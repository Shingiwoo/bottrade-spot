#!/usr/bin/env python3
from __future__ import annotations

"""Settle exact frozen Strategy Matrix EPLR plans on bounded public 5m bars.

The plan manifest and lifecycle semantics are pinned by the pre-outcome commit.
This file never reads detection-movement outcomes or legacy EPL-* outcome stores.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1_SCORE"
SCHEMA_VERSION = "1.0.0"
OUTCOME_AUTHORITY = "EXACT_EPLR_FROZEN_PLAN_24H_5M_LIFECYCLE_V1"

PREREG_COMMIT = "38a7b161954b22451e9a21182acc30238930e0a8"
EXPECTED_PREREG_DATASET_SHA = (
    "dea3dcf10b56c6e3c8b4bfa596a9844c961a3b3fb9529514dd497a9fe982e0f8"
)
EXPECTED_PREREG_FILE_SHA = (
    "b88e2924c48dbe71ff49c79f7aec805fec1faf6ce2c3b73ba1fb8223f9c8c1e9"
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
EPS = 1e-12

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "execution_effect": "NONE",
    "selection_uses_outcome": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "runtime_mutation": False,
    "new_shadow": False,
}


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def semantic_sha(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif hasattr(value, "to_pydatetime"):
        parsed = value.to_pydatetime()
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def iso(value: Any) -> str:
    return ts(value).isoformat().replace("+00:00", "Z")


def normalized_bar(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "open_time": iso(row.get("open_time")),
        "close_time": iso(row.get("close_time")),
        "open": fnum(row.get("open")),
        "high": fnum(row.get("high")),
        "low": fnum(row.get("low")),
        "close": fnum(row.get("close")),
    }


def _zone_fill_proxy(
    row: Mapping[str, Any], *, entry: float, lower: float, upper: float
) -> tuple[float | None, str]:
    low = fnum(row.get("low"))
    high = fnum(row.get("high"))
    if low is None or high is None or not (low <= upper + EPS and high + EPS >= lower):
        return None, "NO_ZONE_TOUCH"
    op = fnum(row.get("open"))
    if op is not None and lower <= op <= upper:
        return op, "BAR_OPEN_IN_ENTRY_ZONE"
    if low <= entry <= high:
        return entry, "ENTRY_REFERENCE_TRADED"
    if op is not None and op < lower:
        return lower, "LOWER_ZONE_BOUNDARY_PROXY"
    if op is not None and op > upper:
        return upper, "UPPER_ZONE_BOUNDARY_PROXY"
    return entry, "ENTRY_REFERENCE_PROXY"


def _entry_activation(
    plan: Mapping[str, Any], row: Mapping[str, Any]
) -> tuple[bool, float | None, str]:
    entry = float(plan["entry_reference"])
    lower = float(plan["entry_zone_low"])
    upper = float(plan["entry_zone_high"])
    entry_type = str(plan["entry_type"])
    op = fnum(row.get("open"))

    if entry_type == "CURRENT_PRICE":
        ceiling = fnum(plan.get("max_entry_ceiling"))
        ceiling = entry if ceiling is None else ceiling
        if op is not None and op <= ceiling + EPS:
            return True, op, "FIRST_BAR_OPEN_AT_OR_BELOW_CEILING"
        proxy, reason = _zone_fill_proxy(row, entry=entry, lower=lower, upper=upper)
        if proxy is not None:
            return True, proxy, reason
        return False, None, "CURRENT_PRICE_CEILING_NOT_REACHED"

    if entry_type in {"PENDING_PULLBACK", "PENDING_RETEST"}:
        proxy, reason = _zone_fill_proxy(row, entry=entry, lower=lower, upper=upper)
        return proxy is not None, proxy, reason

    raise ValueError(f"UNSUPPORTED_ENTRY_TYPE:{entry_type}")


def settle_plan(
    plan: Mapping[str, Any],
    bars: Iterable[Mapping[str, Any]],
    *,
    observed_at: Any,
    horizon_hours: int = 24,
) -> dict[str, Any]:
    start = ts(plan["plan_frozen_at"])
    observed = ts(observed_at)
    horizon_end = start + timedelta(hours=horizon_hours)
    evaluation_end = min(observed, horizon_end)
    horizon_complete = observed >= horizon_end

    entry = float(plan["entry_reference"])
    invalid = float(plan["invalidation_price"])
    tp1 = float((plan.get("targets") or [])[0]["price"])

    rows: list[dict[str, Any]] = []
    for raw in bars:
        row = normalized_bar(raw)
        open_at = ts(row["open_time"])
        close_at = ts(row["close_time"])
        if open_at <= start:
            continue
        if close_at > evaluation_end:
            continue
        if close_at <= open_at:
            continue
        if any(row[key] is None for key in ("open", "high", "low", "close")):
            continue
        rows.append(row)
    rows.sort(key=lambda row: row["open_time"])

    market_evidence_sha = semantic_sha(rows)
    filled = False
    fill_price: float | None = None
    fill_at: str | None = None
    fill_reason: str | None = None
    max_high: float | None = None
    min_low: float | None = None

    base = {
        "entry_plan_id": plan["entry_plan_id"],
        "detection_id": plan["detection_id"],
        "signal_id": plan["signal_id"],
        "symbol": plan["symbol"],
        "lane": plan["lane"],
        "matrix_cell": plan["matrix_cell"],
        "planner_admissible": bool(plan["planner_admissible"]),
        "entry_plan_state_at_freeze": plan["entry_plan_state"],
        "entry_type": plan["entry_type"],
        "plan_sha256": plan["plan_sha256"],
        "planner_file_sha256": plan["planner_file_sha256"],
        "plan_frozen_at": iso(start),
        "horizon_end": iso(horizon_end),
        "observed_at": iso(observed),
        "evaluation_end": iso(evaluation_end),
        "horizon_complete": horizon_complete,
        "entry_reference": entry,
        "entry_zone_low": float(plan["entry_zone_low"]),
        "entry_zone_high": float(plan["entry_zone_high"]),
        "invalidation_price": invalid,
        "tp1_price": tp1,
        "bar_count": len(rows),
        "first_bar_open_at": rows[0]["open_time"] if rows else None,
        "last_bar_close_at": rows[-1]["close_time"] if rows else None,
        "market_evidence_sha256": market_evidence_sha,
        "fill_bar_terminal_evidence_excluded": True,
        "outcome_authority": OUTCOME_AUTHORITY,
    }

    for index, row in enumerate(rows):
        low = float(row["low"])
        high = float(row["high"])
        op = float(row["open"])
        close_at = row["close_time"]

        if not filled:
            invalid_touch = low <= invalid + EPS
            activation, proxy, reason = _entry_activation(plan, row)

            if invalid_touch and activation:
                if op <= invalid + EPS:
                    return {
                        **base,
                        "state": "INVALIDATED_UNFILLED",
                        "resolved": True,
                        "filled": False,
                        "fill_price": None,
                        "fill_at": None,
                        "fill_reason": None,
                        "event_at": close_at,
                        "event_reason": "BAR_OPEN_AT_OR_BELOW_INVALIDATION_BEFORE_VALID_FILL",
                        "mfe_pct": None,
                        "mae_pct": None,
                    }
                return {
                    **base,
                    "state": "AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR",
                    "resolved": False,
                    "filled": False,
                    "fill_price": None,
                    "fill_at": None,
                    "fill_reason": reason,
                    "event_at": close_at,
                    "event_reason": "ENTRY_AND_INVALIDATION_TOUCH_ORDER_UNKNOWN",
                    "mfe_pct": None,
                    "mae_pct": None,
                }

            if invalid_touch:
                return {
                    **base,
                    "state": "INVALIDATED_UNFILLED",
                    "resolved": True,
                    "filled": False,
                    "fill_price": None,
                    "fill_at": None,
                    "fill_reason": None,
                    "event_at": close_at,
                    "event_reason": "STRUCTURAL_INVALIDATION_BEFORE_ENTRY",
                    "mfe_pct": None,
                    "mae_pct": None,
                }

            if not activation:
                continue

            filled = True
            fill_price = float(proxy if proxy is not None else entry)
            fill_at = close_at
            fill_reason = reason
            # Frozen contract: the fill bar cannot resolve TP/SL or MFE/MAE.
            continue

        max_high = high if max_high is None else max(max_high, high)
        min_low = low if min_low is None else min(min_low, low)
        stop_touch = low <= invalid + EPS
        tp1_touch = high + EPS >= tp1

        mfe = (
            round((max_high / fill_price - 1.0) * 100.0, 6)
            if max_high is not None and fill_price
            else None
        )
        mae = (
            round((min_low / fill_price - 1.0) * 100.0, 6)
            if min_low is not None and fill_price
            else None
        )

        if stop_touch and tp1_touch:
            return {
                **base,
                "state": "AMBIGUOUS_TP1_STOP_SAME_BAR",
                "resolved": False,
                "filled": True,
                "fill_price": round(fill_price, 12),
                "fill_at": fill_at,
                "fill_reason": fill_reason,
                "event_at": close_at,
                "event_reason": "TP1_AND_STOP_TOUCH_ORDER_UNKNOWN",
                "mfe_pct": mfe,
                "mae_pct": mae,
            }
        if stop_touch:
            return {
                **base,
                "state": "STOP_FIRST",
                "resolved": True,
                "filled": True,
                "fill_price": round(fill_price, 12),
                "fill_at": fill_at,
                "fill_reason": fill_reason,
                "event_at": close_at,
                "event_reason": "STOP_TOUCH_AFTER_FILL",
                "mfe_pct": mfe,
                "mae_pct": mae,
            }
        if tp1_touch:
            return {
                **base,
                "state": "TP1_FIRST",
                "resolved": True,
                "filled": True,
                "fill_price": round(fill_price, 12),
                "fill_at": fill_at,
                "fill_reason": fill_reason,
                "event_at": close_at,
                "event_reason": "TP1_TOUCH_AFTER_FILL",
                "mfe_pct": mfe,
                "mae_pct": mae,
            }

    mfe = (
        round((max_high / fill_price - 1.0) * 100.0, 6)
        if max_high is not None and fill_price
        else None
    )
    mae = (
        round((min_low / fill_price - 1.0) * 100.0, 6)
        if min_low is not None and fill_price
        else None
    )
    if not filled:
        state = "NO_FILL_HORIZON" if horizon_complete else "NO_FILL_YET"
    else:
        state = "FILLED_HORIZON" if horizon_complete else "WINDOW_OPEN"
    return {
        **base,
        "state": state,
        "resolved": False,
        "filled": filled,
        "fill_price": round(fill_price, 12) if fill_price is not None else None,
        "fill_at": fill_at,
        "fill_reason": fill_reason,
        "event_at": None,
        "event_reason": "HORIZON_COMPLETE_NONTERMINAL"
        if horizon_complete
        else "OBSERVATION_WINDOW_STILL_OPEN",
        "mfe_pct": mfe,
        "mae_pct": mae,
    }


def _load_client():
    if str(APP_ROOT) not in sys.path:
        sys.path.insert(0, str(APP_ROOT))
    from screener_v33.client import BinancePublicClient

    return BinancePublicClient()


def _frame_rows(frame: Any) -> list[dict[str, Any]]:
    if frame is None:
        return []
    return [dict(row) for row in frame.to_dict(orient="records")]


def summarize(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    states = Counter(str(row["state"]) for row in rows)
    decisive = states["TP1_FIRST"] + states["STOP_FIRST"]
    rate = states["TP1_FIRST"] / decisive * 100.0 if decisive else None
    return {
        "row_count": len(rows),
        "horizon_complete_count": sum(bool(row["horizon_complete"]) for row in rows),
        "horizon_open_count": sum(not bool(row["horizon_complete"]) for row in rows),
        "filled_count": sum(bool(row["filled"]) for row in rows),
        "resolved_count": sum(bool(row["resolved"]) for row in rows),
        "decisive_count": decisive,
        "tp1_first_count": states["TP1_FIRST"],
        "stop_first_count": states["STOP_FIRST"],
        "tp1_first_rate_pct_decisive": round(rate, 6) if rate is not None else None,
        "state_counts": dict(sorted(states.items())),
    }


def score(
    prereg_path: Path,
    *,
    observed_at: Any,
    client: Any,
) -> dict[str, Any]:
    if file_sha(prereg_path) != EXPECTED_PREREG_FILE_SHA:
        raise ValueError("PREREG_FILE_SHA_DRIFT")
    prereg = load_json(prereg_path)
    if prereg.get("dataset_sha256") != EXPECTED_PREREG_DATASET_SHA:
        raise ValueError("PREREG_DATASET_SHA_DRIFT")
    if prereg.get("outcome_source_read") is not False:
        raise ValueError("PREREG_OUTCOME_BOUNDARY_INVALID")
    if (prereg.get("settlement_policy") or {}).get("model") != OUTCOME_AUTHORITY:
        raise ValueError("SETTLEMENT_POLICY_MODEL_MISMATCH")

    observed = ts(observed_at)
    rows: list[dict[str, Any]] = []
    fetch_errors: list[dict[str, Any]] = []

    for frozen in prereg.get("rows") or []:
        if not isinstance(frozen, Mapping):
            raise ValueError("PREREG_ROW_INVALID")
        start = ts(frozen["plan_frozen_at"])
        horizon_end = start + timedelta(hours=24)
        end = min(observed, horizon_end)
        try:
            frame = client.get_klines_between(
                str(frozen["symbol"]),
                "5m",
                start,
                end,
                limit=1000,
            )
            bars = _frame_rows(frame)
            outcome = settle_plan(
                frozen,
                bars,
                observed_at=observed,
                horizon_hours=24,
            )
        except Exception as exc:
            fetch_errors.append(
                {
                    "entry_plan_id": frozen.get("entry_plan_id"),
                    "symbol": frozen.get("symbol"),
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )
            continue
        rows.append(outcome)

    if fetch_errors:
        raise RuntimeError(
            "MARKET_SETTLEMENT_FETCH_ERROR:"
            + canonical_json(fetch_errors)
        )
    if len(rows) != 37:
        raise ValueError(f"OUTCOME_COVERAGE_CHANGED:{len(rows)}")

    ids = {str(row["entry_plan_id"]) for row in rows}
    if len(ids) != 37:
        raise ValueError("OUTCOME_EPLR_UNIQUENESS_FAILED")

    admissible = [row for row in rows if row["planner_admissible"]]
    diagnostic = [row for row in rows if not row["planner_admissible"]]
    by_lane: dict[str, Any] = {}
    by_cell: dict[str, Any] = {}
    lane_groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    cell_groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        lane_groups[str(row["lane"])].append(row)
        cell_groups[str(row["matrix_cell"])].append(row)
    for key, group in sorted(lane_groups.items()):
        by_lane[key] = summarize(group)
    for key, group in sorted(cell_groups.items()):
        by_cell[key] = summarize(group)

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": iso(observed),
        "preregistration": {
            "commit": PREREG_COMMIT,
            "file_sha256": EXPECTED_PREREG_FILE_SHA,
            "dataset_sha256": EXPECTED_PREREG_DATASET_SHA,
        },
        "outcome_authority": OUTCOME_AUTHORITY,
        "summary": {
            "exact_eplr_identity_coverage": f"{len(rows)}/37",
            "all_plans": summarize(rows),
            "planner_admissible": summarize(admissible),
            "diagnostic_only": summarize(diagnostic),
            "by_lane": by_lane,
            "by_cell": by_cell,
            "market_fetch_error_count": 0,
            "legacy_epl_outcome_reuse": False,
            "detection_movement_outcome_reuse": False,
            "promotion_authorized": False,
        },
        "rows": rows,
        **SAFETY,
    }
    result["dataset_sha256"] = semantic_sha(
        {key: value for key, value in result.items() if key != "dataset_sha256"}
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preregister", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at", required=True)
    args = parser.parse_args()
    result = score(
        args.preregister,
        observed_at=args.observed_at,
        client=_load_client(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "dataset_sha256": result["dataset_sha256"],
                "observed_at": result["observed_at"],
                "summary": result["summary"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
