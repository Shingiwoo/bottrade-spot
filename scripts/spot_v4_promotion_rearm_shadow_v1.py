#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 persistent promotion/re-arm replay.

This is the first operational V4 shadow runner.  It consumes the completed V6 R5
12-symbol cohort and replays each structural generation as a persistent state
rather than requiring all confirmation evidence on the generation's first bar.

A generation may transition through:

    STRUCTURE -> WAIT_ACCEPTANCE -> ACCEPTED -> READY_SHADOW

Acceptance remains point-in-time and requires the portable Futures composite:
fresh continuation trigger, a confirmed higher-low/pullback, >=4 consecutive
closed candles above a rising EMA13 on 5M or 15M, and contracting opposing
(bearish) volume.  Existing Spot room/risk/SMC/chase/target geometry is then
recomputed at the acceptance timestamp through the existing V6 evaluator.

No canonical READY, Telegram, executor, thresholds, runtime state or 168h shadow
acceptance process is mutated.
"""

import argparse
import gc
import importlib.util
import json
import math
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping, Optional

MODEL = "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
CHECKOUT_ROOT = SCRIPT_DIR.parent
r5 = _load(SCRIPT_DIR / "spot_continuation_rearm_research_v6_r5.py", "spot_v4_r5_dep")
r4 = r5.r4
r2 = r4.r2
v6 = r4.v6


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_ts(value: Any) -> Optional[datetime]:
    return r4.parse_ts(value)


def _load_v4_contracts(target: Path):
    """Load V4 shadow code from the Git checkout, never from production runtime.

    The runtime target is appended only as a compatibility fallback for existing
    v3.3.35 modules/data.  This preserves the active 168h runtime while allowing
    an exact Git SHA to be validated against production historical evidence.
    """
    checkout_root = str(CHECKOUT_ROOT.resolve())
    runtime_root = str(target.resolve())
    if checkout_root in sys.path:
        sys.path.remove(checkout_root)
    sys.path.insert(0, checkout_root)
    if runtime_root not in sys.path:
        sys.path.append(runtime_root)
    from screener_v33.spot_v4.contracts import (  # type: ignore
        continuation_acceptance_proxy,
        stable_generation_id,
        stable_lineage_id,
        stable_plan_snapshot_id,
    )
    return continuation_acceptance_proxy, stable_generation_id, stable_lineage_id, stable_plan_snapshot_id


def latest_r5_report(target: Path, explicit: str = "") -> Path:
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = (target / path).resolve()
        if not path.is_file():
            raise RuntimeError(f"R5_REPORT_NOT_FOUND:{path}")
        return path
    root = target / "research" / "continuation_rearm_v6_r5"
    candidates = sorted(root.glob("report_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise RuntimeError(f"R5_REPORT_NOT_FOUND:{root}")
    return candidates[0]


def load_r5_report(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping) or "V6_R5" not in str(payload.get("model") or ""):
        raise RuntimeError(f"R5_REPORT_MODEL_MISMATCH:{payload.get('model') if isinstance(payload, Mapping) else type(payload)}")
    return payload


def _closed(frame: Any, at: Any):
    import pandas as pd

    if frame is None or getattr(frame, "empty", True):
        return pd.DataFrame()
    stamp = pd.Timestamp(at)
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    column = "close_time" if "close_time" in frame.columns else "open_time"
    data = frame[pd.to_datetime(frame[column], utc=True) <= stamp].copy()
    return data.sort_values(column).reset_index(drop=True)


def consecutive_ema13_hold(frame: Any, *, period: int = 13) -> dict[str, Any]:
    import pandas as pd

    if frame is None or getattr(frame, "empty", True) or len(frame) < period + 4:
        return {"bars": 0, "rising": False, "accepted": False, "ema": None}
    close = pd.to_numeric(frame["close"], errors="coerce")
    ema = close.ewm(span=period, min_periods=period, adjust=False).mean()
    if ema.iloc[-1] != ema.iloc[-1]:
        return {"bars": 0, "rising": False, "accepted": False, "ema": None}
    bars = 0
    for idx in range(len(frame) - 1, max(-1, len(frame) - 13), -1):
        if idx < 0 or pd.isna(ema.iloc[idx]) or pd.isna(close.iloc[idx]):
            break
        if float(close.iloc[idx]) <= float(ema.iloc[idx]):
            break
        bars += 1
    rising = bool(len(ema) >= 4 and pd.notna(ema.iloc[-4]) and float(ema.iloc[-1]) > float(ema.iloc[-4]))
    return {
        "bars": bars,
        "rising": rising,
        "accepted": bool(bars >= 4 and rising),
        "ema": round(float(ema.iloc[-1]), 10),
    }


def opposing_volume_contracting(frame5: Any, *, window: int = 4) -> dict[str, Any]:
    """Compare bearish volume in the most recent window against the prior window."""
    import pandas as pd

    if frame5 is None or getattr(frame5, "empty", True) or len(frame5) < window * 2:
        return {"contracting": False, "recent": None, "prior": None, "available": False}
    data = frame5.tail(window * 2).copy().reset_index(drop=True)
    open_ = pd.to_numeric(data["open"], errors="coerce")
    close = pd.to_numeric(data["close"], errors="coerce")
    volume = pd.to_numeric(data["volume"], errors="coerce").fillna(0.0)
    bearish = volume.where(close < open_, 0.0)
    prior = float(bearish.iloc[:window].sum())
    recent = float(bearish.iloc[window:].sum())
    if prior <= 0 and recent <= 0:
        contracting = False
    elif recent <= 0 < prior:
        contracting = True
    else:
        contracting = bool(prior > 0 and recent <= prior * 0.90)
    return {
        "contracting": contracting,
        "recent": round(recent, 10),
        "prior": round(prior, 10),
        "available": True,
    }


def find_persistent_acceptance(
    frame5: Any,
    frame15: Any,
    *,
    trigger_at: datetime,
    next_generation_at: datetime | None,
    higher_low_evidence: Mapping[str, Any] | None,
    acceptance_window_minutes: int,
    continuation_acceptance_proxy,
) -> dict[str, Any] | None:
    import pandas as pd

    if frame5 is None or getattr(frame5, "empty", True):
        return None
    data = frame5.copy().sort_values("close_time").reset_index(drop=True)
    start = pd.Timestamp(trigger_at)
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")
    window_minutes = max(20, int(acceptance_window_minutes))
    hard_end = start + pd.to_timedelta(window_minutes, unit="min")
    if next_generation_at is not None:
        nxt = pd.Timestamp(next_generation_at)
        if nxt.tzinfo is None:
            nxt = nxt.tz_localize("UTC")
        else:
            nxt = nxt.tz_convert("UTC")
        hard_end = min(hard_end, nxt)

    structural_pullback = bool(
        higher_low_evidence
        and (
            higher_low_evidence.get("higher_low")
            or higher_low_evidence.get("price")
        )
    )
    for _, row in data.iterrows():
        at = pd.Timestamp(row["close_time"])
        if at <= start or at > hard_end:
            continue
        hist5 = _closed(frame5, at)
        hist15 = _closed(frame15, at)
        hold5 = consecutive_ema13_hold(hist5)
        hold15 = consecutive_ema13_hold(hist15)
        volume = opposing_volume_contracting(hist5)
        evidence = {
            "continuation_trigger_v2": True,
            "structural_pullback": structural_pullback,
            "higher_low": structural_pullback,
            "ema13_hold_5m": hold5["bars"],
            "ema13_hold_15m": hold15["bars"],
            "opposing_volume_contracting": volume["contracting"],
        }
        acceptance = continuation_acceptance_proxy(evidence)
        if not acceptance["accepted_for_rearm_shadow"]:
            continue
        close_price = fnum(row.get("close"))
        if close_price is None:
            continue
        return {
            "accepted_at": at.isoformat(),
            "entry_reference": round(close_price, 10),
            "acceptance": acceptance,
            "hold_5m": hold5,
            "hold_15m": hold15,
            "opposing_volume": volume,
            "closed_candle_only": True,
            "no_lookahead": True,
        }
    return None


def _generation_at_acceptance(
    original: Mapping[str, Any],
    acceptance: Mapping[str, Any],
    frame5: Any,
    frame15: Any,
    *,
    config: Mapping[str, Any],
) -> dict[str, Any]:
    accepted_at = parse_ts(acceptance.get("accepted_at"))
    if accepted_at is None:
        return dict(original)
    hist5 = _closed(frame5, accepted_at)
    hist15 = _closed(frame15, accepted_at)
    entry = fnum(acceptance.get("entry_reference"))
    breakout = fnum(original.get("breakout_level"))
    volume_lookback = int(config.get("PRE_PUMP_TRIGGER_VOLUME_LOOKBACK", 8))
    volume_min = float(config.get("PRE_PUMP_TRIGGER_VOLUME_ACCEL_MIN", 1.05))
    chase_limit = float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))
    vol_accel = v6._volume_acceleration(hist5, volume_lookback)
    chase = (entry / breakout - 1.0) * 100.0 if entry is not None and breakout else None
    hl = v6._latest_higher_low(
        hist5,
        left=int(config.get("SMC_INTERNAL_PIVOT_LEFT", 2)),
        right=int(config.get("SMC_INTERNAL_PIVOT_RIGHT", 2)),
    )
    ema15 = v6._ema_acceptance(hist15, 13, hold_bars=4)
    trigger_valid = bool(
        hl
        and acceptance.get("acceptance", {}).get("accepted_for_rearm_shadow")
        and vol_accel is not None
        and vol_accel + 1e-12 >= volume_min
        and chase is not None
        and chase <= chase_limit + 1e-9
    )
    result = dict(original)
    result.update({
        "trigger_at": accepted_at.isoformat(),
        "entry_reference": round(entry, 10) if entry is not None else original.get("entry_reference"),
        "local_chase_pct": round(chase, 6) if chase is not None else None,
        "local_chase_limit_pct": chase_limit,
        "volume_accel": round(vol_accel, 6) if vol_accel is not None else None,
        "volume_accel_min": volume_min,
        "higher_low": hl,
        "ema13_5m_hold": True,
        "ema13_15m_acceptance": ema15,
        "structure_valid": bool(hl),
        "trigger_valid": trigger_valid,
        "persistent_acceptance": dict(acceptance),
        "promotion_transition": "STRUCTURE_TO_ACCEPTANCE",
    })
    return result


def _symbol_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for lineage in rows:
        symbol = str(lineage.get("symbol") or "").upper()
        generations = [dict(x) for x in alist(lineage.get("generations")) if isinstance(x, Mapping)]
        ready = [row for row in generations if bool(row.get("strategy_ready_executable_shadow"))]
        outcomes = Counter(
            str(amap(row.get("ordered_tp1_replay")).get("state") or "NO_REPLAY")
            for row in ready
        )
        summary[symbol] = {
            "generation_count": len(generations),
            "acceptance_found_count": sum(bool(row.get("persistent_acceptance")) for row in generations),
            "ready_generation_count": len(ready),
            "canonical_outcomes": dict(outcomes),
        }
    return summary


def build_report(
    *,
    target: Path,
    r5_report_path: str,
    replay_horizon_hours: float,
    acceptance_window_minutes: int,
) -> dict[str, Any]:
    r5_path = latest_r5_report(target, r5_report_path)
    base = load_r5_report(r5_path)
    continuation_acceptance_proxy, stable_generation_id, stable_lineage_id, stable_plan_snapshot_id = _load_v4_contracts(target)

    core = v6.v5.v4._load_core(target)
    runtime_root = str(target.resolve())
    checkout_root = str(CHECKOUT_ROOT.resolve())
    if checkout_root in sys.path:
        sys.path.remove(checkout_root)
    sys.path.insert(0, checkout_root)
    if runtime_root not in sys.path:
        sys.path.append(runtime_root)
    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    out_rows: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    base_rows = [dict(row) for row in alist(base.get("rows")) if isinstance(row, Mapping)]
    for lineage in base_rows:
        symbol = str(lineage.get("symbol") or "").upper()
        anchor_at = parse_ts(lineage.get("anchor_at"))
        if not symbol or anchor_at is None:
            continue
        end_at = anchor_at + timedelta(hours=replay_horizon_hours)
        frames, errors = v6._fetch_frames(client, symbol, anchor_at, end_at)
        frame_errors.extend(errors)
        original_generations = r2.detect_generation_triggers_full_horizon(
            frames.get("5m"),
            frames.get("15m"),
            start_at=anchor_at,
            config=config,
            max_generations=12,
        )
        lineage_id = stable_lineage_id(
            symbol=symbol,
            origin_id=lineage.get("macro_episode_id") or lineage.get("rearm_lineage_id") or symbol,
            origin_at=anchor_at,
        )
        evaluated: list[dict[str, Any]] = []
        for idx, original in enumerate(original_generations):
            trigger_at = parse_ts(original.get("trigger_at"))
            if trigger_at is None:
                continue
            next_at = (
                parse_ts(original_generations[idx + 1].get("trigger_at"))
                if idx + 1 < len(original_generations)
                else None
            )
            acceptance = find_persistent_acceptance(
                frames.get("5m"),
                frames.get("15m"),
                trigger_at=trigger_at,
                next_generation_at=next_at,
                higher_low_evidence=amap(original.get("higher_low")),
                acceptance_window_minutes=acceptance_window_minutes,
                continuation_acceptance_proxy=continuation_acceptance_proxy,
            )
            generation = dict(original)
            generation_number = idx + 1
            generation["generation_number"] = generation_number
            if acceptance is not None:
                generation = _generation_at_acceptance(
                    generation,
                    acceptance,
                    frames.get("5m"),
                    frames.get("15m"),
                    config=config,
                )
            row = r4.evaluate_generation(
                baseline={"symbol": symbol},
                generation=generation,
                full_frames=frames,
                client=client,
                config=config,
                calc_atr=calc_atr,
                calc_ema_stack=calc_ema_stack,
                detect_hhll=detect_hhll,
                extract_smc_confluence=extract_smc_confluence,
                extract_support_resistance=extract_support_resistance,
                replay_horizon_hours=replay_horizon_hours,
            )
            generation_id = stable_generation_id(
                lineage_id=lineage_id,
                trigger_at=row.get("trigger_at"),
                event="CONTINUATION_ACCEPTANCE" if acceptance else "STRUCTURE_TRIGGER",
                breakout_level=row.get("breakout_level"),
                structural_pivot=amap(row.get("higher_low")).get("price"),
            )
            plan = amap(row.get("research_plan"))
            support = amap(amap(row.get("execution_support")).get("selected"))
            plan_id = stable_plan_snapshot_id(
                generation_id=generation_id,
                entry=row.get("entry_reference"),
                invalid=plan.get("invalid") or row.get("local_invalid"),
                tp1=plan.get("tp1"),
                support_source=support.get("source"),
            )
            row["spot_v4_lineage_id"] = lineage_id
            row["spot_v4_generation_id"] = generation_id
            row["spot_v4_plan_snapshot_id"] = plan_id
            row["persistent_acceptance"] = acceptance
            row["spot_v4_promotion_state"] = (
                "READY_SHADOW"
                if bool(row.get("strategy_ready_executable_shadow"))
                else "ACCEPTED_WAIT_EXECUTABILITY"
                if acceptance
                else "WAIT_ACCEPTANCE"
            )
            evaluated.append(row)
            v6.v5._clear_client_kline_cache(client)
            gc.collect()
        out_rows.append({
            "symbol": symbol,
            "anchor_at": anchor_at.isoformat(),
            "anchor_source": lineage.get("anchor_source"),
            "spot_v4_lineage_id": lineage_id,
            "generation_count": len(evaluated),
            "generations": evaluated,
        })
        frames.clear()
        v6.v5._clear_client_kline_cache(client)
        gc.collect()

    v4_cohort = r4.summarize_ready(out_rows)
    base_cohort = amap(base.get("cohort"))
    base_summary = amap(base.get("symbol_summary"))
    v4_summary = _symbol_summary(out_rows)
    base_ready_symbols = sum(bool(amap(value).get("ready_generation_count")) for value in base_summary.values())
    v4_ready_symbols = sum(bool(amap(value).get("ready_generation_count")) for value in v4_summary.values())

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "input_r5_report": str(r5_path),
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "acceptance_window_minutes": acceptance_window_minutes,
            "ema13_min_hold_bars": 4,
            "opposing_volume_contracting_required": True,
            "v4_code_source": "GIT_CHECKOUT",
            "runtime_data_source": str(target),
        },
        "baseline": {
            "ready_symbol_count": base_ready_symbols,
            "ready_generation_count": base_cohort.get("ready_generation_count"),
            "tp1_first_count": base_cohort.get("tp1_first_count"),
            "stop_first_count": base_cohort.get("stop_first_count"),
            "canonical_tp1_rate_pct": base_cohort.get("canonical_tp1_rate_pct"),
        },
        "spot_v4_shadow": {
            "ready_symbol_count": v4_ready_symbols,
            "ready_generation_count": v4_cohort.get("ready_generation_count"),
            "tp1_first_count": v4_cohort.get("tp1_first_count"),
            "stop_first_count": v4_cohort.get("stop_first_count"),
            "canonical_tp1_rate_pct": v4_cohort.get("canonical_tp1_rate_pct"),
            "milestone_outcomes": v4_cohort.get("milestone_outcomes"),
            "rules": v4_cohort.get("rules"),
        },
        "coverage_delta_ready_symbols": v4_ready_symbols - base_ready_symbols,
        "symbol_summary": v4_summary,
        "rows": out_rows,
        "frame_errors": frame_errors,
        "safety": {
            "execution_effect": "NONE",
            "canonical_ready_changed": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "smc_policy_changed": False,
            "chase_policy_changed": False,
            "paper_executor_changed": False,
            "telegram_changed": False,
            "production_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    base = amap(report.get("baseline"))
    v4s = amap(report.get("spot_v4_shadow"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print(f"BASE_READY_SYMBOL_COUNT={base.get('ready_symbol_count')}")
    print(f"BASE_READY_GENERATION_COUNT={base.get('ready_generation_count')}")
    print(f"BASE_TP1_FIRST={base.get('tp1_first_count')}")
    print(f"BASE_STOP_FIRST={base.get('stop_first_count')}")
    print(f"BASE_CANONICAL_TP1_RATE_PCT={base.get('canonical_tp1_rate_pct')}")
    print(f"V4_READY_SYMBOL_COUNT={v4s.get('ready_symbol_count')}")
    print(f"V4_READY_GENERATION_COUNT={v4s.get('ready_generation_count')}")
    print(f"V4_TP1_FIRST={v4s.get('tp1_first_count')}")
    print(f"V4_STOP_FIRST={v4s.get('stop_first_count')}")
    print(f"V4_CANONICAL_TP1_RATE_PCT={v4s.get('canonical_tp1_rate_pct')}")
    print(f"V4_READY_SYMBOL_COVERAGE_DELTA={report.get('coverage_delta_ready_symbols')}")
    print(f"FRAME_ERROR_COUNT={len(alist(report.get('frame_errors')))}")
    for symbol, summary in sorted(amap(report.get("symbol_summary")).items()):
        print(f"SYMBOL_SUMMARY={json.dumps({'symbol': symbol, **dict(summary)}, sort_keys=True)}")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--r5-report", default="")
    parser.add_argument("--replay-horizon-hours", type=float, default=96.0)
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(
        target=args.target.resolve(),
        r5_report_path=args.r5_report,
        replay_horizon_hours=max(1.0, args.replay_horizon_hours),
        acceptance_window_minutes=max(20, args.acceptance_window_minutes),
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())