#!/usr/bin/env python3
from __future__ import annotations

"""Read-only SOP analysis packet exporter for BOTTRADE-SPOT.

DECISION packets are built only from point-in-time READY/frozen sources.
UPDATE packets are built separately from post-decision monitoring sources.
This module never writes canonical runtime state and has no READY/strategy/
entry/qualification/execution authority.
"""

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

MODEL = "SOP_ANALYSIS_PACKET_V1_1"
SCHEMA_VERSION = "1.1.0"
DECISION_CLASS = "DECISION_PACKET"
UPDATE_CLASS = "UPDATE_PACKET"
VIEW_CLASS = "SOP_10PCT_VIEW"

FORBIDDEN_DECISION_KEYS = {
    "outcome",
    "outcomes",
    "settlement",
    "settlements",
    "mfe_pct",
    "mae_pct",
    "first_hit_at",
    "highest_tp_hit",
    "invalid_at",
    "terminal_reason",
    "canonical_outcome",
    "future_high",
    "future_low",
    "high_since_signal",
    "low_since_signal",
    "fill_price",
    "fill_at",
    "paper_fill_model",
    "window_completed_at",
    "same_bar_ambiguity",
}


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"JSON_READ_FAILED:{path}:{type(exc).__name__}") from exc


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _atomic_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(value, encoding="utf-8")
    tmp.replace(path)


