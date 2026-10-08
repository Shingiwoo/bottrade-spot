"""S8R-4O synthetic-only, read-only Micro Sonar JSON packet validator.

This file is NOT imported by BS/Signal Dev. Its callable disk reader is
hard-limited to absolute disposable /tmp or /var/tmp fixture directories.
Never execute observer, import mutable producer source, access env secrets,
change lifecycle state or authorize PAPER/READY/BE/Telegram/exchange actions.
Passing checks confirms only structural data shape, NOT producer authenticity.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Any

MODEL = "SPOT_V4_MICRO_SONAR_OBSERVER_V1"
SCHEMA = "1.0.0"
MAX_BYTES = 2 * 1024 * 1024  # Candidate design bound, NOT production approved.
MAX_ROWS = 2000
MAX_AGE_SECONDS = 120  # Proposed; actual cadence observed 60 seconds.
FUTURE_SKEW_SECONDS = 10
SYMBOL = re.compile(r"^[A-Z0-9]{2,30}$")
STATES = ("NORMAL", "MICRO_WATCH", "BUILDING", "EARLY_ARMED")
COUNT_KEYS = ("normal", "micro_watch", "building", "early_armed")
NON_MUTATION_FLAGS = (
    "be_mutation", "changes_admission", "changes_score",
    "live_order_change", "paper_mutation", "ready_mutation",
    "telegram_mutation",
)
ROW_KEYS = {
    "be_mutation", "buy_sell_imbalance", "buy_sell_imbalance_status",
    "change_1m_pct", "changes_admission", "changes_score",
    "decision_authority", "evidence_flags", "execution_effect",
    "history_sample_count", "live_order_change", "micro_state",
    "observed_at", "paper_mutation", "persistence_5m", "price",
    "prior_rank_1m", "quote_volume_1m", "rank_1m", "rank_cutoff",
    "rank_delta_1m", "ready_mutation", "symbol", "telegram_mutation",
    "volume_median_prior_samples", "volume_ratio_vs_prior_median",
}
ROOT_KEYS = {
    "counts", "decision_authority", "evaluated_at", "execution_effect",
    "fetch_telemetry", "model", "policy", "rows", "schema_version",
}


class RejectedPacket(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _deny(condition: bool, code: str) -> None:
    if condition:
        raise RejectedPacket(code)


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        _deny(key in out, "DUPLICATE_JSON_KEY")
        out[key] = val
    return out


def _nonfinite(value: str) -> None:
    raise RejectedPacket("JSON_NONFINITE_NUMBER")


def _json(data: bytes) -> Any:
    _deny(len(data) > MAX_BYTES, "PACKET_OVERSIZE")
    try:
        return json.loads(data.decode("utf-8"),
                          object_pairs_hook=_unique_pairs,
                          parse_constant=_nonfinite)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise RejectedPacket("INVALID_JSON") from exc


def _utc(value: Any) -> datetime:
    _deny(not isinstance(value, str), "TIMESTAMP_NOT_STRING")
    _deny(len(value) > 48, "TIMESTAMP_BAD_FORMAT")
    try:
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise RejectedPacket("TIMESTAMP_BAD_FORMAT") from exc
    _deny(instant.tzinfo is None or instant.utcoffset() is None,
          "TIMESTAMP_NOT_UTC")
    _deny(instant.utcoffset().total_seconds() != 0, "TIMESTAMP_NOT_UTC")
    return instant.astimezone(timezone.utc)


def _finite_tree(value: Any, depth: int = 0) -> None:
    _deny(depth > 16, "OBJECT_NESTING_LIMIT")
    if isinstance(value, float):
        _deny(not math.isfinite(value), "JSON_NONFINITE_NUMBER")
    elif isinstance(value, dict):
        for item in value.values():
            _finite_tree(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _finite_tree(item, depth + 1)


def validate_bytes(data: bytes, *, now: datetime) -> dict[str, Any]:
    """Validate *untrusted* candidate data; never return an action plan."""
    _deny(now.tzinfo is None or now.utcoffset() is None, "CLOCK_NOT_TZ_AWARE")
    snapshot = _json(data)
    _deny(not isinstance(snapshot, dict), "ROOT_NOT_OBJECT")
    _deny(set(snapshot) != ROOT_KEYS, "ROOT_SCHEMA_MISMATCH")
    _deny(snapshot["model"] != MODEL or snapshot["schema_version"] != SCHEMA,
          "MODEL_OR_VERSION_MISMATCH")
    _deny(snapshot["decision_authority"] != "NONE"
          or snapshot["execution_effect"] != "NONE", "ROOT_AUTHORITY_INVALID")
    policy = snapshot["policy"]
    _deny(not isinstance(policy, dict)
          or policy.get("automatic_promotion") is not False,
          "AUTOMATIC_PROMOTION_FORBIDDEN")
    telemetry = snapshot["fetch_telemetry"]
    _deny(not isinstance(telemetry, dict)
          or telemetry.get("decision_authority") != "NONE"
          or telemetry.get("execution_effect") != "NONE",
          "FETCH_AUTHORITY_INVALID")
    evaluated = _utc(snapshot["evaluated_at"])
    age = (now.astimezone(timezone.utc) - evaluated).total_seconds()
    _deny(age > MAX_AGE_SECONDS, "PACKET_STALE")
    _deny(age < -FUTURE_SKEW_SECONDS, "PACKET_FUTURE_CLOCK")
    rows = snapshot["rows"]
    _deny(not isinstance(rows, list), "ROWS_NOT_LIST")
    _deny(len(rows) > MAX_ROWS, "ROW_LIMIT_EXCEEDED")
    counts = snapshot["counts"]
    _deny(not isinstance(counts, dict)
          or set(counts) != set(COUNT_KEYS) | {"total"}, "COUNTS_SCHEMA_INVALID")
    _deny(any(type(counts[k]) is not int or counts[k] < 0 for k in counts),
          "COUNTS_INVALID_TYPE")
    _deny(counts["total"] != len(rows)
          or sum(counts[k] for k in COUNT_KEYS) != len(rows),
          "COUNTS_TOTAL_MISMATCH")
    observed_counts = dict.fromkeys(STATES, 0)
    unique_symbols: set[str] = set()
    for row in rows:
        _deny(not isinstance(row, dict), "ROW_NOT_OBJECT")
        _deny(set(row) != ROW_KEYS, "ROW_SCHEMA_MISMATCH")
        symbol = row.get("symbol")
        _deny(not isinstance(symbol, str) or SYMBOL.fullmatch(symbol) is None,
              "INVALID_SYMBOL")
        _deny(symbol in unique_symbols, "DUPLICATE_SYMBOL")
        unique_symbols.add(symbol)
        state = row.get("micro_state")
        _deny(state not in observed_counts, "UNKNOWN_MICRO_STATE")
        observed_counts[state] += 1
        _deny(row.get("decision_authority") != "NONE"
              or row.get("execution_effect") != "NONE", "ROW_AUTHORITY_INVALID")
        _deny(any(row.get(k) is not False for k in NON_MUTATION_FLAGS),
              "ROW_MUTATION_FORBIDDEN")
        observed = _utc(row.get("observed_at"))
        _deny((observed - evaluated).total_seconds() > FUTURE_SKEW_SECONDS
              or (evaluated - observed).total_seconds() > MAX_AGE_SECONDS,
              "ROW_TIMESTAMP_INCONSISTENT")
        _finite_tree(row)
    _finite_tree(snapshot)
    for state in STATES:
        _deny(counts[state.lower()] != observed_counts[state],
              "STATE_COUNT_MISMATCH")
    return {
        "model": "S8R_4O_SYNTHETIC_SHADOW_DATA_VALIDATOR_V1",
        "status": "CANDIDATE_JSON_SHAPE_OK_UNTRUSTED",
        "rows": len(rows), "sha256": hashlib.sha256(data).hexdigest(),
        "freshness_seconds": round(age, 3),
        "producer_identity_attested": False,
        "root_code_trust_attested": False,
        "canonical_ready_authorized": False,
        "paper_mutation_authorized": False,
        "exchange_order_authorized": False,
        "deployment_authorized": False,
    }


def _open_fixture_directory(path: Path) -> int:
    """Walk absolute fixture path using pinned directory fds and O_NOFOLLOW."""
    value = str(path)
    _deny(not path.is_absolute()
          or not (value.startswith("/tmp/") or value.startswith("/var/tmp/")),
          "FIXTURE_ROOT_ONLY")
    components = value.split("/")[1:]
    _deny(any(part in ("", ".", "..") for part in components), "PATH_TRAVERSAL")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open("/", flags)
    try:
        for part in components:
            next_fd = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def read_fixture_packet(path: Path) -> bytes:
    """Only 'latest.json' in synthetic fixture directory; no state.json reads."""
    try:
        dirfd = _open_fixture_directory(path)
    except RejectedPacket:
        raise
    except OSError as exc:
        raise RejectedPacket("FIXTURE_PATH_UNSAFE") from exc
    try:
        try:
            before = os.stat("latest.json", dir_fd=dirfd, follow_symlinks=False)
            fd = os.open("latest.json", os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dirfd)
        except OSError as exc:
            raise RejectedPacket("PACKET_OPEN_UNSAFE") from exc
        try:
            meta = os.fstat(fd)
            _deny(not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1,
                  "PACKET_NOT_EXCLUSIVE_REGULAR_FILE")
            _deny(meta.st_size > MAX_BYTES, "PACKET_OVERSIZE")
            _deny((before.st_dev, before.st_ino) != (meta.st_dev, meta.st_ino),
                  "PACKET_REPLACED_DURING_READ")
            chunks: list[bytes] = []
            remaining = MAX_BYTES + 1
            while remaining:
                part = os.read(fd, min(remaining, 65536))
                if not part:
                    break
                chunks.append(part)
                remaining -= len(part)
            raw = b"".join(chunks)
            _deny(len(raw) > MAX_BYTES, "PACKET_OVERSIZE")
            after = os.fstat(fd)
            current = os.stat("latest.json", dir_fd=dirfd, follow_symlinks=False)
            fingerprint = lambda st: (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
            _deny(fingerprint(before) != fingerprint(meta)
                  or fingerprint(meta) != fingerprint(after)
                  or fingerprint(after) != fingerprint(current)
                  or len(raw) != meta.st_size, "PACKET_CHANGED_DURING_READ")
            return raw
        finally:
            os.close(fd)
    finally:
        os.close(dirfd)


def inspect_fixture(path: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Output must not be interpreted as live runtime acceptance."""
    try:
        report = validate_bytes(
            read_fixture_packet(path),
            now=now if now is not None else datetime.now(timezone.utc),
        )
    except (RejectedPacket, OSError) as exc:
        return {
            "status": "REJECTED_SYNTHETIC_PACKET",
            "reason": exc.code if isinstance(exc, RejectedPacket) else "OS_ERROR",
            "deployment_authorized": False,
            "canonical_ready_authorized": False,
            "exchange_order_authorized": False,
        }
    return report


if __name__ == "__main__":
    # Deliberately NO CLI that could read production or become a consumer.
    print("S8R-4O synthetic-only library; invoke isolated unittest fixtures.")
    raise SystemExit(4)
