#!/usr/bin/env python3
from __future__ import annotations

"""Forward observer for causal resistance blockers -> fresh generation clearance.

The observer is research-only. It starts from immutable Planner Causal Geometry
Audit V1 blockers, joins the natural incremental-generation checkpoint, and
checks whether the exact frozen resistance was causally cleared before a fresh
generation trigger. It never creates/revives a signal, mutates READY/PAPER, or
changes BE/live-order authority.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG, is_excluded_spot_symbol
import screener_v33.support_resistance as snr
from screener_v33.spot_v4 import incremental_generation_state as generation_state

MODEL = "SPOT_V4_FRESH_GENERATION_CLEARANCE_OBSERVER_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_AUDIT_MODEL = "SPOT_V4_PLANNER_CAUSAL_GEOMETRY_AUDIT_V1"
SOURCE_AUDIT_STATE = "CAUSAL_BLOCK_CONFIRMED"
CHECKPOINT_MODEL = generation_state.MODEL
EXECUTION_EFFECT = "NONE"
ROOM_GATE_POLICY = "INSIDE_ACTIVE_RESISTANCE_ONLY"
R = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_AUDIT = R / "research/spot_v4_planner_causal_geometry_audit_v1/latest.json"
DEFAULT_CHECKPOINT_DIR = R / "research/spot_v4_incremental_generation_paper_owner_canary_v1/checkpoints"
DEFAULT_OUTPUT_ROOT = R / "research/spot_v4_fresh_generation_clearance_observer_v1"
ATR_PERIOD = int(CONFIG.get("SNR_ATR_PERIOD", 50))
BREAK_BUFFER_ATR_MULT = float(CONFIG.get("SNR_BREAK_BUFFER_ATR_MULT", 0.10))
HOLD_BARS_5M = max(1, int(CONFIG.get("MAIN_CONTINUATION_HOLD_MIN", 4)))

SAFETY = {
    "execution_effect": EXECUTION_EFFECT,
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
    "historical_backfill": False,
    "historical_structure_reconstruction": False,
    "canonical_ready_eligible": False,
    "ready_allowed": False,
    "be_authority": "NO_CHANGE",
    "old_generation_revival": False,
}

ROOM_BLOCKER_PREFIXES = (
    "ROOM_",
    "TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE",
    "SCALP_INSIDE_ACTIVE_RESISTANCE",
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        result = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(value) if isinstance(value, Mapping) else None


def _atomic_json(path: Path, payload: Mapping[str, Any], *, immutable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    if immutable and path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise RuntimeError(f"IMMUTABLE_EVIDENCE_COLLISION:{path.name}")
        return
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _room_blockers(blockers: list[str]) -> list[str]:
    return [item for item in blockers if item.startswith(ROOM_BLOCKER_PREFIXES)]


def _validate_audit(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != SOURCE_AUDIT_MODEL:
        errors.append("AUDIT_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("AUDIT_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE":
        errors.append("AUDIT_EXECUTION_EFFECT_UNSAFE")
    if payload.get("ready_allowed") is not False:
        errors.append("AUDIT_READY_ALLOWED_UNSAFE")
    if payload.get("selection_uses_outcome") is not False:
        errors.append("AUDIT_OUTCOME_SELECTION_UNSAFE")
    if payload.get("be_authority") != "NO_CHANGE":
        errors.append("AUDIT_BE_AUTHORITY_UNSAFE")
    return sorted(set(errors))


def classify_checkpoint(
    evidence: Mapping[str, Any],
    checkpoint: Mapping[str, Any] | None,
    *,
    forward_not_before: datetime,
) -> dict[str, Any]:
    identity = evidence.get("identity") if isinstance(evidence.get("identity"), Mapping) else {}
    symbol = str(identity.get("symbol") or "").upper()
    block_at = _ts(evidence.get("signal_decision_at"))
    if block_at is None:
        return {"state": "INTEGRITY_FAIL", "errors": ["BLOCK_DECISION_AT_MISSING"], "symbol": symbol}

    forward_eligible = block_at >= forward_not_before
    base = {
        "symbol": symbol,
        "block_decision_at": _iso(block_at),
        "forward_eligible": forward_eligible,
        "cohort": "FORWARD" if forward_eligible else "PRE_CUTOVER_REFERENCE",
    }
    if not forward_eligible:
        return {**base, "state": "PRE_CUTOVER_REFERENCE", "errors": []}
    if not isinstance(checkpoint, Mapping):
        return {**base, "state": "WAIT_CHECKPOINT", "errors": []}
    if checkpoint.get("model") != CHECKPOINT_MODEL:
        return {**base, "state": "INTEGRITY_FAIL", "errors": ["CHECKPOINT_MODEL_MISMATCH"]}
    cp_identity = checkpoint.get("identity") if isinstance(checkpoint.get("identity"), Mapping) else {}
    valid, reason = generation_state.validate_checkpoint(checkpoint, cp_identity)
    if not valid:
        return {**base, "state": "INTEGRITY_FAIL", "errors": [reason]}
    if str(cp_identity.get("symbol") or "").upper() != symbol:
        return {**base, "state": "INTEGRITY_FAIL", "errors": ["CHECKPOINT_SYMBOL_MISMATCH"]}

    stage = checkpoint.get("latest_stage") if isinstance(checkpoint.get("latest_stage"), Mapping) else {}
    trigger_at = _ts(stage.get("trigger_at"))
    generation_id = str(stage.get("generation_id") or "") or None
    blockers = [str(item) for item in (stage.get("blockers") or [])]
    detail = {
        **base,
        "checkpoint_digest": checkpoint.get("checkpoint_digest"),
        "checkpoint_observed_at": checkpoint.get("observed_at"),
        "detector_contract": cp_identity.get("detector_contract"),
        "fresh_generation_id": generation_id,
        "fresh_trigger_at": _iso(trigger_at),
        "fresh_generation_state": stage.get("state"),
        "fresh_generation_blockers": blockers,
        "room_blockers_remaining": _room_blockers(blockers),
        "non_room_blockers_remaining": [item for item in blockers if item not in _room_blockers(blockers)],
        "errors": [],
    }
    if trigger_at is None or generation_id is None:
        return {**detail, "state": "WAIT_FRESH_GENERATION"}
    if trigger_at <= block_at:
        return {**detail, "state": "WAIT_FRESH_GENERATION"}
    return {**detail, "state": "FRESH_GENERATION_DETECTED"}


def first_zone_break(
    frame: pd.DataFrame,
    *,
    zone: Mapping[str, Any],
    block_at: datetime,
    fresh_trigger_at: datetime,
    atr_period: int = ATR_PERIOD,
    break_buffer_atr_mult: float = BREAK_BUFFER_ATR_MULT,
) -> dict[str, Any] | None:
    if frame is None or frame.empty:
        return None
    top = _fnum(zone.get("top"))
    if top is None or top <= 0:
        return None
    data = frame.sort_values("close_time").reset_index(drop=True)
    atr = snr._atr(data, max(1, int(atr_period)))
    for index, row in data.iterrows():
        at = _ts(row.get("close_time"))
        close = _fnum(row.get("close"))
        if at is None or close is None or at <= block_at or at > fresh_trigger_at:
            continue
        atr_value = _fnum(atr.iloc[index]) or 0.0
        buffer_value = max(atr_value * float(break_buffer_atr_mult), close * 1e-8)
        threshold = top + buffer_value
        if close > threshold:
            return {
                "break_at": _iso(at),
                "close": close,
                "zone_top": top,
                "atr": atr_value,
                "break_buffer": buffer_value,
                "break_threshold": threshold,
                "closed_candle_only": True,
            }
    return None


def first_retest_or_hold(
    frame5: pd.DataFrame,
    *,
    zone: Mapping[str, Any],
    break_at: datetime,
    fresh_trigger_at: datetime,
    hold_bars: int = HOLD_BARS_5M,
) -> dict[str, Any] | None:
    if frame5 is None or frame5.empty:
        return None
    top = _fnum(zone.get("top"))
    bottom = _fnum(zone.get("bottom"))
    if top is None or bottom is None:
        return None
    hold = 0
    required = max(1, int(hold_bars))
    for _, row in frame5.sort_values("close_time").iterrows():
        at = _ts(row.get("close_time"))
        close = _fnum(row.get("close"))
        high = _fnum(row.get("high"))
        low = _fnum(row.get("low"))
        if None in (at, close, high, low) or at <= break_at or at > fresh_trigger_at:
            continue
        above = bool(close > top)
        hold = hold + 1 if above else 0
        intersects = bool(high >= bottom and low <= top)
        if intersects and above:
            return {
                "accepted_at": _iso(at),
                "mode": "RETEST_ACCEPTED_ABOVE_FORMER_RESISTANCE",
                "close": close,
                "hold_bars": hold,
                "closed_candle_only": True,
            }
        if hold >= required:
            return {
                "accepted_at": _iso(at),
                "mode": f"PERSISTENT_HOLD_{required}X5M",
                "close": close,
                "hold_bars": hold,
                "closed_candle_only": True,
            }
    return None


def _market_frames(
    client: BinancePublicClient,
    *,
    symbol: str,
    timeframe: str,
    block_at: datetime,
    fresh_trigger_at: datetime,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    base = client.get_klines(symbol, timeframe, max(ATR_PERIOD + 20, 120), as_of=pd.Timestamp(block_at))
    if base.empty or "open_time" not in base.columns:
        return pd.DataFrame(), pd.DataFrame()
    start = pd.Timestamp(base["open_time"].iloc[0])
    if timeframe in {"5m", "15m", "1h"}:
        clearance = client.get_klines_between_paginated(
            symbol, timeframe, start, pd.Timestamp(fresh_trigger_at), max_rows=20_000
        )
    else:
        clearance = client.get_klines_between(symbol, timeframe, start, pd.Timestamp(fresh_trigger_at), limit=1000)
    retest_start = pd.Timestamp(block_at) - pd.Timedelta(1, unit="h")
    frame5 = client.get_klines_between_paginated(
        symbol, "5m", retest_start, pd.Timestamp(fresh_trigger_at), max_rows=20_000
    )
    return clearance, frame5


def observe_route(
    *,
    audit_row: Mapping[str, Any],
    evidence: Mapping[str, Any],
    checkpoint: Mapping[str, Any] | None,
    forward_not_before: datetime,
    client: BinancePublicClient | None,
) -> dict[str, Any]:
    classified = classify_checkpoint(evidence, checkpoint, forward_not_before=forward_not_before)
    identity = evidence.get("identity") if isinstance(evidence.get("identity"), Mapping) else {}
    zone = evidence.get("blocking_resistance") if isinstance(evidence.get("blocking_resistance"), Mapping) else {}
    row = {
        "detection_id": identity.get("detection_id"),
        "signal_id": identity.get("signal_id"),
        "symbol": identity.get("symbol"),
        "matrix_cell": identity.get("matrix_cell"),
        "strategy": identity.get("strategy"),
        "audit_sha256": evidence.get("audit_sha256"),
        "geometry_snapshot_sha256": evidence.get("geometry_snapshot_sha256"),
        "blocking_zone_id": zone.get("zone_id"),
        "blocking_timeframe": zone.get("timeframe"),
        "blocking_zone_bottom": zone.get("bottom"),
        "blocking_zone_top": zone.get("top"),
        **classified,
    }
    if classified.get("state") != "FRESH_GENERATION_DETECTED":
        return row
    if client is None:
        return {**row, "state": "WAIT_MARKET_CLEARANCE_PROBE", "errors": []}
    block_at = _ts(evidence.get("signal_decision_at"))
    trigger_at = _ts(classified.get("fresh_trigger_at"))
    timeframe = str(zone.get("timeframe") or "")
    if block_at is None or trigger_at is None or not timeframe or not zone:
        return {**row, "state": "INTEGRITY_FAIL", "errors": ["CLEARANCE_INPUT_MISSING"]}
    try:
        clearance_frame, frame5 = _market_frames(
            client,
            symbol=str(identity.get("symbol") or "").upper(),
            timeframe=timeframe,
            block_at=block_at,
            fresh_trigger_at=trigger_at,
        )
        broken = first_zone_break(
            clearance_frame,
            zone=zone,
            block_at=block_at,
            fresh_trigger_at=trigger_at,
        )
        if broken is None:
            return {
                **row,
                "state": "FRESH_GENERATION_PRE_CLEARANCE",
                "zone_break": None,
                "clearance_acceptance": None,
                "closed_candle_only": True,
            }
        accepted = first_retest_or_hold(
            frame5,
            zone=zone,
            break_at=_ts(broken["break_at"]),
            fresh_trigger_at=trigger_at,
        )
        if accepted is None:
            state = "FRESH_GENERATION_AFTER_BREAK_WAIT_ACCEPTANCE"
        else:
            state = "FRESH_GENERATION_AFTER_CLEARANCE"
        return {
            **row,
            "state": state,
            "zone_break": broken,
            "clearance_acceptance": accepted,
            "closed_candle_only": True,
            "room_gate_policy": ROOM_GATE_POLICY,
        }
    except Exception as exc:
        return {**row, "state": "MARKET_EVIDENCE_ERROR", "errors": [f"{type(exc).__name__}:{exc}"]}


def run(
    *,
    audit_path: Path,
    checkpoint_dir: Path,
    output_root: Path,
    forward_not_before: datetime,
    client: BinancePublicClient | None = None,
) -> dict[str, Any]:
    audit = _load(audit_path)
    errors = _validate_audit(audit or {}) if audit else ["AUDIT_MISSING_OR_INVALID"]
    rows: list[dict[str, Any]] = []
    excluded_source_symbols: set[str] = set()
    excluded_source_route_count = 0
    if not errors:
        for audit_row in audit.get("rows") or []:
            if not isinstance(audit_row, Mapping) or audit_row.get("state") != SOURCE_AUDIT_STATE:
                continue
            evidence_path = Path(str(audit_row.get("evidence_path") or ""))
            evidence = _load(evidence_path)
            if not evidence:
                rows.append({
                    "symbol": audit_row.get("symbol"),
                    "state": "INTEGRITY_FAIL",
                    "errors": ["AUDIT_EVIDENCE_MISSING"],
                })
                continue
            identity = evidence.get("identity") if isinstance(evidence.get("identity"), Mapping) else {}
            symbol = str(identity.get("symbol") or audit_row.get("symbol") or "").upper()
            if is_excluded_spot_symbol(symbol):
                excluded_source_route_count += 1
                excluded_source_symbols.add(symbol)
                continue
            checkpoint_path = checkpoint_dir / f"{symbol}.json"
            checkpoint = _load(checkpoint_path)
            row = observe_route(
                audit_row=audit_row,
                evidence=evidence,
                checkpoint=checkpoint,
                forward_not_before=forward_not_before,
                client=client,
            )
            row["checkpoint_path"] = str(checkpoint_path)
            row["checkpoint_sha256"] = _file_sha256(checkpoint_path) if checkpoint_path.is_file() else None
            if row.get("forward_eligible") and row.get("state") in {
                "FRESH_GENERATION_PRE_CLEARANCE",
                "FRESH_GENERATION_AFTER_BREAK_WAIT_ACCEPTANCE",
                "FRESH_GENERATION_AFTER_CLEARANCE",
            }:
                evidence_key = _sha({
                    "audit_sha256": row.get("audit_sha256"),
                    "checkpoint_digest": row.get("checkpoint_digest"),
                    "fresh_generation_id": row.get("fresh_generation_id"),
                    "fresh_trigger_at": row.get("fresh_trigger_at"),
                })
                evidence_file = output_root / "evidence" / f"{symbol}__{evidence_key}.json"
                frozen = {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "forward_not_before": _iso(forward_not_before),
                    **SAFETY,
                    **row,
                }
                frozen["evidence_sha256"] = _sha(frozen)
                _atomic_json(evidence_file, frozen, immutable=True)
                row["evidence_path"] = str(evidence_file)
                row["evidence_sha256"] = frozen["evidence_sha256"]
            rows.append(row)

    state_counts = Counter(str(row.get("state") or "UNKNOWN") for row in rows)
    forward_rows = [row for row in rows if row.get("forward_eligible") is True]
    forward_clear = [row for row in forward_rows if row.get("state") == "FRESH_GENERATION_AFTER_CLEARANCE"]
    integrity_errors = list(errors)
    integrity_errors.extend(
        f"{row.get('symbol')}:{','.join(row.get('errors') or [])}"
        for row in rows
        if row.get("state") == "INTEGRITY_FAIL"
    )
    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(datetime.now(UTC)),
        "forward_not_before": _iso(forward_not_before),
        "source_audit_observed_at": (audit or {}).get("observed_at"),
        "source_confirmed_blocker_count": (audit or {}).get("confirmed_count", 0),
        "excluded_source_route_count": excluded_source_route_count,
        "excluded_source_symbols": sorted(excluded_source_symbols),
        "crypto_only_policy": "CANONICAL_IS_EXCLUDED_SPOT_SYMBOL",
        "source_crypto_eligible_blocker_count": len(rows),
        "route_count": len(rows),
        "forward_route_count": len(forward_rows),
        "forward_fresh_generation_count": sum(
            1 for row in forward_rows if str(row.get("state") or "").startswith("FRESH_GENERATION_")
        ),
        "forward_clearance_count": len(forward_clear),
        "state_counts": dict(sorted(state_counts.items())),
        "integrity": "PASS" if not integrity_errors else "FAIL",
        "integrity_errors": sorted(set(integrity_errors)),
        "market_fetch_policy": "ONLY_FORWARD_CAUSAL_BLOCK_WITH_FRESH_GENERATION",
        "fresh_structure_source": "NATURAL_INCREMENTAL_GENERATION_CHECKPOINT",
        "structure_reconstruction": False,
        "closed_candle_only": True,
        "historical_population_backfill": False,
        "post_block_causal_reconstruction": True,
        "automatic_promotion": False,
        **SAFETY,
        "rows": rows,
    }
    snapshot_body = dict(payload)
    snapshot_body.pop("observed_at", None)
    payload["snapshot_sha256"] = _sha(snapshot_body)
    _atomic_json(output_root / "latest.json", payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--checkpoint-dir", type=Path, default=DEFAULT_CHECKPOINT_DIR)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--forward-not-before", required=True)
    parser.add_argument("--no-market-fetch", action="store_true")
    args = parser.parse_args()
    forward_not_before = _ts(args.forward_not_before)
    if forward_not_before is None:
        raise SystemExit("FORWARD_NOT_BEFORE_INVALID")
    client = None if args.no_market_fetch else BinancePublicClient()
    payload = run(
        audit_path=args.audit,
        checkpoint_dir=args.checkpoint_dir,
        output_root=args.output_root,
        forward_not_before=forward_not_before,
        client=client,
    )
    print(_canonical({
        "model": payload["model"],
        "integrity": payload["integrity"],
        "route_count": payload["route_count"],
        "forward_route_count": payload["forward_route_count"],
        "forward_fresh_generation_count": payload["forward_fresh_generation_count"],
        "forward_clearance_count": payload["forward_clearance_count"],
        "state_counts": payload["state_counts"],
        "ready_allowed": payload["ready_allowed"],
        "live_order_change": payload["live_order_change"],
        "be_authority": payload["be_authority"],
    }))
    return 0 if payload["integrity"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
