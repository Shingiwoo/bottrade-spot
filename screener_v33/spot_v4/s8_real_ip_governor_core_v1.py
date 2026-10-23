"""Cross-process Binance Spot IP-weight governor core, fail closed by default.

Not wired to any live BS/PAPER/Micro broker. Requires complete trusted owner
attestation and a *genuine* header bootstrap from the controlled market sender
before any permit. No HTTP, UDS socket, keys, market endpoint, timer or daemon.
"""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import math
import time
import subprocess
from typing import Any, Mapping

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_market_only_weight_gate_v1 import (
    dynamic_minute_limit, endpoint_weight, used_header,
)

from screener_v33.spot_v4.s8_web_rest_ip_weight_v1 import web_rest_weight

MODEL = "SPOT_V4_S8_G1B_CROSS_PROCESS_IP_GOVERNOR_CORE_V1"
OWNERS = {978: "PAPER", 979: "BS", 980: "MICRO"}
# Observed live Web REST is a fourth same-IP owner, but UID0 Web MUST NOT
# become an authorized broker peer: process UID0 alone cannot distinguish
# fresh-rotation-web from unrelated root-owned programs.
WEB_REST_INVENTORY_OWNER = "WEB_REST"
REQUIRED_INVENTORY_OWNERS = frozenset((*OWNERS.values(), WEB_REST_INVENTORY_OWNER))
WEB_REST_SERVICE = "fresh-rotation-web.service"
PCT = 70
MAX_STATE = 32768
MAX_HEADER_AGE = 8.0
MAX_INFLIGHT_AGE = 15.0
MAX_RETRY = 259200
ROLLOVER_PROBE_WEIGHT = 20
ROLLOVER_MAX_MINUTE_GAP = 2
REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{8,80}$")


class GovernorDenied(MarketOnlyRejected):
    pass


def _int(value: object, minimum: int = 0) -> bool:
    return type(value) is int and value >= minimum


def trusted_policy(policy: Mapping[str, Any]) -> bool:
    """Full same-public-IP sender adoption attestation is mandatory.

    The policy must be provisioned out-of-band by an operator and authenticated
    with its root-owned regular-file DAC, not supplied by a peer's JSON.
    """
    return (
        isinstance(policy, dict)
        and policy.get("model") == "SPOT_V4_G1B_COMPLETE_IP_OWNER_ATTESTATION_V1"
        and policy.get("entire_public_ip_inventory_verified") is True
        and policy.get("all_senders_admission_enforced") is True
        and policy.get("unknown_senders") == []
        and policy.get("owner_uids") == {str(k): v for k, v in OWNERS.items()}
        and isinstance(policy.get("public_ip_inventory_digest"), str)
        and bool(re.fullmatch(r"[0-9a-f]{64}", policy["public_ip_inventory_digest"]))
        and isinstance(policy.get("release_sha_by_owner"), dict)
        and set(policy["release_sha_by_owner"]) == REQUIRED_INVENTORY_OWNERS
        and all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{40}", x)
                for x in policy["release_sha_by_owner"].values())
        and isinstance(policy.get("owner_cap_percent"), dict)
        and set(policy["owner_cap_percent"]) == REQUIRED_INVENTORY_OWNERS
        and all(type(x) is int and 0 < x <= PCT
                for x in policy["owner_cap_percent"].values())
        and sum(policy["owner_cap_percent"].values()) <= PCT
        # An attested declaration MUST refer to the actual Web service and
        # an independently reviewed Web REST quota hook. This metadata is
        # not a runtime proof: only a later verified cutover can set it true.
        and isinstance(policy.get("web_rest_egress"), dict)
        and policy["web_rest_egress"].get("service") == WEB_REST_SERVICE
        and type(policy["web_rest_egress"].get("process_uid")) is int
        and policy["web_rest_egress"]["process_uid"] == 0
        and policy["web_rest_egress"].get("public_rest_api_covered") is True
        and policy["web_rest_egress"].get("shared_ip_admission_enforced") is True
    )


