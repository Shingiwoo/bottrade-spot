from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

MODEL = "SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1"
SCHEMA_VERSION = "1.1.0"


class FocusedPositionDetailError(ValueError):
    pass


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        return None
    return stamp.astimezone(timezone.utc)


def _age_seconds(value: Any, now: datetime) -> float | None:
    stamp = _parse_time(value)
    if stamp is None:
        return None
    return round(max(0.0, (now - stamp).total_seconds()), 3)


def _continuation_state(internal_state: str | None) -> str:
    state = str(internal_state or "")
    if state in {"SECOND_IGNITION_ACTIVE", "CONTINUATION_ACTIVE"}:
        return "ACTIVE"
    if state in {"SECOND_IGNITION_READY", "CONTINUATION_READY"}:
        return "READY"
    if state in {"HOLD_STALLED", "HOLD_HEALTHY", "PROFIT_PROTECTION"}:
        return "STALLED" if state == "HOLD_STALLED" else "ACTIVE"
    if state in {"HOLD_DEGRADED", "EXIT_WARNING", "INVALID", "DATA_STALE"}:
        return "FAILED"
    return "UNAVAILABLE"


def _second_ignition_state(internal_state: str | None) -> str:
    state = str(internal_state or "")
    if state == "SECOND_IGNITION_ACTIVE":
        return "ACTIVE"
    if state == "SECOND_IGNITION_READY":
        return "READY"
    return "NOT_CONFIRMED"


def _rotation_eligibility(internal_state: str | None) -> str:
    state = str(internal_state or "")
    if state in {"INVALID", "EXIT_WARNING"}:
        return "YES"
    if state in {"HOLD_DEGRADED", "HOLD_STALLED", "PROFIT_PROTECTION", "DATA_STALE"}:
        return "WATCH"
    return "NO"


def _decision_trace(internal_state: str | None, reason_codes: list[str]) -> list[str]:
    state = str(internal_state or "")
    mapping = {
        "HOLD_HEALTHY": [
            "healthy pullback / thesis intact",
            "structure belum terkonfirmasi rusak",
            "HOLD shadow; belum exit",
        ],
        "HOLD_STALLED": [
            "progress terbatas",
            "thesis belum invalid",
            "WATCH shadow; tunggu reacceleration atau degradation",
        ],
        "HOLD_DEGRADED": [
            "structure / RS mulai melemah",
            "belum cukup untuk hard invalidation",
            "WATCH shadow; butuh reclaim atau konfirmasi failure",
        ],
        "CONTINUATION_READY": [
            "structure accepted",
            "continuation evidence membaik",
            "HOLD shadow; ignition belum aktif",
        ],
        "CONTINUATION_ACTIVE": [
            "structure accepted",
            "continuation aktif",
            "HOLD shadow; monitor target path",
        ],
        "SECOND_IGNITION_READY": [
            "continuation confluence tersedia",
            "second ignition belum aktif",
            "WATCH shadow; tunggu reacceleration",
        ],
        "SECOND_IGNITION_ACTIVE": [
            "reacceleration terkonfirmasi oleh shadow engine",
            "second ignition aktif",
            "EXTEND shadow; bukan order instruction",
        ],
        "PROFIT_PROTECTION": [
            "move besar / giveback risk terdeteksi",
            "HTF belum otomatis invalid",
            "PROTECT shadow; bukan auto-exit",
        ],
        "EXIT_WARNING": [
            "multi-factor degradation terdeteksi",
            "exit evidence shadow menguat",
            "EXIT WARN shadow; keputusan tetap manual",
        ],
        "INVALID": [
            "hard invalidation / thesis failure terdeteksi",
            "state shadow INVALID",
            "EXIT shadow; tidak mengirim order",
        ],
        "DATA_STALE": [
            "evidence utama stale",
            "aggressive state diblok",
            "WATCH shadow sampai data fresh",
        ],
    }
    if state in mapping:
        return mapping[state]
    if reason_codes:
        return [str(code).replace("_", " ") for code in reason_codes[:3]]
    return ["shadow evidence masih warming up"]


def _target_path(position: Mapping[str, Any]) -> list[dict[str, Any]]:
    entry = _float(position.get("actual_entry"))
    targets = position.get("targets")
    if not isinstance(targets, list):
        return []
    out = []
    for index, value in enumerate(targets, 1):
        price = _float(value)
        if price is None or price <= 0:
            continue
        pct = ((price / entry - 1.0) * 100.0) if entry and entry > 0 else None
        out.append({
            "checkpoint": f"TP{index}",
            "price": price,
            "pct_from_actual_entry": round(pct, 6) if pct is not None else None,
            "provenance": "ADVISORY_CHECKPOINT",
        })
    return out


