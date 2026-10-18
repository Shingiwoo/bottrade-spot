from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.macro_weekly_source_packet_v1 import (
    FreshnessPolicy,
    MacroWeeklySourcePublishError,
    MacroWeeklySourceValidationError,
    build_weekly_source_packet,
    content_hash,
    publish_weekly_source_packet,
    validate_weekly_source_packet,
    weekend_blocking_gate,
)

CUTOFF = "2026-10-04T12:00:00Z"
WEEK = "2026-10-05/2026-10-11"


def btc_packet(generated_at: str = "2026-10-04T11:55:00Z"):
    return {
        "packet_version": "SOP_ANALYSIS_DATA_PACKET_V2",
        "symbol": "BTCUSDT",
        "generated_at": generated_at,
        "authority": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
        "candidate_stage_inputs": {
            "current_price": 100000.0,
            "return_1h_pct": 0.5,
            "return_4h_pct": 1.2,
            "return_24h_pct": 2.3,
        },
        "flow_positioning": {
            "spot": {
                "volume_1h_quote": 100.0,
                "rvol_1h_vs_prior3h": 1.2,
                "taker_buy_ratio_1h": 0.55,
            },
            "futures": {
                "open_interest": {
                    "current_open_interest": 1.0,
                    "current_open_interest_value": 2.0,
                    "change_1h_pct": 1.0,
                    "change_8h_pct": 2.0,
                    "change_24h_pct": 3.0,
                },
                "funding": {"last_funding_rate_pct": 0.01},
                "global_long_short": {
                    "long_short_ratio": 1.1,
                    "long_pct": 0.52,
                    "short_pct": 0.48,
                    "timestamp": 1,
                },
                "top_trader_accounts": {
                    "long_short_ratio": 1.2,
                    "long_pct": 0.55,
                    "short_pct": 0.45,
                    "timestamp": 1,
                },
                "top_trader_positions": {
                    "long_short_ratio": 1.3,
                    "long_pct": 0.56,
                    "short_pct": 0.44,
                    "timestamp": 1,
                },
                "taker_long_short": {
                    "buy_sell_ratio": 1.05,
                    "buy_vol": 51,
                    "sell_vol": 49,
                },
                "volume_1h_quote": 200.0,
                "taker_buy_ratio_1h": 0.54,
            },
        },
        "technical_smc": {
            "timeframes": {"1H": {"close": 100000}, "15M": {"close": 100000}},
            "required_order": ["D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M"],
        },
        "target_inputs": {},
        "invalidation_inputs": {},
        "provenance": {"packet_sha256": "btc-packet-hash"},
    }


def calendar(verification: str = "VERIFIED"):
    return [{
        "event_id": "EV-CPI",
        "event_name": "US CPI",
        "event_category": "INFLATION",
        "importance": "HIGH",
        "source_schedule": "calendar-provider://cpi",
        "schedule_publisher": "Calendar Provider",
        "scheduled_at_utc": "2026-10-08T12:30:00+00:00",
        "release_time_wib": "2026-10-08T19:30:00+07:00",
        "verification_status": verification,
        "consensus": 2.9,
        "source_consensus": "calendar-provider://cpi",
        "consensus_as_of": "2026-10-04T10:00:00Z",
        "schedule_as_of": "2026-10-04T10:00:00Z",
        "retrieved_at": "2026-10-04T11:00:00Z",
    }]


def source(source_id, family, value, as_of="2026-10-03T20:00:00Z", delayed=False):
    return {
        "status": "COMPLETE",
        "source_id": source_id,
        "source_type": "PUBLIC_MARKET_SOURCE",
        "publisher": "Example",
        "reference": f"source://{family}",
        "as_of": as_of,
        "fetched_at": "2026-10-04T11:00:00Z",
        "delayed": delayed,
        "data": {"value": value},
    }


