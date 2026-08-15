#!/usr/bin/env python3
from __future__ import annotations

"""Read-only forensic audit for V4 RC1 READY timing and direction quality.

This audit does not mutate the active RC1 cohort. It separates:

1. Existing TP1_FIRST signals that must be preserved as winner controls.
2. STOP_FIRST signals that later reach the original TP1, which are candidates
   for earlier entry / better stop geometry rather than direction rejection.
3. STOP_FIRST signals without meaningful bounded recovery, which require a
   pre-entry direction-gate review before any successor may emit READY.
4. Whether a four-bar rising EMA13 hold was already available on 1m / 3m / 5m /
   15m before the RC1 READY timestamp.

The EMA timing probe is diagnostic only. It is not a replacement READY rule.
Any successor still has to revalidate room, support/SL, risk, SMC, freshness,
anti-chase and point-in-time confirmation before PAPER READY promotion.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import json
import math
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Optional

import pandas as pd


MODEL = "SPOT_V4_ENTRY_TIMING_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json")
DEFAULT_PRE_READY_LOOKBACK_HOURS = 4.0
DEFAULT_POST_STOP_LOOKAHEAD_HOURS = 48.0
DEFAULT_DIRECTION_RECOVERY_FLOOR_PCT = 2.0

TIMEFRAMES = ("1m", "3m", "5m", "15m")
STRUCTURE_STATES = frozenset(
    {
        "V4_WATCH",
        "V4_ARMED",
        "V4_BLOCKED_CURRENT_GENERATION",
        "V4_READY_STALE_NOT_FROZEN",
    }
)

KEEP_RC1_WINNER_PATH = "KEEP_RC1_WINNER_PATH"
REPAIR_LATE_OR_TIGHT_EXECUTION = "REPAIR_LATE_OR_TIGHT_EXECUTION"
DIRECTION_FAILURE_CANDIDATE = "DIRECTION_FAILURE_CANDIDATE"
UNRESOLVED_DIRECTION_OR_EXECUTION = "UNRESOLVED_DIRECTION_OR_EXECUTION"
OPEN_NO_DECISION = "OPEN_NO_DECISION"
AMBIGUOUS_NO_DECISION = "AMBIGUOUS_NO_DECISION"
NO_FILL_NO_DECISION = "NO_FILL_NO_DECISION"


def _ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        text = raw.strip()
        if not text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"JSONL_INVALID:{path}:{line_no}:{exc}") from exc
        if isinstance(payload, Mapping):
            rows.append(dict(payload))
    return rows


def load_frozen(runtime_root: Path) -> list[dict[str, Any]]:
    root = runtime_root / "paper" / "frozen"
    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("P4F-*.json")):
        payload = _json(path, None)
        if isinstance(payload, Mapping):
            rows.append(dict(payload))
    rows.sort(key=lambda row: str(row.get("trigger_at") or ""))
    return rows


def load_settlement_map(runtime_root: Path) -> dict[str, dict[str, Any]]:
    root = runtime_root / "paper" / "settlements"
    result: dict[str, dict[str, Any]] = {}
    for path in sorted(root.glob("P4F-*.json")):
        payload = _json(path, None)
        if isinstance(payload, Mapping) and payload.get("snapshot_id"):
            result[str(payload["snapshot_id"])] = dict(payload)
    return result


def load_stage_events(runtime_root: Path) -> list[dict[str, Any]]:
    return _jsonl(runtime_root / "paper" / "events.jsonl")


def latest_structure_event_before(
    events: Iterable[Mapping[str, Any]],
    *,
    symbol: str,
    ready_at: Any,
    max_age_hours: float,
) -> Optional[dict[str, Any]]:
    ready = _ts(ready_at)
    if ready is None:
        return None
    lower = ready - timedelta(hours=max(0.25, float(max_age_hours)))
    candidates: list[tuple[datetime, dict[str, Any]]] = []
    symbol = symbol.upper()
    for raw in events:
        if str(raw.get("symbol") or "").upper() != symbol:
            continue
        if str(raw.get("state") or "").upper() not in STRUCTURE_STATES:
            continue
        stamp = _ts(raw.get("trigger_at") or raw.get("observed_at"))
        if stamp is None or stamp > ready or stamp < lower:
            continue
        candidates.append((stamp, dict(raw)))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1]


def _normalized_frame(frame: Any) -> pd.DataFrame:
    if frame is None or getattr(frame, "empty", True):
        return pd.DataFrame()
    data = frame.copy()
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    if time_col not in data.columns or "close" not in data.columns:
        return pd.DataFrame()
    data[time_col] = pd.to_datetime(data[time_col], utc=True, errors="coerce")
    for column in ("open", "high", "low", "close", "volume"):
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=[time_col, "close"]).sort_values(time_col).reset_index(drop=True)
    data.attrs["time_col"] = time_col
    return data


def first_ema13_hold4(
    frame: Any,
    *,
    start_at: Any,
    end_at: Any,
    period: int = 13,
    min_bars: int = 4,
) -> Optional[dict[str, Any]]:
    """Return the earliest closed-candle rising-EMA13 hold inside the window."""
    data = _normalized_frame(frame)
    start = _ts(start_at)
    end = _ts(end_at)
    if data.empty or start is None or end is None or start > end:
        return None
    time_col = str(data.attrs.get("time_col") or "close_time")
    close = data["close"].astype(float)
    ema = close.ewm(span=period, min_periods=period, adjust=False).mean()

    consecutive = 0
    for idx in range(len(data)):
        at = _ts(data.iloc[idx][time_col])
        if at is None:
            continue
        if at < start:
            consecutive = 0
            continue
        if at > end:
            break
        c = _fnum(close.iloc[idx])
        e = _fnum(ema.iloc[idx])
        if c is None or e is None or c <= e:
            consecutive = 0
            continue
        consecutive += 1
        if consecutive < min_bars:
            continue
        slope_idx = idx - (min_bars - 1)
        if slope_idx < 0:
            continue
        old_ema = _fnum(ema.iloc[slope_idx])
        rising = bool(old_ema is not None and e > old_ema)
        if not rising:
            continue
        return {
            "accepted_at": at.isoformat(),
            "close": round(c, 12),
            "ema13": round(e, 12),
            "hold_bars": consecutive,
            "ema13_rising": True,
            "closed_candle_only": True,
        }
    return None


def first_price_touch(
    frame: Any,
    *,
    price: float,
    start_at: Any,
    end_at: Any,
) -> Optional[str]:
    data = _normalized_frame(frame)
    start = _ts(start_at)
    end = _ts(end_at)
    if data.empty or start is None or end is None or "high" not in data.columns:
        return None
    time_col = str(data.attrs.get("time_col") or "close_time")
    for _, row in data.iterrows():
        at = _ts(row.get(time_col))
        high = _fnum(row.get("high"))
        if at is None or high is None or at < start or at > end:
            continue
        if high + 1e-12 >= price:
            return at.isoformat()
    return None


def max_high_pct(
    frame: Any,
    *,
    entry: float,
    start_at: Any,
    end_at: Any,
) -> Optional[float]:
    data = _normalized_frame(frame)
    start = _ts(start_at)
    end = _ts(end_at)
    if data.empty or start is None or end is None or "high" not in data.columns or entry <= 0:
        return None
    time_col = str(data.attrs.get("time_col") or "close_time")
    stamps = pd.to_datetime(data[time_col], utc=True)
    mask = (stamps >= pd.Timestamp(start)) & (stamps <= pd.Timestamp(end))
    highs = pd.to_numeric(data.loc[mask, "high"], errors="coerce").dropna()
    if highs.empty:
        return None
    return round((float(highs.max()) / entry - 1.0) * 100.0, 6)


def classify_signal(
    *,
    canonical_outcome: str,
    post_stop_tp1_hit: bool,
    post_stop_mfe_pct: Optional[float],
    direction_recovery_floor_pct: float = DEFAULT_DIRECTION_RECOVERY_FLOOR_PCT,
) -> dict[str, Any]:
    state = str(canonical_outcome or "").upper()
    if state == "TP1_FIRST":
        return {
            "classification": KEEP_RC1_WINNER_PATH,
            "recommended_action": "PRESERVE_AS_CONTROL",
            "reason_codes": ["CANONICAL_TP1_FIRST"],
        }
    if state == "STOP_FIRST":
        if post_stop_tp1_hit:
            return {
                "classification": REPAIR_LATE_OR_TIGHT_EXECUTION,
                "recommended_action": "AUDIT_EARLIER_ENTRY_AND_STOP_GEOMETRY",
                "reason_codes": ["STOP_FIRST", "ORIGINAL_TP1_REACHED_AFTER_STOP"],
            }
        if post_stop_mfe_pct is not None and post_stop_mfe_pct >= direction_recovery_floor_pct:
            return {
                "classification": UNRESOLVED_DIRECTION_OR_EXECUTION,
                "recommended_action": "DO_NOT_PROMOTE_CHANGE_UNTIL_DIRECTION_AND_GEOMETRY_SEPARATED",
                "reason_codes": ["STOP_FIRST", "PARTIAL_POST_STOP_RECOVERY"],
            }
        return {
            "classification": DIRECTION_FAILURE_CANDIDATE,
            "recommended_action": "REQUIRE_PRE_ENTRY_DIRECTION_REJECTION_ANALYSIS",
            "reason_codes": ["STOP_FIRST", "NO_OR_WEAK_POST_STOP_RECOVERY"],
        }
    if state == "WINDOW_OPEN":
        return {
            "classification": OPEN_NO_DECISION,
            "recommended_action": "KEEP_OPEN_OUT_OF_WIN_LOSS_DENOMINATOR",
            "reason_codes": ["WINDOW_OPEN"],
        }
    if state == "AMBIGUOUS_TP1_STOP_SAME_BAR":
        return {
            "classification": AMBIGUOUS_NO_DECISION,
            "recommended_action": "FAIL_CLOSED_NO_DIRECTION_OR_TIMING_CONCLUSION",
            "reason_codes": ["AMBIGUOUS_TP1_STOP_SAME_BAR"],
        }
    if state in {"NO_FILL_YET", "NO_FILL"}:
        return {
            "classification": NO_FILL_NO_DECISION,
            "recommended_action": "SEPARATE_FILL_QUALITY_FROM_DIRECTION",
            "reason_codes": [state],
        }
    return {
        "classification": UNRESOLVED_DIRECTION_OR_EXECUTION,
        "recommended_action": "MANUAL_REVIEW",
        "reason_codes": [state or "UNKNOWN_OUTCOME"],
    }


def _load_client(git_root: Path):
    root = str(git_root.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.client import BinancePublicClient  # type: ignore

    return BinancePublicClient()


def _fetch_frame(client: Any, symbol: str, timeframe: str, start: datetime, end: datetime) -> pd.DataFrame:
    return client.get_klines_between_paginated(symbol, timeframe, start, end, max_rows=10000)


def _canonical_outcome(settlement: Mapping[str, Any]) -> tuple[str, Mapping[str, Any]]:
    canonical = settlement.get("canonical_resolution")
    if not isinstance(canonical, Mapping):
        canonical = {}
    state = str(canonical.get("state") or settlement.get("state") or "NO_SETTLEMENT")
    return state, canonical


def audit_signal(
    *,
    snapshot: Mapping[str, Any],
    settlement: Mapping[str, Any],
    stage_events: list[dict[str, Any]],
    frames: Mapping[str, Any],
    pre_ready_lookback_hours: float,
    post_stop_lookahead_hours: float,
    direction_recovery_floor_pct: float,
) -> dict[str, Any]:
    symbol = str(snapshot.get("symbol") or "").upper()
    ready_at = _ts(snapshot.get("trigger_at"))
    entry = _fnum(snapshot.get("entry_reference"))
    tp1 = _fnum(snapshot.get("canonical_tp1"))
    stop = _fnum(snapshot.get("invalid_below"))
    outcome, canonical = _canonical_outcome(settlement)
    event_at = _ts(canonical.get("event_at"))
    if ready_at is None:
        raise RuntimeError(f"READY_AT_INVALID:{snapshot.get('snapshot_id')}")

    structure = latest_structure_event_before(
        stage_events,
        symbol=symbol,
        ready_at=ready_at,
        max_age_hours=pre_ready_lookback_hours,
    )
    structure_at = _ts(structure.get("trigger_at") or structure.get("observed_at")) if structure else None
    anchor_source = "V4_STAGE_EVENT" if structure_at is not None else "FALLBACK_PRE_READY_WINDOW"
    probe_start = structure_at or (ready_at - timedelta(hours=max(0.25, pre_ready_lookback_hours)))

    timing: dict[str, Any] = {}
    for tf in TIMEFRAMES:
        hold = first_ema13_hold4(frames.get(tf), start_at=probe_start, end_at=ready_at)
        if hold:
            hold_at = _ts(hold.get("accepted_at"))
            close = _fnum(hold.get("close"))
            hold["lead_vs_rc1_ready_minutes"] = (
                round((ready_at - hold_at).total_seconds() / 60.0, 6) if hold_at is not None else None
            )
            hold["entry_improvement_vs_rc1_pct"] = (
                round((entry / close - 1.0) * 100.0, 6)
                if entry is not None and close is not None and close > 0
                else None
            )
            hold["structure_anchor_source"] = anchor_source
            hold["promotion_ready"] = False
            hold["diagnostic_only"] = True
        timing[tf] = hold

    post_stop: dict[str, Any] = {
        "applicable": outcome == "STOP_FIRST",
        "lookahead_hours": float(post_stop_lookahead_hours),
        "original_tp1_hit_after_stop": False,
        "original_tp1_hit_after_stop_at": None,
        "max_high_pct_from_rc1_entry_after_stop": None,
    }
    if outcome == "STOP_FIRST" and event_at is not None and tp1 is not None and entry is not None:
        stop_end = event_at + timedelta(hours=max(1.0, post_stop_lookahead_hours))
        touch = first_price_touch(frames.get("5m"), price=tp1, start_at=event_at, end_at=stop_end)
        mfe = max_high_pct(frames.get("5m"), entry=entry, start_at=event_at, end_at=stop_end)
        post_stop.update(
            {
                "original_tp1_hit_after_stop": touch is not None,
                "original_tp1_hit_after_stop_at": touch,
                "max_high_pct_from_rc1_entry_after_stop": mfe,
            }
        )

    classification = classify_signal(
        canonical_outcome=outcome,
        post_stop_tp1_hit=bool(post_stop["original_tp1_hit_after_stop"]),
        post_stop_mfe_pct=_fnum(post_stop["max_high_pct_from_rc1_entry_after_stop"]),
        direction_recovery_floor_pct=direction_recovery_floor_pct,
    )

    return {
        "symbol": symbol,
        "signal_id": snapshot.get("signal_id"),
        "snapshot_id": snapshot.get("snapshot_id"),
        "generation_id": snapshot.get("generation_id"),
        "baseline": {
            "ready_at": ready_at.isoformat(),
            "entry_reference": entry,
            "entry_zone": snapshot.get("entry_zone"),
            "invalid_below": stop,
            "canonical_tp1": tp1,
            "canonical_outcome": outcome,
            "event_at": event_at.isoformat() if event_at else None,
            "filled": canonical.get("filled"),
            "fill_price_proxy": canonical.get("fill_price_proxy"),
            "settlement_finalized": settlement.get("finalized"),
            "settlement_scored": settlement.get("scored"),
        },
        "structure_anchor": {
            "source": anchor_source,
            "state": structure.get("state") if structure else None,
            "trigger_at": structure_at.isoformat() if structure_at else None,
            "observed_at": structure.get("observed_at") if structure else None,
            "blockers": structure.get("blockers") if structure else None,
            "decision_grade_anchor": structure_at is not None,
        },
        "ema13_hold4_timing_probe": timing,
        "post_stop_direction_probe": post_stop,
        "classification": classification,
        "microstructure": {
            "historical_exact_reconstruction": False,
            "market_intelligence_used_for_classification": False,
            "reason": "NO_EXACT_HISTORICAL_ORDERBOOK_TRADEFLOW_RECONSTRUCTION_CLAIMED",
        },
        "safety": {
            "active_rc1_mutated": False,
            "canonical_outcome_mutated": False,
            "ema_probe_is_ready_rule": False,
            "outcome_used_to_select_early_entry": False,
        },
    }


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    as_of: datetime,
    symbols: set[str] | None,
    pre_ready_lookback_hours: float,
    post_stop_lookahead_hours: float,
    direction_recovery_floor_pct: float,
) -> dict[str, Any]:
    frozen = load_frozen(runtime_root)
    settlements = load_settlement_map(runtime_root)
    events = load_stage_events(runtime_root)
    if symbols:
        frozen = [row for row in frozen if str(row.get("symbol") or "").upper() in symbols]
    if not frozen:
        raise RuntimeError(f"FROZEN_COHORT_EMPTY:{runtime_root}")

    client = _load_client(git_root)
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for snapshot in frozen:
        sid = str(snapshot.get("snapshot_id") or "")
        symbol = str(snapshot.get("symbol") or "").upper()
        ready_at = _ts(snapshot.get("trigger_at"))
        settlement = settlements.get(sid, {})
        _, canonical = _canonical_outcome(settlement)
        event_at = _ts(canonical.get("event_at"))
        if not symbol or ready_at is None:
            errors.append({"snapshot_id": sid, "symbol": symbol, "error": "IDENTITY_OR_READY_AT_INVALID"})
            continue

        structure = latest_structure_event_before(
            events,
            symbol=symbol,
            ready_at=ready_at,
            max_age_hours=pre_ready_lookback_hours,
        )
        structure_at = _ts(structure.get("trigger_at") or structure.get("observed_at")) if structure else None
        start = structure_at or (ready_at - timedelta(hours=max(0.25, pre_ready_lookback_hours)))
        end = ready_at
        if event_at is not None:
            end = max(end, event_at + timedelta(hours=max(1.0, post_stop_lookahead_hours)))
        end = min(end, as_of)
        if end <= start:
            end = as_of

        frames: dict[str, Any] = {}
        try:
            for tf in TIMEFRAMES:
                frames[tf] = _fetch_frame(client, symbol, tf, start - timedelta(minutes=30), end)
            rows.append(
                audit_signal(
                    snapshot=snapshot,
                    settlement=settlement,
                    stage_events=events,
                    frames=frames,
                    pre_ready_lookback_hours=pre_ready_lookback_hours,
                    post_stop_lookahead_hours=post_stop_lookahead_hours,
                    direction_recovery_floor_pct=direction_recovery_floor_pct,
                )
            )
        except Exception as exc:
            errors.append({"snapshot_id": sid, "symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    outcome_counts = Counter(str(row["baseline"]["canonical_outcome"]) for row in rows)
    class_counts = Counter(str(row["classification"]["classification"]) for row in rows)
    resolved = outcome_counts.get("TP1_FIRST", 0) + outcome_counts.get("STOP_FIRST", 0)
    tp1_rate = round(outcome_counts.get("TP1_FIRST", 0) / resolved * 100.0, 6) if resolved else None
    earlier_counts = {
        tf: sum(
            bool(row["ema13_hold4_timing_probe"].get(tf))
            and float(row["ema13_hold4_timing_probe"][tf].get("lead_vs_rc1_ready_minutes") or 0.0) > 0
            for row in rows
        )
        for tf in TIMEFRAMES
    }

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "as_of": as_of.isoformat(),
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "strategy_change": STRATEGY_CHANGE,
        "cohort_reset": COHORT_RESET,
        "live_order_change": LIVE_ORDER_CHANGE,
        "runtime_root": str(runtime_root),
        "source_git_root": str(git_root),
        "parameters": {
            "pre_ready_lookback_hours": float(pre_ready_lookback_hours),
            "post_stop_lookahead_hours": float(post_stop_lookahead_hours),
            "direction_recovery_floor_pct": float(direction_recovery_floor_pct),
            "ema13_hold_bars": 4,
            "ema_timeframes": list(TIMEFRAMES),
        },
        "baseline": {
            "frozen_count": len(frozen),
            "audited_count": len(rows),
            "outcome_counts": dict(sorted(outcome_counts.items())),
            "resolved_tp1_stop_count": resolved,
            "canonical_tp1_rate_pct": tp1_rate,
        },
        "forensic_summary": {
            "classification_counts": dict(sorted(class_counts.items())),
            "winner_preservation_count": class_counts.get(KEEP_RC1_WINNER_PATH, 0),
            "late_or_tight_execution_repair_candidate_count": class_counts.get(REPAIR_LATE_OR_TIGHT_EXECUTION, 0),
            "direction_failure_candidate_count": class_counts.get(DIRECTION_FAILURE_CANDIDATE, 0),
            "unresolved_direction_or_execution_count": class_counts.get(UNRESOLVED_DIRECTION_OR_EXECUTION, 0),
            "open_no_decision_count": class_counts.get(OPEN_NO_DECISION, 0),
            "ema13_hold4_available_before_rc1_ready_count_by_tf": earlier_counts,
        },
        "promotion_contract": {
            "preserve_existing_tp1_first_paths": True,
            "repair_only_when_evidence_identifies_timing_or_geometry_failure": True,
            "direction_failure_must_be_blocked_before_successor_ready": True,
            "ema_1m_3m_probe_is_not_a_ready_rule": True,
            "future_early_ready_requires_full_safety_revalidation": [
                "ROOM_GTE_4PCT",
                "VALID_SUPPORT_AND_STOP",
                "RISK_CAP",
                "SMC_DIRECTION",
                "MARKET_FRESHNESS",
                "ANTI_CHASE",
                "POINT_IN_TIME_CONFIRMATION",
            ],
            "market_intelligence_exact_history_invented": False,
        },
        "rows": rows,
        "errors": errors,
        "frame_or_symbol_error_count": len(errors),
        "production_gate_change": "NO",
    }


def print_compact(report: Mapping[str, Any]) -> None:
    base = report.get("baseline") if isinstance(report.get("baseline"), Mapping) else {}
    summary = report.get("forensic_summary") if isinstance(report.get("forensic_summary"), Mapping) else {}
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"RUNTIME_ROOT={report.get('runtime_root')}")
    print(f"FROZEN_COUNT={base.get('frozen_count', 0)}")
    print(f"AUDITED_COUNT={base.get('audited_count', 0)}")
    print("OUTCOME_COUNTS=" + json.dumps(base.get("outcome_counts") or {}, sort_keys=True))
    print(f"RESOLVED_TP1_STOP_COUNT={base.get('resolved_tp1_stop_count', 0)}")
    print(f"CANONICAL_TP1_RATE_PCT={base.get('canonical_tp1_rate_pct')}")
    print("CLASSIFICATION_COUNTS=" + json.dumps(summary.get("classification_counts") or {}, sort_keys=True))
    print(f"WINNER_PRESERVATION_COUNT={summary.get('winner_preservation_count', 0)}")
    print(
        "LATE_OR_TIGHT_EXECUTION_REPAIR_CANDIDATE_COUNT="
        + str(summary.get("late_or_tight_execution_repair_candidate_count", 0))
    )
    print(f"DIRECTION_FAILURE_CANDIDATE_COUNT={summary.get('direction_failure_candidate_count', 0)}")
    print(
        "EMA13_HOLD4_AVAILABLE_BEFORE_RC1_READY_COUNT_BY_TF="
        + json.dumps(summary.get("ema13_hold4_available_before_rc1_ready_count_by_tf") or {}, sort_keys=True)
    )
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={report.get('frame_or_symbol_error_count', 0)}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit RC1 READY timing without mutating the active paper cohort")
    parser.add_argument("--git-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--as-of", default="")
    parser.add_argument("--symbols", default="")
    parser.add_argument("--pre-ready-lookback-hours", type=float, default=DEFAULT_PRE_READY_LOOKBACK_HOURS)
    parser.add_argument("--post-stop-lookahead-hours", type=float, default=DEFAULT_POST_STOP_LOOKAHEAD_HOURS)
    parser.add_argument("--direction-recovery-floor-pct", type=float, default=DEFAULT_DIRECTION_RECOVERY_FLOOR_PCT)
    args = parser.parse_args()

    as_of = _ts(args.as_of) if args.as_of else datetime.now(UTC)
    if as_of is None:
        raise RuntimeError(f"AS_OF_INVALID:{args.as_of}")
    symbols = {item.strip().upper() for item in str(args.symbols).split(",") if item.strip()} or None

    report = build_report(
        git_root=args.git_root.resolve(),
        runtime_root=args.runtime_root.resolve(),
        as_of=as_of,
        symbols=symbols,
        pre_ready_lookback_hours=max(0.25, args.pre_ready_lookback_hours),
        post_stop_lookahead_hours=max(1.0, args.post_stop_lookahead_hours),
        direction_recovery_floor_pct=max(0.0, args.direction_recovery_floor_pct),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print_compact(report)
    print(f"FULL_REPORT={args.output}")
    return 0 if int(report.get("frame_or_symbol_error_count") or 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
