"""G2.7B fixed-path root-only OBSERVATIONAL owner snapshot reader (not issuer).

Separate from historical UID979 G2.7/PAPER. The future observational
process UID/group and root-controlled state path must be separately provisioned
and independently approved. No root-side write, marker, HMAC, Stage authority
or service activation occurs here. Production interface has NO path/UID override.

This is a source-only candidate until G1 review and immutable release.
"""
from __future__ import annotations

from datetime import datetime, timezone
import grp
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
from typing import Any, Mapping

from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import (
    OWNER_MODELS, _digest,
)

MODEL = "SPOT_V4_P1_G27B_OBSERVATION_OWNER_FD_V1"
OWNER = "spotv4observe"
STATE = Path("/var/lib/bottrade-spot-s8/bs-observation-v1")
MAX_FILE = 8_000_000
MAX_ROWS = 20_000
MAX_AGE_SECONDS = 900
MAX_OWNER_SKEW_SECONDS = 180
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
SYMBOL = re.compile(r"[A-Z0-9]{3,20}\Z")
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK


class ObservationOwnerRejected(ValueError):
    """Fail closed when a dedicated observer snapshot cannot be authenticated."""


def _utc(text: Any) -> datetime:
    if not isinstance(text, str) or not 1 <= len(text) <= 45:
        raise ObservationOwnerRejected("OBSERVATION_SOURCE_TIME_INVALID")
    try:
        stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ObservationOwnerRejected("OBSERVATION_SOURCE_TIME_INVALID") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ObservationOwnerRejected("OBSERVATION_SOURCE_TIME_NAIVE")
    return stamp.astimezone(timezone.utc)


def _verify_dir(fd: int, *, uid: int, gid: int, mode: int = 0o700) -> os.stat_result:
    st = os.fstat(fd)
    if (not stat.S_ISDIR(st.st_mode) or st.st_uid != uid or st.st_gid != gid
            or stat.S_IMODE(st.st_mode) != mode):
        raise ObservationOwnerRejected("OBSERVATION_DIRECTORY_OWNER_OR_MODE_DRIFT")
    return st


def _open_fixed_state(owner_uid: int, owner_gid: int) -> int:
    """Production-only root-anchored nofollow FD walk, includes / ancestors."""
    fd = os.open("/", DIR_FLAGS)
    try:
        root = os.fstat(fd)
        if (root.st_uid != 0 or not stat.S_ISDIR(root.st_mode)
                or (root.st_mode & 0o022)):
            raise ObservationOwnerRejected("OBSERVATION_ROOT_ANCESTOR_UNTRUSTED")
        for index, part in enumerate(STATE.parts[1:], 1):
            newfd = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = newfd
            st = os.fstat(fd)
            last = index == len(STATE.parts) - 1
            if last:
                _verify_dir(fd, uid=owner_uid, gid=owner_gid)
            elif (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0
                  or (st.st_mode & 0o022)):
                raise ObservationOwnerRejected("OBSERVATION_PARENT_UNTRUSTED")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _read_json_file(dirfd: int, *, uid: int, gid: int, same_dev: int) -> dict:
    fd = -1
    try:
        fd = os.open("latest.json", FILE_FLAGS, dir_fd=dirfd)
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != uid or st.st_gid != gid
                or stat.S_IMODE(st.st_mode) != 0o600
                or st.st_nlink != 1 or st.st_dev != same_dev
                or not 2 <= st.st_size <= MAX_FILE):
            raise ObservationOwnerRejected("OBSERVATION_SNAPSHOT_OWNER_OR_MODE_DRIFT")
        data = os.read(fd, MAX_FILE + 1)
        after = os.fstat(fd)
        if (len(data) != st.st_size or st.st_ino != after.st_ino
                or st.st_dev != after.st_dev or st.st_size != after.st_size
                or st.st_mtime_ns != after.st_mtime_ns):
            raise ObservationOwnerRejected("OBSERVATION_SNAPSHOT_RACED")
    finally:
        if fd >= 0:
            os.close(fd)

    def _no_dupes(pairs: list) -> dict:
        result = {}
        for key, val in pairs:
            if key in result:
                raise ObservationOwnerRejected("OBSERVATION_SNAPSHOT_DUPLICATE_JSON_KEY")
            result[key] = val
        return result

    def _no_constant(_value: str) -> Any:
        raise ObservationOwnerRejected("OBSERVATION_SNAPSHOT_NONFINITE_NUMBER")

    try:
        parsed = json.loads(
            data, object_pairs_hook=_no_dupes, parse_constant=_no_constant)
    except (UnicodeError, ValueError) as exc:
        if isinstance(exc, ObservationOwnerRejected):
            raise
        raise ObservationOwnerRejected("OBSERVATION_SNAPSHOT_MALFORMED_JSON") from exc
    if not isinstance(parsed, dict):
        raise ObservationOwnerRejected("OBSERVATION_SNAPSHOT_MODEL_NOT_OBJECT")
    return parsed