def complete_kwargs():
    return dict(
        week_id=WEEK,
        generated_at=CUTOFF,
        btc_sop_packet=btc_packet(),
        calendar_events=calendar(),
        historical_macro_series={
            "CPI_YOY": source("HIST-CPI", "historical", [3.1, 3.0, 2.9], as_of="2026-09-15T12:30:00Z"),
        },
        cross_market={
            "us2y": source("US2Y", "us2y", 3.7),
            "us10y": source("US10Y", "us10y", 4.1),
            "dxy": source("DXY", "dxy", 98.5),
            "oil": source("WTI", "oil", 72.0),
            "equity_risk": source("SPX", "equity", 6100),
        },
        liquidity_context=source("LIQ", "liquidity", {"fed_bs": 1}, as_of="2026-10-01T20:00:00Z"),
        institutional_context=source("ETF", "institutional", {"btc_etf_flow": 100}),
        pre_pricing_state=source("PRE", "pre_pricing", {"state": "NEUTRAL"}, as_of="2026-10-04T11:00:00Z"),
        consensus_nowcast_inputs={"status": "COMPLETE", "items": [{"event_id": "EV-CPI"}]},
        macro_cluster_inputs={"status": "COMPLETE", "clusters": {"INFLATION": {"inputs": [2.9]}}},
        event_clusters=[{
            "event_cluster_id": "MCL-INF",
            "cluster_start_wib": "2026-10-08T19:00:00+07:00",
            "cluster_end_wib": "2026-10-08T21:00:00+07:00",
            "cluster_components": ["EV-CPI"],
            "cluster_primary_driver": "EV-CPI",
            "cluster_conflict_risk": "LOW",
            "cluster_importance": "HIGH",
        }],
        weekend_events=[],
    )


def test_build_complete_packet_reuses_existing_btc_packet():
    packet = build_weekly_source_packet(**complete_kwargs())
    assert packet["schema"] == "SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1"
    assert packet["current_btc_state"]["source"] == "SOP_ANALYSIS_DATA_PACKET_V2"
    assert packet["current_btc_state"]["btc"]["price"] == 100000.0
    assert packet["source_policy"]["duplicate_binance_full_market_collector"] is False
    assert packet["completeness"]["gate_status"] == "READY_FOR_REASONING"


@pytest.mark.parametrize(
    ("missing_family", "reason"),
    [
        ("historical_macro_series", "REASONING_CORE_HISTORICAL_MACRO_SERIES_INCOMPLETE"),
        ("consensus_nowcast_inputs", "REASONING_CORE_CONSENSUS_NOWCAST_INPUTS_INCOMPLETE"),
        ("macro_cluster_inputs", "REASONING_CORE_MACRO_CLUSTER_INPUTS_INCOMPLETE"),
    ],
)
def test_missing_core_macro_evidence_never_grants_full_ready(missing_family, reason):
    kwargs = complete_kwargs()
    if missing_family == "historical_macro_series":
        kwargs[missing_family] = {}
    else:
        kwargs[missing_family] = {
            "status": "REQUIRES_EXTERNAL_VERIFICATION",
            "items": [] if missing_family == "consensus_nowcast_inputs" else None,
        }
    packet = build_weekly_source_packet(**kwargs)
    assert packet["completeness"]["gate_status"] == "PARTIAL_READY_FOR_REASONING"
    assert reason in packet["completeness"]["required_gap_reasons"]
    assert packet["completeness"]["section_status"][missing_family] != "COMPLETE"
    assert validate_weekly_source_packet(packet, require_content_hash=True) == packet


def test_stale_legacy_full_ready_packet_with_missing_consensus_is_rejected():
    kwargs = complete_kwargs()
    kwargs["consensus_nowcast_inputs"] = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION", "items": []
    }
    packet = build_weekly_source_packet(**kwargs)
    packet["completeness"]["gate_status"] = "READY_FOR_REASONING"
    packet["content_hash"] = content_hash(packet)
    with pytest.raises(
        MacroWeeklySourceValidationError,
        match="READY_WITH_INCOMPLETE_CONSENSUS_NOWCAST_INPUTS",
    ):
        validate_weekly_source_packet(packet, require_content_hash=True)


