"""G2.10 bounded READ-ONLY root-native prior Stage V2 chain inspection.

Source gate only: no signer, market issuer, reservation, append, or approval.
Production root path/UID are fixed and cannot be overridden by caller data.
"""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import re
import stat
from typing import Any

from screener_v33.spot_v4.stage_episode_continuity_v2 import (
    PRIOR_MODEL, STAGE_MODEL, _digest, _stamp,
)
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import _check_v2_chain
from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import (
    ROOT_UID, STORE_ROOT, LEDGER_NAME, LOCK_NAME, MAX_LEDGER_BYTES,
    _audit_private_store_fd,
)

MAX_LINE = 200_000
MAX_CHAIN_ROWS = 2048
HEX64 = re.compile(r"[0-9a-f]{64}\Z")

class PriorLedgerRejected(ValueError):
    """No trusted prior Stage can be selected."""


def _reject_dupes(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PriorLedgerRejected("PRIOR_DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _reject_nonfinite(_):
    raise PriorLedgerRejected("PRIOR_NONFINITE_NUMBER")


def _read_rows_from_fd(dirfd: int, *, expected_uid: int) -> list[dict[str, Any]]:
    fd = -1
    try:
        fd = os.open(LEDGER_NAME, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC,
                     dir_fd=dirfd)
        before = os.fstat(fd)
        parent = os.fstat(dirfd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != expected_uid
                or (before.st_mode & 0o777) != 0o600 or before.st_nlink != 1
                or before.st_dev != parent.st_dev
                or not 0 < before.st_size <= MAX_LEDGER_BYTES):
            raise PriorLedgerRejected("PRIOR_LEDGER_NOT_PRIVATE_OR_EMPTY")
        pieces = []
        remaining = before.st_size
        while remaining:
            part = os.read(fd, min(65_536, remaining))
            if not part:
                raise PriorLedgerRejected("PRIOR_LEDGER_SHORT_READ")
            pieces.append(part)
            remaining -= len(part)
        after = os.fstat(fd)
        if (after.st_dev != before.st_dev or after.st_ino != before.st_ino
                or after.st_size != before.st_size
                or after.st_mtime_ns != before.st_mtime_ns
                or after.st_ctime_ns != before.st_ctime_ns):
            raise PriorLedgerRejected("PRIOR_LEDGER_CHANGED_DURING_READ")
    except OSError as exc:
        raise PriorLedgerRejected("PRIOR_LEDGER_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)
    raw = b"".join(pieces)
    if not raw.endswith(b"\n"):
        raise PriorLedgerRejected("PRIOR_LEDGER_TORN_TAIL")
    rows = []
    for item in raw.splitlines():
        if not 0 < len(item) <= MAX_LINE:
            raise PriorLedgerRejected("PRIOR_LEDGER_BAD_LINE_SIZE")
        try:
            row = json.loads(item.decode("utf-8"),
                             object_pairs_hook=_reject_dupes,
                             parse_constant=_reject_nonfinite)
            if not isinstance(row, dict) or row.get("receipt_id") != _digest({
                    k: v for k, v in row.items() if k != "receipt_id"}):
                raise PriorLedgerRejected("PRIOR_LEDGER_HASH_MISMATCH")
        except (UnicodeError, ValueError, TypeError, OverflowError) as exc:
            if isinstance(exc, PriorLedgerRejected):
                raise
            raise PriorLedgerRejected("PRIOR_LEDGER_INVALID_JSON") from exc
        rows.append(row)
        if len(rows) > MAX_CHAIN_ROWS:
            raise PriorLedgerRejected("PRIOR_LEDGER_ROW_LIMIT_EXCEEDED")
    try:
        _check_v2_chain(rows)
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        raise PriorLedgerRejected("PRIOR_LEDGER_CHAIN_INVALID") from exc
    return rows


def _select_prior(dirfd: int, *, owner_uid: int, symbol: str,
                  opportunity_id: str, episode_index: int,
                  expected_prior_receipt_id: str,
                  expected_ledger_count: int,
                  expected_ledger_tail_receipt_id: str,
                  current_closed_1h_at: str, evaluated_at: str) -> dict[str, Any]:
    if (not isinstance(symbol, str) or not symbol
            or not isinstance(opportunity_id, str) or not opportunity_id
            or type(episode_index) is not int or episode_index < 1
            or not isinstance(expected_prior_receipt_id, str)
            or not HEX64.fullmatch(expected_prior_receipt_id)
            or type(expected_ledger_count) is not int
            or expected_ledger_count < 1
            or not isinstance(expected_ledger_tail_receipt_id, str)
            or not HEX64.fullmatch(expected_ledger_tail_receipt_id)):
        raise PriorLedgerRejected("PRIOR_LOOKUP_IDENTITY_INVALID")
    current = _stamp(current_closed_1h_at)
    evaluated = _stamp(evaluated_at)
    if (current is None or evaluated is None or current > evaluated
            or (evaluated - current).total_seconds() > 7200
            or current.minute != 0 or current.second != 0 or current.microsecond != 0):
        raise PriorLedgerRejected("PRIOR_CURRENT_TIME_INVALID")
    rows = _read_rows_from_fd(dirfd, expected_uid=owner_uid)
    # Pin the entire hash-chain snapshot to the separately approved run,
    # not merely to the newest receipt for this episode. A stale global
    # read is not authority to proceed against a new unrelated append.
    if (len(rows) != expected_ledger_count or
            rows[-1]["receipt_id"] != expected_ledger_tail_receipt_id):
        raise PriorLedgerRejected("PRIOR_GLOBAL_LEDGER_TAIL_DRIFT")
    matches = [row for row in rows
               if row.get("opportunity_id") == opportunity_id
               and row.get("symbol") == symbol
               and row.get("episode_index") == episode_index]
    if not matches or matches[-1].get("receipt_id") != expected_prior_receipt_id:
        raise PriorLedgerRejected("PRIOR_NOT_LATEST_EPISODE_RECEIPT")
    prior = matches[-1]
    state = prior.get("stage_state")
    close = _stamp(prior.get("source_close_time"))
    prior_eval = _stamp(prior.get("evaluated_at"))
    if (prior.get("model") != PRIOR_MODEL
            or not isinstance(state, dict) or state.get("model") != STAGE_MODEL
            or state.get("opportunity_id") != opportunity_id
            or state.get("symbol") != symbol
            or state.get("market_context_id") != prior.get("market_context_id")
            or state.get("last_source_close_time") != prior.get("source_close_time")
            or (prior.get("stage") is not None and
                state.get("stage") != prior.get("stage"))
            or _stamp(state.get("evaluated_at")) != prior_eval
            or close is None or prior_eval is None
            or not close <= prior_eval <= evaluated
            or not close < current):
        raise PriorLedgerRejected("PRIOR_STAGE_SOURCE_OR_CAUSAL_MISMATCH")
    return {
        "status": "PRIOR_STAGE_SOURCE_CHAIN_READ_ONLY",
        "prior_receipt_id": prior["receipt_id"],
        "prior_stage": state,
        "prior_source_close_time": prior["source_close_time"],
        "rows_checked": len(rows),
        "verified_ledger_tail_receipt_id": rows[-1]["receipt_id"],
        "market_issuer_authenticated": False,
        "root_commit_signed": False,
        "root_writer_authorized": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
    }


def _select_under_lock(dirfd: int, **kwargs) -> dict[str, Any]:
    """Hold the existing broker lock while reading the native ledger."""
    fd = -1
    try:
        fd = os.open(LOCK_NAME, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC,
                     dir_fd=dirfd)
        st = os.fstat(fd)
        ds = os.fstat(dirfd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != kwargs["owner_uid"]
                or (st.st_mode & 0o777) != 0o600 or st.st_nlink != 1
                or st.st_dev != ds.st_dev):
            raise PriorLedgerRejected("PRIOR_LOCK_NOT_PRIVATE")
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise PriorLedgerRejected("PRIOR_LEDGER_WRITER_BUSY") from exc
        return _select_prior(dirfd, **kwargs)
    except OSError as exc:
        raise PriorLedgerRejected("PRIOR_LOCK_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def read_prior_stage_test_only(*, test_store: Path, symbol: str,
                               opportunity_id: str, episode_index: int,
                               expected_prior_receipt_id: str,
                               expected_ledger_count: int,
                               expected_ledger_tail_receipt_id: str,
                               current_closed_1h_at: str,
                               evaluated_at: str) -> dict[str, Any]:
    """Explicit nonroot fixture path. Never production/root authority."""
    if os.geteuid() == ROOT_UID:
        raise PriorLedgerRejected("ROOT_CANNOT_USE_SYNTHETIC_PRIOR")
    fd = -1
    try:
        fd = os.open(test_store, os.O_RDONLY | os.O_DIRECTORY |
                     os.O_NOFOLLOW | os.O_CLOEXEC)
        _audit_private_store_fd(fd, expected_uid=os.geteuid())
        return _select_under_lock(fd, owner_uid=os.geteuid(), symbol=symbol,
                             opportunity_id=opportunity_id,
                             episode_index=episode_index,
                             expected_prior_receipt_id=expected_prior_receipt_id,
                             expected_ledger_count=expected_ledger_count,
                             expected_ledger_tail_receipt_id=expected_ledger_tail_receipt_id,
                             current_closed_1h_at=current_closed_1h_at,
                             evaluated_at=evaluated_at)
    except OSError as exc:
        raise PriorLedgerRejected("SYNTHETIC_PRIOR_STORE_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def require_root_prior_stage_readonly(*, symbol: str,
                                      opportunity_id: str,
                                      episode_index: int,
                                      expected_prior_receipt_id: str,
                                      expected_ledger_count: int,
                                      expected_ledger_tail_receipt_id: str,
                                      current_closed_1h_at: str,
                                      evaluated_at: str) -> dict[str, Any]:
    """Fixed UID0 store; evidence precondition ONLY, not G2 acceptance.

    Intended for a future reviewed root broker under its lock. This helper
    does NOT take a caller-supplied path, UID or trusted issuer assertion.
    """
    if os.geteuid() != ROOT_UID:
        raise PriorLedgerRejected("ROOT_PRIOR_READER_REQUIRED")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY |
                 os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        for i, segment in enumerate(STORE_ROOT.parts[1:]):
            nextfd = os.open(segment, os.O_RDONLY | os.O_DIRECTORY |
                             os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = nextfd
            entry = os.fstat(fd)
            if (not stat.S_ISDIR(entry.st_mode) or entry.st_uid != ROOT_UID
                    or entry.st_mode & 0o022 or
                    (i == len(STORE_ROOT.parts) - 2 and
                     (entry.st_mode & 0o777) != 0o700)):
                raise PriorLedgerRejected("ROOT_PRIOR_STORE_UNTRUSTED")
        _audit_private_store_fd(fd, expected_uid=ROOT_UID)
        return _select_under_lock(fd, owner_uid=ROOT_UID, symbol=symbol,
                             opportunity_id=opportunity_id,
                             episode_index=episode_index,
                             expected_prior_receipt_id=expected_prior_receipt_id,
                             expected_ledger_count=expected_ledger_count,
                             expected_ledger_tail_receipt_id=expected_ledger_tail_receipt_id,
                             current_closed_1h_at=current_closed_1h_at,
                             evaluated_at=evaluated_at)
    except OSError as exc:
        raise PriorLedgerRejected("ROOT_PRIOR_STORE_MISSING") from exc
    finally:
        os.close(fd)