def _read_four_at_state_fd(statefd: int, *, uid: int, gid: int) -> dict[str, dict]:
    """Fixture-injectable internal reader; never grants root-trusted provenance."""
    if type(uid) is not int or type(gid) is not int or uid <= 0 or gid <= 0:
        raise ObservationOwnerRejected("OBSERVATION_OWNER_ID_INVALID")
    home = _verify_dir(statefd, uid=uid, gid=gid)
    researchfd = -1
    try:
        researchfd = os.open("research", DIR_FLAGS, dir_fd=statefd)
        research = _verify_dir(researchfd, uid=uid, gid=gid)
        if research.st_dev != home.st_dev:
            raise ObservationOwnerRejected("OBSERVATION_RESEARCH_DEVICE_DRIFT")
        result = {}
        for key, (folder, _, _, _) in OWNER_MODELS.items():
            one = -1
            try:
                one = os.open(folder, DIR_FLAGS, dir_fd=researchfd)
                st = _verify_dir(one, uid=uid, gid=gid)
                if st.st_dev != home.st_dev:
                    raise ObservationOwnerRejected("OBSERVATION_OWNER_DEVICE_DRIFT")
                result[key] = _read_json_file(
                    one, uid=uid, gid=gid, same_dev=home.st_dev)
            finally:
                if one >= 0:
                    os.close(one)
        return result
    finally:
        if researchfd >= 0:
            os.close(researchfd)


