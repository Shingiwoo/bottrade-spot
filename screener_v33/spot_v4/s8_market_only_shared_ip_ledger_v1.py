"""Multi-process S8 Spot IP-budget ledger: SYNTHETIC/OFFLINE only.

Uses local secure files + POSIX flock so multiple existing S8 broker *processes*
can coordinate reservation experiments on ONE machine without a new daemon/IP.
NOT authentic Binance request authorization: real shared-IP tenant coverage,
trusted bootstrap, kernel peer-to-owner identity and actual HTTP retry attempts
still require separate full G1B approval. The actual broker CLI remains OFF.
"""
from __future__ import annotations

import fcntl
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import time
from typing import Any, Mapping

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_market_only_weight_gate_v1 import (
    endpoint_weight, used_header,
)

MODEL = "SPOT_V4_S8_G1B_SYNTHETIC_MULTIPROCESS_IP_LEDGER_V1"
SCOPE = "SYNTHETIC_SINGLE_IP_ONLY"
OWNERS = frozenset({"ORIGINAL_UNIFIED_BS", "SIGNAL_DEV_PAPER"})
MAX_AGE = 12
CAP_PERCENT = 70
MAX_STATE_BYTES = 16384


def validated_identity(uid_to_owner: Mapping[int, str]) -> dict[int, str]:
    if not isinstance(uid_to_owner, dict) or len(uid_to_owner) != 2:
        raise MarketOnlyRejected("complete two-owner peer identity map required")
    if set(uid_to_owner.values()) != OWNERS:
        raise MarketOnlyRejected("both unique original owners required")
    if any(type(uid) is not int or uid <= 0 for uid in uid_to_owner):
        # Currently both original VPS services run as uid 0. Not separable!
        raise MarketOnlyRejected("root or invalid owner peer UID")
    return dict(uid_to_owner)


def secure_root(path: Path) -> Path:
    if path.is_symlink() or not path.is_dir():
        raise MarketOnlyRejected("shared ledger root absent or symlink")
    meta = path.stat()
    if (meta.st_uid != os.geteuid() or meta.st_mode & 0o077 or
            not stat.S_ISDIR(meta.st_mode)):
        raise MarketOnlyRejected("shared ledger root not owner-private 0700")
    return path.resolve()


def open_lock(root: Path) -> int:
    path = root / "quota.lock"
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    m = os.fstat(fd)
    if (not stat.S_ISREG(m.st_mode) or m.st_uid != os.geteuid() or
            m.st_nlink != 1 or m.st_mode & 0o077):
        os.close(fd)
        raise MarketOnlyRejected("untrusted quota lock inode")
    return fd


def read_state(root: Path) -> dict[str, Any]:
    p = root / "quota.json"
    if p.is_symlink() or not p.is_file():
        raise MarketOnlyRejected("quota not explicitly seeded")
    m = p.stat()
    if m.st_uid != os.geteuid() or m.st_nlink != 1 or m.st_mode & 0o077 or m.st_size > MAX_STATE_BYTES:
        raise MarketOnlyRejected("quota state permission or size invalid")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        raw = os.read(fd, MAX_STATE_BYTES + 1)
    finally:
        os.close(fd)
    try:
        data = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise MarketOnlyRejected("corrupt quota state") from exc
    if not isinstance(data, dict):
        raise MarketOnlyRejected("invalid quota state")
    return data


def write_state(root: Path, data: Mapping[str, Any]) -> None:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if len(encoded) > MAX_STATE_BYTES:
        raise MarketOnlyRejected("quota state exceeds size limit")
    fd, temp = tempfile.mkstemp(prefix=".s8-ip-", dir=root)
    target = root / "quota.json"
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(encoded)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, target)
        fd2 = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd2)
        finally:
            os.close(fd2)
    finally:
        if os.path.lexists(temp):
            os.unlink(temp)