def _canonical_hash(payload: Mapping[str, Any]) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def _parse_ts(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise RuntimeError(f"{field}:TIMESTAMP_REQUIRED")
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise RuntimeError(f"{field}:TIMESTAMP_INVALID") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise RuntimeError(f"{field}:TIMESTAMP_TIMEZONE_REQUIRED")
    return dt.astimezone(UTC)


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _availability(value: Any, source: str | None, *, status: str | None = None) -> dict[str, Any]:
    if status is None:
        status = "AVAILABLE" if value is not None else "NOT_AVAILABLE"
    return {"value": value, "availability": status, "source": source}


def _assert_no_forbidden_decision_keys(payload: Any, path: str = "$") -> None:
    if isinstance(payload, Mapping):
        for key, value in payload.items():
            if str(key).lower() in FORBIDDEN_DECISION_KEYS:
                raise RuntimeError(f"DECISION_OUTCOME_LEAKAGE:{path}.{key}")
            _assert_no_forbidden_decision_keys(value, f"{path}.{key}")
    elif isinstance(payload, list):
        for index, value in enumerate(payload):
            _assert_no_forbidden_decision_keys(value, f"{path}[{index}]")


def _find_ready_row(ready_feed: Path, signal_id: str) -> dict[str, Any]:
    data = _load_json(ready_feed)
    if not isinstance(data, list):
        raise RuntimeError("READY_FEED_NOT_LIST")
    matches = [
        row
        for row in data
        if isinstance(row, Mapping) and str(row.get("signal_id") or "") == signal_id
    ]
    if len(matches) != 1:
        raise RuntimeError(f"READY_SIGNAL_MATCH_COUNT:{len(matches)}")
    row = dict(matches[0])
    _assert_no_forbidden_decision_keys(row)
    return row


def _find_frozen_snapshot(
    frozen_dir: Path, signal_id: str, generation_id: str | None
) -> tuple[Path, dict[str, Any]]:
    matches: list[tuple[Path, dict[str, Any]]] = []
    for path in sorted(frozen_dir.glob("P4F-*.json")):
        raw = _load_json(path)
        if not isinstance(raw, Mapping):
            continue
        if str(raw.get("signal_id") or "") != signal_id:
            continue
        if generation_id and str(raw.get("generation_id") or "") != generation_id:
            continue
        matches.append((path, dict(raw)))
    if len(matches) != 1:
        raise RuntimeError(f"FROZEN_SIGNAL_MATCH_COUNT:{len(matches)}")
    path, row = matches[0]
    if row.get("outcome_fields_present_at_freeze") not in ([], tuple()):
        raise RuntimeError("FROZEN_OUTCOME_FIELDS_PRESENT")
    return path, row


def _nested(mapping: Mapping[str, Any], *keys: str) -> Any:
    cur: Any = mapping
    for key in keys:
        if not isinstance(cur, Mapping):
            return None
        cur = cur.get(key)
    return cur


def _float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _strategy_id(ready: Mapping[str, Any]) -> Any:
    return (
        ready.get("strategy_id")
        or _nested(ready, "structure_provenance", "identity", "strategy_id")
        or ready.get("model")
    )


def _detection_id(ready: Mapping[str, Any]) -> str | None:
    value = ready.get("detection_id") or _nested(
        ready, "structure_provenance", "identity", "detection_id"
    )
    return str(value) if value else None


def _exact_macro(
    runtime_root: Path, ready: Mapping[str, Any], decision_at: datetime
) -> tuple[dict[str, Any] | None, str | None]:
    detection_id = _detection_id(ready)
    if not detection_id:
        return None, None
    path = (
        runtime_root
        / "research/spot_v4_macro_context_v1/registrations"
        / f"{detection_id}.json"
    )
    if not path.is_file():
        return None, None
    row = _load_json(path)
    if not isinstance(row, Mapping):
        return None, None
    cutoffs = [
        _nested(row, "btc", "btc_closed_bar_cutoff_at"),
        _nested(row, "relative_strength", "coin_closed_bar_cutoff_at"),
        _nested(row, "usdt_d", "usdt_d_sample_at"),
    ]
    for value in [v for v in cutoffs if v]:
        if _parse_ts(value, "macro_source_at") > decision_at:
            return None, None
    return dict(row), str(path)


def _tf_structure(ready: Mapping[str, Any], source_tf: str) -> dict[str, Any]:
    by_tf = _nested(
        ready, "target_intelligence_v2_features", "support_resistance", "by_timeframe"
    )
    if not isinstance(by_tf, Mapping):
        return {"availability": "NOT_AVAILABLE", "source": None}
    row = by_tf.get(source_tf)
    if not isinstance(row, Mapping):
        return {"availability": "NOT_AVAILABLE", "source": None}
    zones = row.get("zones") if isinstance(row.get("zones"), list) else []
    active_support = sum(
        1
        for z in zones
        if isinstance(z, Mapping)
        and z.get("state") == "ACTIVE"
        and z.get("direction") == "SUPPORT"
    )
    active_resistance = sum(
        1
        for z in zones
        if isinstance(z, Mapping)
        and z.get("state") == "ACTIVE"
        and z.get("direction") == "RESISTANCE"
    )
    return {
        "availability": "AVAILABLE",
        "source": (
            "ready.target_intelligence_v2_features.support_resistance.by_timeframe."
            + source_tf
        ),
        "timeframe": row.get("timeframe") or source_tf,
        "latest_at": row.get("latest_at"),
        "latest_close": row.get("latest_close"),
        "atr": row.get("atr"),
        "active_support_count": active_support,
        "active_resistance_count": active_resistance,
    }


def _zone_summary(zone: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "timeframe": zone.get("timeframe"),
        "bottom": zone.get("bottom"),
        "top": zone.get("top"),
        "base_price": zone.get("base_price"),
        "state": zone.get("state"),
        "method": zone.get("method"),
        "maturity_pass": zone.get("maturity_pass"),
        "strength_score": zone.get("strength_score"),
        "available_at": zone.get("available_at"),
        "zone_id": zone.get("zone_id"),
    }


def _active_zones(ready: Mapping[str, Any], direction: str) -> list[dict[str, Any]]:
    by_tf = _nested(
        ready, "target_intelligence_v2_features", "support_resistance", "by_timeframe"
    )
    if not isinstance(by_tf, Mapping):
        return []
    rows: list[dict[str, Any]] = []
    for tf in ("5m", "15m", "1h", "4h", "1d", "1D"):
        item = by_tf.get(tf)
        if not isinstance(item, Mapping):
            continue
        zones = item.get("zones") if isinstance(item.get("zones"), list) else []
        for zone in zones:
            if not isinstance(zone, Mapping):
                continue
            if zone.get("state") != "ACTIVE" or zone.get("direction") != direction:
                continue
            rows.append(_zone_summary(zone))
    rows.sort(
        key=lambda z: (
            _float(z.get("base_price")) is None,
            _float(z.get("base_price")) or 0.0,
            str(z.get("timeframe") or ""),
        )
    )
    return rows


def _target_rows(
    ready: Mapping[str, Any], frozen: Mapping[str, Any]
) -> list[dict[str, Any]]:
    raw = ready.get("targets")
    if not isinstance(raw, list) or not raw:
        raw = _nested(frozen, "p2_target_ladder", "targets")
    if not isinstance(raw, list) or not raw:
        raise RuntimeError("TARGETS_NOT_AVAILABLE")
    result = []
    for index, target in enumerate(raw, start=1):
        if not isinstance(target, Mapping):
            continue
        level = int(target.get("level") or index)
        kind = target.get("kind")
        result.append(
            {
                "level": level,
                "label": target.get("label") or f"TP{level}",
                "price": target.get("price"),
                "raw_price": target.get("raw_price"),
                "return_pct": target.get("return_pct"),
                "rr": target.get("rr"),
                "kind": kind,
                "target_authority": kind or "UNCLASSIFIED",
                "source": target.get("source"),
            }
        )
    if not result:
        raise RuntimeError("TARGETS_NOT_AVAILABLE")
    return result


def _resistance_before_10(
    ready: Mapping[str, Any], entry: float
) -> tuple[bool | None, dict[str, Any] | None]:
    sr = _nested(ready, "target_intelligence_v2_features", "support_resistance")
    if not isinstance(sr, Mapping) or sr.get("available") is not True:
        return None, None
    threshold = entry * 1.10
    candidates = []
    for zone in _active_zones(ready, "RESISTANCE"):
        price = (
            _float(zone.get("bottom"))
            or _float(zone.get("base_price"))
            or _float(zone.get("top"))
        )
        if price is not None and entry < price <= threshold:
            candidates.append((price, zone))
    if not candidates:
        return False, None
    candidates.sort(key=lambda item: item[0])
    return True, candidates[0][1]


def _market_payload(
    macro: Mapping[str, Any] | None,
    macro_source: str | None,
    *,
    availability: str = "AVAILABLE_EXACT_DETECTION_JOIN",
    source_identity_type: str | None = None,
    source_identity: str | None = None,
) -> dict[str, Any]:
    if not macro:
        unavailable = _availability(None, None)
        return {
            "availability": "NOT_AVAILABLE_EXACT_JOIN",
            "source_identity_type": source_identity_type,
            "source_identity": source_identity,
            "context_complete": False,
            "btc_regime": unavailable,
            "usdt_d_regime": unavailable,
            "relative_strength": unavailable,
            "macro_regime": unavailable,
        }
    btc_state = _nested(macro, "btc", "btc_stress_state")
    usdt = macro.get("usdt_d") if isinstance(macro.get("usdt_d"), Mapping) else {}
    rs = (
        macro.get("relative_strength")
        if isinstance(macro.get("relative_strength"), Mapping)
        else {}
    )
    delta1h = _float(usdt.get("usdt_d_delta_1h_pct_points"))
    usdt_regime = None
    if delta1h is not None:
        usdt_regime = "RISING" if delta1h > 0 else "FALLING" if delta1h < 0 else "FLAT"
    rs1h = _float(rs.get("coin_vs_btc_1h_pct_points"))
    rs_state = None
    if rs1h is not None:
        rs_state = (
            "STRONGER_THAN_BTC"
            if rs1h > 0
            else "WEAKER_THAN_BTC"
            if rs1h < 0
            else "INLINE_WITH_BTC"
        )
    return {
        "availability": availability,
        "source_identity_type": source_identity_type,
        "source_identity": source_identity,
        "context_complete": macro.get("context_complete"),
        "btc_regime": _availability(btc_state, macro_source),
        "usdt_d_regime": _availability(usdt_regime, macro_source),
        "relative_strength": _availability(rs_state, macro_source),
        "macro_regime": _availability(macro.get("macro_regime"), macro_source),
        "raw": {
            "btc": dict(macro.get("btc") or {}),
            "usdt_d": dict(usdt),
            "relative_strength": dict(rs),
        },
    }


def _flow_payload(ready: Mapping[str, Any]) -> dict[str, Any]:
    ex = (
        ready.get("ex_ante_features")
        if isinstance(ready.get("ex_ante_features"), Mapping)
        else {}
    )
    source = "ready.ex_ante_features"
    return {
        "rvol": _availability(None, None),
        "spot_volume_acceleration": _availability(ex.get("volume_accel"), source),
        "opposing_volume_contracting": _availability(
            ex.get("opposing_volume_contracting"), source
        ),
        "oi_delta": _availability(
            None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
        ),
        "taker_ratio": _availability(
            None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
        ),
        "funding": _availability(
            None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
        ),
        "global_long_short": _availability(
            None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
        ),
        "top_trader_long_short": _availability(
            None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
        ),
    }


def _sop_10pct(
    ready: Mapping[str, Any],
    targets: list[dict[str, Any]],
    market: Mapping[str, Any],
    entry: float,
) -> dict[str, Any]:
    ex = (
        ready.get("ex_ante_features")
        if isinstance(ready.get("ex_ante_features"), Mapping)
        else {}
    )
    explicit_authoritative = ready.get("authoritative_ready")
    if explicit_authoritative is None:
        ready_ok = ready.get("canonical_ready") is True and str(
            ready.get("status") or ""
        ).upper() in {"READY_SIGNAL", "READY"}
    else:
        ready_ok = explicit_authoritative is True
    chase = _float(ex.get("local_chase_pct"))
    chase_limit = _float(ex.get("local_chase_limit_pct"))
    entry_not_chase = (
        chase is not None and chase_limit is not None and chase <= chase_limit
    )
    ge10 = [
        t for t in targets if (_float(t.get("return_pct")) or -1e9) >= 10.0
    ]
    target_ge10 = bool(ge10)
    resistance_before, resistance = _resistance_before_10(ready, entry)
    sr = _nested(ready, "target_intelligence_v2_features", "support_resistance")
    structure_room_known = isinstance(sr, Mapping) and sr.get("available") is True
    room_open = (
        structure_room_known
        and sr.get("inside_active_resistance") is False
        and resistance_before is False
    )
    structure_valid = (
        ready.get("structure_valid") is True
        and _nested(
            ready, "structure_provenance", "structure_provenance_complete"
        )
        is True
    )
    macro_regime = _nested(market, "macro_regime", "value")
    market_available = market.get("availability") in {
        "AVAILABLE_EXACT_DETECTION_JOIN",
        "AVAILABLE_CAUSAL_SOURCE_JOIN",
    }
    market_pass = (
        market_available
        and isinstance(macro_regime, str)
        and "STRESS" not in macro_regime
        and "WEAK_USDTD_RISING" not in macro_regime
    )
    distribution_pass = ex.get("opposing_volume_contracting") is True

    checks = {
        "authoritative_ready_by_source_owner": ready_ok,
        "entry_quality_not_chase": entry_not_chase,
        "target_ge_10pct": target_ge10,
        "structural_room_to_10pct_open": room_open,
        "no_major_resistance_before_10pct": resistance_before is False,
        "mtf_structure_valid": structure_valid,
        "btc_usdt_d_not_fail": market_pass,
        "no_distribution_blocker": distribution_pass,
    }
    reasons = [key for key, value in checks.items() if value is not True]
    return {
        "target_ge_10pct": target_ge10,
        "room_to_10pct_pct_from_entry": 10.0,
        "threshold_price": entry * 1.10,
        "resistance_before_10pct": resistance_before,
        "nearest_resistance_before_10pct": resistance,
        "checks": checks,
        "sop_10pct_candidate": all(value is True for value in checks.values()),
        "not_candidate_reasons": reasons,
        "semantics": "READ_ONLY_PRESENTATION_ATTRIBUTE_NOT_QUALIFICATION_AUTHORITY",
    }


def _msp_decision_snapshot(
    runtime_root: Path, signal_id: str
) -> tuple[Path, dict[str, Any]]:
    path = (
        runtime_root
        / "research/spot_v4_multi_strategy_paper_v1/decisions"
        / f"{signal_id}.json"
    )
    if not path.is_file():
        raise RuntimeError("MSP_DECISION_SNAPSHOT_NOT_FOUND")
    raw = _load_json(path)
    if not isinstance(raw, Mapping):
        raise RuntimeError("MSP_DECISION_SNAPSHOT_NOT_MAPPING")
    snapshot = dict(raw)
    if snapshot.get("model") != "SPOT_V4_MULTI_STRATEGY_DECISION_SNAPSHOT_V1":
        raise RuntimeError("MSP_DECISION_SNAPSHOT_MODEL_MISMATCH")
    if snapshot.get("immutable") is not True:
        raise RuntimeError("MSP_DECISION_SNAPSHOT_NOT_IMMUTABLE")
    if snapshot.get("historical_reconstruction") is not False:
        raise RuntimeError("MSP_DECISION_HISTORICAL_RECONSTRUCTION_FORBIDDEN")
    if snapshot.get("authoritative_ready") is not True:
        raise RuntimeError("MSP_DECISION_NOT_AUTHORITATIVE_READY")
    if snapshot.get("outcome_fields_present") not in ([], tuple()):
        raise RuntimeError("MSP_DECISION_OUTCOME_PRESENT")
    stored_hash = str(snapshot.get("snapshot_sha256") or "")
    hash_input = dict(snapshot)
    hash_input.pop("snapshot_sha256", None)
    if not stored_hash or _canonical_hash(hash_input) != stored_hash:
        raise RuntimeError("MSP_DECISION_SNAPSHOT_HASH_MISMATCH")
    _assert_no_forbidden_decision_keys(snapshot)
    return path, snapshot


def _tf_structure_from_sr(sr: Mapping[str, Any] | None, source_tf: str) -> dict[str, Any]:
    if not isinstance(sr, Mapping):
        return {"availability": "NOT_AVAILABLE", "source": None}
    by_tf = sr.get("by_timeframe")
    if not isinstance(by_tf, Mapping):
        return {"availability": "NOT_AVAILABLE", "source": None}
    row = by_tf.get(source_tf)
    if not isinstance(row, Mapping):
        return {"availability": "NOT_AVAILABLE", "source": None}
    zones = row.get("zones") if isinstance(row.get("zones"), list) else []
    return {
        "availability": "AVAILABLE",
        "source": f"decision_snapshot.support_resistance.by_timeframe.{source_tf}",
        "timeframe": row.get("timeframe") or source_tf,
        "latest_at": row.get("latest_at"),
        "latest_close": row.get("latest_close"),
        "atr": row.get("atr"),
        "active_support_count": sum(
            1
            for zone in zones
            if isinstance(zone, Mapping)
            and zone.get("state") == "ACTIVE"
            and zone.get("direction") == "SUPPORT"
        ),
        "active_resistance_count": sum(
            1
            for zone in zones
            if isinstance(zone, Mapping)
            and zone.get("state") == "ACTIVE"
            and zone.get("direction") == "RESISTANCE"
        ),
    }


def _active_zones_from_sr(
    sr: Mapping[str, Any] | None, direction: str
) -> list[dict[str, Any]]:
    if not isinstance(sr, Mapping):
        return []
    by_tf = sr.get("by_timeframe")
    if not isinstance(by_tf, Mapping):
        return []
    rows: list[dict[str, Any]] = []
    for tf in ("5m", "15m", "1h", "4h", "1d", "1D"):
        item = by_tf.get(tf)
        if not isinstance(item, Mapping):
            continue
        zones = item.get("zones") if isinstance(item.get("zones"), list) else []
        for zone in zones:
            if (
                isinstance(zone, Mapping)
                and zone.get("state") == "ACTIVE"
                and zone.get("direction") == direction
            ):
                rows.append(_zone_summary(zone))
    rows.sort(
        key=lambda zone: (
            _float(zone.get("base_price")) is None,
            _float(zone.get("base_price")) or 0.0,
            str(zone.get("timeframe") or ""),
        )
    )
    return rows


def _msp_context_parts(
    snapshot: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    signal = (
        dict(snapshot.get("causal_signal"))
        if isinstance(snapshot.get("causal_signal"), Mapping)
        else {}
    )
    context = (
        dict(snapshot.get("decision_context"))
        if isinstance(snapshot.get("decision_context"), Mapping)
        else {}
    )
    strategy = str(snapshot.get("strategy_id") or signal.get("strategy_id") or "")
    ready_row: dict[str, Any] = {}
    plan: dict[str, Any] = {}
    sr: dict[str, Any] = {}

    if strategy == "MACRO_SCALP_V1":
        geometry = (
            dict(context.get("causal_geometry"))
            if isinstance(context.get("causal_geometry"), Mapping)
            else {}
        )
        plan_raw = geometry.get("plan")
        plan = (
            dict(plan_raw)
            if isinstance(plan_raw, Mapping)
            else dict(geometry)
        )
        sr_raw = geometry.get("support_resistance")
        if isinstance(sr_raw, Mapping):
            sr = dict(sr_raw)
    else:
        ready_raw = context.get("ready_row")
        if isinstance(ready_raw, Mapping):
            ready_row = dict(ready_raw)
        sr_raw = _nested(
            ready_row,
            "target_intelligence_v2_features",
            "support_resistance",
        )
        if isinstance(sr_raw, Mapping):
            sr = dict(sr_raw)
    return signal, context, ready_row, {"plan": plan, "sr": sr}


def _market_from_msp_snapshot(
    snapshot: Mapping[str, Any],
    context: Mapping[str, Any],
    decision_at: datetime,
    runtime_root: Path,
    ready_row: Mapping[str, Any],
) -> dict[str, Any]:
    # A5.2: MSP Decision Packets may consume only market context embedded in
    # the immutable pre-lifecycle decision snapshot. Runtime registration
    # lookup is intentionally forbidden here to prevent retrospective joins.
    embedded = context.get("market_context")
    if isinstance(embedded, Mapping):
        source_identity_type = str(
            embedded.get("source_identity_type") or ""
        )
        source_identity = str(embedded.get("source_identity") or "")
        if source_identity_type != str(snapshot.get("source_identity_type") or ""):
            raise RuntimeError("MSP_MARKET_CONTEXT_IDENTITY_TYPE_MISMATCH")
        if source_identity != str(snapshot.get("source_identity") or ""):
            raise RuntimeError("MSP_MARKET_CONTEXT_IDENTITY_MISMATCH")
        if str(embedded.get("symbol") or "").upper() != str(
            snapshot.get("symbol") or ""
        ).upper():
            raise RuntimeError("MSP_MARKET_CONTEXT_SYMBOL_MISMATCH")
        if _parse_ts(embedded.get("decision_at"), "msp_market_decision_at") != decision_at:
            raise RuntimeError("MSP_MARKET_CONTEXT_DECISION_AT_MISMATCH")
        if embedded.get("causal_boundary_verified") is not True:
            raise RuntimeError("MSP_MARKET_CONTEXT_CAUSAL_BOUNDARY_UNVERIFIED")
        if embedded.get("retrospective_join") is not False:
            raise RuntimeError("MSP_MARKET_CONTEXT_RETROSPECTIVE_JOIN_FORBIDDEN")
        if embedded.get("future_source_read") is not False:
            raise RuntimeError("MSP_MARKET_CONTEXT_FUTURE_SOURCE_FORBIDDEN")
        if embedded.get("outcome_source_read") is not False:
            raise RuntimeError("MSP_MARKET_CONTEXT_OUTCOME_SOURCE_FORBIDDEN")
        for value in (
            _nested(embedded, "btc", "btc_closed_bar_cutoff_at"),
            _nested(embedded, "relative_strength", "coin_closed_bar_cutoff_at"),
            _nested(embedded, "usdt_d", "usdt_d_sample_at"),
        ):
            if value and _parse_ts(value, "msp_market_source_at") > decision_at:
                raise RuntimeError("MSP_MARKET_CONTEXT_AFTER_DECISION")
        availability = (
            "AVAILABLE_CAUSAL_SOURCE_JOIN"
            if embedded.get("context_complete") is True
            else "AVAILABLE_CAUSAL_SOURCE_JOIN_PARTIAL"
        )
        payload = _market_payload(
            embedded,
            "decision_snapshot.decision_context.market_context",
            availability=availability,
            source_identity_type=source_identity_type,
            source_identity=source_identity,
        )
        payload["join_semantics"] = "EMBEDDED_PRE_FREEZE_CAUSAL_CONTEXT"
        payload["retrospective_join"] = False
        payload["post_decision_context_read"] = False
        return payload

    # Backward-compatible Macro Scalp snapshots already froze exact macro
    # telemetry before lifecycle. Keep consuming that embedded source.
    macro = context.get("macro_context")
    if isinstance(macro, Mapping):
        for value in (
            _nested(macro, "btc", "btc_closed_bar_cutoff_at"),
            _nested(macro, "relative_strength", "coin_closed_bar_cutoff_at"),
            _nested(macro, "usdt_d", "usdt_d_sample_at"),
        ):
            if value and _parse_ts(value, "msp_macro_source_at") > decision_at:
                raise RuntimeError("MSP_MACRO_CONTEXT_AFTER_DECISION")
        payload = _market_payload(
            macro,
            "decision_snapshot.decision_context.macro_context",
            source_identity_type=str(snapshot.get("source_identity_type") or "") or None,
            source_identity=str(snapshot.get("source_identity") or "") or None,
        )
        payload["join_semantics"] = "EMBEDDED_LEGACY_MACRO_CONTEXT"
        payload["retrospective_join"] = False
        payload["post_decision_context_read"] = False
        return payload

    # Legacy Continuation snapshots created before A5.2 stay fail-closed.
    # Never synthesize context from the current macro registration tree.
    payload = _market_payload(
        None,
        None,
        source_identity_type=str(snapshot.get("source_identity_type") or "") or None,
        source_identity=str(snapshot.get("source_identity") or "") or None,
    )
    status = str(context.get("market_context_status") or "")
    if status.startswith("NOT_AVAILABLE_"):
        payload["availability"] = status
    payload["join_semantics"] = "NO_RETROSPECTIVE_FALLBACK"
    payload["retrospective_join"] = False
    payload["post_decision_context_read"] = False
    return payload


def build_msp_decision_packet(
    *, runtime_root: Path, signal_id: str
) -> dict[str, Any]:
    snapshot_path, snapshot = _msp_decision_snapshot(runtime_root, signal_id)
    signal, context, ready_row, parts = _msp_context_parts(snapshot)
    plan = parts["plan"]
    sr = parts["sr"]
    strategy = str(snapshot.get("strategy_id") or signal.get("strategy_id") or "")
    decision_at = _parse_ts(snapshot.get("decision_at"), "decision_at")
    entry = _float(signal.get("entry_reference"))
    invalid = _float(signal.get("invalid_below"))
    if entry is None or invalid is None:
        raise RuntimeError("MSP_ENTRY_OR_INVALIDATION_MISSING")
    targets = _target_rows(signal, {})
    sp = (
        dict(signal.get("structure_provenance"))
        if isinstance(signal.get("structure_provenance"), Mapping)
        else {}
    )
    market = _market_from_msp_snapshot(
        snapshot, context, decision_at, runtime_root, ready_row
    )

    if strategy == "MACRO_SCALP_V1":
        early = (
            context.get("early_detection")
            if isinstance(context.get("early_detection"), Mapping)
            else {}
        )
        features = (
            early.get("features_at_detection")
            if isinstance(early, Mapping)
            and isinstance(early.get("features_at_detection"), Mapping)
            else {}
        )
        ex = {
            "local_chase_pct": plan.get("local_chase_pct_at_trigger"),
            "local_chase_limit_pct": plan.get("local_chase_limit_pct"),
            "risk_pct": plan.get("risk_pct"),
            "room_state": (
                "OPEN"
                if plan.get("room_pass") is True
                else "BLOCKED"
                if plan.get("room_pass") is False
                else None
            ),
            "opposing_volume_contracting": None,
            "ema13_hold_5m": features.get("ema13_hold_5m_closed"),
            "ema13_hold_15m": features.get("ema13_hold_15m_closed"),
        }
        detection_price = (
            early.get("checkpoint_price")
            if isinstance(early, Mapping)
            else None
        )
    else:
        ex = (
            dict(ready_row.get("ex_ante_features"))
            if isinstance(ready_row.get("ex_ante_features"), Mapping)
            else {}
        )
        detection_price = None

    sr_for_sop = dict(sr)
    if sr_for_sop and sr_for_sop.get("available") is None:
        sr_for_sop["available"] = bool(sr_for_sop.get("by_timeframe"))
    if strategy == "MACRO_SCALP_V1" and sr_for_sop:
        if sr_for_sop.get("inside_active_resistance") is None:
            sr_for_sop["inside_active_resistance"] = plan.get(
                "inside_active_resistance"
            )

    ready_for_sop = {
        "authoritative_ready": True,
        "status": "READY",
        "canonical_ready": None,
        "ex_ante_features": ex,
        "structure_valid": (
            sp.get("structure_provenance_complete") is True
            if sp
            else bool(ready_row.get("structure_valid"))
        ),
        "structure_provenance": sp,
        "target_intelligence_v2_features": {
            "support_resistance": sr_for_sop
        },
    }

    packet = {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": DECISION_CLASS,
        "authority": {
            "read_only_consumer": True,
            "ready_owner": False,
            "entry_owner": False,
            "strategy_owner": False,
            "qualification_owner": False,
            "target_owner": False,
            "execution_effect": "NONE",
        },
        "identity": {
            "symbol": snapshot.get("symbol"),
            "signal_id": signal_id,
            "generation_id": snapshot.get("generation_id"),
            "detection_id": snapshot.get("detection_id"),
            "source_identity_type": snapshot.get("source_identity_type"),
            "source_identity": snapshot.get("source_identity"),
            "opportunity_id": ready_row.get("opportunity_id"),
            "plan_snapshot_id": ready_row.get("plan_snapshot_id"),
            "decision_at": _iso(decision_at),
            "trigger_at": (
                _nested(sp, "entry_trigger_at")
                or ready_row.get("trigger_at")
                or snapshot.get("decision_at")
            ),
        },
        "state": {
            "lifecycle": "AUTHORITATIVE_READY",
            "lane": signal.get("lane"),
            "strategy": strategy,
            "strategy_version": snapshot.get("strategy_version"),
            "profile": None,
            "profile_authority": "NOT_AVAILABLE_FROM_READY_OWNER",
        },
        "price": {
            "detection_price": _availability(
                detection_price,
                "decision_snapshot.decision_context.early_detection",
            ),
            "current_price": _availability(
                None, None, status="NOT_AVAILABLE_IN_DECISION_PACKET"
            ),
            "entry_reference": entry,
            "entry_zone": ready_row.get("entry_zone"),
        },
        "entry_quality": {
            "entry_model": signal.get("entry_model"),
            "entry_type": signal.get("entry_type"),
            "entry_type_source": signal.get("entry_type_source"),
            "entry_type_native": signal.get("entry_type_native"),
            "chase_pct": ex.get("local_chase_pct"),
            "chase_ceiling": ex.get("local_chase_limit_pct"),
            "retest_policy": None,
            "retest_policy_availability": "NOT_AVAILABLE_EXPLICIT_POLICY",
        },
        "structure": {
            "d1": _tf_structure_from_sr(sr, "1d"),
            "h4": _tf_structure_from_sr(sr, "4h"),
            "h1": _tf_structure_from_sr(sr, "1h"),
            "m15": _tf_structure_from_sr(sr, "15m"),
            "m5": _tf_structure_from_sr(sr, "5m"),
            "ema13_state": {
                "availability": (
                    "AVAILABLE_PARTIAL"
                    if ex.get("ema13_hold_5m") is not None
                    or ex.get("ema13_hold_15m") is not None
                    else "NOT_AVAILABLE"
                ),
                "ema13_hold_5m": ex.get("ema13_hold_5m"),
                "ema13_hold_15m": ex.get("ema13_hold_15m"),
                "source": "decision_snapshot",
            },
            "ema21_state": _availability(None, None),
            "ema50_state": _availability(None, None),
            "bos": {
                "at": sp.get("first_bos_at"),
                "price": sp.get("first_bos_price"),
                "level": sp.get("first_bos_level"),
                "timeframe": sp.get("first_bos_tf"),
                "event_id": sp.get("first_bos_event_id"),
            },
            "choch": {
                "at": sp.get("first_choch_at"),
                "price": sp.get("first_choch_price"),
                "level": sp.get("first_choch_level"),
                "timeframe": sp.get("first_choch_tf"),
                "event_id": sp.get("first_choch_event_id"),
            },
            "support": _active_zones_from_sr(sr, "SUPPORT"),
            "resistance": _active_zones_from_sr(sr, "RESISTANCE"),
            "provenance": sp,
        },
        "market": market,
        "flow": (
            _flow_payload(ready_row)
            if ready_row
            else {
                "rvol": _availability(None, None),
                "spot_volume_acceleration": _availability(None, None),
                "opposing_volume_contracting": _availability(None, None),
                "oi_delta": _availability(
                    None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
                ),
                "taker_ratio": _availability(
                    None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
                ),
                "funding": _availability(
                    None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
                ),
                "global_long_short": _availability(
                    None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
                ),
                "top_trader_long_short": _availability(
                    None, None, status="NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
                ),
            }
        ),
        "risk": {
            "invalidation": invalid,
            "risk_pct": ex.get("risk_pct"),
            "room_state": ex.get("room_state"),
            "room_available_pct": plan.get("room_available_pct"),
            "room_required_pct": plan.get("room_required_pct"),
            "inside_active_resistance": plan.get("inside_active_resistance"),
        },
        "targets": targets,
        "qualification": {
            "authoritative_ready": True,
            "ready_source": snapshot.get("ready_source"),
            "ready_owner_contract": snapshot.get("ready_owner_contract"),
            "canonical_ready": snapshot.get("canonical_ready"),
            "canonical_ready_applicability": snapshot.get(
                "canonical_ready_applicability"
            ),
            "blockers": [],
            "warnings": [],
        },
        "source_decision": {
            "snapshot": snapshot,
        },
        "provenance": {
            "immutable": True,
            "source_files": {
                "multi_strategy_decision_snapshot": str(snapshot_path),
                "multi_strategy_lifecycle_signal": None,
            },
            "source_contract_versions": {
                "decision_snapshot_model": snapshot.get("model"),
                "decision_snapshot_schema_version": snapshot.get("schema_version"),
                "strategy_version": snapshot.get("strategy_version"),
                "structure_model": sp.get("model"),
                "structure_schema_version": sp.get("schema_version"),
            },
            "outcome_sources_read": False,
            "lifecycle_source_read": False,
            "p2_sources_read": False,
        },
    }
    packet["room_10pct"] = _sop_10pct(
        ready_for_sop, targets, market, entry
    )
    packet["sop_10pct_candidate"] = packet["room_10pct"][
        "sop_10pct_candidate"
    ]
    _assert_no_forbidden_decision_keys(packet)
    packet["provenance"]["packet_sha256"] = _canonical_hash(packet)
    return packet


def build_decision_packet(
    *, runtime_root: Path, signal_id: str
) -> dict[str, Any]:
    if str(signal_id).startswith("MSP-"):
        return build_msp_decision_packet(
            runtime_root=runtime_root,
            signal_id=signal_id,
        )

    ready_path = runtime_root / "paper/ready_feed.json"
    frozen_dir = runtime_root / "paper/frozen"
    ready = _find_ready_row(ready_path, signal_id)
    generation_id = (
        str(
            ready.get("generation_id")
            or ready.get("rearm_generation_id")
            or ""
        ).strip()
        or None
    )
    frozen_path, frozen = _find_frozen_snapshot(
        frozen_dir, signal_id, generation_id
    )

    decision_raw = (
        ready.get("ready_at")
        or ready.get("trigger_at")
        or _nested(ready, "structure_provenance", "decision_at")
    )
    decision_at = _parse_ts(decision_raw, "decision_at")
    trigger_at = ready.get("trigger_at") or _nested(
        ready, "structure_provenance", "entry_trigger_at"
    )
    entry = _float(ready.get("entry_reference"))
    invalid = _float(ready.get("invalid_below"))
    if entry is None or invalid is None:
        raise RuntimeError("ENTRY_OR_INVALIDATION_MISSING")
    targets = _target_rows(ready, frozen)
    macro, macro_source = _exact_macro(runtime_root, ready, decision_at)
    market = _market_payload(macro, macro_source)
    ex = (
        ready.get("ex_ante_features")
        if isinstance(ready.get("ex_ante_features"), Mapping)
        else {}
    )
    sp = (
        ready.get("structure_provenance")
        if isinstance(ready.get("structure_provenance"), Mapping)
        else {}
    )
    frozen_ladder = (
        frozen.get("p2_target_ladder")
        if isinstance(frozen.get("p2_target_ladder"), Mapping)
        else {}
    )
    target_profile = (
        frozen_ladder.get("target_profile")
        if isinstance(frozen_ladder.get("target_profile"), Mapping)
        else {}
    )

    packet = {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": DECISION_CLASS,
        "authority": {
            "read_only_consumer": True,
            "ready_owner": False,
            "entry_owner": False,
            "strategy_owner": False,
            "qualification_owner": False,
            "target_owner": False,
            "execution_effect": "NONE",
        },
        "identity": {
            "symbol": ready.get("symbol"),
            "signal_id": signal_id,
            "generation_id": generation_id,
            "detection_id": _detection_id(ready),
            "opportunity_id": ready.get("opportunity_id"),
            "plan_snapshot_id": ready.get("plan_snapshot_id"),
            "decision_at": _iso(decision_at),
            "trigger_at": trigger_at,
        },
        "state": {
            "lifecycle": ready.get("status") or ready.get("state"),
            "lane": ready.get("lane"),
            "strategy": _strategy_id(ready),
            "profile": target_profile.get("profile"),
        },
        "price": {
            "detection_price": _availability(
                None, None, status="NOT_AVAILABLE_EXACT_SOURCE"
            ),
            "current_price": _availability(
                None, None, status="NOT_AVAILABLE_IN_DECISION_PACKET"
            ),
            "entry_reference": entry,
            "entry_zone": ready.get("entry_zone") or frozen.get("entry_zone"),
        },
        "entry_quality": {
            "entry_model": ready.get("entry_type_source") or ready.get("entry_type"),
            "chase_pct": ex.get("local_chase_pct"),
            "chase_ceiling": ex.get("local_chase_limit_pct"),
            "retest_policy": None,
            "retest_policy_availability": "NOT_AVAILABLE_EXPLICIT_POLICY",
        },
        "structure": {
            "d1": {"availability": "NOT_AVAILABLE", "source": None},
            "h4": _tf_structure(ready, "4h"),
            "h1": _tf_structure(ready, "1h"),
            "m15": _tf_structure(ready, "15m"),
            "m5": _tf_structure(ready, "5m"),
            "ema13_state": {
                "availability": (
                    "AVAILABLE_PARTIAL"
                    if ex.get("ema13_hold_5m") is not None
                    or ex.get("ema13_hold_15m") is not None
                    else "NOT_AVAILABLE"
                ),
                "ema13_hold_5m": ex.get("ema13_hold_5m"),
                "ema13_hold_15m": ex.get("ema13_hold_15m"),
                "source": "ready.ex_ante_features",
            },
            "ema21_state": _availability(None, None),
            "ema50_state": _availability(None, None),
            "bos": {
                "at": sp.get("first_bos_at"),
                "price": sp.get("first_bos_price"),
                "level": sp.get("first_bos_level"),
                "timeframe": sp.get("first_bos_tf"),
                "event_id": sp.get("first_bos_event_id"),
            },
            "choch": {
                "at": sp.get("first_choch_at"),
                "price": sp.get("first_choch_price"),
                "level": sp.get("first_choch_level"),
                "timeframe": sp.get("first_choch_tf"),
                "event_id": sp.get("first_choch_event_id"),
            },
            "support": _active_zones(ready, "SUPPORT"),
            "resistance": _active_zones(ready, "RESISTANCE"),
        },
        "market": market,
        "flow": _flow_payload(ready),
        "risk": {
            "invalidation": invalid,
            "risk_pct": (
                ex.get("risk_pct")
                if ex.get("risk_pct") is not None
                else frozen_ladder.get("risk_pct")
            ),
            "room_state": ex.get("room_state")
            or _nested(ready, "support_resistance", "room_state"),
        },
        "targets": targets,
        "qualification": {
            "authoritative_ready": ready.get("canonical_ready") is True,
            "ready_source": "CANONICAL_V4_READY",
            "ready_owner_contract": ready.get("model"),
            "canonical_ready": ready.get("canonical_ready") is True,
            "canonical_ready_applicability": "APPLICABLE",
            "blockers": list(ready.get("blockers") or [])
            + list(_nested(ready, "generation_rearm", "blockers") or [])
            + list(
                _nested(ready, "generation_rearm", "safety_blockers") or []
            ),
            "warnings": list(
                _nested(ready, "generation_rearm", "warnings") or []
            ),
        },
        "source_decision": {
            "ready": ready,
            "frozen_pre_entry": frozen,
        },
        "provenance": {
            "immutable": True,
            "source_files": {
                "ready": str(ready_path),
                "frozen_pre_entry": str(frozen_path),
                "macro_exact_join": macro_source,
            },
            "source_contract_versions": {
                "ready_model": ready.get("model"),
                "ready_schema_version": ready.get("schema_version"),
                "strategy_version": ready.get("strategy_version"),
                "structure_model": sp.get("model"),
                "structure_schema_version": sp.get("schema_version"),
                "target_feature_model": _nested(
                    ready, "target_intelligence_v2_features", "model"
                ),
                "target_feature_schema_version": _nested(
                    ready,
                    "target_intelligence_v2_features",
                    "schema_version",
                ),
                "frozen_version": frozen.get("version"),
                "frozen_schema_version": frozen.get("schema_version"),
                "target_ladder_version": frozen_ladder.get("version"),
            },
            "outcome_sources_read": False,
            "p2_sources_read": False,
        },
    }
    packet["room_10pct"] = _sop_10pct(ready, targets, market, entry)
    packet["sop_10pct_candidate"] = packet["room_10pct"][
        "sop_10pct_candidate"
    ]
    _assert_no_forbidden_decision_keys(packet)
    packet["provenance"]["packet_sha256"] = _canonical_hash(packet)
    return packet


def _find_multi_strategy_signal(
    runtime_root: Path, signal_id: str
) -> tuple[Path | None, dict[str, Any] | None]:
    path = (
        runtime_root
        / "research/spot_v4_multi_strategy_paper_v1/signals"
        / f"{signal_id}.json"
    )
    if not path.is_file():
        return None, None
    raw = _load_json(path)
    return path, dict(raw) if isinstance(raw, Mapping) else None


def _find_frozen_by_signal(
    runtime_root: Path, signal_id: str
) -> tuple[Path | None, dict[str, Any] | None]:
    for path in sorted((runtime_root / "paper/frozen").glob("P4F-*.json")):
        raw = _load_json(path)
        if isinstance(raw, Mapping) and str(raw.get("signal_id") or "") == signal_id:
            return path, dict(raw)
    return None, None


def _settlement_for_frozen(
    runtime_root: Path, frozen: Mapping[str, Any] | None
) -> tuple[Path | None, dict[str, Any] | None]:
    if not frozen:
        return None, None
    snapshot_id = str(frozen.get("snapshot_id") or "")
    if not snapshot_id:
        return None, None
    path = runtime_root / "paper/settlements" / f"{snapshot_id}.json"
    if not path.is_file():
        return None, None
    raw = _load_json(path)
    return path, dict(raw) if isinstance(raw, Mapping) else None


def _tp_reached_from_first_hit(first_hit: Any) -> list[str]:
    if not isinstance(first_hit, Mapping):
        return []
    return sorted(
        [str(k) for k, v in first_hit.items() if v],
        key=lambda x: (
            int(x[2:]) if x.startswith("TP") and x[2:].isdigit() else 999
        ),
    )


def build_update_packet(
    *,
    runtime_root: Path,
    signal_id: str,
    decision_packet: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if decision_packet is not None:
        if decision_packet.get("packet_class") != DECISION_CLASS:
            raise RuntimeError("DECISION_PACKET_REQUIRED")
        if _nested(decision_packet, "identity", "signal_id") != signal_id:
            raise RuntimeError("DECISION_SIGNAL_ID_MISMATCH")

    signal_path, signal = _find_multi_strategy_signal(runtime_root, signal_id)
    frozen_path, frozen = _find_frozen_by_signal(runtime_root, signal_id)
    settlement_path, settlement = _settlement_for_frozen(runtime_root, frozen)

    observed_at = None
    current_structure = None
    current_blockers: list[Any] = []
    current_price = None
    high_since = None
    low_since = None
    mfe = None
    mae = None
    tp_reached: list[str] = []
    invalidation_hit = None
    lifecycle = None
    source_kind = "NO_POST_DECISION_SOURCE"

    if signal:
        source_kind = "MULTI_STRATEGY_SIGNAL_LIFECYCLE"
        observed_at = signal.get("observed_at")
        current_price = signal.get("current_price")
        high_since = signal.get("high_since_signal")
        low_since = signal.get("low_since_signal")
        mfe = signal.get("mfe_pct")
        mae = signal.get("mae_pct")
        tp_reached = _tp_reached_from_first_hit(signal.get("first_hit_at"))
        invalidation_hit = signal.get("invalid_at") is not None
        lifecycle = signal.get("state")
        current_structure = signal.get("structure_provenance")
        current_blockers = list(signal.get("blockers") or [])
    elif settlement:
        source_kind = "PAPER_SETTLEMENT"
        observed_at = settlement.get("evaluated_at")
        resolution = (
            settlement.get("canonical_resolution")
            if isinstance(settlement.get("canonical_resolution"), Mapping)
            else {}
        )
        lifecycle = settlement.get("state")
        invalidation_hit = resolution.get("state") == "STOP_FIRST"
        if resolution.get("state") == "TP1_FIRST":
            tp_reached = ["TP1"]
        highest = 0
        policies = (
            settlement.get("policies")
            if isinstance(settlement.get("policies"), Mapping)
            else {}
        )
        for policy in policies.values():
            if isinstance(policy, Mapping):
                runner = (
                    policy.get("runner")
                    if isinstance(policy.get("runner"), Mapping)
                    else {}
                )
                try:
                    highest = max(
                        highest, int(runner.get("highest_tp_reached") or 0)
                    )
                except (TypeError, ValueError):
                    pass
        if highest > 0:
            tp_reached = [f"TP{i}" for i in range(1, highest + 1)]

    packet = {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": UPDATE_CLASS,
        "authority": {
            "read_only_consumer": True,
            "canonical_mutation": False,
            "decision_feedback_allowed": False,
            "execution_effect": "NONE",
        },
        "identity": {
            "signal_id": signal_id,
            "symbol": _nested(decision_packet or {}, "identity", "symbol")
            or (signal or {}).get("symbol")
            or (frozen or {}).get("symbol"),
            "generation_id": _nested(
                decision_packet or {}, "identity", "generation_id"
            )
            or (signal or {}).get("generation_id")
            or (frozen or {}).get("generation_id"),
            "decision_packet_sha256": _nested(
                decision_packet or {}, "provenance", "packet_sha256"
            ),
        },
        "monitoring": {
            "observed_at": observed_at,
            "current_price": _availability(
                current_price, str(signal_path) if signal_path else None
            ),
            "high_since_signal": _availability(
                high_since, str(signal_path) if signal_path else None
            ),
            "low_since_signal": _availability(
                low_since, str(signal_path) if signal_path else None
            ),
            "mfe_pct": _availability(
                mfe, str(signal_path) if signal_path else None
            ),
            "mae_pct": _availability(
                mae, str(signal_path) if signal_path else None
            ),
            "tp_reached": tp_reached,
            "invalidation_hit": invalidation_hit,
            "current_structure": current_structure,
            "current_blockers": current_blockers,
            "lifecycle": lifecycle,
        },
        "provenance": {
            "source_kind": source_kind,
            "multi_strategy_signal": (
                str(signal_path) if signal_path else None
            ),
            "frozen_pre_entry": str(frozen_path) if frozen_path else None,
            "paper_settlement": (
                str(settlement_path) if settlement_path else None
            ),
            "can_feed_decision_packet": False,
            "p2_sources_read": False,
        },
    }
    packet["provenance"]["packet_sha256"] = _canonical_hash(packet)
    return packet


def build_sop_view(decision_packet: Mapping[str, Any]) -> dict[str, Any]:
    if decision_packet.get("packet_class") != DECISION_CLASS:
        raise RuntimeError("DECISION_PACKET_REQUIRED")
    room = (
        decision_packet.get("room_10pct")
        if isinstance(decision_packet.get("room_10pct"), Mapping)
        else {}
    )
    return {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": VIEW_CLASS,
        "authority": "PRESENTATION_ONLY",
        "signal_id": _nested(decision_packet, "identity", "signal_id"),
        "symbol": _nested(decision_packet, "identity", "symbol"),
        "lane": _nested(decision_packet, "state", "lane"),
        "strategy": _nested(decision_packet, "state", "strategy"),
        "profile": _nested(decision_packet, "state", "profile"),
        "entry_reference": _nested(
            decision_packet, "price", "entry_reference"
        ),
        "invalidation": _nested(decision_packet, "risk", "invalidation"),
        "targets": decision_packet.get("targets") or [],
        "sop_10pct_candidate": room.get("sop_10pct_candidate") is True,
        "checks": room.get("checks") or {},
        "not_candidate_reasons": room.get("not_candidate_reasons") or [],
        "telegram_send_allowed": False,
        "decision_packet_sha256": _nested(
            decision_packet, "provenance", "packet_sha256"
        ),
    }


def render_sop_text(view: Mapping[str, Any]) -> str:
    targets = (
        view.get("targets") if isinstance(view.get("targets"), list) else []
    )
    target_text = ", ".join(
        f"TP{t.get('level')}={t.get('price')} ({t.get('return_pct')}%)"
        for t in targets
        if isinstance(t, Mapping)
    )
    status = "YES" if view.get("sop_10pct_candidate") is True else "NO"
    reasons = ", ".join(view.get("not_candidate_reasons") or []) or "NONE"
    return (
        f"SOP ANALYSIS — {view.get('symbol')}\n"
        f"Signal: {view.get('signal_id')}\n"
        f"Lane/Strategy/Profile: {view.get('lane')} / "
        f"{view.get('strategy')} / {view.get('profile')}\n"
        f"Entry: {view.get('entry_reference')}\n"
        f"Invalidation: {view.get('invalidation')}\n"
        f"Targets: {target_text}\n"
        f"SOP_10PCT_CANDIDATE: {status}\n"
        f"Reasons: {reasons}\n"
        "Authority: PRESENTATION_ONLY / NO_READY_MUTATION / "
        "NO_TELEGRAM_SEND\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="BOTTRADE-SPOT SOP Analysis Packet V1"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    dec = sub.add_parser("decision")
    dec.add_argument("--runtime-root", type=Path, required=True)
    dec.add_argument("--signal-id", required=True)
    dec.add_argument("--output", type=Path, required=True)

    upd = sub.add_parser("update")
    upd.add_argument("--runtime-root", type=Path, required=True)
    upd.add_argument("--signal-id", required=True)
    upd.add_argument("--decision-packet", type=Path)
    upd.add_argument("--output", type=Path, required=True)

    view = sub.add_parser("view")
    view.add_argument("--decision-packet", type=Path, required=True)
    view.add_argument("--output-json", type=Path, required=True)
    view.add_argument("--output-text", type=Path, required=True)

    args = parser.parse_args()

    if args.command == "decision":
        payload = build_decision_packet(
            runtime_root=args.runtime_root, signal_id=args.signal_id
        )
        _atomic_json(args.output, payload)
        print(f"PACKET_CLASS={DECISION_CLASS}")
        print(f"SIGNAL_ID={args.signal_id}")
        print(f"PACKET_SHA256={payload['provenance']['packet_sha256']}")
        print("DECISION_PACKET_OUTCOME_LEAKAGE=0")
        print("EXECUTION_EFFECT=NONE")
    elif args.command == "update":
        decision = None
        if args.decision_packet:
            raw = _load_json(args.decision_packet)
            if not isinstance(raw, Mapping):
                raise RuntimeError("DECISION_PACKET_NOT_MAPPING")
            decision = raw
        payload = build_update_packet(
            runtime_root=args.runtime_root,
            signal_id=args.signal_id,
            decision_packet=decision,
        )
        _atomic_json(args.output, payload)
        print(f"PACKET_CLASS={UPDATE_CLASS}")
        print(f"SIGNAL_ID={args.signal_id}")
        print(f"PACKET_SHA256={payload['provenance']['packet_sha256']}")
        print("DECISION_FEEDBACK_ALLOWED=FALSE")
        print("EXECUTION_EFFECT=NONE")
    else:
        raw = _load_json(args.decision_packet)
        if not isinstance(raw, Mapping):
            raise RuntimeError("DECISION_PACKET_NOT_MAPPING")
        payload = build_sop_view(raw)
        _atomic_json(args.output_json, payload)
        _atomic_text(args.output_text, render_sop_text(payload))
        print(f"PACKET_CLASS={VIEW_CLASS}")
        print(
            "SOP_10PCT_CANDIDATE="
            + ("YES" if payload["sop_10pct_candidate"] else "NO")
        )
        print("TELEGRAM_SEND_ALLOWED=FALSE")
        print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
