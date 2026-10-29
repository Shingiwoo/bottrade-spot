from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess
import sys

import pytest

from screener_v33.spot_v4.macro_reasoning_bridge_v1 import (
    ProviderAdapterConfig,
    MacroReasoningBridgeError,
    MacroReasoningValidationError,
    build_provider_envelope,
    build_reasoning_request,
    build_reasoning_result,
    extract_weekly_baseline_candidate,
    payload_hash,
    persist_baseline_candidate,
    persist_reasoning_request,
    persist_reasoning_result,
    validate_reasoning_result,
)
from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet

WEEK = "2026-10-05/2026-10-11"
CUTOFF = "2026-10-04T12:00:00Z"


def btc_packet(generated_at: str = "2026-10-04T11:55:00Z"):
    return {
        "packet_version": "SOP_ANALYSIS_DATA_PACKET_V2",
        "symbol": "BTCUSDT",
        "generated_at": generated_at,
        "authority": {"decision_authority": "NONE", "execution_effect": "NONE"},
        "candidate_stage_inputs": {
            "current_price": 100000.0,
            "return_1h_pct": 0.5,
            "return_4h_pct": 1.2,
            "return_24h_pct": 2.3,
        },
        "flow_positioning": {
            "spot": {"volume_1h_quote": 100.0, "rvol_1h_vs_prior3h": 1.2, "taker_buy_ratio_1h": 0.55},
            "futures": {
                "open_interest": {
                    "current_open_interest": 1.0,
                    "current_open_interest_value": 2.0,
                    "change_1h_pct": 1.0,
                    "change_8h_pct": 2.0,
                    "change_24h_pct": 3.0,
                },
                "funding": {"last_funding_rate_pct": 0.01},
                "global_long_short": {"long_short_ratio": 1.1, "long_pct": 0.52, "short_pct": 0.48, "timestamp": 1},
                "top_trader_accounts": {"long_short_ratio": 1.2, "long_pct": 0.55, "short_pct": 0.45, "timestamp": 1},
                "top_trader_positions": {"long_short_ratio": 1.3, "long_pct": 0.56, "short_pct": 0.44, "timestamp": 1},
                "taker_long_short": {"buy_sell_ratio": 1.05, "buy_vol": 51, "sell_vol": 49},
                "volume_1h_quote": 200.0,
                "taker_buy_ratio_1h": 0.54,
            },
        },
        "technical_smc": {"timeframes": {"1H": {"close": 100000}, "15M": {"close": 100000}}, "required_order": ["D1","12H","8H","6H","4H","1H","15M","5M"]},
        "target_inputs": {},
        "invalidation_inputs": {},
        "provenance": {"packet_sha256": "btc-packet-hash"},
    }


def source(source_id, family, value, as_of="2026-10-03T20:00:00Z"):
    return {
        "status": "COMPLETE",
        "source_id": source_id,
        "source_type": "PUBLIC_MARKET_SOURCE",
        "publisher": "Example",
        "reference": f"source://{family}",
        "as_of": as_of,
        "fetched_at": "2026-10-04T11:00:00Z",
        "delayed": False,
        "data": {"value": value},
    }