def secure_dir(root: Path, owner_uid: int) -> None:
    if not root.is_absolute() or ".." in root.parts:
        raise GovernorDenied("invalid ledger path")
    meta = root.lstat()
    if (not stat.S_ISDIR(meta.st_mode) or meta.st_uid != owner_uid or
            meta.st_mode & 0o077):
        raise GovernorDenied("shared quota directory unsafe")


def load_policy(path: Path, *, expected_uid: int = 0) -> dict:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            meta = os.fstat(fd)
            if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != expected_uid or
                    meta.st_mode & 0o022 or not 1 <= meta.st_size <= 8192 or
                    meta.st_nlink != 1):
                raise GovernorDenied("untrusted attestation inode")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                item = json.loads(stream.read(8193))
        finally:
            os.close(fd)
        if not trusted_policy(item):
            raise GovernorDenied("incomplete same-IP sender coverage")
        return item
    except (OSError, ValueError, TypeError) as exc:
        raise GovernorDenied("missing or corrupt all-owner attestation") from exc


def _is_verified_web_process(pid: int, uid: int) -> bool:
    """Kernel procfs + exact service MainPID; never accept a JSON claimed UID."""
    if type(pid) is not int or pid <= 1 or type(uid) is not int or uid != 0:
        return False
    try:
        result = subprocess.run(
            ["/usr/bin/systemctl", "show", WEB_REST_SERVICE,
             "-p", "MainPID", "-p", "ActiveState", "--no-pager"],
            capture_output=True, text=True, timeout=3, check=True,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
        )
        fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        if fields.get("ActiveState") != "active" or fields.get("MainPID") != str(pid):
            return False
        lines = (Path("/proc") / str(pid) / "status").read_text()
        matches = re.findall(r"^Uid:\s+(\d+)\s+", lines, re.M)
        if len(matches) != 1 or int(matches[0]) != uid:
            return False
        cg = (Path("/proc") / str(pid) / "cgroup").read_text()
        return any(part == WEB_REST_SERVICE for part in cg.replace("\n", "/").split("/"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


class LockedIPGovernor:
    """Durable conservative IP admissions, never unverified default permits.

    Use only inside a reviewed broker with trusted SO_PEERCRED. The *current*
    running brokers do not invoke this class, so creating a ledger by itself
    is not a production quota cutover.
    """

    def __init__(self, root: Path, attestation: Path,
                 *, owner_uid: int | None = None, policy_uid: int = 0):
        self.root = Path(root)
        self.attestation = Path(attestation)
        self.owner_uid = os.geteuid() if owner_uid is None else owner_uid
        self.policy_uid = policy_uid
        secure_dir(self.root, self.owner_uid)
        self._policy()

    def _policy(self) -> dict:
        return load_policy(self.attestation, expected_uid=self.policy_uid)

    def _locked(self, fn):
        secure_dir(self.root, self.owner_uid)
        self._policy()
        file = self.root / "quota.lock"
        fd = os.open(file, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            m = os.fstat(fd)
            if (not stat.S_ISREG(m.st_mode) or m.st_uid != self.owner_uid
                    or m.st_mode & 0o077 or m.st_nlink != 1):
                raise GovernorDenied("untrusted lock")
            fcntl.flock(fd, fcntl.LOCK_EX)
            return fn()
        finally:
            os.close(fd)

    def _read(self) -> dict:
        p = self.root / "quota.json"
        m = p.lstat()
        if (not stat.S_ISREG(m.st_mode) or m.st_uid != self.owner_uid
                or m.st_mode & 0o077 or m.st_nlink != 1
                or not 1 <= m.st_size <= MAX_STATE):
            raise GovernorDenied("quota state untrusted")
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            raw = os.read(fd, MAX_STATE + 1)
        finally:
            os.close(fd)
        try:
            state = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise GovernorDenied("quota state corrupt") from exc
        if (not isinstance(state, dict) or state.get("model") != MODEL or
                state.get("policy_digest") != self._policy()["public_ip_inventory_digest"] or
                type(state.get("blocked")) is not bool or
                not _int(state.get("minute")) or not _int(state.get("limit"), 1) or
                not _int(state.get("used")) or
                not isinstance(state.get("observed_at"), (int, float)) or
                not isinstance(state.get("inflight"), dict) or
                not _int(state.get("reserved_total")) or
                not _int(state.get("bootstrap_used")) or
                type(state.get("blocked_until")) not in (int, float) or
                not math.isfinite(state["blocked_until"]) or
                state["blocked_until"] < 0 or
                not isinstance(state.get("owner_reserved"), dict) or
                ("rollover_probe" in state and state["rollover_probe"] is not None
                 and (not isinstance(state["rollover_probe"], dict) or
                      set(state["rollover_probe"]) != {"request_id", "minute", "reserved_at"} or
                      not isinstance(state["rollover_probe"]["request_id"], str) or
                      not REQUEST_ID.fullmatch(state["rollover_probe"]["request_id"]) or
                      not _int(state["rollover_probe"]["minute"], 1) or
                      type(state["rollover_probe"]["reserved_at"]) not in (int, float) or
                      not math.isfinite(state["rollover_probe"]["reserved_at"]) or
                      state["rollover_probe"]["minute"] <= state["minute"])) or
                set(state["owner_reserved"]) != REQUIRED_INVENTORY_OWNERS or
                any(not _int(x) for x in state["owner_reserved"].values()) or
                sum(state["owner_reserved"].values()) != state["reserved_total"] or
                not isinstance(state.get("seen_ids"), list) or
                not 0 <= len(state["seen_ids"]) <= 500 or
                state["used"] > state["limit"] or
                state["bootstrap_used"] > state["used"]):

            raise GovernorDenied("quota state schema or owner drift")
        if any(not isinstance(i, str) or not REQUEST_ID.fullmatch(i)
               for i in state["seen_ids"]) or len(set(state["seen_ids"])) != len(state["seen_ids"]):
            raise GovernorDenied("invalid previously seen request IDs")
        used_inflight = 0
        for request, details in state["inflight"].items():
            if (not isinstance(request, str) or not REQUEST_ID.fullmatch(request)
                    or not isinstance(details, dict)
                    or details.get("owner") not in REQUIRED_INVENTORY_OWNERS
                    or not _int(details.get("weight"), 1)
                    or type(details.get("reserved_at")) not in (int, float)
                    or not math.isfinite(details["reserved_at"])):

                raise GovernorDenied("invalid active reservations")
            used_inflight += details["weight"]
        if state["reserved_total"] < used_inflight or state["reserved_total"] > state["limit"]:
            raise GovernorDenied("invalid reserved weight")
        return state

    def _write(self, state: dict) -> None:
        data = json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
        if len(data) > MAX_STATE:
            raise GovernorDenied("quota state exceeds bound")
        fd, tmp = tempfile.mkstemp(prefix=".global-ip-", dir=self.root)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as dest:
                dest.write(data)
                dest.flush()
                os.fsync(dest.fileno())
            os.replace(tmp, self.root / "quota.json")
            dfd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        finally:
            if os.path.lexists(tmp):
                os.unlink(tmp)

    def begin_initial_probe(
        self, *, peer_uid: int, request_id: str, now: float | None = None,
    ) -> None:
        """Durably authorize exactly ONE first-minute public BS exchangeInfo.

        NO HTTP here. Actual egress must be the reviewed fixed-owner gateway.
        A persistent marker prevents retries after process crashes or lost
        responses, and is retained even after a successful bootstrap.
        """
        if type(peer_uid) is not int or peer_uid != 979:
            raise GovernorDenied("first bootstrap reserved for fixed BS principal")
        if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
            raise GovernorDenied("first bootstrap request ID invalid")
        t = time.time() if now is None else now
        if type(t) not in (int,float) or not math.isfinite(t) or t < 0:
            raise GovernorDenied("first bootstrap timestamp invalid")
        def make():
            quota=self.root/"quota.json"
            marker=self.root/"initial-probe.intent"
            if quota.exists() or quota.is_symlink() or marker.exists() or marker.is_symlink():
                raise GovernorDenied("initial bootstrap already spent or uncertain")
            packet={
                "model":"G1B_REAL_FIRST_MINUTE_PROBE_INTENT_V1",
                "request_id":request_id, "minute":int(t//60),
                "reserved_at":t, "peer_uid":peer_uid,
                "policy_digest":self._policy()["public_ip_inventory_digest"],
            }
            fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            try:
                with os.fdopen(fd,"wb") as out:
                    out.write(json.dumps(packet,sort_keys=True).encode())
                    out.flush()
                    os.fsync(out.fileno())
                dfd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(dfd)
                finally:os.close(dfd)
            except BaseException:
                # The intent must remain poisoned even if fsync fails.
                raise
        self._locked(make)

    def complete_initial_probe(
        self, request_id: str, info: Mapping[str, Any],
        headers: Mapping[str, Any], *, status: int, now: float | None = None,
    ) -> None:
        """Commit only SAME upstream 200 body + IP header of reserved send.

        On any invalid reply the persistent intent remains: no automatic
        second bootstrap, no invented remaining quota, no retries.
        """
        if type(status) is not int or status != 200:
            raise GovernorDenied("initial Binance bootstrap failed: operator hold")
        limit=dynamic_minute_limit(info)
        used=used_header(headers)
        t=time.time() if now is None else now
        if (type(t) not in (int,float) or not math.isfinite(t)
                or not 0 <= used <= limit
                or not isinstance(request_id,str) or not REQUEST_ID.fullmatch(request_id)):
            raise GovernorDenied("invalid initial Binance proof: operator hold")
        def commit():
            marker=self.root/"initial-probe.intent"
            meta=marker.lstat()
            if (not stat.S_ISREG(meta.st_mode) or meta.st_uid!=self.owner_uid
                    or meta.st_mode&0o077 or meta.st_nlink!=1
                    or not 1<=meta.st_size<=1024):
                raise GovernorDenied("initial intent file untrusted")
            fd=os.open(marker,os.O_RDONLY|os.O_NOFOLLOW)
            try:
                proof=json.loads(os.read(fd,1025))
            finally:os.close(fd)
            if (proof.get("model")!="G1B_REAL_FIRST_MINUTE_PROBE_INTENT_V1"
                    or proof.get("request_id")!=request_id
                    or proof.get("peer_uid")!=979
                    or proof.get("policy_digest")!=self._policy()["public_ip_inventory_digest"]
                    or proof.get("minute")!=int(t//60)
                    or type(proof.get("reserved_at")) not in (int,float)
                    or t<proof["reserved_at"]
                    or t-proof["reserved_at"]>MAX_INFLIGHT_AGE
                    or (self.root/"quota.json").exists()
                    or (self.root/"quota.json").is_symlink()
                    or ROLLOVER_PROBE_WEIGHT > limit *
                        self._policy()["owner_cap_percent"]["BS"]//100):
                raise GovernorDenied("initial proof replay, stale or unexpected")
            owners={owner:0 for owner in REQUIRED_INVENTORY_OWNERS}
            owners["BS"]=ROLLOVER_PROBE_WEIGHT
            self._write({
                "model":MODEL,
                "policy_digest":proof["policy_digest"],
                "minute":int(t//60),
                "limit":limit,"used":used,"bootstrap_used":used,
                "observed_at":t,"reserved_total":ROLLOVER_PROBE_WEIGHT,
                "inflight":{},"seen_ids":[request_id],
                "owner_reserved":owners,"blocked":False,"blocked_until":0,
            })
            # Keep first-probe intent on disk forever as a replay tombstone.
        self._locked(commit)

    def bootstrap(self, info: Mapping[str, Any], headers: Mapping[str, Any],
                  *, now: float | None = None) -> None:
        """Trusted response bootstrap; not callable from untrusted UDS frames."""
        limit = dynamic_minute_limit(info)
        used = used_header(headers)
        t = time.time() if now is None else now
        if (type(t) not in (int, float) or not math.isfinite(t) or
                not (0 <= used <= limit) or t < 0):
            raise GovernorDenied("invalid real-IP bootstrap")
        def start():
            # Never quietly replenish budget in the same minute or on
            # process restart. Explicit new-minute response is mandatory.
            p = self.root / "quota.json"
            # New live senders must not circumvent an outstanding (or once
            # successful) first-minute intent via legacy bootstrap().
            if (self.root / "initial-probe.intent").exists() or (
                    self.root / "initial-probe.intent").is_symlink():
                raise GovernorDenied("initial probe already reserved; no legacy bootstrap")
            if p.exists() or p.is_symlink():
                old = self._read()
                if int(t // 60) <= old["minute"]:
                    raise GovernorDenied("quota cannot be reseeded or replayed")
                if old["inflight"] or old.get("rollover_probe") is not None:
                    raise GovernorDenied("unreconciled send/probe prevents rollover")
                if old["blocked"]:
                    raise GovernorDenied("blocked ledger requires operator recovery")
            self._write({
                "model": MODEL,
                "policy_digest": self._policy()["public_ip_inventory_digest"],
                "minute": int(t // 60),
                "limit": limit, "used": used, "bootstrap_used": used,
                "observed_at": t, "reserved_total": 0,
                "inflight": {}, "seen_ids": [],
                "owner_reserved": {owner: 0 for owner in REQUIRED_INVENTORY_OWNERS},
                "blocked": False, "blocked_until": 0,
            })
        self._locked(start)

    def begin_minute_probe(
        self, *, peer_uid: int, request_id: str, now: float | None = None
    ) -> None:
        """Reserve ONLY one real next-minute exchangeInfo control-plane GET.

        This method sends NOTHING. Only a trusted UID979 BS market-only
        broker may use its permit to issue exactly one real exchangeInfo GET.
        An arbitrary peer packet, Web/root caller or simulated time cannot
        acquire a normal Spot market permit from this method.
        """
        if type(peer_uid) is not int or peer_uid != 979:
            raise GovernorDenied("only reviewed BS bootstrap sender admitted")
        if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
            raise GovernorDenied("minute probe identifier invalid")
        t = time.time() if now is None else now
        if type(t) not in (int, float) or not math.isfinite(t) or t < 0:
            raise GovernorDenied("minute probe timestamp invalid")
        def record():
            state = self._read()
            minute = int(t // 60)
            if (state["blocked"] or t < state["blocked_until"] or
                    minute <= state["minute"] or
                    minute - state["minute"] > ROLLOVER_MAX_MINUTE_GAP or
                    state["inflight"] or state.get("rollover_probe") is not None or
                    request_id in state["seen_ids"] or
                    state["limit"] < ROLLOVER_PROBE_WEIGHT):
                raise GovernorDenied("rollover probe unsafe or already in progress")
            # Cannot issue a SECOND probe while first is uncertain; WAL-like
            # fsync of intent happens before network permission is returned.
            state["rollover_probe"] = {
                "request_id": request_id, "minute": minute, "reserved_at": t,
            }
            self._write(state)
        self._locked(record)

    def complete_minute_probe(
        self, request_id: str, info: Mapping[str, Any],
        headers: Mapping[str, Any], *, status: int, now: float | None = None,
    ) -> None:
        """Commit actual new-minute rateLimits+header from ONE original GET.

        A timeout, 429/418, malformed/missing header or untrusted body
        permanently holds the old ledger for operator review.
        """
        t = time.time() if now is None else now
        try:
            if type(status) is not int or status != 200:
                raise GovernorDenied("bootstrap response not successful")
            limit = dynamic_minute_limit(info)
            used = used_header(headers)
            if (type(t) not in (int, float) or not math.isfinite(t) or
                    not 0 <= used <= limit or
                    not isinstance(request_id, str) or
                    not REQUEST_ID.fullmatch(request_id)):
                raise GovernorDenied("bootstrap response invalid")
            def finish():
                old = self._read()
                probe = old.get("rollover_probe")
                if (old["blocked"] or old["inflight"] or
                        not isinstance(probe, dict) or
                        probe["request_id"] != request_id or
                        probe["minute"] != int(t // 60) or
                        t < probe["reserved_at"] or
                        t - probe["reserved_at"] > MAX_INFLIGHT_AGE):
                    raise GovernorDenied("bootstrap probe mismatch, uncertain")
                # The authorized exchangeInfo cost is retained as spent for
                # the new minute (no free control-plane market calls).
                owners = {name: 0 for name in REQUIRED_INVENTORY_OWNERS}
                owners["BS"] = ROLLOVER_PROBE_WEIGHT
                if ROLLOVER_PROBE_WEIGHT > limit * self._policy()["owner_cap_percent"]["BS"] // 100:
                    raise GovernorDenied("bootstrap outside BS cap")
                self._write({
                    "model": MODEL,
                    "policy_digest": self._policy()["public_ip_inventory_digest"],
                    "minute": int(t // 60),
                    "limit": limit, "used": used, "bootstrap_used": used,
                    "observed_at": t, "reserved_total": ROLLOVER_PROBE_WEIGHT,
                    "inflight": {}, "seen_ids": [request_id],
                    "owner_reserved": owners, "blocked": False,
                    "blocked_until": 0, "rollover_probe": None,
                })
            self._locked(finish)
        except (OSError, ValueError, TypeError, MarketOnlyRejected):
            # On any uncertain send or receipt, maintain explicit operator
            # recovery gate. No automatic retry, no fresh budget invented.
            self.poison(headers=headers if isinstance(headers, Mapping) else None)
            raise

    def reserve(self, path: str, params: Mapping[str, str],
                *, peer_uid: int, request_id: str,
                now: float | None = None) -> int:
        if type(peer_uid) is not int or peer_uid not in OWNERS:
            raise GovernorDenied("kernel UID not in full-owner inventory")
        if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
            raise GovernorDenied("request identifier not valid")
        cost = endpoint_weight(path, params)
        return self._reserve_owner(
            OWNERS[peer_uid], cost, request_id=request_id, now=now
        )

    def reserve_web(
        self, url: str, *, peer_pid: int, peer_uid: int,
        request_id: str, now: float | None = None,
    ) -> int:
        """For a FUTURE trusted UDS SO_PEERCRED handler; not live-wired.

        UID0 is NOT an approved BS/PAPER/Micro peer. For root Web, require
        the current systemd MainPID AND kernel procfs UID/cgroup match.
        """
        if not _is_verified_web_process(peer_pid, peer_uid):
            raise GovernorDenied("untrusted Web REST service identity")
        _path, cost = web_rest_weight(url)
        if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
            raise GovernorDenied("Web request ID untrusted")
        return self._reserve_owner("WEB_REST", cost, request_id=request_id, now=now)

    def _reserve_owner(
        self, owner: str, cost: int, *, request_id: str, now: float | None = None
    ) -> int:
        if owner not in REQUIRED_INVENTORY_OWNERS or type(cost) is not int or cost <= 0:
            raise GovernorDenied("invalid owner weight")
        t = time.time() if now is None else now
        if type(t) not in (int, float) or not math.isfinite(t):
            raise GovernorDenied("invalid admission time")
        def add():
            state = self._read()
            if (state["blocked"] or t < state["blocked_until"] or
                    t < state["observed_at"] or
                    t - state["observed_at"] > MAX_HEADER_AGE or
                    int(t // 60) != state["minute"] or
                    any(t - float(v.get("reserved_at", t)) > MAX_INFLIGHT_AGE
                        for v in state["inflight"].values())):
                raise GovernorDenied("stale or blocked global IP evidence")
            if request_id in state["seen_ids"]:
                raise GovernorDenied("replayed send identifier")
            if len(state["seen_ids"]) >= 500:
                raise GovernorDenied("request ID ledger full")
            # Preserve existing PAPER/BS capacity; a future Micro sender
            # cannot consume the full IP budget merely because it's free.
            owner_cap = state["limit"] * self._policy()["owner_cap_percent"][owner] // 100
            if state["owner_reserved"][owner] + cost > owner_cap:
                raise GovernorDenied("owner-specific budget exhausted")
            # Conservative: counted reservations remain spent for the entire
            # minute, even after their responses are reconciled.
            effective = max(state["used"], state["reserved_total"] + state["bootstrap_used"])
            if effective + cost > state["limit"] * PCT // 100:
                raise GovernorDenied("shared IP soft cap exhausted")
            state["reserved_total"] += cost
            state["owner_reserved"][owner] += cost
            state["seen_ids"].append(request_id)
            state["inflight"][request_id] = {
                "owner": owner, "weight": cost, "reserved_at": t}
            self._write(state)
            return cost
        return self._locked(add)

    def observe(self, request_id: str, status: int,
                headers: Mapping[str, Any], *, now: float | None = None) -> None:
        # 429/418 never initiate an automatic retry. Persist a minimum
        # Retry-After cooldown but retain blocked=True until operator recovery.
        if type(status) is not int or status != 200:
            self.poison(headers=headers)
            raise GovernorDenied("upstream failed or rate limited; IP blocked")
        try:
            actual = used_header(headers)
        except MarketOnlyRejected:
            self.poison()
            raise
        t = time.time() if now is None else now
        if type(t) not in (int, float) or not math.isfinite(t):
            self.poison()
            raise GovernorDenied("invalid response timestamp")
        def update():
            state = self._read()
            reserved = state["inflight"].get(request_id)
            if (state["blocked"] or not isinstance(reserved, dict) or
                    int(t // 60) != state["minute"] or
                    t < state["observed_at"] or
                    t < reserved["reserved_at"] or
                    t - reserved["reserved_at"] > MAX_INFLIGHT_AGE or
                    actual > state["limit"]):
                state["blocked"] = True
                self._write(state)
                raise GovernorDenied("unreconciled IP response")
            # Binance's used-weight response header is an IP-wide sample.
            # With multiple concurrent real upstream GETs, an older response
            # may arrive *after* a newer response with a larger 1m counter.
            # A smaller observation must NEVER reduce the accounted budget,
            # but is not itself an IP ban or proof of response corruption.
            # Our durable reserved_total remains spent for the minute.
            state["used"] = max(state["used"], actual)
            state["observed_at"] = t
            state["inflight"].pop(request_id)
            self._write(state)
        self._locked(update)

    def poison(self, *, headers: Mapping[str, Any] | None = None) -> None:
        delay = 120
        if isinstance(headers, Mapping):
            fields = [str(value) for name, value in headers.items()
                      if isinstance(name, str) and name.lower() == "retry-after"]
            if len(fields) == 1 and re.fullmatch(r"[1-9][0-9]{0,5}", fields[0]):
                delay = min(int(fields[0]), MAX_RETRY)
        until = time.time() + delay
        def block():
            state = self._read()
            state["blocked"] = True
            state["blocked_until"] = max(state["blocked_until"], until)
            self._write(state)
        self._locked(block)