def verify_four_observer_packets(
    *, packets: Mapping[str, Any], witness: Mapping[str, Any], checked_at: str,
) -> dict[str, Any]:
    """Content-only pure join; hashes supplied by caller are NOT root auth."""
    if (not isinstance(packets, Mapping) or set(packets) != set(OWNER_MODELS)
            or not isinstance(witness, Mapping)
            or set(witness) != {"symbol", "source_packet_sha256"}):
        raise ObservationOwnerRejected("OBSERVATION_SOURCE_WITNESS_SCHEMA")
    symbol = witness["symbol"]
    digests = witness["source_packet_sha256"]
    if (not isinstance(symbol, str) or not SYMBOL.fullmatch(symbol)
            or not isinstance(digests, Mapping)
            or set(digests) != set(OWNER_MODELS) | {"native_htf", "stage_fact"}
            or any(not isinstance(h, str) or not HEX64.fullmatch(h)
                   for h in digests.values())):
        raise ObservationOwnerRejected("OBSERVATION_SOURCE_DIGEST_SCHEMA")
    now = _utc(checked_at)
    matches = {}
    stamps = []
    opportunity_id = None
    for key, (_, model, rows_name, stamp_name) in OWNER_MODELS.items():
        packet = packets[key]
        if (not isinstance(packet, dict) or packet.get("model") != model
                or not isinstance(packet.get(rows_name), list)
                or not 1 <= len(packet[rows_name]) <= MAX_ROWS):
            raise ObservationOwnerRejected("OBSERVATION_OWNER_MODEL_DRIFT:" + key)
        stamp = _utc(packet.get(stamp_name))
        if not 0 <= (now - stamp).total_seconds() <= MAX_AGE_SECONDS:
            raise ObservationOwnerRejected("OBSERVATION_OWNER_STALE:" + key)
        stamps.append(stamp)
        rows = packet[rows_name]
        by_hash = [r for r in rows if isinstance(r, dict) and r.get("symbol") == symbol
                   and _digest(r) == digests[key]]
        if len(by_hash) != 1:
            raise ObservationOwnerRejected("OBSERVATION_SOURCE_ROW_NOT_UNIQUE:" + key)
        row = by_hash[0]
        ident = row.get("opportunity_id")
        if not isinstance(ident, str) or not 1 <= len(ident) <= 128:
            raise ObservationOwnerRejected("OBSERVATION_OPPORTUNITY_ID_INVALID")
        # A unique digest is insufficient if two rows claim the same episode
        # with different payload bytes.
        if sum(isinstance(item, dict) and item.get("symbol") == symbol
               and item.get("opportunity_id") == ident for item in rows) != 1:
            raise ObservationOwnerRejected("OBSERVATION_DUPLICATE_EPISODE:" + key)
        if opportunity_id is None:
            opportunity_id = ident
        elif opportunity_id != ident:
            raise ObservationOwnerRejected("OBSERVATION_CROSS_OWNER_EPISODE_DRIFT")
        mcid = row.get("market_context_id")
        if not isinstance(mcid, str) or not 1 <= len(mcid) <= 128:
            raise ObservationOwnerRejected("OBSERVATION_MARKET_CONTEXT_ID_MISSING:" + key)
        matches[key] = row
    if (max(stamps) - min(stamps)).total_seconds() > MAX_OWNER_SKEW_SECONDS:
        raise ObservationOwnerRejected("OBSERVATION_CROSS_OWNER_SNAPSHOT_SKEW")
    if len({r["market_context_id"] for r in matches.values()}) != 1:
        raise ObservationOwnerRejected("OBSERVATION_CROSS_OWNER_CONTEXT_DRIFT")
    market = _utc(matches["market_context"].get("market_data_as_of"))
    if not 0 <= (now - market).total_seconds() <= MAX_AGE_SECONDS:
        raise ObservationOwnerRejected("OBSERVATION_MARKET_SOURCE_STALE")
    # Include the complete client-hashed packet family ONLY as a comparison
    # fingerprint. Root has not independently rebuilt the Native HTF/Stage.
    packet_family = hashlib.sha256(json.dumps(
        {"symbol": symbol, "opportunity_id": opportunity_id,
         "market_context_id": matches["market_context"]["market_context_id"],
         "packet_sha256": dict(digests)},
        sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode()).hexdigest()
    return {
        "model": MODEL,
        "status": "FOUR_OBSERVATIONAL_OWNER_CONTENT_MATCH_ONLY",
        "packet_family_sha256": packet_family,
        "canonical_market_data_as_of": market.isoformat().replace("+00:00", "Z"),
        "matched_owner_count": 4,
        "root_fd_origin_checked": False,
        "new_observer_uid_provisioned": False,
        "market_issuer_authenticated": False,
        "native_htf_independently_verified": False,
        "stage_fact_independently_verified": False,
        "root_prior_ledger_verified": False,
        "root_signed_receipt_committed": False,
        "p1_runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def require_root_observer_owner_sources(
    *, witness: Mapping[str, Any],
) -> dict[str, Any]:
    """The ONLY production entrypoint: fixed path/username, root, clock.

    No user-controlled source path, owner UID/GID or evaluation timestamp.
    Even fully matched owner packets still do not prove market or Stage origin.
    """
    if os.geteuid() != 0:
        raise ObservationOwnerRejected("OBSERVATION_ROOT_SUPERVISOR_REQUIRED")
    try:
        user = pwd.getpwnam(OWNER)
        group = grp.getgrnam(OWNER)
        canonical_user = pwd.getpwuid(user.pw_uid)
        canonical_group = grp.getgrgid(group.gr_gid)
    except KeyError as exc:
        raise ObservationOwnerRejected("OBSERVATION_DEDICATED_OWNER_NOT_PROVISIONED") from exc
    if canonical_user.pw_name != OWNER or canonical_group.gr_name != OWNER:
        raise ObservationOwnerRejected('OBSERVATION_NSS_ID_ALIAS_COLLISION')
    if (user.pw_uid in (0, 979) or user.pw_uid < 100
            or user.pw_gid != group.gr_gid
            or group.gr_gid in (0, 973) or group.gr_gid < 100):
        raise ObservationOwnerRejected("OBSERVATION_OWNER_CONFLICTS_WITH_PAPER")
    fd = -1
    try:
        fd = _open_fixed_state(user.pw_uid, group.gr_gid)
        packets = _read_four_at_state_fd(fd, uid=user.pw_uid, gid=group.gr_gid)
        result = verify_four_observer_packets(
            packets=packets, witness=witness,
            checked_at=datetime.now(timezone.utc).isoformat())
        result["root_fd_origin_checked"] = True
        result["new_observer_uid_provisioned"] = True
        return result
    except OSError as exc:
        raise ObservationOwnerRejected("OBSERVATION_PROTECTED_STATE_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)