def calendar(verification="VERIFIED"):
    return [{
        "event_id": "EV-CPI",
        "event_name": "US CPI",
        "event_category": "INFLATION",
        "importance": "HIGH",
        "previous_original": 3.0,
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


def source_packet(*, partial=False, weekend_wait=False):
    cross = {
        "us2y": source("US2Y", "us2y", 3.7),
        "us10y": source("US10Y", "us10y", 4.1),
        "dxy": source("DXY", "dxy", 98.5),
        "oil": source("WTI", "oil", 72.0),
        "equity_risk": source("SPX", "equity", 6100),
    }
    if partial:
        cross.pop("dxy")
    weekend = []
    if weekend_wait:
        weekend = [{
            "event_id": "WKND-OPEC",
            "blocking_weekend_event": True,
            "official_result_status": "UNAVAILABLE",
        }]
    return build_weekly_source_packet(
        week_id=WEEK,
        generated_at=CUTOFF,
        btc_sop_packet=btc_packet(),
        calendar_events=calendar(),
        historical_macro_series={
            "CPI_YOY": source("HIST-CPI", "historical", [3.1,3.0,2.9], as_of="2026-09-15T12:30:00Z"),
        },
        cross_market=cross,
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
        weekend_events=weekend,
    )


def request(packet=None, allow_partial=False):
    packet = packet or source_packet()
    return build_reasoning_request(
        packet,
        input_packet_path="/evidence/source-packet.json",
        created_at="2026-10-04T12:01:00Z",
        deadline_at="2026-10-04T14:00:00Z",
        allow_partial_source_packet=allow_partial,
    )


def baseline(packet=None):
    packet = packet or source_packet()
    ev = packet["weekly_calendar"]["events"][0]
    cal_src = next(x for x in packet["source_manifest"] if x["source_type"] == "ECONOMIC_CALENDAR")
    return {
        "schema": "SPOT_V4_MACRO_BASELINE_V1",
        "schema_version": "1.0.0",
        "baseline_id": "MW-2026-W41-v1",
        "week_id": WEEK,
        "generated_at": "2026-10-04T12:09:00+00:00",
        "generated_at_wib": "2026-10-04T19:09:00+07:00",
        "valid_from": "2026-10-05T00:00:00+07:00",
        "valid_until": "2026-10-12T00:00:00+07:00",
        "sop_version": "SOP_WEEKLY_MACRO_BTC_V1_1",
        "status": "FROZEN",
        "parent_revision_id": None,
        "weekly_regime": ["INFLATION_SENSITIVE"],
        "macro_cluster_state": {"INFLATION": "MIXED"},
        "macro_consistency": "MEDIUM",
        "financial_conditions": "NEUTRAL",
        "liquidity_regime": "NEUTRAL",
        "macro_confidence": "MEDIUM",
        "btc_current_state": {"state": "RANGE"},
        "btc_path": {
            "base": ["HOLD_SUPPORT"],
            "bull": ["ACCEPT_BULL_SWITCH"],
            "bear": ["LOSE_BEAR_SWITCH"],
            "bull_switch": 102000,
            "bear_switch": 98000,
            "base_direction": "SIDEWAYS",
        },
        "major_support": [98000],
        "major_resistance": [102000],
        "scheduled_events": [{
            "event_id": ev["event_id"],
            "event_name": ev["event_name"],
            "event_category": ev["event_category"],
            "importance": ev["importance"],
            "source_schedule": ev["source_schedule"],
            "source_consensus": ev["source_consensus"],
            "scheduled_at_utc": ev["scheduled_at_utc"],
            "release_time_wib": ev["release_time_wib"],
            "verification_status": ev["verification_status"],
            "previous_original": ev["previous_original"],
            "previous_revised": None,
            "consensus": ev["consensus"],
            "consensus_as_of": ev["consensus_as_of"],
        }],
        "event_clusters": [],
        "daily_paths": {
            "SUN_NIGHT_TO_MON": [],
            "MON_TO_TUE": [],
            "TUE_TO_WED": [],
            "WED_TO_THU": [],
            "THU_TO_FRI": [],
            "FRI_TO_WEEKEND": [],
        },
        "main_high_risk_windows_wib": ["2026-10-08T19:00:00+07:00/2026-10-08T21:00:00+07:00"],
        "forecast_actual_ranges": [{
            "event_id": "EV-CPI",
            "expected_direction": "DOWN",
            "previous": 3.0,
            "public_calendar_consensus": 2.9,
            "low": 2.7,
            "high": 2.9,
            "point_forecast": 2.8,
            "unit": "PCT_YOY",
            "confidence": "MEDIUM",
            "rationale": "HISTORICAL_CPI_DOWNTREND_FROM_SOURCE_PACKET",
            "method": "PRE_RELEASE_HISTORICAL_CLUSTER_NOWCAST",
            "forecast_created_at_utc": "2026-10-04T12:08:00Z",
        }],
        "surprise_scenarios": [],
        "priced_in_risk": {"state": "MIXED"},
        "invalidation": {"macro": [], "btc": []},
        "source_manifest": [{
            "source_id": cal_src["source_id"],
            "source_type": cal_src["source_type"],
            "publisher": cal_src["publisher"],
            "reference": cal_src["reference"],
            "retrieved_at": cal_src["retrieved_at"],
        }],
        "completeness": {"calendar": "CALENDAR_VERIFIED", "macro_series": "PARTIAL"},
        "authority": {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"},
    }


def result(req=None, packet=None, output=None):
    req = req or request(packet)
    packet = packet or source_packet()
    return build_reasoning_result(
        req,
        provider="EXTERNAL_CHATGPT_AUTOMATION",
        provider_run_id="chatgpt-run-001",
        started_at="2026-10-04T12:02:00Z",
        completed_at="2026-10-04T12:10:00Z",
        output_payload=output or baseline(packet),
        reasoning_provenance={
            "mode": "EXTERNAL_CHATGPT_AUTOMATION",
            "sop": "SOP_WEEKLY_MACRO_BTC_V1_1",
            "operator_review_required_before_publish": True,
        },
    )


def test_build_weekly_reasoning_request_binds_packet_hash_and_cutoff():
    packet = source_packet()
    req = request(packet)
    assert req["request_type"] == "WEEKLY_BASELINE"
    assert req["input_packet_hash"] == packet["content_hash"]
    assert req["cutoff_at"] == packet["source_cutoff"]
    assert req["required_output_schema"] == "SPOT_V4_MACRO_BASELINE_V1"
    assert req["publication_authority"] == "NONE"


def test_partial_packet_rejected_by_default():
    packet = source_packet(partial=True)
    assert packet["completeness"]["gate_status"] == "PARTIAL_READY_FOR_REASONING"
    with pytest.raises(MacroReasoningValidationError, match="PARTIAL_REQUIRES_EXPLICIT_ALLOW"):
        request(packet)


def test_partial_packet_requires_explicit_allow_and_is_recorded():
    packet = source_packet(partial=True)
    req = request(packet, allow_partial=True)
    assert req["source_gate_status"] == "PARTIAL_READY_FOR_REASONING"
    assert req["partial_source_packet_explicitly_allowed"] is True


def test_wait_source_packet_cannot_be_sent_to_reasoning():
    packet = source_packet(weekend_wait=True)
    assert packet["completeness"]["gate_status"] == "WAIT_SOURCE"
    with pytest.raises(MacroReasoningValidationError, match="NOT_REASONABLE:WAIT_SOURCE"):
        request(packet)


def test_external_chatgpt_provider_envelope_is_network_free():
    env = build_provider_envelope(
        request(),
        config=ProviderAdapterConfig(provider="EXTERNAL_CHATGPT_AUTOMATION", enabled=True),
    )
    assert env["status"] == "READY_FOR_EXTERNAL_CHATGPT_AUTOMATION"
    assert env["transport"] == "RESTRICTED_FILE_BRIDGE"
    assert env["network_call_count"] == 0
    assert env["api_native_execution_in_this_module"] is False


def test_operator_fallback_provider_envelope():
    env = build_provider_envelope(
        request(),
        config=ProviderAdapterConfig(provider="OPERATOR_FALLBACK", enabled=True),
    )
    assert env["status"] == "READY_FOR_OPERATOR_FALLBACK"
    assert env["network_call_count"] == 0


def test_openai_api_provider_requires_explicit_approval():
    with pytest.raises(MacroReasoningValidationError, match="REQUIRES_EXPLICIT_APPROVAL"):
        build_provider_envelope(
            request(),
            config=ProviderAdapterConfig(provider="APPROVED_OPENAI_API_PROVIDER", enabled=True, model="gpt-model"),
        )


def test_approved_openai_provider_is_only_an_external_executor_contract():
    env = build_provider_envelope(
        request(),
        config=ProviderAdapterConfig(
            provider="APPROVED_OPENAI_API_PROVIDER",
            enabled=True,
            api_native_approved=True,
            model="approved-model",
            max_output_tokens=12000,
            timeout_seconds=120,
        ),
    )
    assert env["status"] == "READY_FOR_APPROVED_EXECUTOR"
    assert env["transport"] == "SEPARATELY_APPROVED_API_EXECUTOR"
    assert env["api_native_execution_in_this_module"] is False
    assert env["network_call_count"] == 0


def test_valid_result_is_bound_to_request():
    req = request()
    res = result(req=req)
    validate_reasoning_result(res, request=req)
    assert res["input_packet_hash"] == req["input_packet_hash"]
    assert res["source_manifest_hash"] == req["source_manifest_hash"]
    assert res["output_payload_hash"] == payload_hash(res["output_payload"])


def test_result_packet_hash_mismatch_rejected():
    req = request()
    res = result(req=req)
    res["input_packet_hash"] = "bad"
    with pytest.raises(MacroReasoningValidationError, match="input_packet_hash:MISMATCH"):
        validate_reasoning_result(res, request=req)


def test_result_output_hash_mismatch_rejected():
    req = request()
    res = result(req=req)
    res["output_payload"]["macro_confidence"] = "HIGH"
    with pytest.raises(MacroReasoningValidationError, match="output_payload_hash:MISMATCH"):
        validate_reasoning_result(res, request=req)


def test_unapproved_provider_rejected():
    req = request()
    with pytest.raises(MacroReasoningValidationError, match="provider:UNAPPROVED"):
        build_reasoning_result(
            req,
            provider="RANDOM_PROVIDER",
            provider_run_id="x",
            started_at="2026-10-04T12:02:00Z",
            completed_at="2026-10-04T12:10:00Z",
            output_payload=baseline(),
            reasoning_provenance={"mode": "test"},
        )


def test_result_cannot_start_before_source_cutoff():
    req = request()
    with pytest.raises(MacroReasoningValidationError, match="BEFORE_SOURCE_CUTOFF"):
        build_reasoning_result(
            req,
            provider="EXTERNAL_CHATGPT_AUTOMATION",
            provider_run_id="x",
            started_at="2026-10-04T11:59:00Z",
            completed_at="2026-10-04T12:10:00Z",
            output_payload=baseline(),
            reasoning_provenance={"mode": "test"},
        )


def test_non_pass_result_requires_error():
    req = request()
    with pytest.raises(MacroReasoningValidationError, match="error:REQUIRED_FOR_NON_PASS"):
        build_reasoning_result(
            req,
            provider="EXTERNAL_CHATGPT_AUTOMATION",
            provider_run_id="x",
            started_at="2026-10-04T12:02:00Z",
            completed_at="2026-10-04T12:10:00Z",
            output_payload=None,
            reasoning_provenance={"mode": "test"},
            status="ERROR",
        )


def test_extract_valid_m1_candidate_without_publish():
    packet = source_packet()
    req = request(packet)
    res = result(req=req, packet=packet)
    candidate = extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)
    assert candidate["m1_validation"] == "PASS"
    assert candidate["publish_status"] == "NOT_PUBLISHED"
    assert candidate["auto_publish_enabled"] is False
    assert candidate["requires_m9d_publication"] is True
    assert len(candidate["baseline_content_hash"]) == 64
    assert candidate["publication_authority"] == "NONE"


def test_hallucinated_source_is_rejected():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["source_manifest"][0]["source_id"] = "SRC-HALLUCINATED"
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="NOT_IN_SOURCE_PACKET"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_hallucinated_event_is_rejected():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["scheduled_events"][0]["event_id"] = "EV-HALLUCINATED"
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="event_id:NOT_IN_SOURCE_PACKET"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_event_schedule_mutation_is_rejected():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["scheduled_events"][0]["scheduled_at_utc"] = "2026-10-08T13:30:00+00:00"
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="scheduled_at_utc:SOURCE_PACKET_MISMATCH"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_baseline_generated_before_cutoff_rejected():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["generated_at"] = "2026-10-04T11:59:00+00:00"
    out["generated_at_wib"] = "2026-10-04T18:59:00+07:00"
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="BEFORE_SOURCE_CUTOFF"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_baseline_generated_after_reasoning_completion_rejected():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["generated_at"] = "2026-10-04T12:11:00+00:00"
    out["generated_at_wib"] = "2026-10-04T19:11:00+07:00"
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="AFTER_REASONING_COMPLETED_AT"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_m1_authority_escalation_rejected_by_deterministic_validator():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["authority"]["ready_effect"] = "RANK"
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="m1:authority.ready_effect:MUST_BE_NONE"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_released_actual_rejected_by_m1_validator():
    packet = source_packet()
    req = request(packet)
    out = baseline(packet)
    out["scheduled_events"][0]["official_actual"] = 2.8
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="FROZEN_BASELINE_CANNOT_CONTAIN_RELEASED_ACTUAL"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


def test_request_result_candidate_persistence_is_immutable_and_idempotent(tmp_path: Path):
    packet = source_packet()
    req = request(packet)
    res = result(req=req, packet=packet)
    cand = extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)
    root = tmp_path / "spot_v4_weekly_macro_context_v1"
    assert persist_reasoning_request(req, state_root=root)["idempotent"] is False
    assert persist_reasoning_request(req, state_root=root)["idempotent"] is True
    assert persist_reasoning_result(res, request=req, state_root=root)["idempotent"] is False
    assert persist_reasoning_result(res, request=req, state_root=root)["idempotent"] is True
    assert persist_baseline_candidate(cand, state_root=root)["idempotent"] is False
    assert persist_baseline_candidate(cand, state_root=root)["idempotent"] is True
    assert not (root / "macro_baseline_active.json").exists()


def test_legacy_namespace_rejected(tmp_path: Path):
    packet = source_packet()
    req = request(packet)
    with pytest.raises(MacroReasoningBridgeError, match="LEGACY_MACRO_NAMESPACE_FORBIDDEN"):
        persist_reasoning_request(req, state_root=tmp_path / "spot_v4_macro_context_v1")


def test_bridge_has_no_provider_network_client_and_no_m1_publish_call():
    repo = Path(__file__).resolve().parents[1]
    src = (repo / "screener_v33/spot_v4/macro_reasoning_bridge_v1.py").read_text()
    assert "api.openai.com" not in src
    assert "from openai" not in src
    assert "import openai" not in src
    assert "urlopen(" not in src
    assert "requests." not in src
    assert "publish_baseline(" not in src


def test_cli_request_and_provider_envelope_smoke(tmp_path: Path):
    repo = Path(__file__).resolve().parents[1]
    packet_path = tmp_path / "source.json"
    request_path = tmp_path / "request.json"
    envelope_path = tmp_path / "envelope.json"
    packet_path.write_text(json.dumps(source_packet()))
    cp = subprocess.run(
        [
            sys.executable,
            str(repo / "scripts/spot_v4_macro_reasoning_request_v1.py"),
            "request",
            "--source-packet", str(packet_path),
            "--created-at", "2026-10-04T12:01:00Z",
            "--deadline-at", "2026-10-04T14:00:00Z",
            "--output", str(request_path),
        ],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    assert cp.returncode == 0, cp.stdout + cp.stderr
    cp = subprocess.run(
        [
            sys.executable,
            str(repo / "scripts/spot_v4_macro_reasoning_request_v1.py"),
            "provider-envelope",
            "--request", str(request_path),
            "--provider", "EXTERNAL_CHATGPT_AUTOMATION",
            "--enabled",
            "--output", str(envelope_path),
        ],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    assert cp.returncode == 0, cp.stdout + cp.stderr
    env = json.loads(envelope_path.read_text())
    assert env["network_call_count"] == 0
    assert env["transport"] == "RESTRICTED_FILE_BRIDGE"


def test_cli_import_result_creates_candidate_but_not_active_baseline(tmp_path: Path):
    repo = Path(__file__).resolve().parents[1]
    packet = source_packet()
    req = request(packet)
    res = result(req=req, packet=packet)
    packet_path = tmp_path / "source.json"
    req_path = tmp_path / "req.json"
    res_path = tmp_path / "res.json"
    out_path = tmp_path / "candidate.json"
    state_root = tmp_path / "spot_v4_weekly_macro_context_v1"
    packet_path.write_text(json.dumps(packet))
    req_path.write_text(json.dumps(req))
    res_path.write_text(json.dumps(res))
    cp = subprocess.run(
        [
            sys.executable,
            str(repo / "scripts/spot_v4_macro_reasoning_request_v1.py"),
            "import-result",
            "--request", str(req_path),
            "--source-packet", str(packet_path),
            "--result", str(res_path),
            "--state-root", str(state_root),
            "--persist",
            "--candidate-output", str(out_path),
        ],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    assert cp.returncode == 0, cp.stdout + cp.stderr
    candidate = json.loads(out_path.read_text())
    assert candidate["publish_status"] == "NOT_PUBLISHED"
    assert not (state_root / "macro_baseline_active.json").exists()


def test_provider_run_id_is_required():
    req = request()
    with pytest.raises(MacroReasoningValidationError, match="provider_run_id:REQUIRED"):
        build_reasoning_result(
            req,
            provider="EXTERNAL_CHATGPT_AUTOMATION",
            provider_run_id="",
            started_at="2026-10-04T12:02:00Z",
            completed_at="2026-10-04T12:10:00Z",
            output_payload=baseline(),
            reasoning_provenance={"mode": "test"},
        )


def test_late_provider_result_after_deadline_is_rejected():
    req = request()
    with pytest.raises(MacroReasoningValidationError, match="AFTER_REQUEST_DEADLINE"):
        build_reasoning_result(
            req,
            provider="EXTERNAL_CHATGPT_AUTOMATION",
            provider_run_id="late-run",
            started_at="2026-10-04T12:02:00Z",
            completed_at="2026-10-04T14:01:00Z",
            output_payload=baseline(),
            reasoning_provenance={"mode": "test"},
        )


def test_provider_retry_results_do_not_overwrite_prior_attempt(tmp_path: Path):
    packet = source_packet()
    req = request(packet)
    first = result(req=req, packet=packet)
    second = build_reasoning_result(
        req,
        provider="EXTERNAL_CHATGPT_AUTOMATION",
        provider_run_id="chatgpt-run-002",
        started_at="2026-10-04T12:11:00Z",
        completed_at="2026-10-04T12:12:00Z",
        output_payload=baseline(packet),
        reasoning_provenance={"mode": "retry"},
    )
    root = tmp_path / "spot_v4_weekly_macro_context_v1"
    a = persist_reasoning_result(first, request=req, state_root=root)
    b = persist_reasoning_result(second, request=req, state_root=root)
    assert a["result_path"] != b["result_path"]
    assert Path(a["result_path"]).exists()
    assert Path(b["result_path"]).exists()


def test_provider_cannot_upgrade_partial_calendar_to_verified():
    packet = build_weekly_source_packet(
        week_id=WEEK,
        generated_at=CUTOFF,
        btc_sop_packet=btc_packet(),
        calendar_events=calendar("PARTIAL"),
        cross_market={
            "us2y": source("US2Y", "us2y", 3.7),
            "us10y": source("US10Y", "us10y", 4.1),
            "dxy": source("DXY", "dxy", 98.5),
        },
        weekend_events=[],
    )
    req = request(packet, allow_partial=True)
    out = baseline(source_packet())
    src_event = packet["weekly_calendar"]["events"][0]
    out["scheduled_events"][0].update({
        "event_id": src_event["event_id"],
        "event_name": src_event["event_name"],
        "event_category": src_event["event_category"],
        "importance": src_event["importance"],
        "source_schedule": src_event["source_schedule"],
        "scheduled_at_utc": src_event["scheduled_at_utc"],
        "release_time_wib": src_event["release_time_wib"],
        "source_consensus": src_event["source_consensus"],
        "consensus": src_event["consensus"],
        "consensus_as_of": src_event["consensus_as_of"],
        "verification_status": "VERIFIED",
    })
    # Use a source row actually present in this partial packet.
    cal_src = next(x for x in packet["source_manifest"] if x["source_type"] == "ECONOMIC_CALENDAR")
    out["source_manifest"] = [{
        "source_id": cal_src["source_id"],
        "source_type": cal_src["source_type"],
        "publisher": cal_src["publisher"],
        "reference": cal_src["reference"],
        "retrieved_at": cal_src["retrieved_at"],
    }]
    res = result(req=req, packet=packet, output=out)
    with pytest.raises(MacroReasoningValidationError, match="verification_status:SOURCE_PACKET_MISMATCH|CANNOT_EXCEED_SOURCE_PACKET"):
        extract_weekly_baseline_candidate(request=req, source_packet=packet, result=res)


# M9C is a strict forecast-first bridge. Tests must not accidentally pass a
# calendar-only M1 as a complete weekly reasoning result.
def test_forecast_first_rejects_empty_m1_weekly_ranges():
    out = baseline()
    out["forecast_actual_ranges"] = []
    with pytest.raises(MacroReasoningValidationError, match="FORECAST_FIRST_REQUIRED"):
        extract_weekly_baseline_candidate(
            request=request(), source_packet=source_packet(),
            result=result(output=out),
        )


def test_forecast_first_rejects_missing_or_false_direction():
    for direction in (None, "NA", "UP", "FLAT"):
        out = baseline()
        if direction is None:
            out["forecast_actual_ranges"][0].pop("expected_direction")
        else:
            out["forecast_actual_ranges"][0]["expected_direction"] = direction
        with pytest.raises(MacroReasoningValidationError, match="expected_direction:"):
            extract_weekly_baseline_candidate(
                request=request(), source_packet=source_packet(),
                result=result(output=out),
            )


def test_forecast_first_rejects_out_of_range_or_missing_previous_consensus():
    for label, value, error in (
        ("point_forecast", 5.0, "point_forecast:OUTSIDE_RANGE"),
        ("low", None, "low:FINITE_NUMBER_REQUIRED"),
        ("previous", 2.0, "previous:SOURCE_PACKET_MISMATCH"),
        ("public_calendar_consensus", None, "consensus:FINITE_SOURCE_VALUE_REQUIRED"),
        ("unit", None, "unit:REQUIRED"),
        ("rationale", "", "rationale:REQUIRED"),
    ):
        out=baseline()
        out["forecast_actual_ranges"][0][label]=value
        with pytest.raises(MacroReasoningValidationError, match=error):
            extract_weekly_baseline_candidate(
                request=request(), source_packet=source_packet(),
                result=result(output=out),
            )


def test_forecast_first_requires_pre_release_and_preweek_timestamps():
    for t in ("2026-10-08T12:30:00Z", "2026-10-08T13:00:00Z"):
        out=baseline()
        out["forecast_actual_ranges"][0]["forecast_created_at_utc"]=t
        with pytest.raises(MacroReasoningValidationError, match="NOT_PRE_RELEASE"):
            extract_weekly_baseline_candidate(
                request=request(), source_packet=source_packet(),
                result=result(output=out),
            )
    out=baseline()
    out["generated_at"]="2026-10-05T00:00:00+07:00"
    out["generated_at_wib"]="2026-10-05T00:00:00+07:00"
    with pytest.raises(MacroReasoningValidationError, match="NOT_PREWEEK"):
        extract_weekly_baseline_candidate(
            request=request(), source_packet=source_packet(),
            result=result(output=out),
        )


def test_forecast_first_requires_btc_base_direction_and_scenarios():
    for key,value,error in (
        ("base_direction", None, "base_direction:UP_DOWN_SIDEWAYS_REQUIRED"),
        ("bull", [], "BASE_BULL_BEAR_NONEMPTY_REQUIRED"),
    ):
        out=baseline()
        out["btc_path"][key]=value
        with pytest.raises(MacroReasoningValidationError, match=error):
            extract_weekly_baseline_candidate(
                request=request(), source_packet=source_packet(),
                result=result(output=out),
            )


def test_forecast_first_rejects_forecast_for_unknown_or_duplicate_event():
    for change,error in (
        ("unknown", "event_id:NOT_IN_SOURCE_PACKET"),
        ("duplicate", "event_id:DUPLICATE"),
    ):
        out=baseline()
        if change=="unknown":
            out["forecast_actual_ranges"][0]["event_id"]="OTHER-UNKNOWN"
        else:
            out["forecast_actual_ranges"].append(dict(out["forecast_actual_ranges"][0]))
        with pytest.raises(MacroReasoningValidationError, match=error):
            extract_weekly_baseline_candidate(
                request=request(), source_packet=source_packet(),
                result=result(output=out),
            )
