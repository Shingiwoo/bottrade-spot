from __future__ import annotations

import pytest

from screener_v33.spot_v4.sop_analysis_data_packet_v2 import (
    MODEL,
    PACKET_CLASS,
    SCHEMA_VERSION,
    SECTION_ORDER,
    build_packet,
    validate_packet,
)


def live_fixture():
    payload = {}
    for key in SECTION_ORDER:
        payload[key] = {"status": "COMPLETE", "fixture": key}
    payload["technical_smc"] = {
        "status": "COMPLETE",
        "required_order": ["D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M"],
        "timeframes": {"1H": {"status": "COMPLETE"}},
    }
    return payload


def web_fixture():
    return {
        "ui": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "be_connected": False,
            "model": "SPOT_V4_CANONICAL_PRESENTATION_V1",
        },
        "rotation_candidates": [{"symbol": "TESTUSDT", "status": "EARLY_ROTATION"}],
        "open_positions": [],
        "ready_pending_positions": [],
        "observation_monitoring": [],
        "active_signals": [],
        "signal_history": [],
        "canonical_ready_count": 3,
        "market_movers": {"windows": {}},
    }


def test_packet_is_directly_bound_to_sop_v2_requirements_and_read_only():
    packet = build_packet(
        symbol="testusdt",
        live_data=live_fixture(),
        web_snapshot=web_fixture(),
        generated_at="2026-09-25T00:00:00Z",
        generated_at_wib="2026-09-25T07:00:00+07:00",
    )
    validate_packet(packet)

    assert packet["packet_version"] == MODEL
    assert packet["schema_version"] == SCHEMA_VERSION
    assert packet["packet_class"] == PACKET_CLASS
    assert packet["symbol"] == "TESTUSDT"
    assert packet["requirements"]["document"] == "SOP-ANALISIS-CRYPTO-v2.1.md"
    assert packet["requirements"]["section_order"] == list(SECTION_ORDER)
    assert packet["authority"]["read_only"] is True
    assert packet["authority"]["data_only"] is True
    assert packet["authority"]["reasoning_authority"] == "ASSISTANT"
    assert packet["authority"]["decision_authority"] == "NONE"
    assert packet["authority"]["execution_effect"] == "NONE"
    assert packet["completeness"]["complete_count"] == len(SECTION_ORDER)
    assert packet["completeness"]["analysis_ready"] is True
    assert len(packet["provenance"]["packet_sha256"]) == 64


def test_unified_bs_is_supplemental_only_and_symbol_bounded():
    packet = build_packet(
        symbol="TESTUSDT",
        live_data=live_fixture(),
        web_snapshot=web_fixture(),
    )
    context = packet["unified_bs_context"]
    assert context["role"] == "SUPPLEMENTAL_CONTEXT_ONLY"
    assert len(context["rotation_candidates"]) == 1
    assert context["rotation_candidates"][0]["symbol"] == "TESTUSDT"
    assert packet["source_policy"]["primary_live_market_source"] == (
        "BINANCE_PUBLIC_SPOT_AND_USDM_FUTURES"
    )


def test_external_research_sections_are_explicit_not_inferred():
    live = live_fixture()
    live["fundamental_catalyst"] = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION",
        "catalyst": None,
    }
    live["astro_bazi"] = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION",
        "main_window": None,
    }
    packet = build_packet(symbol="TESTUSDT", live_data=live, web_snapshot=web_fixture())

    assert "fundamental_catalyst" in packet["completeness"]["incomplete_or_external_sections"]
    assert "astro_bazi" in packet["completeness"]["incomplete_or_external_sections"]
    assert packet["completeness"]["analysis_ready"] is True


def test_missing_required_section_fails_closed():
    live = live_fixture()
    del live["flow_positioning"]
    with pytest.raises(ValueError, match="SOP_DATA_PACKET_REQUIRED_SECTIONS_MISSING"):
        build_packet(symbol="TESTUSDT", live_data=live)


def test_supplemental_web_authority_drift_fails_closed():
    web = web_fixture()
    web["ui"]["decision_authority"] = "ACTIVE"
    with pytest.raises(ValueError, match="SOP_DATA_PACKET_WEB_DECISION_AUTHORITY_INVALID"):
        build_packet(symbol="TESTUSDT", live_data=live_fixture(), web_snapshot=web)