def _freshness(packet: Mapping[str, Any], position: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    market_price = _mapping(packet.get("market_price"))
    bs_context = _mapping(packet.get("bs_context"))
    opportunity = _mapping(bs_context.get("opportunity"))
    market_context = _mapping(bs_context.get("market_context"))
    qualification = _mapping(bs_context.get("qualification"))
    sonar = _mapping(packet.get("sonar"))
    macro = _mapping(packet.get("market_reference"))
    external = _mapping(packet.get("external_intelligence"))

    bs_ages = [
        _float(source.get("age_seconds"))
        for source in (opportunity, market_context, qualification)
    ]
    bs_ages = [age for age in bs_ages if age is not None]

    return {
        "registry_timestamp": position.get("updated_at") or position.get("created_at"),
        "registry_age_seconds": _age_seconds(position.get("updated_at") or position.get("created_at"), now),
        "market_price_status": market_price.get("status"),
        "market_price_age_seconds": _float(market_price.get("age_seconds")),
        "bs_snapshot_age_seconds": max(bs_ages) if bs_ages else None,
        "sonar_status": sonar.get("status"),
        "sonar_age_seconds": _float(sonar.get("age_seconds")),
        "macro_status": macro.get("status"),
        "macro_age_seconds": _float(macro.get("age_seconds")),
        "external_intelligence_status": external.get("status"),
        "external_intelligence_age_seconds": _float(external.get("age_seconds")),
    }


def build_focused_position_detail(
    *,
    position: Mapping[str, Any],
    packet: Mapping[str, Any],
    compact_shadow: Mapping[str, Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

    if packet.get("state_engine_shadow_only") is not True:
        raise FocusedPositionDetailError("DETAIL_PACKET_NOT_SHADOW_ONLY")
    if packet.get("decision_authority") != "NONE_CANONICAL":
        raise FocusedPositionDetailError("DETAIL_PACKET_AUTHORITY_INVALID")
    if packet.get("execution_effect") != "NONE":
        raise FocusedPositionDetailError("DETAIL_PACKET_EXECUTION_EFFECT_INVALID")
    for key in ("ready_mutation", "paper_mutation", "be_mutation", "live_order_change"):
        if packet.get(key) is not False:
            raise FocusedPositionDetailError(f"DETAIL_PACKET_{key.upper()}_INVALID")

    truth = _mapping(packet.get("position_truth"))
    watch_evidence = _mapping(packet.get("watch_evidence"))
    state_shadow = _mapping(packet.get("state_shadow"))
    features = _mapping(state_shadow.get("features"))
    structure_1h = _mapping(features.get("structure_1h_shadow_proxy"))
    pullback_15m = _mapping(features.get("pullback_15m_shadow_proxy"))
    flow_5m = _mapping(features.get("immediate_flow_5m"))
    rs = _mapping(features.get("relative_strength"))
    sonar_features = _mapping(features.get("internal_sonar"))
    protection = _mapping(features.get("profit_protection"))

    market_reference = _mapping(packet.get("market_reference"))
    market_data = _mapping(market_reference.get("data"))
    btc = _mapping(market_data.get("btc"))
    usdt_d = _mapping(market_data.get("usdt_d"))

    sonar_source = _mapping(packet.get("sonar"))
    sonar_data = _mapping(sonar_source.get("data"))
    sonar_source_features = _mapping(sonar_data.get("features"))

    internal_state = str(state_shadow.get("state") or "")
    reason_codes = [str(x) for x in list(state_shadow.get("reason_codes") or [])[:8]]
    ui_state = str(compact_shadow.get("ui_state_shadow") or "WATCH")

    position_age = _mapping(truth.get("position_age"))
    target_path = _target_path(position)

    next_ignition_level = (
        sonar_data.get("next_ignition_level")
        or sonar_data.get("trigger_price")
        or sonar_source_features.get("next_ignition_level")
        or sonar_source_features.get("trigger_price")
    )

    warning_level = (
        "EXIT" if internal_state == "INVALID"
        else "EXIT_WARN" if internal_state == "EXIT_WARNING"
        else "PROTECT" if internal_state == "PROFIT_PROTECTION"
        else "WATCH" if internal_state in {"HOLD_DEGRADED", "HOLD_STALLED", "DATA_STALE"}
        else "NONE"
    )

    hard_invalidation = (
        truth.get("user_invalidation")
        if truth.get("user_invalidation") is not None
        else position.get("initial_invalidation")
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "FRESH" if packet.get("data_quality") != "DATA_STALE" else "STALE",
        "built_at": packet.get("built_at"),
        "focused_position_id": position.get("focused_position_id"),
        "symbol": position.get("symbol"),
        "position_type": position.get("position_type"),
        "mode": position.get("mode"),
        "shadow_only": True,
        "automatic_promotion": False,
        "deep_evidence_loaded": True,
        "deep_evidence_scope": "BOUNDED_DERIVED_DETAIL",
        "raw_candles_returned": False,
        "browser_binance_connections": 0,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "canonical_ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "decision": {
            "ui_state_shadow": ui_state,
            "internal_state": internal_state or None,
            "confidence": state_shadow.get("confidence"),
            "intelligence_summary": compact_shadow.get("intelligence_summary"),
            "reason_codes": reason_codes,
            "trace": _decision_trace(internal_state, reason_codes),
        },
        "watch_evidence": dict(watch_evidence) if position.get("position_type") == "WATCH_ONLY" else None,
        "holder_lifecycle_applicable": position.get("position_type") != "WATCH_ONLY",
        "current_position": {
            "actual_entry": position.get("actual_entry"),
            "entry_at": position.get("entry_at"),
            "current_price": (
                _mapping(watch_evidence.get("market_price")).get("price")
                if position.get("position_type") == "WATCH_ONLY"
                else truth.get("current_price")
            ),
            "current_return_pct": truth.get("current_return_pct"),
            "mfe_pct": truth.get("mfe_pct"),
            "mae_pct": truth.get("mae_pct"),
            "peak_price": truth.get("peak_price"),
            "peak_at": truth.get("peak_at"),
            "trough_price": truth.get("trough_price"),
            "profit_giveback_pp": truth.get("profit_giveback_pp"),
            "age_seconds": position_age.get("seconds"),
            "age_hours": position_age.get("hours"),
            "quantity": position.get("quantity"),
            "unrealized_pnl_quote": truth.get("unrealized_pnl_quote"),
        },
        "position_health": {
            "setup_1h": structure_1h.get("state"),
            "pullback_15m": pullback_15m.get("state"),
            "immediate_flow_5m": flow_5m.get("state"),
            "flow_3bar_return_pct": flow_5m.get("ret_3bar_pct"),
            "flow_volume_ratio": flow_5m.get("volume_ratio_recent3_vs_prior6"),
            "rs_state_15m": rs.get("state_15m"),
            "rs_state_1h": rs.get("state_1h"),
            "rs_coin_vs_btc_15m_pp": rs.get("coin_vs_btc_15m_pp"),
            "rs_delta_15m_pp": rs.get("delta_15m_pp"),
            "rs_stable_or_improving": rs.get("stable_or_improving"),
            "btc_context": {
                "stress_state": btc.get("stress_state"),
                "ret_15m_pct": btc.get("ret_15m_pct"),
                "ret_1h_pct": btc.get("ret_1h_pct"),
                "ret_4h_pct": btc.get("ret_4h_pct"),
            },
            "usdt_d_context": {
                "available": usdt_d.get("available"),
                "pct": usdt_d.get("pct"),
                "transition_state": usdt_d.get("transition_state"),
                "sample_at": usdt_d.get("sample_at"),
            },
        },
        "sonar": {
            "source_status": sonar_source.get("status"),
            "internal_state": sonar_features.get("current_state"),
            "pulse_count": sonar_features.get("current_pulse_count"),
            "prior_state": sonar_features.get("prior_state"),
            "prior_pulse_count": sonar_features.get("prior_pulse_count"),
            "supportive": sonar_features.get("supportive"),
            "reacceleration": sonar_features.get("reacceleration"),
            "major_mover_candidate": sonar_features.get("major_mover_candidate"),
            "score": sonar_data.get("score") or sonar_data.get("sonar_score"),
            "recent_peak_state": sonar_data.get("recent_peak_state"),
            "motion_lane": sonar_data.get("motion_lane"),
            "activity_state": sonar_data.get("activity_state"),
            "micro_acceleration": sonar_data.get("micro_acceleration"),
            "buy_sell_dominance": sonar_data.get("buy_sell_dominance"),
            "alerts_per_hour": sonar_data.get("alerts_per_hour"),
        },
        "continuation": {
            "state": _continuation_state(internal_state),
            "next_ignition_level": _float(next_ignition_level),
            "second_ignition_state": _second_ignition_state(internal_state),
        },
        "target_path": target_path,
        "protection_exit": {
            "profit_protection_state": (
                "ACTIVE" if internal_state == "PROFIT_PROTECTION"
                else "RISK_PRESENT" if protection.get("giveback_risk")
                else "INACTIVE"
            ),
            "warning_level": warning_level,
            "hard_invalidation": hard_invalidation,
            "exit_evidence": reason_codes,
            "rotation_eligibility": _rotation_eligibility(internal_state),
            "rotation_authority": "SHADOW_ADVISORY_ONLY",
        },
        "freshness": _freshness(packet, position, now),
        "provenance": {
            "registry_created_at": position.get("created_at"),
            "registry_updated_at": position.get("updated_at"),
            "evidence_model": packet.get("model"),
            "state_model": state_shadow.get("model"),
            "truth_model": truth.get("truth_model"),
            "source_summary": list(packet.get("source_summary") or []),
            "target_provenance": (
                "ADVISORY_CHECKPOINT" if target_path else "NONE"
            ),
        },
    }


__all__ = [
    "FocusedPositionDetailError",
    "MODEL",
    "SCHEMA_VERSION",
    "build_focused_position_detail",
]
