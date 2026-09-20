#!/usr/bin/env python3
from __future__ import annotations

"""P2 V3.1 multi-strategy point-in-time full-plan dataset freeze.

This research-only builder creates one deduplicated independence unit per
source opportunity:

* DETECTION:<detection_id> for Early Entry / Strategy Matrix detections.
  Canonical MACRO_SCALP_V1 signals and Strategy Matrix downstream layers are
  linked into the same detection cluster instead of being counted again.
* GENERATION:<generation_id> for CONTINUATION_V4 generations, because the
  canonical continuation owner has no retrospective detection-id join.

The output deliberately excludes outcome/lifecycle measurements (MFE, MAE,
TP-hit state, invalidation hit time, etc.). It freezes only causal
point-in-time inputs, owner/provenance layers, and same-plan geometry so later
profile discovery can join outcomes *after* this dataset is frozen.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

# Frozen copy of the active Strategy Matrix Shadow V1 point-in-time rule
# contract. The active runtime module is currently not tracked by Git main, so
# this research builder must not import mutable runtime code. The build command
# verifies the runtime source SHA against this pinned value before freezing data.
MATRIX_POLICY_MODEL = "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1"
MATRIX_POLICY_SCHEMA_VERSION = "1.0.0"
MATRIX_POLICY_BASIS = "BUY_ALL_FORWARD_EVIDENCE_HYPOTHESIS_V1"
MATRIX_POLICY_RUNTIME_SHA256 = "f1f261e15b4b7326bd3c2164d6e124145302f0089a73429e0ecef9c47c3e8e2c"

MATRIX_CELLS = (
    "FAST_BREAKOUT",
    "FAST_PULLBACK",
    "FAST_MOMENTUM",
    "FAST_REVERSAL_EXHAUSTION",
    "MEDIUM_BREAKOUT",
    "MEDIUM_PULLBACK",
    "MEDIUM_MOMENTUM",
    "MEDIUM_TREND_FOLLOWING",
    "MEDIUM_REVERSAL_EXHAUSTION",
    "SWING_BREAKOUT",
    "SWING_PULLBACK",
    "SWING_MOMENTUM",
    "SWING_TREND_FOLLOWING",
    "SWING_REVERSAL_RECLAIM",
)

UNDER_SPECIFIED_CELLS = {
    "FAST_REVERSAL_EXHAUSTION": (
        "explicit_exhaustion_or_reversal_event",
        "reclaim_or_choch_confirmation",
    ),
    "MEDIUM_REVERSAL_EXHAUSTION": (
        "explicit_exhaustion_or_reversal_event",
        "medium_tf_reclaim_or_choch_confirmation",
    ),
    "SWING_REVERSAL_RECLAIM": (
        "swing_reclaim_level",
        "higher_tf_reversal_confirmation",
    ),
}

CELL_RULES = {
    "FAST_BREAKOUT": (
        ("above_ema13_5m", "is", True),
        ("vs_prev1h_high_pct", ">=", -1.5),
        ("rs_1h_vs_btc_pp", ">=", 2.0),
    ),
    "FAST_PULLBACK": (
        ("above_ema13_5m", "is", True),
        ("ema5_hold", ">=", 4),
        ("dist_ema13_5m_pct", "between", (-2.0, 0.75)),
        ("rs_1h_vs_btc_pp", ">=", 1.0),
    ),
    "FAST_MOMENTUM": (
        ("above_ema13_5m", "is", True),
        ("rs_1h_vs_btc_pp", ">=", 3.0),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "MEDIUM_BREAKOUT": (
        ("above_ema13_5m", "is", True),
        ("ema15_hold", ">=", 4),
        ("vs_prev4h_high_pct", ">=", -2.0),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "MEDIUM_PULLBACK": (
        ("above_ema13_5m", "is", True),
        ("ema15_hold", ">=", 4),
        ("dist_ema13_5m_pct", "between", (-2.5, 0.75)),
        ("rs_4h_vs_btc_pp", ">=", 2.0),
    ),
    "MEDIUM_MOMENTUM": (
        ("rs_1h_vs_btc_pp", ">=", 2.0),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
        ("coin_ret_1h_pct", ">", 0.0),
    ),
    "MEDIUM_TREND_FOLLOWING": (
        ("above_ema13_5m", "is", True),
        ("ema15_hold", ">=", 8),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "SWING_BREAKOUT": (
        ("above_ema13_5m", "is", True),
        ("ema15_hold", ">=", 8),
        ("vs_prev4h_high_pct", ">=", -3.0),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "SWING_PULLBACK": (
        ("above_ema13_5m", "is", True),
        ("ema15_hold", ">=", 8),
        ("dist_ema13_5m_pct", "between", (-3.0, 1.0)),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "SWING_MOMENTUM": (
        ("ema15_hold", ">=", 4),
        ("rs_4h_vs_btc_pp", ">=", 4.0),
        ("coin_ret_4h_pct", ">", 0.0),
    ),
    "SWING_TREND_FOLLOWING": (
        ("above_ema13_5m", "is", True),
        ("ema15_hold", ">=", 10),
        ("rs_4h_vs_btc_pp", ">=", 3.0),
        ("coin_ret_4h_pct", ">", 0.0),
    ),
}

def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

def extract_facts(
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
) -> dict[str, Any]:
    features = early_registration.get("features_at_detection")
    features = features if isinstance(features, Mapping) else {}
    macro = macro_registration if isinstance(macro_registration, Mapping) else {}
    rs = macro.get("relative_strength")
    rs = rs if isinstance(rs, Mapping) else {}
    btc = macro.get("btc")
    btc = btc if isinstance(btc, Mapping) else {}
    usdt_d = macro.get("usdt_d")
    usdt_d = usdt_d if isinstance(usdt_d, Mapping) else {}
    return {
        "detection_id": early_registration.get("detection_id"),
        "symbol": str(early_registration.get("symbol") or "").upper(),
        "detection_at": early_registration.get("detection_executable_fill_at"),
        "observer_detection_age_min": fnum(early_registration.get("observer_detection_age_min")),
        "fill_move_pct": fnum(early_registration.get("detection_fill_move_from_checkpoint_pct")),
        "ema5_hold": _int(features.get("ema13_hold_5m_closed")),
        "ema15_hold": _int(features.get("ema13_hold_15m_closed")),
        "higher_low_5m": features.get("higher_low_5m_proxy"),
        "above_ema13_5m": features.get("latest_closed_5m_above_ema13"),
        "dist_ema13_5m_pct": fnum(features.get("cp_dist_ema13_5m_pct")),
        "vs_prev1h_high_pct": fnum(features.get("cp_vs_prev1h_high_pct")),
        "vs_prev4h_high_pct": fnum(features.get("cp_vs_prev4h_high_pct")),
        "macro_available": bool(macro),
        "macro_regime": macro.get("macro_regime"),
        "btc_stress_state": btc.get("btc_stress_state"),
        "coin_ret_15m_pct": fnum(rs.get("coin_ret_15m_pct")),
        "coin_ret_1h_pct": fnum(rs.get("coin_ret_1h_pct")),
        "coin_ret_4h_pct": fnum(rs.get("coin_ret_4h_pct")),
        "rs_15m_vs_btc_pp": fnum(rs.get("coin_vs_btc_15m_pct_points")),
        "rs_1h_vs_btc_pp": fnum(rs.get("coin_vs_btc_1h_pct_points")),
        "rs_4h_vs_btc_pp": fnum(rs.get("coin_vs_btc_4h_pct_points")),
        "usdt_d_delta_1h_pp": fnum(usdt_d.get("usdt_d_delta_1h_pct_points")),
        "usdt_d_delta_4h_pp": fnum(usdt_d.get("usdt_d_delta_4h_pct_points")),
    }

def _rule_passes(rule: tuple[str, str, Any], facts: Mapping[str, Any]) -> bool:
    key, op, expected = rule
    actual = facts.get(key)
    if actual is None:
        return False
    if op == "is":
        return actual is expected
    if op == ">=":
        return float(actual) >= float(expected)
    if op == ">":
        return float(actual) > float(expected)
    if op == "<=":
        return float(actual) <= float(expected)
    if op == "between":
        low, high = expected
        return float(low) <= float(actual) <= float(high)
    raise ValueError(f"RULE_OPERATOR_UNSUPPORTED:{op}")

def evaluate_matrix(facts: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for cell in MATRIX_CELLS:
        if cell in UNDER_SPECIFIED_CELLS:
            result[cell] = {"matched": False, "state": "EVIDENCE_MISSING"}
            continue
        matched = all(_rule_passes(rule, facts) for rule in CELL_RULES[cell])
        result[cell] = {"matched": matched, "state": "MATCH" if matched else "NO_MATCH"}
    return result

MODEL = "SPOT_V4_P2_V3_1_MULTI_STRATEGY_POINT_IN_TIME_FULL_PLAN_DATASET_V1"
SCHEMA_VERSION = "1.0.0"
TP1_MIN_DISTANCE_PCT = 4.0
MIN_RR = 2.0

FORBIDDEN_OUTCOME_KEYS = frozenset(
    {
        "mfe_pct",
        "mae_pct",
        "current_return_pct",
        "highest_tp_hit",
        "invalid_at",
        "first_hit_at",
        "terminal",
        "outcome",
        "outcomes",
        "tp1_hit",
        "sl_hit",
        "stop_first",
        "tp1_first",
    }
)

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "execution_effect": "NONE",
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "telegram_mutation": False,
    "paper_execution_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "selection_uses_outcome": False,
    "outcome_source_read": False,
    "historical_backfill": False,
    "runtime_mutation": False,
}


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def sha_value(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def fnum(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value)
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def ts_le(left: Any, right: Any) -> bool | None:
    a = parse_ts(left)
    b = parse_ts(right)
    if a is None or b is None:
        return None
    return a <= b


def load_json_bytes(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value), sha_bytes(raw)


def load_record_dir(
    directory: Path,
    *,
    id_getter,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    manifest_rows: list[dict[str, str]] = []
    files = sorted(directory.glob("*.json"))
    for path in files:
        raw = path.read_bytes()
        sha = sha_bytes(raw)
        value = json.loads(raw)
        if not isinstance(value, Mapping):
            continue
        row = dict(value)
        key = str(id_getter(row, path))
        if not key:
            raise ValueError(f"EMPTY_RECORD_ID:{path}")
        if key in records:
            raise ValueError(f"DUPLICATE_RECORD_ID:{directory}:{key}")
        records[key] = row
        manifest_rows.append({"name": path.name, "sha256": sha})
    return records, {
        "path": str(directory),
        "file_count": len(manifest_rows),
        "manifest_sha256": sha_value(manifest_rows),
        "first_file": manifest_rows[0]["name"] if manifest_rows else None,
        "last_file": manifest_rows[-1]["name"] if manifest_rows else None,
    }


def target_prices(raw: Any) -> list[float]:
    result: list[float] = []
    for item in raw or []:
        price = fnum(item.get("price")) if isinstance(item, Mapping) else fnum(item)
        if price is not None:
            result.append(price)
    return result


def compact_targets(raw: Any) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for index, item in enumerate(raw or [], 1):
        if isinstance(item, Mapping):
            price = fnum(item.get("price"))
            result.append(
                {
                    "level": item.get("level") or index,
                    "label": item.get("label"),
                    "price": price,
                    "kind": item.get("kind"),
                    "source": item.get("source"),
                }
            )
        else:
            result.append({"level": index, "label": None, "price": fnum(item), "kind": None, "source": None})
    return result


def plan_geometry(*, entry: Any, stop: Any, targets: Any) -> dict[str, Any]:
    e = fnum(entry)
    s = fnum(stop)
    prices = target_prices(targets)
    core_errors: list[str] = []
    contract_errors: list[str] = []
    risk_pct: float | None = None
    tp1_distance_pct: float | None = None
    required_tp1_distance_pct: float | None = None

    if e is None or e <= 0:
        core_errors.append("ENTRY_INVALID")
    if s is None or s <= 0:
        core_errors.append("STOP_INVALID")
    if not prices:
        core_errors.append("TARGETS_MISSING")
    if len(prices) > 1 and any(prices[i + 1] <= prices[i] for i in range(len(prices) - 1)):
        core_errors.append("TARGET_LADDER_NON_INCREASING")

    if e is not None and e > 0 and s is not None and s > 0:
        if s >= e:
            core_errors.append("STOP_NOT_BELOW_ENTRY")
        else:
            risk_pct = (e - s) / e * 100.0

    tp1 = prices[0] if prices else None
    if e is not None and e > 0 and tp1 is not None:
        tp1_distance_pct = (tp1 / e - 1.0) * 100.0
        if tp1 <= e:
            core_errors.append("TP1_NOT_ABOVE_ENTRY")
        required_tp1_distance_pct = max(
            TP1_MIN_DISTANCE_PCT,
            MIN_RR * risk_pct if risk_pct is not None and risk_pct > 0 else 0.0,
        )
        if tp1_distance_pct + 1e-9 < required_tp1_distance_pct:
            contract_errors.append("TP1_BELOW_CURRENT_RESEARCH_CONTRACT")

    core_errors = sorted(set(core_errors))
    contract_errors = sorted(set(contract_errors))
    return {
        "risk_pct_computed": round(risk_pct, 6) if risk_pct is not None else None,
        "tp1_distance_pct": round(tp1_distance_pct, 6) if tp1_distance_pct is not None else None,
        "required_tp1_distance_pct": (
            round(required_tp1_distance_pct, 6)
            if required_tp1_distance_pct is not None
            else None
        ),
        "core_geometry_pass": not core_errors,
        "current_research_target_contract_pass": not contract_errors,
        "full_plan_integrity_pass": not core_errors and not contract_errors,
        "core_errors": core_errors,
        "contract_errors": contract_errors,
    }


def compact_event(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    return {
        "event_id": raw.get("event_id"),
        "kind": raw.get("kind"),
        "direction": raw.get("direction"),
        "timeframe": raw.get("timeframe"),
        "channel": raw.get("channel"),
        "event_at": raw.get("event_at"),
        "pivot_confirmed_at": raw.get("pivot_confirmed_at"),
        "level": fnum(raw.get("level")),
        "price": fnum(raw.get("price")),
        "break_pct": fnum(raw.get("break_pct")),
    }


def compact_structure(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    channels: list[dict[str, Any]] = []
    for item in raw.get("channels") or []:
        if not isinstance(item, Mapping):
            continue
        channels.append(
            {
                "channel": item.get("channel"),
                "timeframe": item.get("timeframe"),
                "fresh_bullish_choch_then_bos": item.get("fresh_bullish_choch_then_bos"),
                "last_opposite_event_at": item.get("last_opposite_event_at"),
                "bullish_choch": compact_event(item.get("bullish_choch")),
                "bullish_bos_after_choch": compact_event(item.get("bullish_bos_after_choch")),
            }
        )
    return {
        "model": raw.get("model"),
        "schema_version": raw.get("schema_version"),
        "decision_at": raw.get("decision_at"),
        "structure_provenance_complete": raw.get("structure_provenance_complete"),
        "native_forward_observability": raw.get("native_forward_observability"),
        "historical_reconstruction": raw.get("historical_reconstruction"),
        "selection_uses_outcome": raw.get("selection_uses_outcome"),
        "provenance_sha256": raw.get("provenance_sha256"),
        "entry_trigger_at": raw.get("entry_trigger_at"),
        "entry_trigger_at_source": raw.get("entry_trigger_at_source"),
        "entry_trigger_tf": raw.get("entry_trigger_tf"),
        "entry_trigger_type": raw.get("entry_trigger_type"),
        "first_choch_at": raw.get("first_choch_at"),
        "first_choch_tf": raw.get("first_choch_tf"),
        "first_choch_level": fnum(raw.get("first_choch_level")),
        "first_choch_price": fnum(raw.get("first_choch_price")),
        "first_bos_at": raw.get("first_bos_at"),
        "first_bos_tf": raw.get("first_bos_tf"),
        "first_bos_level": fnum(raw.get("first_bos_level")),
        "first_bos_price": fnum(raw.get("first_bos_price")),
        "secondary_configured_tf": raw.get("secondary_configured_tf"),
        "secondary_confirmation_at": raw.get("secondary_confirmation_at"),
        "secondary_confirmation_tf": raw.get("secondary_confirmation_tf"),
        "secondary_confirmation_type": raw.get("secondary_confirmation_type"),
        "waited_for_secondary_confirmation": raw.get("waited_for_secondary_confirmation"),
        "missing_provenance_fields": list(raw.get("missing_provenance_fields") or []),
        "provenance_errors": list(raw.get("provenance_errors") or []),
        "channels": channels,
    }


def structure_temporal_integrity(structure: Mapping[str, Any] | None) -> dict[str, Any]:
    if not structure:
        return {"status": "NOT_AVAILABLE", "violations": []}
    decision_at = structure.get("decision_at")
    violations: list[str] = []
    checked = 0

    for name in ("entry_trigger_at", "first_choch_at", "first_bos_at", "secondary_confirmation_at"):
        value = structure.get(name)
        if value is None:
            continue
        result = ts_le(value, decision_at)
        if result is not None:
            checked += 1
            if not result:
                violations.append(f"{name.upper()}_AFTER_DECISION")

    for idx, channel in enumerate(structure.get("channels") or []):
        if not isinstance(channel, Mapping):
            continue
        for event_name in ("bullish_choch", "bullish_bos_after_choch"):
            event = channel.get(event_name)
            if not isinstance(event, Mapping):
                continue
            for field in ("event_at", "pivot_confirmed_at"):
                value = event.get(field)
                if value is None:
                    continue
                result = ts_le(value, decision_at)
                if result is not None:
                    checked += 1
                    if not result:
                        violations.append(f"CHANNEL_{idx}_{event_name}_{field}_AFTER_DECISION")

    return {
        "status": "PASS" if not violations else "FAIL",
        "checked_timestamp_count": checked,
        "violations": sorted(set(violations)),
    }


def detection_temporal_integrity(
    early: Mapping[str, Any],
    macro: Mapping[str, Any] | None,
) -> dict[str, Any]:
    decision_at = early.get("detection_executable_fill_at")
    violations: list[str] = []
    checks: dict[str, Any] = {}

    features = early.get("features_at_detection")
    features = features if isinstance(features, Mapping) else {}
    checks["early_closed_bar_cutoff_le_detection"] = ts_le(
        features.get("closed_bar_cutoff_at"), decision_at
    )

    if isinstance(macro, Mapping):
        relative = macro.get("relative_strength")
        relative = relative if isinstance(relative, Mapping) else {}
        btc = macro.get("btc")
        btc = btc if isinstance(btc, Mapping) else {}
        usdt_d = macro.get("usdt_d")
        usdt_d = usdt_d if isinstance(usdt_d, Mapping) else {}
        checks["macro_coin_cutoff_le_detection"] = ts_le(
            relative.get("coin_closed_bar_cutoff_at"), decision_at
        )
        checks["macro_btc_cutoff_le_detection"] = ts_le(
            btc.get("btc_closed_bar_cutoff_at"), decision_at
        )
        checks["macro_usdt_d_sample_le_detection"] = ts_le(
            usdt_d.get("usdt_d_sample_at"), decision_at
        )

    for key, value in checks.items():
        if value is False:
            violations.append(key.upper())

    known = [v for v in checks.values() if v is not None]
    return {
        "status": "PASS" if not violations else "FAIL",
        "checks": checks,
        "known_check_count": len(known),
        "violations": violations,
    }


def macro_compact(raw: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    rs = raw.get("relative_strength")
    rs = rs if isinstance(rs, Mapping) else {}
    btc = raw.get("btc")
    btc = btc if isinstance(btc, Mapping) else {}
    usdt = raw.get("usdt_d")
    usdt = usdt if isinstance(usdt, Mapping) else {}
    return {
        "model": raw.get("model"),
        "schema_version": raw.get("schema_version"),
        "detection_id": raw.get("detection_id"),
        "symbol": raw.get("symbol"),
        "detection_executable_fill_at": raw.get("detection_executable_fill_at"),
        "macro_regime": raw.get("macro_regime"),
        "context_complete": raw.get("context_complete"),
        "relative_strength": {
            "coin_closed_bar_cutoff_at": rs.get("coin_closed_bar_cutoff_at"),
            "coin_ret_15m_pct": fnum(rs.get("coin_ret_15m_pct")),
            "coin_ret_1h_pct": fnum(rs.get("coin_ret_1h_pct")),
            "coin_ret_4h_pct": fnum(rs.get("coin_ret_4h_pct")),
            "coin_vs_btc_15m_pct_points": fnum(rs.get("coin_vs_btc_15m_pct_points")),
            "coin_vs_btc_1h_pct_points": fnum(rs.get("coin_vs_btc_1h_pct_points")),
            "coin_vs_btc_4h_pct_points": fnum(rs.get("coin_vs_btc_4h_pct_points")),
        },
        "btc": {
            "btc_closed_bar_cutoff_at": btc.get("btc_closed_bar_cutoff_at"),
            "btc_context_complete": btc.get("btc_context_complete"),
            "btc_stress_state": btc.get("btc_stress_state"),
            "btc_ret_15m_pct": fnum(btc.get("btc_ret_15m_pct")),
            "btc_ret_1h_pct": fnum(btc.get("btc_ret_1h_pct")),
            "btc_ret_4h_pct": fnum(btc.get("btc_ret_4h_pct")),
            "btc_volatility_1h_pct": fnum(btc.get("btc_volatility_1h_pct")),
            "btc_vs_ema13_5m_pct": fnum(btc.get("btc_vs_ema13_5m_pct")),
            "btc_vs_ema13_15m_pct": fnum(btc.get("btc_vs_ema13_15m_pct")),
        },
        "usdt_d": {
            "available": usdt.get("usdt_d_available"),
            "context_complete": usdt.get("usdt_d_context_complete"),
            "pct": fnum(usdt.get("usdt_d_pct")),
            "delta_15m_pct_points": fnum(usdt.get("usdt_d_delta_15m_pct_points")),
            "delta_1h_pct_points": fnum(usdt.get("usdt_d_delta_1h_pct_points")),
            "delta_4h_pct_points": fnum(usdt.get("usdt_d_delta_4h_pct_points")),
            "sample_age_at_detection_min": fnum(usdt.get("usdt_d_sample_age_at_detection_min")),
            "sample_at": usdt.get("usdt_d_sample_at"),
            "source": usdt.get("usdt_d_source"),
            "riskoff": usdt.get("usdt_d_riskoff"),
            "riskoff_policy": usdt.get("usdt_d_riskoff_policy"),
        },
    }


def early_features_compact(early: Mapping[str, Any], facts: Mapping[str, Any]) -> dict[str, Any]:
    features = early.get("features_at_detection")
    features = features if isinstance(features, Mapping) else {}
    return {
        "closed_bar_cutoff_at": features.get("closed_bar_cutoff_at"),
        "complete": features.get("complete"),
        "observer_detection_age_min": fnum(early.get("observer_detection_age_min")),
        "fill_move_from_checkpoint_pct": fnum(early.get("detection_fill_move_from_checkpoint_pct")),
        "ema13_hold_5m_closed": facts.get("ema5_hold"),
        "ema13_hold_15m_closed": facts.get("ema15_hold"),
        "higher_low_5m_proxy": facts.get("higher_low_5m"),
        "latest_closed_5m_above_ema13": facts.get("above_ema13_5m"),
        "cp_dist_ema13_5m_pct": facts.get("dist_ema13_5m_pct"),
        "cp_vs_prev1h_high_pct": facts.get("vs_prev1h_high_pct"),
        "cp_vs_prev4h_high_pct": facts.get("vs_prev4h_high_pct"),
    }


def plan_from_msp(signal: Mapping[str, Any], *, namespace: str) -> dict[str, Any]:
    entry = signal.get("entry_reference")
    stop = signal.get("invalid_below")
    targets = compact_targets(signal.get("targets"))
    geometry = plan_geometry(entry=entry, stop=stop, targets=targets)
    provenance = signal.get("provenance")
    provenance = provenance if isinstance(provenance, Mapping) else {}
    return {
        "plan_namespace": namespace,
        "owner_strategy_id": signal.get("strategy_id"),
        "owner_strategy_version": signal.get("strategy_version"),
        "signal_id": signal.get("signal_id"),
        "decision_at": signal.get("decision_at"),
        "lane": signal.get("lane"),
        "entry_type": signal.get("entry_type"),
        "entry_price": fnum(entry),
        "invalidation_price": fnum(stop),
        "targets": targets,
        "declared_target_count": signal.get("target_count"),
        "execution_policy_id": provenance.get("execution_policy_id"),
        "geometry_model": provenance.get("geometry_model"),
        "structure_provenance": compact_structure(signal.get("structure_provenance")),
        "plan_geometry": geometry,
    }


def plan_from_planner(
    planner: Mapping[str, Any],
    *,
    route: Mapping[str, Any] | None,
    planner_path: str,
    planner_file_sha256: str,
) -> dict[str, Any]:
    entry = planner.get("entry_reference_price")
    stop = planner.get("invalidation_price")
    targets = compact_targets(planner.get("targets"))
    geometry = plan_geometry(entry=entry, stop=stop, targets=targets)
    return {
        "plan_namespace": "STRATEGY_MATRIX_P3P4_PLANNER",
        "owner_strategy_id": planner.get("strategy_id"),
        "owner_strategy_version": planner.get("strategy_version"),
        "signal_id": planner.get("source_signal_id"),
        "detection_id": planner.get("current_generation_id"),
        "decision_at": planner.get("signal_decision_at"),
        "plan_frozen_at": planner.get("plan_frozen_at"),
        "geometry_cutoff_at": planner.get("geometry_cutoff_at"),
        "matrix_cell": planner.get("matrix_cell"),
        "lane": planner.get("lane"),
        "strategy_family": planner.get("strategy_family"),
        "entry_type": planner.get("entry_type"),
        "entry_plan_state": planner.get("entry_plan_state"),
        "entry_price": fnum(entry),
        "entry_zone_low": fnum(planner.get("entry_zone_low")),
        "entry_zone_high": fnum(planner.get("entry_zone_high")),
        "invalidation_price": fnum(stop),
        "invalidation_source": planner.get("invalidation_source"),
        "targets": targets,
        "target_sources": list(planner.get("target_sources") or []),
        "risk_pct_declared": fnum(planner.get("risk_pct")),
        "rr_to_tp1_declared": fnum(planner.get("rr_to_tp1")),
        "remaining_room_pct": fnum(planner.get("remaining_room_pct")),
        "room_state": planner.get("room_state"),
        "evidence_missing": list(planner.get("evidence_missing") or []),
        "historical_structure_reconstruction": planner.get("historical_structure_reconstruction"),
        "selection_uses_outcome": planner.get("selection_uses_outcome"),
        "plan_sha256": planner.get("plan_sha256"),
        "planner_path": planner_path,
        "planner_file_sha256": planner_file_sha256,
        "route_state": route.get("state") if isinstance(route, Mapping) else None,
        "p4_reviewable": route.get("p4_reviewable") if isinstance(route, Mapping) else None,
        "plan_geometry": geometry,
        "temporal_integrity": {
            "geometry_cutoff_le_signal_decision": ts_le(
                planner.get("geometry_cutoff_at"), planner.get("signal_decision_at")
            ),
        },
    }


def final_contract_link(signal: Mapping[str, Any]) -> dict[str, Any]:
    identity = signal.get("identity")
    identity = identity if isinstance(identity, Mapping) else {}
    strategy = signal.get("strategy")
    strategy = strategy if isinstance(strategy, Mapping) else {}
    return {
        "contract_id": signal.get("contract_id"),
        "contract_sha256": signal.get("contract_sha256"),
        "detection_id": identity.get("detection_id"),
        "signal_id": identity.get("signal_id"),
        "cell": strategy.get("cell"),
        "lane": strategy.get("lane"),
        "strategy_family": strategy.get("family"),
    }


def owner_registration_compact(raw: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    return {
        "model": raw.get("model"),
        "schema_version": raw.get("schema_version"),
        "detection_id": raw.get("detection_id"),
        "detection_at": raw.get("detection_at"),
        "registered_at": raw.get("registered_at"),
        "primary_cell": raw.get("primary_cell"),
        "primary_lane": raw.get("primary_lane"),
        "primary_strategy": raw.get("primary_strategy"),
        "owner_persistence_policy": raw.get("owner_persistence_policy"),
        "historical_structure_reconstruction": raw.get("historical_structure_reconstruction"),
        "selection_uses_outcome": raw.get("selection_uses_outcome"),
    }


def owner_signal_compact(raw: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    structure = compact_structure(raw.get("structure_provenance"))
    return {
        "model": raw.get("model"),
        "schema_version": raw.get("schema_version"),
        "detection_id": raw.get("detection_id"),
        "signal_id": raw.get("signal_id"),
        "decision_at": raw.get("decision_at"),
        "entry_reference": fnum(raw.get("entry_reference")),
        "entry_trigger_at": raw.get("entry_trigger_at"),
        "matrix_cell": raw.get("matrix_cell"),
        "lane": raw.get("lane"),
        "strategy_id": raw.get("strategy_id"),
        "owner_binding_source": raw.get("owner_binding_source"),
        "market_fetch_scope": raw.get("market_fetch_scope"),
        "historical_structure_reconstruction": raw.get("historical_structure_reconstruction"),
        "selection_uses_outcome": raw.get("selection_uses_outcome"),
        "structure_provenance": structure,
        "structure_temporal_integrity": structure_temporal_integrity(structure),
    }


def output_forbidden_keys(value: Any, *, path: str = "$") -> list[str]:
    hits: list[str] = []
    if isinstance(value, Mapping):
        for key, child in value.items():
            if str(key).lower() in FORBIDDEN_OUTCOME_KEYS:
                hits.append(f"{path}.{key}")
            hits.extend(output_forbidden_keys(child, path=f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            hits.extend(output_forbidden_keys(child, path=f"{path}[{index}]"))
    return hits


def build(
    *,
    early_dir: Path,
    macro_dir: Path,
    msp_signal_dir: Path,
    owner_registration_dir: Path,
    owner_signal_dir: Path,
    p3p4_path: Path,
    final_contract_path: Path,
    matrix_policy_runtime_source: Path | None = None,
    observed_at: str | None = None,
) -> dict[str, Any]:
    matrix_policy_source_manifest: dict[str, Any] = {
        "expected_sha256": MATRIX_POLICY_RUNTIME_SHA256,
        "runtime_path": str(matrix_policy_runtime_source) if matrix_policy_runtime_source else None,
        "runtime_sha256": None,
        "runtime_sha_match": None,
        "git_main_tracked": False,
        "freeze_semantics": "PINNED_RULE_CONTRACT_IN_RESEARCH_BUILDER",
    }
    if matrix_policy_runtime_source is not None:
        raw_policy = matrix_policy_runtime_source.read_bytes()
        actual_policy_sha = sha_bytes(raw_policy)
        matrix_policy_source_manifest["runtime_sha256"] = actual_policy_sha
        matrix_policy_source_manifest["runtime_sha_match"] = (
            actual_policy_sha == MATRIX_POLICY_RUNTIME_SHA256
        )
        if actual_policy_sha != MATRIX_POLICY_RUNTIME_SHA256:
            raise ValueError(
                "MATRIX_POLICY_RUNTIME_SHA_MISMATCH:"
                f"{actual_policy_sha}!={MATRIX_POLICY_RUNTIME_SHA256}"
            )

    early, early_manifest = load_record_dir(
        early_dir,
        id_getter=lambda row, path: row.get("detection_id") or path.stem,
    )
    macro, macro_manifest = load_record_dir(
        macro_dir,
        id_getter=lambda row, path: row.get("detection_id") or path.stem,
    )

    msp_by_signal, msp_manifest = load_record_dir(
        msp_signal_dir,
        id_getter=lambda row, path: row.get("signal_id") or path.stem,
    )
    owner_regs, owner_reg_manifest = load_record_dir(
        owner_registration_dir,
        id_getter=lambda row, path: row.get("detection_id") or path.stem,
    )
    owner_signal_by_id, owner_signal_manifest = load_record_dir(
        owner_signal_dir,
        id_getter=lambda row, path: row.get("signal_id") or path.stem,
    )

    p3p4, p3p4_sha = load_json_bytes(p3p4_path)
    final_contract, final_sha = load_json_bytes(final_contract_path)

    macro_signals_by_detection: dict[str, list[dict[str, Any]]] = defaultdict(list)
    continuation_signals: list[dict[str, Any]] = []
    unsupported_msp: Counter[str] = Counter()
    for signal in msp_by_signal.values():
        sid = str(signal.get("strategy_id") or "")
        if sid == "MACRO_SCALP_V1":
            det = str(signal.get("detection_id") or "")
            if det:
                macro_signals_by_detection[det].append(signal)
        elif sid == "CONTINUATION_V4":
            continuation_signals.append(signal)
        else:
            unsupported_msp[sid or "MISSING"] += 1

    owner_signals_by_detection: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for signal in owner_signal_by_id.values():
        det = str(signal.get("detection_id") or "")
        if det:
            owner_signals_by_detection[det].append(signal)

    routes_by_detection: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for route in p3p4.get("routes") or []:
        if not isinstance(route, Mapping):
            continue
        det = str(route.get("detection_id") or "")
        if det:
            routes_by_detection[det].append(dict(route))

    final_by_detection: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for signal in final_contract.get("signals") or []:
        if not isinstance(signal, Mapping):
            continue
        identity = signal.get("identity")
        identity = identity if isinstance(identity, Mapping) else {}
        det = str(identity.get("detection_id") or "")
        if det:
            final_by_detection[det].append(dict(signal))

    rows: list[dict[str, Any]] = []
    coverage = Counter()
    cell_match_counts = Counter()
    plan_namespace_counts = Counter()
    plan_integrity_counts = Counter()
    temporal_counts = Counter()
    macro_signal_links = 0
    owner_signal_links = 0
    planner_links = 0
    final_links = 0

    for detection_id in sorted(early):
        registration = early[detection_id]
        macro_row = macro.get(detection_id)
        facts = extract_facts(registration, macro_row)
        evaluations = evaluate_matrix(facts)
        matched_cells = sorted(
            cell for cell, result in evaluations.items() if result.get("matched")
        )
        for cell in matched_cells:
            cell_match_counts[cell] += 1

        owner_reg = owner_regs.get(detection_id)
        owner_signal_list = sorted(
            owner_signals_by_detection.get(detection_id, []),
            key=lambda x: (str(x.get("decision_at") or ""), str(x.get("signal_id") or "")),
        )
        route_list = sorted(
            routes_by_detection.get(detection_id, []),
            key=lambda x: (str(x.get("primary_cell") or ""), str(x.get("signal_id") or "")),
        )
        final_list = sorted(
            final_by_detection.get(detection_id, []),
            key=lambda x: str(x.get("contract_id") or ""),
        )

        plans: list[dict[str, Any]] = []

        for signal in sorted(
            macro_signals_by_detection.get(detection_id, []),
            key=lambda x: str(x.get("signal_id") or ""),
        ):
            plan = plan_from_msp(signal, namespace="CANONICAL_MSP_MACRO_SCALP")
            plans.append(plan)
            macro_signal_links += 1

        route_planner_paths: set[str] = set()
        for route in route_list:
            raw_path = str(route.get("planner_path") or "")
            if not raw_path or raw_path in route_planner_paths:
                continue
            route_planner_paths.add(raw_path)
            path = Path(raw_path)
            if not path.is_file():
                continue
            try:
                planner, planner_sha = load_json_bytes(path)
            except Exception:
                continue
            plans.append(
                plan_from_planner(
                    planner,
                    route=route,
                    planner_path=raw_path,
                    planner_file_sha256=planner_sha,
                )
            )
            planner_links += 1

        for plan in plans:
            plan_namespace_counts[str(plan.get("plan_namespace"))] += 1
            geometry = plan.get("plan_geometry")
            geometry = geometry if isinstance(geometry, Mapping) else {}
            key = (
                "PASS"
                if geometry.get("full_plan_integrity_pass") is True
                else "FAIL"
            )
            plan_integrity_counts[key] += 1

        owner_signal_links += len(owner_signal_list)
        final_links += len(final_list)

        temporal = detection_temporal_integrity(registration, macro_row)
        temporal_counts[temporal["status"]] += 1

        row = {
            "cluster_id": f"DETECTION:{detection_id}",
            "cluster_type": "DETECTION",
            "independence_key": detection_id,
            "symbol": str(registration.get("symbol") or "").upper(),
            "detection_id": detection_id,
            "generation_id": None,
            "decision_anchor_at": registration.get("detection_executable_fill_at"),
            "source_identity_semantics": "EXACT_DETECTION_ID_CLUSTER",
            "early_entry": {
                "model": registration.get("model"),
                "schema_version": registration.get("schema_version"),
                "first_discovered_at": registration.get("first_discovered_at"),
                "checkpoint_at": registration.get("checkpoint_at"),
                "checkpoint_price": fnum(registration.get("checkpoint_price")),
                "detection_executable_fill_at": registration.get("detection_executable_fill_at"),
                "detection_executable_fill_price": fnum(registration.get("detection_executable_fill_price")),
                "features": early_features_compact(registration, facts),
            },
            "macro_context": macro_compact(macro_row),
            "matrix": {
                "model": "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1",
                "matched_cells": matched_cells,
                "match_count": len(matched_cells),
                "under_specified_cells": {
                    cell: list(UNDER_SPECIFIED_CELLS[cell])
                    for cell in MATRIX_CELLS
                    if cell in UNDER_SPECIFIED_CELLS
                },
            },
            "owner_registration": owner_registration_compact(owner_reg),
            "owner_signals": [owner_signal_compact(x) for x in owner_signal_list],
            "p3p4_routes": [
                {
                    "detection_id": route.get("detection_id"),
                    "signal_id": route.get("signal_id"),
                    "primary_cell": route.get("primary_cell"),
                    "primary_lane": route.get("primary_lane"),
                    "primary_strategy": route.get("primary_strategy"),
                    "p3_state": route.get("p3_state"),
                    "p4_intake_accepted": route.get("p4_intake_accepted"),
                    "p4_reviewable": route.get("p4_reviewable"),
                    "planner_path": route.get("planner_path"),
                    "planner_source": route.get("planner_source"),
                    "errors": list(route.get("errors") or []),
                }
                for route in route_list
            ],
            "owner_plans": plans,
            "final_contract_links": [final_contract_link(x) for x in final_list],
            "coverage": {
                "early_entry": True,
                "macro_context_exact_join": macro_row is not None,
                "owner_registration": owner_reg is not None,
                "owner_signal_structure": bool(owner_signal_list),
                "p3p4_route": bool(route_list),
                "full_plan_evidence": bool(plans),
                "final_contract": bool(final_list),
                "canonical_macro_signal_count": len(macro_signals_by_detection.get(detection_id, [])),
            },
            "temporal_integrity": temporal,
            "future_profile_discovery": {
                "feature_snapshot_frozen": True,
                "outcome_joined": False,
                "has_matched_strategy_cell": bool(matched_cells),
                "has_owner_plan": bool(plans),
                "has_full_plan_geometry_pass": any(
                    (p.get("plan_geometry") or {}).get("full_plan_integrity_pass") is True
                    for p in plans
                ),
                "independence_cluster_required": True,
            },
        }
        rows.append(row)

        coverage["detection_rows"] += 1
        if macro_row is not None:
            coverage["macro_context_exact_join"] += 1
        if owner_reg is not None:
            coverage["owner_registration"] += 1
        if owner_signal_list:
            coverage["owner_signal_structure"] += 1
        if route_list:
            coverage["p3p4_route"] += 1
        if plans:
            coverage["full_plan_evidence"] += 1
        if final_list:
            coverage["final_contract"] += 1
        if any(
            (p.get("plan_geometry") or {}).get("full_plan_integrity_pass") is True
            for p in plans
        ):
            coverage["full_plan_geometry_pass_cluster"] += 1

    continuation_generation_seen: set[str] = set()
    continuation_duplicate_generation_count = 0
    for signal in sorted(
        continuation_signals,
        key=lambda x: (str(x.get("generation_id") or ""), str(x.get("signal_id") or "")),
    ):
        generation_id = str(signal.get("generation_id") or "")
        if not generation_id:
            raise ValueError(f"CONTINUATION_GENERATION_ID_MISSING:{signal.get('signal_id')}")
        if generation_id in continuation_generation_seen:
            continuation_duplicate_generation_count += 1
            raise ValueError(f"DUPLICATE_CONTINUATION_GENERATION:{generation_id}")
        continuation_generation_seen.add(generation_id)

        plan = plan_from_msp(signal, namespace="CANONICAL_MSP_CONTINUATION")
        structure = plan.get("structure_provenance")
        temporal = structure_temporal_integrity(
            structure if isinstance(structure, Mapping) else None
        )
        temporal_counts[f"CONTINUATION_{temporal['status']}"] += 1
        plan_namespace_counts["CANONICAL_MSP_CONTINUATION"] += 1
        geometry = plan.get("plan_geometry")
        geometry = geometry if isinstance(geometry, Mapping) else {}
        plan_integrity_counts[
            "PASS" if geometry.get("full_plan_integrity_pass") is True else "FAIL"
        ] += 1

        row = {
            "cluster_id": f"GENERATION:{generation_id}",
            "cluster_type": "GENERATION",
            "independence_key": generation_id,
            "symbol": str(signal.get("symbol") or "").upper(),
            "detection_id": None,
            "generation_id": generation_id,
            "decision_anchor_at": signal.get("decision_at"),
            "source_identity_semantics": "CANONICAL_CONTINUATION_GENERATION_ID",
            "early_entry": None,
            "macro_context": None,
            "matrix": None,
            "owner_registration": None,
            "owner_signals": [],
            "p3p4_routes": [],
            "owner_plans": [plan],
            "final_contract_links": [],
            "coverage": {
                "early_entry": False,
                "macro_context_exact_join": False,
                "macro_context_reason": "NOT_AVAILABLE_EXACT_JOIN_NO_RETROSPECTIVE_FALLBACK",
                "owner_registration": False,
                "owner_signal_structure": structure is not None,
                "p3p4_route": False,
                "full_plan_evidence": True,
                "final_contract": False,
                "canonical_macro_signal_count": 0,
            },
            "temporal_integrity": temporal,
            "future_profile_discovery": {
                "feature_snapshot_frozen": True,
                "outcome_joined": False,
                "has_matched_strategy_cell": False,
                "has_owner_plan": True,
                "has_full_plan_geometry_pass": geometry.get("full_plan_integrity_pass") is True,
                "independence_cluster_required": True,
            },
        }
        rows.append(row)
        coverage["continuation_generation_rows"] += 1
        coverage["full_plan_evidence"] += 1
        if structure is not None:
            coverage["continuation_structure_provenance"] += 1
        if geometry.get("full_plan_integrity_pass") is True:
            coverage["full_plan_geometry_pass_cluster"] += 1

    cluster_ids = [str(row["cluster_id"]) for row in rows]
    if len(cluster_ids) != len(set(cluster_ids)):
        raise ValueError("DUPLICATE_CLUSTER_ID")

    source_manifest = {
        "matrix_policy_runtime_source": matrix_policy_source_manifest,
        "early_entry_registrations": early_manifest,
        "macro_context_registrations": macro_manifest,
        "msp_signals": msp_manifest,
        "owner_registrations": owner_reg_manifest,
        "owner_signals": owner_signal_manifest,
        "p3p4_latest": {
            "path": str(p3p4_path),
            "sha256": p3p4_sha,
            "route_count": len(p3p4.get("routes") or []),
            "observed_at": p3p4.get("observed_at"),
        },
        "final_contract_latest": {
            "path": str(final_contract_path),
            "sha256": final_sha,
            "signal_count": len(final_contract.get("signals") or []),
            "observed_at": final_contract.get("observed_at"),
        },
    }

    summary = {
        "independence_unit_count": len(rows),
        "detection_cluster_count": int(coverage["detection_rows"]),
        "continuation_generation_cluster_count": int(coverage["continuation_generation_rows"]),
        "macro_signal_link_count": macro_signal_links,
        "owner_signal_link_count": owner_signal_links,
        "p3p4_planner_link_count": planner_links,
        "final_contract_link_count": final_links,
        "coverage_counts": {k: int(v) for k, v in sorted(coverage.items())},
        "matrix_match_counts": {k: int(v) for k, v in sorted(cell_match_counts.items())},
        "plan_namespace_counts": {k: int(v) for k, v in sorted(plan_namespace_counts.items())},
        "plan_integrity_counts": {k: int(v) for k, v in sorted(plan_integrity_counts.items())},
        "temporal_integrity_counts": {k: int(v) for k, v in sorted(temporal_counts.items())},
        "unsupported_msp_strategy_counts": {k: int(v) for k, v in sorted(unsupported_msp.items())},
        "continuation_duplicate_generation_count": continuation_duplicate_generation_count,
    }

    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "freeze_contract": {
            "unit_of_independence": "DETECTION_ID_OR_CONTINUATION_GENERATION_ID",
            "cross_layer_counts_are_independent": False,
            "matrix_outcome_join": "FORBIDDEN_IN_V3_1",
            "outcome_join_next_stage_only": True,
            "same_plan_geometry_required": True,
            "target_contract": "TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)",
            "continuation_market_context_policy": "NO_RETROSPECTIVE_FALLBACK",
        },
        "source_manifest": source_manifest,
        "summary": summary,
        "rows": rows,
        **SAFETY,
    }

    forbidden = output_forbidden_keys(payload)
    if forbidden:
        raise ValueError("FORBIDDEN_OUTCOME_KEYS_IN_OUTPUT:" + ",".join(forbidden[:20]))

    payload["dataset_sha256"] = sha_value(
        {k: v for k, v in payload.items() if k != "dataset_sha256"}
    )
    return payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--early-dir", type=Path, required=True)
    ap.add_argument("--macro-dir", type=Path, required=True)
    ap.add_argument("--msp-signal-dir", type=Path, required=True)
    ap.add_argument("--owner-registration-dir", type=Path, required=True)
    ap.add_argument("--owner-signal-dir", type=Path, required=True)
    ap.add_argument("--p3p4", type=Path, required=True)
    ap.add_argument("--final-contract", type=Path, required=True)
    ap.add_argument("--matrix-policy-runtime-source", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--observed-at", default=None)
    args = ap.parse_args()

    result = build(
        early_dir=args.early_dir,
        macro_dir=args.macro_dir,
        msp_signal_dir=args.msp_signal_dir,
        owner_registration_dir=args.owner_registration_dir,
        owner_signal_dir=args.owner_signal_dir,
        p3p4_path=args.p3p4,
        final_contract_path=args.final_contract,
        matrix_policy_runtime_source=args.matrix_policy_runtime_source,
        observed_at=args.observed_at,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "model": result["model"],
                "observed_at": result["observed_at"],
                "dataset_sha256": result["dataset_sha256"],
                "summary": result["summary"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