def sonar_sources_fixture():
    return {
        "micro_sonar": {
            "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "rows": [{
                "symbol": "TESTUSDT",
                "micro_state": "EARLY_ARMED",
                "persistence_5m": {"ready": True, "persistent_up": True, "net_return_pct": 4.17},
                "evidence_flags": ["RELATIVE_VOLUME_GTE_2X", "PERSISTENCE_UP_5M"],
                "observed_at": "2026-09-30T06:00:00Z",
            }],
        },
        "attention_sonar": {
            "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "rows": [{
                "symbol": "TESTUSDT",
                "opportunity_id": "UO-TEST",
                "sonar_state": "BUILDING",
                "activity_state": "SECOND_LEG",
                "evidence_flags": ["MICRO_EARLY_ARMED"],
                "observed_at": "2026-09-30T06:01:00Z",
            }],
        },
        "fast_strength": {
            "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "rows": [{
                "symbol": "TESTUSDT",
                "active": True,
                "episode_id": "FSI-TEST",
                "episode_seq": 7,
                "episode_started_at": "2026-09-30T06:01:00Z",
                "ingress_path": "MARKET_MOVER_CONFIRMED",
                "reason_codes": ["MARKET_MOVER_TOP10_STRENGTH"],
                "observed_at": "2026-09-30T06:02:00Z",
            }],
        },
        "fast_qualification": {
            "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "rows": [{
                "symbol": "TESTUSDT",
                "candidate_stage": "HEALTHY_CONTINUATION",
                "qualification_status": "WAIT_RETEST",
                "fast_strength_episode_id": "FSI-TEST",
                "reason_codes": ["5M_EXECUTION_NOT_CONFIRMED"],
                "last_qualified_at": "2026-09-30T06:03:00Z",
            }],
        },
        "entry_decision": {
            "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "rows": [{
                "symbol": "TESTUSDT",
                "decision_id": "SD-TEST",
                "decision_at": "2026-09-30T06:03:01Z",
                "action": "WAIT_RETEST",
                "actionable_entry_shadow": False,
                "decision_lane": "SECOND_LEG",
                "qualification_status": "WAIT_RETEST",
                "candidate_stage": "HEALTHY_CONTINUATION",
                "fast_strength_episode_id": "FSI-TEST",
                "fast_strength_context": {
                    "active": True,
                    "episode_id": "FSI-TEST",
                    "episode_seq": 7,
                    "episode_started_at": "2026-09-30T06:01:00Z",
                    "ingress_path": "MARKET_MOVER_CONFIRMED",
                },
                "sonar_context": {
                    "sonar_state": "BUILDING",
                    "micro_state": "EARLY_ARMED",
                    "activity_state": "SECOND_LEG",
                },
                "decision_snapshot": {
                    "breakout_5m": False,
                    "breakout_15m": True,
                    "breakout_1h": True,
                    "reclaim_5m": True,
                    "micro_higher_low_5m": True,
                },
                "structure_15m": {"pass": True},
                "execution_5m": {"pass": False},
                "setup_1h": {"pass": True},
                "flow": {"pass": True},
                "relative_strength": {
                    "rs_15m_vs_btc_pp": 2.0,
                    "rs_1h_vs_btc_pp": 5.0,
                    "rs_4h_vs_btc_pp": 9.0,
                    "rs_slope_15m_pp": 1.2,
                    "rs_slope_1h_pp": 1.5,
                },
                "support_resistance": {
                    "fast_resistance_authority": {"state": "NO_ACTIVE_RESISTANCE", "gate_pass": True}
                },
                "target_feasibility": {"target_edge_pct": 18.0},
                "extension": {"chase": False},
                "reason_codes": ["WAIT_IS_ACTIONABLE_DECISION_NOT_ENTRY"],
            }],
        },
    }


