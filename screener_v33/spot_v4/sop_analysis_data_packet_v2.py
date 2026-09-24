from __future__ import annotations

"""SOP Analysis Data Packet V2.

Data-only packet derived from SOP-ANALISIS-CRYPTO-v2.0.md.  The packet gathers
live/public evidence and supplemental Unified BS context, but it never turns
that evidence into a trade decision, READY plan, lifecycle mutation, or order.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SOP_ANALYSIS_DATA_PACKET_V2"
SCHEMA_VERSION = "2.1.0"
PACKET_CLASS = "SOP_V2_DATA_REQUIREMENTS_PACKET"
REQUIREMENTS_DOC = "SOP-ANALISIS-CRYPTO-v2.0.md"
REQUIREMENTS_DOC_DATE = "2026-09-24"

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
            "derivation": "DIRECT_FROM_CANONICAL_SOP_V2_AND_24_SEP_PRECISION_ADDENDUM",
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


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PACKET_CLASS",
    "REQUIREMENTS_DOC",
    "REQUIREMENTS_MANIFEST",
    "SECTION_ORDER",
    "build_packet",
    "extract_unified_bs_context",
    "validate_packet",
]
