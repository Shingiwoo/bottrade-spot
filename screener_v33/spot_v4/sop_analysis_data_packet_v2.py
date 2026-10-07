from __future__ import annotations

"""SOP Analysis Data Packet V2.

Data-only packet derived from SOP-ANALISIS-CRYPTO-v2.1.md.  The packet gathers
live/public evidence and supplemental Unified BS context, but it never turns
that evidence into a trade decision, READY plan, lifecycle mutation, or order.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SOP_ANALYSIS_DATA_PACKET_V2"
SCHEMA_VERSION = "2.2.0"
PACKET_CLASS = "SOP_V2_1_DATA_REQUIREMENTS_PACKET"
REQUIREMENTS_DOC = "SOP-ANALISIS-CRYPTO-v2.1.md"
REQUIREMENTS_DOC_DATE = "2026-09-30"

MOMENTUM_TIMEFRAMES = ("D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M")
MOMENTUM_REQUIRED_FIELDS = (
    "rsi14",
    "rsi_slope",
    "macd_line",
    "macd_signal",
    "macd_histogram",
    "macd_histogram_prev",
    "macd_histogram_slope",
    "macd_zero_line_state",
    "candle_closed",
)

SECTION_ORDER = (
    "market_regime",
    "candidate_stage_inputs",
    "fundamental_catalyst",
    "technical_smc",
    "relative_strength_vs_btc",
    "flow_positioning",
    "entry_quality_inputs",
    "astronacci_inputs",
    "astro_bazi",
    "magnitude_inputs",
    "hyper_pump_inputs",
    "target_inputs",
    "invalidation_inputs",
)

VALID_SECTION_STATUS = {
    "COMPLETE",
    "PARTIAL",
    "UNAVAILABLE",
    "REQUIRES_REASONING",
    "REQUIRES_EXTERNAL_VERIFICATION",
}

REQUIREMENTS_MANIFEST: dict[str, list[str]] = {
    "market_regime": [
        "BTCUSDT trend/structure/support-resistance",
        "ETHUSDT",
        "ETHBTC",
        "BTC.D",
        "USDT.D",
        "alt breadth",
        "macro/risk events",
    ],
    "candidate_stage_inputs": [
        "BASE/PRE-EXPANSION inputs",
        "EARLY EXPANSION inputs",
        "CONTINUATION inputs",
        "VERTICAL/PARABOLIC inputs",
        "EXHAUSTION/DISTRIBUTION inputs",
    ],
    "fundamental_catalyst": [
        "catalyst",
        "freshness",
        "token impact",
        "narrative/context",
    ],
    "technical_smc": [
        "D1",
        "12H",
        "8H",
        "6H",
        "4H",
        "1H",
        "15M",
        "5M",
        "HH/HL/LH/LL",
        "CHoCH/BOS inputs",
        "support/demand/resistance/supply inputs",
        "RSI14 + RSI slope per D1/12H/8H/6H/4H/1H/15M/5M",
        "MACD(12,26,9) line/signal/histogram/histogram slope per TF",
        "closed-candle momentum authority; live candle provisional only",
    ],
    "relative_strength_vs_btc": [
        "RS 1H",
        "RS 4H",
        "RS 24H",
        "BTC pullback reaction",
        "downside resilience",
    ],
    "flow_positioning": [
        "volume",
        "RVOL",
        "OI 1H",
        "OI 8H",
        "OI 24H",
        "OI since base inputs",
        "funding",
        "global long/short",
        "top trader accounts",
        "top trader positions",
        "taker flow",
        "spot vs futures",
        "order book",
    ],
    "entry_quality_inputs": [
        "aggressive/early inputs",
        "ideal entry inputs",
        "breakout inputs",
        "retest inputs",
        "chase threshold inputs",
    ],
    "astronacci_inputs": [
        "fib swing",
        "23.6",
        "38.2",
        "50",
        "61.8",
        "78.6",
        "extension 1.272",
        "extension 1.414",
        "extension 1.618",
        "extension 2.0",
        "fib time 5/8/13/21",
    ],
    "astro_bazi": [
        "current window",
        "main window",
        "peak window",
        "secondary window",
        "astro strength",
        "BaZi strength",
    ],
    "magnitude_inputs": [
        "normal +5-15%",
        "strong +15-30%",
        "major +30-50%",
        "extreme +50-100%",
        "parabolic +100-300%",
        "hyper +300-1000%",
        "LSK-class >1000%",
        "canonical pump anchor inputs",
        "historical room",
        "major supply",
    ],
    "hyper_pump_inputs": [
        "base accumulation",
        "OI reservoir",
        "RS",
        "volume expansion",
        "squeeze conditions",
        "phase inputs",
    ],
    "target_inputs": [
        "TP1 inputs",
        "TP2 inputs",
        "TP3 inputs",
        "extended target inputs",
        "continuation recheck inputs",
    ],
    "invalidation_inputs": [
        "micro",
        "15M",
        "1H",
        "4H",
    ],
}


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _canonical_hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _validate_supplemental_web_snapshot(snapshot: Mapping[str, Any]) -> None:
    if not snapshot:
        return
    ui = _mapping(snapshot.get("ui"))
    if ui.get("decision_authority") != "NONE":
        raise ValueError("SOP_DATA_PACKET_WEB_DECISION_AUTHORITY_INVALID")
    if ui.get("execution_effect") != "NONE":
        raise ValueError("SOP_DATA_PACKET_WEB_EXECUTION_EFFECT_INVALID")
    if ui.get("be_connected") is not False:
        raise ValueError("SOP_DATA_PACKET_WEB_BE_BOUNDARY_INVALID")


def _rows_for_symbol(source: Mapping[str, Any], key: str, symbol: str) -> list[dict[str, Any]]:
    rows = source.get(key)
    if not isinstance(rows, list):
        return []
    wanted = symbol.upper()
    return [
        deepcopy(dict(row))
        for row in rows
        if isinstance(row, Mapping) and str(row.get("symbol") or "").upper() == wanted
    ]


def extract_unified_bs_context(
    snapshot: Mapping[str, Any] | None,
    symbol: str,
) -> dict[str, Any]:
    """Bounded read-only Unified BS/VPS context. Never becomes decision authority."""
    if not snapshot:
        return {
            "status": "UNAVAILABLE",
            "role": "SUPPLEMENTAL_CONTEXT_ONLY",
            "symbol": symbol,
            "reason": "UNIFIED_BS_SNAPSHOT_NOT_AVAILABLE",
        }
    _validate_supplemental_web_snapshot(snapshot)
    source = deepcopy(dict(snapshot))
    movers = _mapping(source.get("market_movers"))
    window_matches: dict[str, dict[str, list[dict[str, Any]]]] = {}
    windows = movers.get("windows")
    if isinstance(windows, Mapping):
        for window, payload in windows.items():
            if not isinstance(payload, Mapping):
                continue
            selected: dict[str, list[dict[str, Any]]] = {"gainers": [], "losers": []}
            for side in ("gainers", "losers"):
                rows = payload.get(side)
                if isinstance(rows, list):
                    selected[side] = [
                        deepcopy(dict(row))
                        for row in rows
                        if isinstance(row, Mapping)
                        and str(row.get("symbol") or "").upper() == symbol.upper()
                    ]
            if selected["gainers"] or selected["losers"]:
                window_matches[str(window)] = selected
    return {
        "status": "COMPLETE",
        "role": "SUPPLEMENTAL_CONTEXT_ONLY",
        "symbol": symbol,
        "rotation_candidates": _rows_for_symbol(source, "rotation_candidates", symbol),
        "open_positions": _rows_for_symbol(source, "open_positions", symbol),
        "ready_pending_positions": _rows_for_symbol(source, "ready_pending_positions", symbol),
        "observation_monitoring": _rows_for_symbol(source, "observation_monitoring", symbol),
        "active_signals": _rows_for_symbol(source, "active_signals", symbol),
        "signal_history": _rows_for_symbol(source, "signal_history", symbol),
        "market_mover_windows": window_matches,
        "canonical_ready_count": source.get("canonical_ready_count"),
        "ui": deepcopy(dict(_mapping(source.get("ui")))),
    }



SONAR_SOURCE_KEYS = (
    "micro_sonar",
    "attention_sonar",
    "fast_strength",
    "major_mover_precursor",
    "fast_qualification",
    "entry_decision",
)

def _source_row(source: Mapping[str, Any] | None, symbol: str) -> dict[str, Any] | None:
    if not isinstance(source, Mapping):
        return None
    wanted = symbol.upper()
    rows = source.get("rows")
    if isinstance(rows, list):
        matches = [
            dict(row) for row in rows
            if isinstance(row, Mapping) and str(row.get("symbol") or "").upper() == wanted
        ]
        if matches:
            matches.sort(
                key=lambda row: str(
                    row.get("evaluated_at")
                    or row.get("observed_at")
                    or row.get("decision_at")
                    or row.get("last_evaluated_at")
                    or ""
                ),
                reverse=True,
            )
            return deepcopy(matches[0])
    for container_key in ("symbols", "by_symbol", "state", "contexts"):
        container = source.get(container_key)
        if isinstance(container, Mapping):
            row = container.get(wanted)
            if isinstance(row, Mapping):
                return deepcopy(dict(row))
    direct = source.get(wanted)
    if isinstance(direct, Mapping):
        return deepcopy(dict(direct))
    return None


def _validate_sonar_source(name: str, source: Mapping[str, Any] | None) -> None:
    if not source:
        return
    if source.get("decision_authority") not in (None, "NONE"):
        raise ValueError(f"SOP_DATA_PACKET_SONAR_AUTHORITY_INVALID:{name}")
    if source.get("execution_effect") not in (None, "NONE"):
        raise ValueError(f"SOP_DATA_PACKET_SONAR_EXECUTION_INVALID:{name}")
    for key in (
        "changes_admission",
        "changes_score",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
        "automatic_promotion",
    ):
        if source.get(key) is True:
            raise ValueError(f"SOP_DATA_PACKET_SONAR_MUTATION_INVALID:{name}:{key}")


def _event_rows(events: Any, symbol: str) -> list[dict[str, Any]]:
    if not isinstance(events, list):
        return []
    wanted = symbol.upper()
    out = [
        deepcopy(dict(row))
        for row in events
        if isinstance(row, Mapping)
        and str(row.get("symbol") or "").upper() == wanted
        and row.get("decision_authority") in (None, "NONE")
        and row.get("execution_effect") in (None, "NONE")
    ]
    out.sort(key=lambda row: str(row.get("observed_at") or row.get("evaluated_at") or ""))
    return out


def _unique_reason_codes(*rows: Mapping[str, Any] | None) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        for key in ("reason_codes", "evidence_flags", "new_trigger_keys"):
            values = row.get(key)
            if isinstance(values, list):
                for value in values:
                    text = str(value)
                    if text and text not in seen:
                        seen.add(text)
                        out.append(text)
    return out


def extract_sonar_handoff(
    *,
    symbol: str,
    sonar_sources: Mapping[str, Mapping[str, Any]] | None = None,
    sonar_events: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Project existing Sonar evidence into the analysis packet without re-detecting."""
    wanted = symbol.upper()
    sources = dict(sonar_sources or {})
    for name in SONAR_SOURCE_KEYS:
        _validate_sonar_source(name, _mapping(sources.get(name)))

    micro = _source_row(sources.get("micro_sonar"), wanted)
    attention = _source_row(sources.get("attention_sonar"), wanted)
    strength = _source_row(sources.get("fast_strength"), wanted)
    precursor = _source_row(sources.get("major_mover_precursor"), wanted)
    qualification = _source_row(sources.get("fast_qualification"), wanted)
    decision = _source_row(sources.get("entry_decision"), wanted)

    detected = any(row is not None for row in (micro, attention, strength, precursor, qualification, decision))
    if not detected:
        context = {
            "status": "UNAVAILABLE",
            "role": "SUPPLEMENTAL_CAUSAL_EVIDENCE_ONLY",
            "symbol": wanted,
            "detected": False,
            "reason": "SONAR_EVIDENCE_NOT_AVAILABLE_FOR_SYMBOL",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
        transition = {
            "status": "UNAVAILABLE",
            "role": "SUPPLEMENTAL_CAUSAL_EVIDENCE_ONLY",
            "symbol": wanted,
            "reason": "SONAR_TRANSITION_EVIDENCE_NOT_AVAILABLE",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
        return context, transition

    ds = _mapping((decision or {}).get("decision_snapshot"))
    rs = _mapping((decision or {}).get("relative_strength"))
    flow = _mapping((decision or {}).get("flow"))
    structure15 = _mapping((decision or {}).get("structure_15m"))
    execution5 = _mapping((decision or {}).get("execution_5m"))
    setup1h = _mapping((decision or {}).get("setup_1h"))
    resistance = _mapping(_mapping((decision or {}).get("support_resistance")).get("fast_resistance_authority"))
    target = _mapping((decision or {}).get("target_feasibility"))
    sonar_d = _mapping((decision or {}).get("sonar_context"))
    fast_d = _mapping((decision or {}).get("fast_strength_context"))
    persistence = _mapping((micro or {}).get("persistence_5m"))

    source_freshness: dict[str, Any] = {}
    for name, source in sources.items():
        if not isinstance(source, Mapping):
            continue
        row = _source_row(source, wanted)
        source_freshness[name] = {
            "source_model": source.get("model"),
            "schema_version": source.get("schema_version"),
            "source_evaluated_at": source.get("evaluated_at"),
            "row_observed_at": (
                row.get("evaluated_at") or row.get("observed_at") or row.get("last_evaluated_at")
                if isinstance(row, Mapping) else None
            ),
        }

    reason_codes = _unique_reason_codes(micro, attention, strength, precursor, qualification, decision)
    full_decision_detail = bool(
        decision
        and any(
            isinstance(decision.get(key), Mapping)
            for key in ("decision_snapshot", "relative_strength", "flow", "structure_15m", "execution_5m")
        )
    )
    context = {
        "status": "COMPLETE" if full_decision_detail and strength else "PARTIAL",
        "role": "SUPPLEMENTAL_CAUSAL_EVIDENCE_ONLY",
        "symbol": wanted,
        "detected": True,
        "sonar_state": sonar_d.get("sonar_state") or (attention or {}).get("sonar_state"),
        "micro_state": sonar_d.get("micro_state") or (micro or {}).get("micro_state") or (strength or {}).get("micro_state"),
        "activity_state": sonar_d.get("activity_state") or (attention or {}).get("activity_state") or (strength or {}).get("activity_state"),
        "candidate_stage": (decision or {}).get("candidate_stage") or (qualification or {}).get("candidate_stage"),
        "decision_lane": (decision or {}).get("decision_lane"),
        "qualification_status": (decision or {}).get("qualification_status") or (qualification or {}).get("qualification_status"),
        "decision_action": (decision or {}).get("action"),
        "actionable_entry_shadow": (decision or {}).get("actionable_entry_shadow"),
        "fast_strength_active": fast_d.get("active") if fast_d else (strength or {}).get("active"),
        "fast_strength_episode_id": (decision or {}).get("fast_strength_episode_id") or (strength or {}).get("episode_id"),
        "ingress_path": fast_d.get("ingress_path") or (strength or {}).get("ingress_path"),
        "evidence_flags": deepcopy((attention or {}).get("evidence_flags") or (micro or {}).get("evidence_flags") or []),
        "persistence_5m": deepcopy(dict(persistence)) if persistence else None,
        "breakout_5m": ds.get("breakout_5m"),
        "breakout_15m": ds.get("breakout_15m"),
        "breakout_1h": ds.get("breakout_1h"),
        "reclaim_5m": ds.get("reclaim_5m"),
        "micro_higher_low_5m": ds.get("micro_higher_low_5m"),
        "structure_15m_pass": structure15.get("pass"),
        "execution_5m_pass": execution5.get("pass"),
        "setup_1h_pass": setup1h.get("pass"),
        "flow_pass": flow.get("pass"),
        "rs_15m": rs.get("rs_15m_vs_btc_pp"),
        "rs_1h": rs.get("rs_1h_vs_btc_pp"),
        "rs_4h": rs.get("rs_4h_vs_btc_pp"),
        "rs_slope_15m": rs.get("rs_slope_15m_pp"),
        "rs_slope_1h": rs.get("rs_slope_1h_pp"),
        "resistance_state": resistance.get("state"),
        "resistance_gate_pass": resistance.get("gate_pass"),
        "target_edge": target.get("target_edge_pct"),
        "chase_state": _mapping((decision or {}).get("extension")).get("chase"),
        "reason_codes": reason_codes,
        "source_freshness": source_freshness,
        "source_identity": {
            "opportunity_id": (attention or {}).get("opportunity_id"),
            "fast_strength_episode_id": (decision or {}).get("fast_strength_episode_id") or (strength or {}).get("episode_id"),
            "decision_id": (decision or {}).get("decision_id"),
            "decision_at": (decision or {}).get("decision_at"),
        },
        "raw_evidence": {
            "micro_sonar": deepcopy(micro),
            "attention_sonar": deepcopy(attention),
            "fast_strength": deepcopy(strength),
            "major_mover_precursor": deepcopy(precursor),
            "fast_qualification": deepcopy(qualification),
            "entry_decision": deepcopy(decision),
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "reasoning_required": True,
    }

    events_map = dict(sonar_events or {})
    attention_events = _event_rows(events_map.get("attention_sonar"), wanted)
    state_events = [
        row for row in attention_events
        if row.get("sonar_state") is not None
    ]
    current_state = context.get("sonar_state")
    previous_state = None
    state_changed_at = None
    for row in reversed(state_events):
        event_state = row.get("sonar_state")
        if current_state is None:
            current_state = event_state
            state_changed_at = row.get("observed_at")
            continue
        if event_state != current_state:
            previous_state = event_state
            break
    if state_events and state_changed_at is None:
        for row in reversed(state_events):
            if row.get("sonar_state") == current_state:
                state_changed_at = row.get("observed_at")
                break

    decision_events = _event_rows(events_map.get("entry_decision"), wanted)
    previous_action = None
    decision_changed_at = None
    if decision_events:
        last = decision_events[-1]
        previous_action = last.get("from")
        decision_changed_at = last.get("observed_at")

    lane = str(context.get("decision_lane") or "").upper()
    activity = str(context.get("activity_state") or "").upper()
    sonar_state_text = str(current_state or "").upper()
    reasons_upper = {str(x).upper() for x in reason_codes}
    reaccel = (
        lane == "REACCEL"
        or "REACCEL" in activity
        or any("REACCEL" in x for x in reasons_upper)
    )
    second_leg = lane == "SECOND_LEG" or "SECOND_LEG" in activity
    new_ignition = sonar_state_text == "IGNITION" and previous_state != current_state

    transition = {
        "status": "COMPLETE" if (attention_events or decision_events or strength) else "PARTIAL",
        "role": "SUPPLEMENTAL_CAUSAL_EVIDENCE_ONLY",
        "symbol": wanted,
        "previous_state": previous_state,
        "current_state": current_state,
        "state_changed_at": state_changed_at,
        "previous_decision_action": previous_action,
        "current_decision_action": context.get("decision_action"),
        "decision_changed_at": decision_changed_at,
        "episode_id": (decision or {}).get("fast_strength_episode_id") or (strength or {}).get("episode_id"),
        "episode_seq": (strength or {}).get("episode_seq") or fast_d.get("episode_seq"),
        "episode_started_at": (strength or {}).get("episode_started_at") or fast_d.get("episode_started_at"),
        "new_ignition_detected": bool(new_ignition),
        "reacceleration_detected": bool(reaccel),
        "second_leg_detected": bool(second_leg),
        "reset_revalidation_required": bool(new_ignition or reaccel or second_leg),
        "transition_basis": "PERSISTED_CAUSAL_SOURCE_STATE_AND_EVENT_SEQUENCE",
        "transition_evidence": {
            "attention_events_tail": deepcopy(attention_events[-10:]),
            "entry_decision_events_tail": deepcopy(decision_events[-10:]),
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "reasoning_required": True,
    }
    return context, transition

def _section_status(section: Any) -> str:
    if not isinstance(section, Mapping):
        return "UNAVAILABLE"
    value = str(section.get("status") or "").upper()
    return value if value in VALID_SECTION_STATUS else "PARTIAL"


def build_packet(
    *,
    symbol: str,
    live_data: Mapping[str, Any],
    web_snapshot: Mapping[str, Any] | None = None,
    generated_at: str | None = None,
    generated_at_wib: str | None = None,
    source_errors: list[Mapping[str, Any]] | None = None,
    sonar_sources: Mapping[str, Mapping[str, Any]] | None = None,
    sonar_events: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> dict[str, Any]:
    wanted = str(symbol or "").upper().strip()
    if not wanted:
        raise ValueError("SOP_DATA_PACKET_SYMBOL_REQUIRED")

    missing_sections = [key for key in SECTION_ORDER if not isinstance(live_data.get(key), Mapping)]
    if missing_sections:
        raise ValueError("SOP_DATA_PACKET_REQUIRED_SECTIONS_MISSING:" + ",".join(missing_sections))

    section_status = {key: _section_status(live_data.get(key)) for key in SECTION_ORDER}
    incomplete = [key for key, status in section_status.items() if status != "COMPLETE"]
    supplemental = extract_unified_bs_context(web_snapshot, wanted)
    sonar_context, sonar_transition = extract_sonar_handoff(
        symbol=wanted,
        sonar_sources=sonar_sources,
        sonar_events=sonar_events,
    )

    packet: dict[str, Any] = {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": PACKET_CLASS,
        "symbol": wanted,
        "generated_at": generated_at or _iso_now(),
        "generated_at_wib": generated_at_wib,
        "requirements": {
            "document": REQUIREMENTS_DOC,
            "document_date": REQUIREMENTS_DOC_DATE,
            "derivation": "DIRECT_FROM_CANONICAL_SOP_V2_1_AND_30_SEP_SONAR_HANDOFF_ADDENDUM",
            "section_order": list(SECTION_ORDER),
            "manifest": deepcopy(REQUIREMENTS_MANIFEST),
        },
        "authority": {
            "read_only": True,
            "data_only": True,
            "reasoning_authority": "ASSISTANT",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "changes_bs_decision": False,
            "changes_canonical_ready": False,
            "changes_signal_lifecycle": False,
            "changes_paper_execution": False,
            "changes_be": False,
            "changes_live_order": False,
            "runtime_market_fetch_allowed": True,
            "decision_feedback_allowed": False,
        },
        "source_policy": {
            "primary_live_market_source": "BINANCE_PUBLIC_SPOT_AND_USDM_FUTURES",
            "public_market_context_source": "COINGECKO_GLOBAL_WHEN_AVAILABLE",
            "unified_bs_role": "SUPPLEMENTAL_CONTEXT_ONLY",
            "external_research_role": "MACRO_CATALYST_ASTRO_BAZI_VERIFICATION",
            "missing_data_rule": "EXPLICIT_UNAVAILABLE_OR_EXTERNAL_VERIFICATION_REQUIRED_NEVER_INFER",
            "all_operational_times": "WIB",
        },
        "market_regime": deepcopy(dict(live_data["market_regime"])),
        "candidate_stage_inputs": deepcopy(dict(live_data["candidate_stage_inputs"])),
        "fundamental_catalyst": deepcopy(dict(live_data["fundamental_catalyst"])),
        "technical_smc": deepcopy(dict(live_data["technical_smc"])),
        "relative_strength_vs_btc": deepcopy(dict(live_data["relative_strength_vs_btc"])),
        "flow_positioning": deepcopy(dict(live_data["flow_positioning"])),
        "entry_quality_inputs": deepcopy(dict(live_data["entry_quality_inputs"])),
        "astronacci_inputs": deepcopy(dict(live_data["astronacci_inputs"])),
        "astro_bazi": deepcopy(dict(live_data["astro_bazi"])),
        "magnitude_inputs": deepcopy(dict(live_data["magnitude_inputs"])),
        "hyper_pump_inputs": deepcopy(dict(live_data["hyper_pump_inputs"])),
        "target_inputs": deepcopy(dict(live_data["target_inputs"])),
        "invalidation_inputs": deepcopy(dict(live_data["invalidation_inputs"])),
        "unified_bs_context": supplemental,
        "sonar_context": sonar_context,
        "sonar_transition": sonar_transition,
        "completeness": {
            "section_status": section_status,
            "complete_count": sum(1 for x in section_status.values() if x == "COMPLETE"),
            "total_count": len(SECTION_ORDER),
            "incomplete_or_external_sections": incomplete,
            "analysis_ready": all(
                section_status[key] in {"COMPLETE", "PARTIAL"}
                for key in (
                    "market_regime",
                    "technical_smc",
                    "relative_strength_vs_btc",
                    "flow_positioning",
                    "entry_quality_inputs",
                    "target_inputs",
                    "invalidation_inputs",
                )
            ),
        },
        "external_enrichment_requests": [
            {
                "section": "market_regime.macro",
                "reason": "LIVE_MACRO_AND_RISK_EVENT_CONTEXT_REQUIRES_PUBLIC_RESEARCH",
            },
            {
                "section": "fundamental_catalyst",
                "reason": "FRESH_CATALYST_AND_TOKEN_IMPACT_REQUIRE_PUBLIC_RESEARCH",
            },
            {
                "section": "astro_bazi",
                "reason": "EXACT_ASTRO_BAZI_CLAIMS_REQUIRE_EXTERNAL_VERIFICATION",
            },
        ],
        "source_errors": [deepcopy(dict(x)) for x in (source_errors or []) if isinstance(x, Mapping)],
        "provenance": {
            "source_contract": MODEL,
            "requirements_document": REQUIREMENTS_DOC,
            "web_snapshot_sha256": _canonical_hash(web_snapshot) if web_snapshot else None,
            "consumer_can_mutate_source": False,
            "decision_feedback_allowed": False,
        },
    }
    packet["provenance"]["packet_sha256"] = _canonical_hash(packet)
    return packet


def validate_packet(packet: Mapping[str, Any]) -> None:
    if packet.get("packet_version") != MODEL:
        raise ValueError("SOP_DATA_PACKET_VERSION_INVALID")
    if packet.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("SOP_DATA_PACKET_SCHEMA_VERSION_INVALID")
    if packet.get("packet_class") != PACKET_CLASS:
        raise ValueError("SOP_DATA_PACKET_CLASS_INVALID")
    authority = _mapping(packet.get("authority"))
    if authority.get("read_only") is not True or authority.get("data_only") is not True:
        raise ValueError("SOP_DATA_PACKET_READ_ONLY_INVALID")
    if authority.get("decision_authority") != "NONE":
        raise ValueError("SOP_DATA_PACKET_DECISION_AUTHORITY_INVALID")
    if authority.get("execution_effect") != "NONE":
        raise ValueError("SOP_DATA_PACKET_EXECUTION_EFFECT_INVALID")
    for key in SECTION_ORDER:
        if not isinstance(packet.get(key), Mapping):
            raise ValueError(f"SOP_DATA_PACKET_SECTION_INVALID:{key}")

    technical = _mapping(packet.get("technical_smc"))
    momentum = technical.get("momentum")
    if not isinstance(momentum, Mapping):
        raise ValueError("SOP_DATA_PACKET_MOMENTUM_MISSING")
    if technical.get("momentum_status") not in {"COMPLETE", "MOMENTUM_DATA_PARTIAL"}:
        raise ValueError("SOP_DATA_PACKET_MOMENTUM_STATUS_INVALID")
    contract = _mapping(technical.get("momentum_contract"))
    if contract.get("closed_candle_authority") is not True:
        raise ValueError("SOP_DATA_PACKET_MOMENTUM_CLOSED_CANDLE_AUTHORITY_INVALID")
    if contract.get("all_timeframes_must_agree") is not False:
        raise ValueError("SOP_DATA_PACKET_MOMENTUM_ALL_GREEN_RULE_FORBIDDEN")
    if contract.get("decision_authority") != "NONE" or contract.get("execution_effect") != "NONE":
        raise ValueError("SOP_DATA_PACKET_MOMENTUM_AUTHORITY_INVALID")
    for tf in MOMENTUM_TIMEFRAMES:
        row = momentum.get(tf)
        if not isinstance(row, Mapping):
            raise ValueError(f"SOP_DATA_PACKET_MOMENTUM_TF_MISSING:{tf}")
        for field in MOMENTUM_REQUIRED_FIELDS:
            if field not in row:
                raise ValueError(f"SOP_DATA_PACKET_MOMENTUM_FIELD_MISSING:{tf}:{field}")
        if row.get("status") == "COMPLETE" and row.get("candle_closed") is not True:
            raise ValueError(f"SOP_DATA_PACKET_MOMENTUM_COMPLETE_NOT_CLOSED:{tf}")

    for key in ("sonar_context", "sonar_transition"):
        block = _mapping(packet.get(key))
        if not block:
            raise ValueError(f"SOP_DATA_PACKET_SONAR_BLOCK_INVALID:{key}")
        if block.get("decision_authority") != "NONE":
            raise ValueError(f"SOP_DATA_PACKET_SONAR_BLOCK_AUTHORITY_INVALID:{key}")
        if block.get("execution_effect") != "NONE":
            raise ValueError(f"SOP_DATA_PACKET_SONAR_BLOCK_EXECUTION_INVALID:{key}")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PACKET_CLASS",
    "REQUIREMENTS_DOC",
    "REQUIREMENTS_MANIFEST",
    "SECTION_ORDER",
    "MOMENTUM_TIMEFRAMES",
    "MOMENTUM_REQUIRED_FIELDS",
    "build_packet",
    "extract_unified_bs_context",
    "extract_sonar_handoff",
    "validate_packet",
]
