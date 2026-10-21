#!/usr/bin/env python3
"""Read-only Farside ETF flow public-data ingestion; no trading imports."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError

from spot_v4_web.etf_flow_radar import SourceUnavailable, publish

MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 3


def _source_code(exc: Exception) -> str:
    """Return only an allowlisted diagnostic code, never raw HTTP error text.

    Parser errors are stable machine-readable codes. Other exceptions must
    not leak response bodies, arbitrary URLs, credentials or filesystem paths.
    """
    if isinstance(exc, HTTPError):
        code = int(exc.code)
        return f"HTTP_{code}" if 400 <= code <= 599 else "HTTP_ERROR"
    if isinstance(exc, URLError):
        return "NETWORK_CONNECTIVITY_ERROR"
    if isinstance(exc, TimeoutError):
        return "SOURCE_TIMEOUT"
    if not isinstance(exc, SourceUnavailable):
        return "NON_SOURCE_TRANSIENT_ERROR"
    raw = str(exc)
    if re.fullmatch(r"[A-Z][A-Z0-9_]{2,79}", raw):
        return raw
    return "UNCLASSIFIED_SOURCE_ERROR"


def _transient(error: Exception) -> bool:
    if isinstance(error, HTTPError):
        return error.code in (408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524)
    if isinstance(error, (URLError, TimeoutError, ConnectionError)):
        return True
    return isinstance(error, SourceUnavailable) and str(error) in {
        "LATEST_FIFTEEN_INCOMPLETE", "EXPECTED_SINGLE_FARSIDE_TABLE",
    }


def _ingest(research_root: Path, *, now: datetime,
            writer=None, sleep=time.sleep) -> tuple[dict, int]:
    """One retry at most, bounded and only for temporary source conditions."""
    writer = publish if writer is None else writer
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return writer(research_root, now=now), attempt
        except (SourceUnavailable, TimeoutError, OSError, UnicodeError, ValueError) as exc:
            if attempt == MAX_ATTEMPTS or not _transient(exc):
                raise
            sleep(RETRY_DELAY_SECONDS)
    raise AssertionError("UNREACHABLE")


def _poll_receipt(root: Path, *, outcome: str, checked_at: datetime,
                  attempts: int, error_code: str | None = None) -> None:
    # Operational audit only. Never modifies immutable ETF evidence/latest.
    status_root = root / "spot_v4_institutional_flow_radar_v1"
    if status_root.is_symlink():
        raise SourceUnavailable("ETL_STATE_SYMLINK_REJECTED")
    status_root.mkdir(parents=True, exist_ok=True)
    dest = status_root / "last_poll.json"
    if dest.is_symlink():
        raise SourceUnavailable("ETL_HEALTH_SYMLINK_REJECTED")
    payload = {
        "schema": "SPOT_V4_ETF_INGEST_HEALTH_V1",
        "status": outcome,
        "checked_at_utc": checked_at.astimezone(UTC).isoformat(),
        "attempts": attempts,
        "error_code": error_code,
        "decision_authority": "NONE", "ready_effect": "NONE",
        "execution_effect": "NONE", "presentation_only": True,
    }
    temp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    try:
        with temp.open("x", encoding="utf-8") as handle:
            json.dump(payload, handle, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, dest)
    finally:
        temp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research-root", type=Path,
                        default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    args = parser.parse_args()
    moment = datetime.now(UTC)
    try:
        result, attempts = _ingest(args.research_root, now=moment)
    except (SourceUnavailable, TimeoutError, OSError, UnicodeError, ValueError) as exc:
        # A source outage remains an actual service failure, not a fake success.
        # Persist only operational health; verified evidence/latest is untouched.
        code = _source_code(exc)
        _poll_receipt(args.research_root, outcome="SOURCE_UNAVAILABLE",
                      checked_at=moment, attempts=MAX_ATTEMPTS if _transient(exc) else 1,
                      error_code=code)
        print(json.dumps({
            "status": "SOURCE_UNAVAILABLE",
            "reason": type(exc).__name__,
            "source_error_code": code,
            "retry": "NEXT_ETF_TIMER",
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        }, sort_keys=True))
        return 1
    _poll_receipt(args.research_root, outcome="SUCCESS",
                  checked_at=moment, attempts=attempts)
    print(json.dumps({**result, "attempts": attempts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