def test_partial_core_macro_packet_requires_explicit_m9c_handoff():
    from screener_v33.spot_v4.macro_reasoning_bridge_v1 import (
        build_reasoning_request, MacroReasoningValidationError,
    )
    kwargs = complete_kwargs()
    kwargs["consensus_nowcast_inputs"] = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION", "items": []
    }
    packet = build_weekly_source_packet(**kwargs)
    with pytest.raises(MacroReasoningValidationError, match="PARTIAL_REQUIRES_EXPLICIT_ALLOW"):
        build_reasoning_request(
            packet,
            input_packet_path="/isolated/packet.json",
            created_at="2026-10-04T12:02:00Z",
            deadline_at="2026-10-04T14:00:00Z",
        )


def test_reasoning_outputs_are_never_filled_by_source_packet():
    packet = build_weekly_source_packet(**complete_kwargs())
    for row in packet["reasoning_outputs"].values():
        assert row["status"] == "REQUIRES_REASONING"
        assert row["value"] is None
        assert row["source_packet_cannot_set"] is True


def test_missing_core_sources_are_explicit_partial_not_inferred():
    packet = build_weekly_source_packet(
        week_id=WEEK,
        generated_at=CUTOFF,
        btc_sop_packet=None,
        calendar_events=[],
        cross_market={},
        weekend_events=[],
    )
    assert packet["current_btc_state"]["status"] == "UNAVAILABLE"
    assert packet["weekly_calendar"]["status"] == "UNAVAILABLE"
    assert "BTC_CURRENT_STATE_UNAVAILABLE" in packet["completeness"]["required_gap_reasons"]
    assert packet["completeness"]["missing_evidence_hidden"] is False
    assert packet["completeness"]["gate_status"] == "PARTIAL_READY_FOR_REASONING"


def test_future_btc_packet_is_rejected():
    kwargs = complete_kwargs()
    kwargs["btc_sop_packet"] = btc_packet("2026-10-04T12:05:00Z")
    with pytest.raises(MacroWeeklySourceValidationError, match="FUTURE_SOURCE_FORBIDDEN"):
        build_weekly_source_packet(**kwargs)


def test_future_cross_market_source_is_rejected():
    kwargs = complete_kwargs()
    kwargs["cross_market"]["dxy"] = source("DXY", "dxy", 99, as_of="2026-10-04T12:05:00Z")
    with pytest.raises(MacroWeeklySourceValidationError, match="FUTURE_SOURCE_FORBIDDEN"):
        build_weekly_source_packet(**kwargs)


def test_calendar_event_outside_target_week_is_rejected():
    kwargs = complete_kwargs()
    kwargs["calendar_events"][0]["release_time_wib"] = "2026-10-12T19:30:00+07:00"
    kwargs["calendar_events"][0]["scheduled_at_utc"] = "2026-10-12T12:30:00+00:00"
    with pytest.raises(MacroWeeklySourceValidationError, match="EVENT_AFTER_TARGET_WEEK"):
        build_weekly_source_packet(**kwargs)


def test_calendar_actual_is_forbidden_before_release():
    kwargs = complete_kwargs()
    kwargs["calendar_events"][0]["actual"] = 2.8
    with pytest.raises(MacroWeeklySourceValidationError, match="FUTURE_ACTUAL_FORBIDDEN"):
        build_weekly_source_packet(**kwargs)


def test_consensus_requires_provenance_and_asof():
    kwargs = complete_kwargs()
    del kwargs["calendar_events"][0]["source_consensus"]
    with pytest.raises(MacroWeeklySourceValidationError, match="source_consensus:REQUIRED"):
        build_weekly_source_packet(**kwargs)


