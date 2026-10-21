#!/usr/bin/env python3
"""Read-only Farside ETF flow public-data ingestion; no trading imports."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re

from spot_v4_web.etf_flow_radar import SourceUnavailable, publish


def _source_code(exc: Exception) -> str:
    """Return only an allowlisted diagnostic code, never raw HTTP error text.

    Parser errors are stable machine-readable codes. Other exceptions must
    not leak response bodies, arbitrary URLs, credentials or filesystem paths.
    """
    if not isinstance(exc, SourceUnavailable):
        return "NON_SOURCE_TRANSIENT_ERROR"
    raw = str(exc)
    if re.fullmatch(r"[A-Z][A-Z0-9_]{2,79}", raw):
        return raw
    return "UNCLASSIFIED_SOURCE_ERROR"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research-root", type=Path,
                        default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    args = parser.parse_args()
    try:
        result = publish(args.research_root, now=datetime.now(UTC))
    except (SourceUnavailable, TimeoutError, OSError, UnicodeError, ValueError) as exc:
        # Keep nonzero exit status so systemd records an unsuccessful ingest.
        # The prior validated snapshot remains readable and is never replaced.
        print(json.dumps({
            "status": "SOURCE_UNAVAILABLE",
            "reason": type(exc).__name__,
            "source_error_code": _source_code(exc),
            "retry": "NEXT_ETF_TIMER",
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        }, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
