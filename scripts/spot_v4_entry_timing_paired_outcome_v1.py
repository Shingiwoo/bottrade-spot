#!/usr/bin/env python3
from __future__ import annotations

"""Forward paired timing/outcome evaluator for immutable Spot V4 pairs.

Inputs are immutable records produced by SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1.
For each pair, the evaluator compares the factual production fill with the
alternative 15m/5m entry candidate on the same symbol and market path.

Outcome is deliberately limited to +4% within 24h plus MFE/MAE. The evaluator
does NOT borrow the later factual structural invalidation for the earlier
alternative entry, because doing so would introduce look-ahead. Therefore this
sidecar is corroborating timing evidence, not a standalone risk/promotion gate.

Research-only. No canonical READY, paper, Telegram, strategy or live-order
mutation.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import json
import math
import os
from pathlib import Path
import statistics
import tempfile
from typing import Any, Iterable, Mapping, Sequence
from urllib.parse import urlencode
from urllib.request import urlopen

MODEL = "SPOT_V4_ENTRY_TIMING_PAIRED_OUTCOME_V1"
SCHEMA_VERSION = "1.0.0"
TARGET_PCT = 4.0
HORIZON_HOURS = 24
MIN_COMPLETE_FOR_DESCRIPTIVE_READY = 10

MUTATION_CONTRACT = {
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
}


def _float(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = value if isinstance(value, datetime) else _ts(value)
    if stamp is None:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _summary(values: Iterable[Any]) -> dict[str, Any]:
    clean = [x for raw in values if (x := _float(raw)) is not None]
    if not clean:
        return {"n": 0, "median": None, "mean": None}
    return {
        "n": len(clean),
        "median": round(float(statistics.median(clean)), 6),
        "mean": round(float(statistics.fmean(clean)), 6),
    }


def _rate(n: int, d: int) -> float | None:
    return round(n / d, 6) if d else None


def _load(path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _atomic_json(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _fetch_1m(symbol: str, start_at: datetime, end_at: datetime) -> list[dict[str, Any]]:
    # Exclude the partially observed entry minute for both sides.
    start_raw = int(start_at.timestamp() * 1000)
    cursor = ((start_raw // 60000) + 1) * 60000
    end_ms = int(end_at.timestamp() * 1000)
    rows: list[dict[str, Any]] = []
    while cursor <= end_ms:
        query = urlencode({
            "symbol": str(symbol).upper(),
            "interval": "1m",
            "startTime": cursor,
            "endTime": end_ms,
            "limit": 1000,
        })
        with urlopen(f"https://api.binance.com/api/v3/klines?{query}", timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list) or not payload:
            break
        last_open = None
        for item in payload:
            if not isinstance(item, list) or len(item) < 7:
                continue
            open_ms = int(item[0])
            close_ms = int(item[6])
            if close_ms > end_ms:
                continue
            rows.append({
                "open_at": datetime.fromtimestamp(open_ms / 1000.0, UTC),
                "close_at": datetime.fromtimestamp(close_ms / 1000.0, UTC),
                "high": float(item[2]),
                "low": float(item[3]),
            })
            last_open = open_ms
        if last_open is None:
            break
        next_cursor = last_open + 60000
        if next_cursor <= cursor:
            break
        cursor = next_cursor
        if len(payload) < 1000:
            break
    return rows


def settle_target4(
    *, rows: Sequence[Mapping[str, Any]], entry_at: datetime, entry_price: float, now: datetime
) -> dict[str, Any]:
    target = entry_price * (1.0 + TARGET_PCT / 100.0)
    horizon_end = entry_at + timedelta(hours=HORIZON_HOURS)
    observed_through = min(now, horizon_end)
    max_high = entry_price
    min_low = entry_price
    for row in rows:
        high = _float(row.get("high"))
        low = _float(row.get("low"))
        if high is None or low is None:
            continue
        max_high = max(max_high, high)
        min_low = min(min_low, low)
        if high >= target:
            return {
                "state": "TARGET4_REACHED",
                "terminal": True,
                "event_at": _iso(row.get("close_at")),
                "target4_price": target,
                "mfe_pct": (max_high / entry_price - 1.0) * 100.0,
                "mae_pct": (min_low / entry_price - 1.0) * 100.0,
                "observed_through": _iso(observed_through),
            }
    terminal = now >= horizon_end
    return {
        "state": "HORIZON_24H" if terminal else "OPEN",
        "terminal": terminal,
        "event_at": _iso(horizon_end) if terminal else None,
        "target4_price": target,
        "mfe_pct": (max_high / entry_price - 1.0) * 100.0,
        "mae_pct": (min_low / entry_price - 1.0) * 100.0,
        "observed_through": _iso(observed_through),
    }


def evaluate_pair(pair: Mapping[str, Any], *, now: datetime) -> dict[str, Any]:
    errors: list[str] = []
    identity = pair.get("identity") if isinstance(pair.get("identity"), Mapping) else {}
    alternative = pair.get("alternative") if isinstance(pair.get("alternative"), Mapping) else {}
    factual = pair.get("factual") if isinstance(pair.get("factual"), Mapping) else {}
    comparison = pair.get("comparison") if isinstance(pair.get("comparison"), Mapping) else {}
    symbol = str(identity.get("symbol") or "").upper()
    signal_id = str(identity.get("signal_id") or "")

    for key, expected in MUTATION_CONTRACT.items():
        if pair.get(key) is not expected:
            errors.append(f"{key.upper()}_CONTRACT_VIOLATION")
    if pair.get("selection_uses_outcome") is not False:
        errors.append("SELECTION_USES_OUTCOME_NOT_FALSE")
    if not bool(pair.get("source_signal_state_is_read_only")):
        errors.append("SOURCE_SIGNAL_NOT_READ_ONLY")

    alt_at = _ts(alternative.get("candidate_entry_at"))
    alt_price = _float(alternative.get("candidate_entry_price"))
    fact_at = _ts(factual.get("fill_at") or factual.get("entry_at"))
    fact_price = _float(factual.get("fill_price") or factual.get("entry_price"))
    if not symbol:
        errors.append("SYMBOL_MISSING")
    if not signal_id:
        errors.append("SIGNAL_ID_MISSING")
    if alt_at is None or alt_price is None or alt_price <= 0:
        errors.append("ALTERNATIVE_ENTRY_INVALID")
    if fact_at is None or fact_price is None or fact_price <= 0:
        errors.append("FACTUAL_ENTRY_INVALID")
    if errors:
        return {"signal_id": signal_id, "symbol": symbol, "errors": errors, "state": "INTEGRITY_FAIL"}

    alt_end = min(now, alt_at + timedelta(hours=HORIZON_HOURS))
    fact_end = min(now, fact_at + timedelta(hours=HORIZON_HOURS))
    alt_rows = _fetch_1m(symbol, alt_at, alt_end)
    fact_rows = _fetch_1m(symbol, fact_at, fact_end)
    alt_outcome = settle_target4(rows=alt_rows, entry_at=alt_at, entry_price=alt_price, now=now)
    fact_outcome = settle_target4(rows=fact_rows, entry_at=fact_at, entry_price=fact_price, now=now)

    if alt_outcome["terminal"] and fact_outcome["terminal"]:
        a = alt_outcome["state"] == "TARGET4_REACHED"
        f = fact_outcome["state"] == "TARGET4_REACHED"
        if a and f:
            paired_state = "BOTH_TARGET4"
        elif a:
            paired_state = "ALTERNATIVE_ONLY_TARGET4"
        elif f:
            paired_state = "FACTUAL_ONLY_TARGET4"
        else:
            paired_state = "NEITHER_TARGET4"
    else:
        paired_state = "PENDING"

    target_event_lead_min = None
    alt_event = _ts(alt_outcome.get("event_at")) if alt_outcome["state"] == "TARGET4_REACHED" else None
    fact_event = _ts(fact_outcome.get("event_at")) if fact_outcome["state"] == "TARGET4_REACHED" else None
    if alt_event is not None and fact_event is not None:
        target_event_lead_min = (fact_event - alt_event).total_seconds() / 60.0

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "signal_id": signal_id,
        "symbol": symbol,
        "lane": pair.get("lane"),
        "state": paired_state,
        "errors": [],
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
        "alternative": {
            "entry_at": _iso(alt_at),
            "entry_price": alt_price,
            "outcome": alt_outcome,
        },
        "factual": {
            "entry_at": _iso(fact_at),
            "entry_price": fact_price,
            "outcome": fact_outcome,
        },
        "comparison": {
            "alternative_is_earlier": comparison.get("alternative_is_earlier"),
            "timing_lead_seconds": _float(comparison.get("timing_lead_seconds")),
            "entry_improvement_pct_long": _float(comparison.get("entry_improvement_pct_long")),
            "target4_event_lead_min": target_event_lead_min,
            "alternative_minus_factual_mfe_pp": (
                alt_outcome["mfe_pct"] - fact_outcome["mfe_pct"]
            ),
            "alternative_minus_factual_mae_pp": (
                alt_outcome["mae_pct"] - fact_outcome["mae_pct"]
            ),
        },
        "risk_note": "NO_ALTERNATIVE_STOP_BORROWED_FROM_LATER_FACTUAL_SIGNAL",
    }


def run(pair_root: Path, output_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    observed_at = (now or datetime.now(UTC)).astimezone(UTC)
    rows: list[dict[str, Any]] = []
    integrity_errors: list[dict[str, Any]] = []
    pair_files = sorted((pair_root / "pairs").glob("*.json")) if (pair_root / "pairs").exists() else []
    for path in pair_files:
        pair = _load(path)
        if not pair:
            integrity_errors.append({"file": path.name, "error": "PAIR_JSON_INVALID"})
            continue
        try:
            result = evaluate_pair(pair, now=observed_at)
        except Exception as exc:
            integrity_errors.append({"file": path.name, "error": f"{type(exc).__name__}:{exc}"})
            continue
        if result.get("state") == "INTEGRITY_FAIL":
            integrity_errors.append({"file": path.name, "error": ";".join(result.get("errors") or [])})
        rows.append(result)
        if result.get("signal_id"):
            _atomic_json(output_root / "pairs" / f"{result['signal_id']}.json", result)

    states = Counter(str(row.get("state") or "UNKNOWN") for row in rows)
    complete = [row for row in rows if row.get("state") in {
        "BOTH_TARGET4", "ALTERNATIVE_ONLY_TARGET4", "FACTUAL_ONLY_TARGET4", "NEITHER_TARGET4"
    }]
    alt_wins = sum(
        (row.get("alternative") or {}).get("outcome", {}).get("state") == "TARGET4_REACHED"
        for row in complete
    )
    fact_wins = sum(
        (row.get("factual") or {}).get("outcome", {}).get("state") == "TARGET4_REACHED"
        for row in complete
    )
    complete_n = len(complete)
    alt_rate = _rate(alt_wins, complete_n)
    fact_rate = _rate(fact_wins, complete_n)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "research_only": True,
        "observed_at": _iso(observed_at),
        "status": (
            "INTEGRITY_FAIL" if integrity_errors
            else "DESCRIPTIVE_READY" if complete_n >= MIN_COMPLETE_FOR_DESCRIPTIVE_READY
            else "WAIT_SAMPLE"
        ),
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
        "counts": {
            "pair_total": len(rows),
            "pair_complete": complete_n,
            "pair_pending": states["PENDING"],
            "both_target4": states["BOTH_TARGET4"],
            "alternative_only_target4": states["ALTERNATIVE_ONLY_TARGET4"],
            "factual_only_target4": states["FACTUAL_ONLY_TARGET4"],
            "neither_target4": states["NEITHER_TARGET4"],
        },
        "paired_state_counts": dict(sorted(states.items())),
        "quality": {
            "alternative_target4_rate_complete": alt_rate,
            "factual_target4_rate_complete": fact_rate,
            "alternative_uplift_pp": (
                round((alt_rate - fact_rate) * 100.0, 6)
                if alt_rate is not None and fact_rate is not None else None
            ),
        },
        "distributions": {
            "timing_lead_seconds": _summary(
                (row.get("comparison") or {}).get("timing_lead_seconds") for row in rows
            ),
            "entry_improvement_pct_long": _summary(
                (row.get("comparison") or {}).get("entry_improvement_pct_long") for row in rows
            ),
            "target4_event_lead_min": _summary(
                (row.get("comparison") or {}).get("target4_event_lead_min") for row in rows
            ),
            "alternative_mfe_pct": _summary(
                (row.get("alternative") or {}).get("outcome", {}).get("mfe_pct") for row in rows
            ),
            "factual_mfe_pct": _summary(
                (row.get("factual") or {}).get("outcome", {}).get("mfe_pct") for row in rows
            ),
            "alternative_mae_pct": _summary(
                (row.get("alternative") or {}).get("outcome", {}).get("mae_pct") for row in rows
            ),
            "factual_mae_pct": _summary(
                (row.get("factual") or {}).get("outcome", {}).get("mae_pct") for row in rows
            ),
        },
        "integrity": {
            "status": "PASS" if not integrity_errors else "FAIL",
            "error_count": len(integrity_errors),
            "errors": integrity_errors[:100],
        },
        "contract": {
            "target": "+4PCT_FROM_EACH_ENTRY",
            "horizon_hours": HORIZON_HOURS,
            "same_symbol_same_market_path": True,
            "alternative_stop": "NOT_EVALUATED_TO_AVOID_LOOKAHEAD",
            "promotion_gate": False,
            "min_complete_for_descriptive_ready": MIN_COMPLETE_FOR_DESCRIPTIVE_READY,
        },
    }
    output_root.mkdir(parents=True, exist_ok=True)
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pair-root",
        type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_shadow_v1"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_outcome_v1"),
    )
    args = parser.parse_args(argv)
    summary = run(args.pair_root, args.output_root)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 2 if summary["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