def test_partial_calendar_remains_visible():
    kwargs = complete_kwargs()
    kwargs["calendar_events"] = calendar("PARTIAL")
    packet = build_weekly_source_packet(**kwargs)
    assert packet["weekly_calendar"]["status"] == "PARTIAL"
    assert packet["completeness"]["gate_status"] == "PARTIAL_READY_FOR_REASONING"


def test_omitted_weekend_inventory_waits_for_source():
    kwargs = complete_kwargs()
    kwargs["weekend_events"] = None
    packet = build_weekly_source_packet(**kwargs)
    gate = packet["weekend_blocking_gate"]
    assert gate["status"] == "WAIT_SOURCE"
    assert gate["inventory_verified"] is False
    assert gate["inventory_status"] == "UNVERIFIED"
    assert "WEEKEND_EVENT_INVENTORY_UNVERIFIED" in packet["completeness"]["required_gap_reasons"]
    assert packet["completeness"]["gate_status"] == "WAIT_SOURCE"


def test_explicit_empty_weekend_inventory_is_verified_none():
    kwargs = complete_kwargs()
    kwargs["weekend_events"] = []
    packet = build_weekly_source_packet(**kwargs)
    gate = packet["weekend_blocking_gate"]
    assert gate["status"] == "READY_FOR_REASONING"
    assert gate["inventory_verified"] is True
    assert gate["inventory_status"] == "VERIFIED"
    assert gate["blocking_event_count"] == 0


def test_weekend_blocking_event_waits_for_official_result():
    gate = weekend_blocking_gate([{
        "event_id": "WKND-OPEC",
        "blocking_weekend_event": True,
        "official_result_status": "UNAVAILABLE",
    }])
    assert gate["status"] == "WAIT_SOURCE"
    assert gate["unresolved_event_ids"] == ["WKND-OPEC"]
    assert gate["invented_result"] is False


def test_weekend_deadline_fail_closed_policy():
    gate = weekend_blocking_gate([{
        "event_id": "WKND-OPEC",
        "blocking_weekend_event": True,
        "official_result_status": "WAIT_OFFICIAL",
    }], deadline_reached=True, deadline_policy="FAIL_CLOSED_NO_BASELINE")
    assert gate["status"] == "FAIL_CLOSED"


def test_weekend_deadline_partial_policy_is_explicit():
    gate = weekend_blocking_gate([{
        "event_id": "WKND-OPEC",
        "blocking_weekend_event": True,
        "official_result_status": "WAIT_OFFICIAL",
    }], deadline_reached=True, deadline_policy="PUBLISH_PARTIAL_WITH_WAIT_OFFICIAL")
    assert gate["status"] == "PARTIAL_READY_FOR_REASONING"


def test_source_specific_freshness_marks_stale_without_global_ttl():
    kwargs = complete_kwargs()
    kwargs["cross_market"]["dxy"] = source("DXY", "dxy", 98, as_of="2026-09-25T12:00:00Z")
    packet = build_weekly_source_packet(**kwargs)
    assert packet["rates_dxy_transmission"]["dxy"]["freshness"] == "STALE"
    assert packet["rates_dxy_transmission"]["dxy"]["status"] == "PARTIAL"
    assert "dxy" in packet["completeness"]["stale_families"]


def test_delayed_cross_market_source_is_preserved():
    kwargs = complete_kwargs()
    kwargs["cross_market"]["us10y"] = source("US10Y", "us10y", 4.1, delayed=True)
    packet = build_weekly_source_packet(**kwargs)
    assert packet["rates_dxy_transmission"]["us10y"]["delayed"] is True
    assert any(x.get("source_id") == "US10Y" and x["delayed"] is True for x in packet["source_manifest"])