def test_v22_sonar_handoff_is_lossless_evidence_not_entry_authority():
    events = {
        "attention_sonar": [
            {
                "symbol": "TESTUSDT",
                "sonar_state": "WATCH",
                "observed_at": "2026-09-30T05:59:00Z",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
            {
                "symbol": "TESTUSDT",
                "sonar_state": "BUILDING",
                "observed_at": "2026-09-30T06:01:00Z",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
        ],
        "entry_decision": [
            {
                "symbol": "TESTUSDT",
                "from": "WAIT_RECLAIM",
                "to": "WAIT_RETEST",
                "observed_at": "2026-09-30T06:03:01Z",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }
        ],
    }
    packet = build_packet(
        symbol="TESTUSDT",
        live_data=live_fixture(),
        sonar_sources=sonar_sources_fixture(),
        sonar_events=events,
    )
    validate_packet(packet)
    ctx = packet["sonar_context"]
    tr = packet["sonar_transition"]
    assert packet["schema_version"] == "2.2.0"
    assert packet["packet_class"] == "SOP_V2_1_DATA_REQUIREMENTS_PACKET"
    assert ctx["detected"] is True
    assert ctx["decision_lane"] == "SECOND_LEG"
    assert ctx["ingress_path"] == "MARKET_MOVER_CONFIRMED"
    assert ctx["structure_15m_pass"] is True
    assert ctx["flow_pass"] is True
    assert ctx["rs_slope_1h"] == 1.5
    assert ctx["resistance_state"] == "NO_ACTIVE_RESISTANCE"
    assert ctx["target_edge"] == 18.0
    assert ctx["decision_authority"] == "NONE"
    assert tr["previous_state"] == "WATCH"
    assert tr["current_state"] == "BUILDING"
    assert tr["second_leg_detected"] is True
    assert tr["reset_revalidation_required"] is True
    assert tr["decision_authority"] == "NONE"


def test_missing_sonar_is_explicit_unavailable_not_fabricated():
    packet = build_packet(symbol="TESTUSDT", live_data=live_fixture())
    assert packet["sonar_context"]["status"] == "UNAVAILABLE"
    assert packet["sonar_context"]["detected"] is False
    assert packet["sonar_transition"]["status"] == "UNAVAILABLE"


def test_unsafe_sonar_authority_fails_closed():
    sources = sonar_sources_fixture()
    sources["entry_decision"]["decision_authority"] = "ACTIVE"
    with pytest.raises(ValueError, match="SOP_DATA_PACKET_SONAR_AUTHORITY_INVALID"):
        build_packet(symbol="TESTUSDT", live_data=live_fixture(), sonar_sources=sources)



def _load_collector():
    from importlib.util import spec_from_file_location, module_from_spec
    from pathlib import Path
    import sys
    path=Path(__file__).resolve().parents[1]/"scripts/spot_v4_sop_analysis_data_packet_v2.py"
    spec=spec_from_file_location("sop_btc_funding_snapshot_test",path)
    obj=module_from_spec(spec)
    sys.modules[spec.name]=obj
    spec.loader.exec_module(obj)
    return obj


def test_premium_snapshot_preserves_exchange_clock_not_funding_settlement():
    collector=_load_collector()
    payload={
      "symbol":"BTCUSDT",
      "markPrice":"50000.00",
      "indexPrice":"49999.00",
      "lastFundingRate":"0.00000000",
      "time":1791448325000,
      "nextFundingTime":1791460800000,
    }
    row=collector._premium_funding_snapshot(payload)
    assert row["status"]=="COMPLETE"
    assert row["last_funding_rate"]==0.0
    assert row["last_funding_rate_pct"]==0.0
    assert row["premium_snapshot_exchange_time_ms"]==payload["time"]
    assert row["premium_snapshot_time_source"]=="BINANCE_USDM_PREMIUM_INDEX.time"
    assert row["last_funding_settlement_observed"] is False
    assert row["last_funding_settlement_time_ms"] is None
    assert row["next_funding_time"]==payload["nextFundingTime"]


@pytest.mark.parametrize("bad",[None,0,"0",True,"invalid"])
def test_premium_missing_or_invalid_exchange_clock_fails_closed(bad):
    collector=_load_collector()
    row=collector._premium_funding_snapshot({"lastFundingRate":"-0.00002000","time":bad})
    assert row["premium_snapshot_exchange_time_ms"] is None
    assert row["premium_snapshot_time_source"] is None
    assert row["last_funding_rate_pct"]==pytest.approx(-0.002)


def test_missing_premium_data_does_not_claim_funding():
    collector=_load_collector()
    row=collector._premium_funding_snapshot({})
    assert row["status"]=="UNAVAILABLE"
    assert row["premium_snapshot_exchange_time_ms"] is None