class SyntheticSharedIPLedger:
    """Only fake data may seed this ledger; caller identity must be trusted UID.

    Atomic reserve and observe persist across separate Linux processes.
    Does not send or authorize HTTP; no live bootstrap or retry reconciliation.
    """

    def __init__(self, directory: Path, *, scope: str = SCOPE,
                 uid_to_owner: Mapping[int, str]):
        if scope != SCOPE:
            raise MarketOnlyRejected("real IP scope not authorized")
        self.root = secure_root(Path(directory))
        self.uid_to_owner = validated_identity(uid_to_owner)

    def _locked(self, callback):
        secure_root(self.root)
        fd = open_lock(self.root)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            return callback()
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def seed_synthetic(self, *, limit: int, observed_weight: int,
                       observed_at: int, owner_caps: Mapping[str, int]) -> None:
        if (any(type(x) is not int for x in (limit, observed_weight, observed_at))
                or not 0 < limit <= 1000000
                or not 0 <= observed_weight <= limit
                or observed_at < 0):
            raise MarketOnlyRejected("synthetic bootstrap values invalid")
        if (not isinstance(owner_caps, dict) or set(owner_caps) != OWNERS
                or any(type(v) is not int or v < 0 for v in owner_caps.values())
                or sum(owner_caps.values()) > limit * CAP_PERCENT // 100):
            raise MarketOnlyRejected("incomplete or unsafe original owner caps")
        def write_once():
            p = self.root / "quota.json"
            if p.exists() or p.is_symlink():
                raise MarketOnlyRejected("existing quota cannot be reseeded")
            record = {
                "model": MODEL, "scope": SCOPE,
                "minute": observed_at // 60,
                "observed_at": observed_at, "limit": limit,
                "initial_header": observed_weight,
                "last_header": observed_weight,
                "owner_uids": {str(k): v for k,v in self.uid_to_owner.items()},
                "owner_caps": dict(owner_caps),
                "owner_reserved": {k:0 for k in OWNERS},
                "total_reserved": 0, "blocked": False,
                "live_request_authorized": False,
            }
            write_state(self.root, record)
        self._locked(write_once)

    def _validate_state(self, state: Mapping[str, Any]) -> None:
        if (state.get("model") != MODEL or state.get("scope") != SCOPE or
                state.get("owner_uids") != {str(k):v for k,v in self.uid_to_owner.items()} or
                state.get("live_request_authorized") is not False):
            raise MarketOnlyRejected("untrusted ledger scope or owner mapping")
        expected = ("minute","limit","initial_header",
                    "last_header","total_reserved")
        if any(type(state.get(k)) is not int or state[k] < 0 for k in expected):
            raise MarketOnlyRejected("malformed quota counters")
        if (type(state.get("observed_at")) not in (int,float) or
                not math.isfinite(state["observed_at"]) or state["observed_at"] < 0):
            raise MarketOnlyRejected("invalid observation time")
        owners = state.get("owner_caps")
        spent = state.get("owner_reserved")
        if (not isinstance(owners, dict) or not isinstance(spent, dict) or
                set(owners) != OWNERS or set(spent) != OWNERS or
                any(type(owners[k]) is not int or type(spent[k]) is not int or
                    owners[k] < 0 or spent[k] < 0 or spent[k] > owners[k]
                    for k in OWNERS) or
                sum(spent.values()) != state["total_reserved"] or
                sum(owners.values()) > state["limit"] * CAP_PERCENT // 100):
            raise MarketOnlyRejected("corrupt per-owner quota accounting")
        if (state["initial_header"] > state["last_header"] or
                state["last_header"] > state["limit"] or
                state["initial_header"] + state["total_reserved"] > state["limit"] or
                type(state.get("blocked")) is not bool):
            raise MarketOnlyRejected("impossible IP ledger state")

    def reserve(self, path: str, params: Mapping[str,str], *,
                peer_uid: int, now: float | None = None) -> int:
        cost = endpoint_weight(path, params)
        if type(peer_uid) is not int or peer_uid not in self.uid_to_owner:
            raise MarketOnlyRejected("unknown or shared owner UID")
        if not isinstance(now, (int,float)) or type(now) is bool:
            raise MarketOnlyRejected("invalid clock")
        t = time.time() if now is None else float(now)
        def commit():
            state = read_state(self.root)
            self._validate_state(state)
            if state["blocked"]:
                raise MarketOnlyRejected("global synthetic ledger blocked")
            if (int(t // 60) != state["minute"] or
                    not state["observed_at"] <= t < state["observed_at"] + MAX_AGE):
                raise MarketOnlyRejected("unobserved window or stale header")
            owner = self.uid_to_owner[peer_uid]
            if state["owner_reserved"][owner] + cost > state["owner_caps"][owner]:
                raise MarketOnlyRejected("owner weight allocation exhausted")
            effective_used = max(
                state["initial_header"] + state["total_reserved"],
                state["last_header"],
            )
            if effective_used + cost > state["limit"] * CAP_PERCENT // 100:
                raise MarketOnlyRejected("IP conservative shared budget exhausted")
            state["owner_reserved"][owner] += cost
            state["total_reserved"] += cost
            write_state(self.root, state)
            return cost
        return self._locked(commit)

    def observe(self, status: int, headers: Mapping[str,Any], *,
                now: float | None = None) -> None:
        try:
            observed = used_header(headers)
        except MarketOnlyRejected:
            self.poison()
            raise
        if type(status) is not int or status != 200:
            self.poison()
            raise MarketOnlyRejected("upstream error blocks synthetic ledger")
        t = time.time() if now is None else float(now)
        def reconcile():
            state = read_state(self.root)
            self._validate_state(state)
            if (state["blocked"] or int(t // 60) != state["minute"] or
                    not state["observed_at"] <= t < state["observed_at"] + MAX_AGE or
                    observed < state["last_header"] or observed > state["limit"]):
                state["blocked"] = True
                write_state(self.root, state)
                raise MarketOnlyRejected("untrusted global header reconciliation")
            state["last_header"] = observed
            state["observed_at"] = t
            write_state(self.root, state)
        self._locked(reconcile)

    def poison(self) -> None:
        def mark():
            state = read_state(self.root)
            self._validate_state(state)
            state["blocked"] = True
            write_state(self.root, state)
        self._locked(mark)

    @property
    def blocked(self) -> bool:
        def read():
            state = read_state(self.root)
            self._validate_state(state)
            return state["blocked"]
        return self._locked(read)

    @property
    def synthetic_only(self) -> bool:
        return True