def test_authority_is_zero():
    packet = build_weekly_source_packet(**complete_kwargs())
    authority = packet["authority"]
    assert authority["reasoning_authority"] == "NONE"
    assert authority["decision_authority"] == "NONE"
    assert authority["ready_effect"] == "NONE"
    assert authority["execution_effect"] == "NONE"
    assert authority["changes_canonical_ready"] is False
    assert authority["changes_paper_execution"] is False
    assert authority["changes_be"] is False
    assert authority["changes_live_order"] is False


def test_content_hash_validation_detects_mutation():
    packet = build_weekly_source_packet(**complete_kwargs())
    validate_weekly_source_packet(packet, require_content_hash=True)
    packet["week_id"] = "2026-10-12/2026-10-18"
    with pytest.raises(MacroWeeklySourceValidationError, match="content_hash:MISMATCH"):
        validate_weekly_source_packet(packet, require_content_hash=True)


def test_publish_is_immutable_idempotent_and_uses_automation_namespace(tmp_path: Path):
    packet = build_weekly_source_packet(**complete_kwargs())
    state = tmp_path / "spot_v4_weekly_macro_context_v1"
    first = publish_weekly_source_packet(packet, state_root=state)
    second = publish_weekly_source_packet(packet, state_root=state)
    assert first["idempotent"] is False
    assert second["idempotent"] is True
    assert "/automation/source_packets/" in first["packet_path"]
    assert Path(first["latest_pointer_path"]).exists()


def test_legacy_namespace_is_rejected(tmp_path: Path):
    packet = build_weekly_source_packet(**complete_kwargs())
    with pytest.raises(MacroWeeklySourcePublishError, match="LEGACY_MACRO_NAMESPACE_FORBIDDEN"):
        publish_weekly_source_packet(packet, state_root=tmp_path / "spot_v4_macro_context_v1")


def test_module_does_not_contain_a_second_binance_http_collector():
    path = Path(__file__).resolve().parents[1] / "screener_v33/spot_v4/macro_weekly_source_packet_v1.py"
    src = path.read_text(encoding="utf-8")
    assert "api.binance.com" not in src
    assert "fapi.binance.com" not in src
    assert "urlopen(" not in src


def test_cli_explicitly_reuses_existing_sop_collector():
    path = Path(__file__).resolve().parents[1] / "scripts/spot_v4_macro_weekly_source_packet_v1.py"
    src = path.read_text(encoding="utf-8")
    assert "spot_v4_sop_analysis_data_packet_v2.py" in src
    assert "collect_live_data" in src
    assert "api.binance.com" not in src


def test_calendar_schedule_freshness_is_source_specific():
    kwargs = complete_kwargs()
    kwargs["calendar_events"][0]["schedule_as_of"] = "2026-09-20T10:00:00Z"
    packet = build_weekly_source_packet(**kwargs)
    assert packet["weekly_calendar"]["status"] == "PARTIAL"
    assert packet["weekly_calendar"]["events"][0]["freshness"] == "STALE"


def test_cross_market_available_record_requires_value():
    kwargs = complete_kwargs()
    kwargs["cross_market"]["us2y"]["data"] = {}
    with pytest.raises(MacroWeeklySourceValidationError, match="data.value:REQUIRED"):
        build_weekly_source_packet(**kwargs)


def test_event_cluster_unknown_component_is_rejected():
    kwargs = complete_kwargs()
    kwargs["event_clusters"][0]["cluster_components"] = ["EV-UNKNOWN"]
    with pytest.raises(MacroWeeklySourceValidationError, match="UNKNOWN_EVENT"):
        build_weekly_source_packet(**kwargs)


def test_source_errors_are_explicit_for_missing_external_families():
    packet = build_weekly_source_packet(
        week_id=WEEK,
        generated_at=CUTOFF,
        btc_sop_packet=btc_packet(),
        calendar_events=calendar(),
        cross_market={},
    )
    families = {x["family"] for x in packet["source_errors"]}
    assert {"us2y", "us10y", "dxy"}.issubset(families)
