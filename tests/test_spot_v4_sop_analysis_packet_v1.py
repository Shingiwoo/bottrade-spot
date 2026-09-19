from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "spot_v4_sop_analysis_packet_v1.py"
spec = importlib.util.spec_from_file_location("sop_packet", MODULE_PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def _runtime(tmp_path: Path, *, with_macro: bool = True) -> Path:
    root = tmp_path / "runtime"
    (root / "paper/frozen").mkdir(parents=True)
    (root / "paper/settlements").mkdir(parents=True)
    (root / "research/spot_v4_macro_context_v1/registrations").mkdir(parents=True)
    (root / "research/spot_v4_multi_strategy_paper_v1/signals").mkdir(parents=True)

    ready = {
        "canonical_ready": True,
        "status": "READY_SIGNAL",
        "model": "SPOT_V4_RC1_PAPER_REARM_OWNER_V1",
        "schema_version": "1.0.0",
        "strategy_version": "4.0.0-rc1-paper",
        "signal_id": "SIG-1",
        "generation_id": "GEN-1",
        "detection_id": "DET-1",
        "symbol": "TESTUSDT",
        "lane": "MEDIUM",
        "entry_reference": 100.0,
        "entry_zone": [99.5, 100.5],
        "invalid_below": 96.0,
        "ready_at": "2026-09-19T01:00:00Z",
        "trigger_at": "2026-09-19T01:00:00Z",
        "entry_type_source": "TEST_ENTRY_V1",
        "structure_valid": True,
        "blockers": [],
        "ex_ante_features": {
            "risk_pct": 4.0,
            "local_chase_pct": 1.0,
            "local_chase_limit_pct": 2.5,
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "ema13_hold_5m": 5,
            "ema13_hold_15m": 6,
            "volume_accel": 1.8,
            "opposing_volume_contracting": True,
        },
        "generation_rearm": {
            "blockers": [],
            "safety_blockers": [],
            "warnings": [],
        },
        "structure_provenance": {
            "model": "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1",
            "schema_version": "1.1.0",
            "structure_provenance_complete": True,
            "identity": {
                "strategy_id": "MOMENTUM",
                "detection_id": "DET-1",
            },
            "first_bos_at": "2026-09-19T00:55:00Z",
            "first_bos_price": 101.0,
            "first_bos_level": 100.8,
            "first_bos_tf": "5m",
            "first_bos_event_id": "BOS-1",
            "first_choch_at": "2026-09-19T00:30:00Z",
            "first_choch_price": 98.0,
            "first_choch_level": 97.8,
            "first_choch_tf": "15m",
            "first_choch_event_id": "CHOCH-1",
        },
        "target_intelligence_v2_features": {
            "model": "TARGET_FEATURES_V1",
            "schema_version": "1.0.0",
            "support_resistance": {
                "available": True,
                "inside_active_resistance": False,
                "by_timeframe": {
                    "5m": {
                        "timeframe": "5m",
                        "latest_at": "2026-09-19T00:59:59Z",
                        "latest_close": 100.0,
                        "atr": 1.0,
                        "zones": [
                            {
                                "direction": "SUPPORT",
                                "state": "ACTIVE",
                                "bottom": 97.0,
                                "top": 98.0,
                                "base_price": 97.5,
                                "timeframe": "5m",
                                "maturity_pass": True,
                                "strength_score": 5,
                                "available_at": "2026-09-19T00:40:00Z",
                                "zone_id": "S1",
                                "method": "PIVOT",
                            }
                        ],
                    },
                    "15m": {
                        "timeframe": "15m",
                        "latest_at": "2026-09-19T00:59:59Z",
                        "latest_close": 100.0,
                        "atr": 2.0,
                        "zones": [],
                    },
                    "1h": {
                        "timeframe": "1h",
                        "latest_at": "2026-09-19T00:59:59Z",
                        "latest_close": 100.0,
                        "atr": 3.0,
                        "zones": [],
                    },
                    "4h": {
                        "timeframe": "4h",
                        "latest_at": "2026-09-19T00:59:59Z",
                        "latest_close": 100.0,
                        "atr": 4.0,
                        "zones": [],
                    },
                },
            },
        },
        "targets": [
            {
                "level": 1,
                "price": 104.0,
                "return_pct": 4.0,
                "rr": 1.0,
                "kind": "CANONICAL",
                "source": "T1",
            },
            {
                "level": 2,
                "price": 111.0,
                "return_pct": 11.0,
                "rr": 2.75,
                "kind": "RESEARCH_EXTENSION",
                "source": "T2",
            },
        ],
    }
    (root / "paper/ready_feed.json").write_text(json.dumps([ready]))

    frozen = {
        "version": "SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V1",
        "schema_version": "1.0.0",
        "valid": True,
        "execution_effect": "NONE",
        "ready_mutated": False,
        "outcome_fields_present_at_freeze": [],
        "signal_id": "SIG-1",
        "generation_id": "GEN-1",
        "symbol": "TESTUSDT",
        "snapshot_id": "P4F-1",
        "trigger_at": "2026-09-19T01:00:00Z",
        "frozen_at": "2026-09-19T01:00:01Z",
        "entry_reference": 100.0,
        "entry_zone": [99.5, 100.5],
        "invalid_below": 96.0,
        "p2_target_ladder": {
            "version": "TARGET_LADDER_V1",
            "risk_pct": 4.0,
            "target_profile": {"profile": "CONTINUATION_TREND"},
            "targets": ready["targets"],
        },
    }
    (root / "paper/frozen/P4F-1.json").write_text(json.dumps(frozen))

    if with_macro:
        macro = {
            "detection_id": "DET-1",
            "symbol": "TESTUSDT",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "model": "MACRO_V1",
            "schema_version": "1.0.0",
            "btc": {
                "btc_closed_bar_cutoff_at": "2026-09-19T00:59:59Z",
                "btc_stress_state": "NEUTRAL",
            },
            "usdt_d": {
                "usdt_d_sample_at": "2026-09-19T00:58:00Z",
                "usdt_d_delta_1h_pct_points": -0.02,
            },
            "relative_strength": {
                "coin_closed_bar_cutoff_at": "2026-09-19T00:59:59Z",
                "coin_vs_btc_1h_pct_points": 2.0,
            },
        }
        (
            root
            / "research/spot_v4_macro_context_v1/registrations/DET-1.json"
        ).write_text(json.dumps(macro))
    return root


def test_decision_packet_parity_and_sop_candidate(tmp_path):
    root = _runtime(tmp_path)
    packet = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    assert packet["price"]["entry_reference"] == 100.0
    assert packet["risk"]["invalidation"] == 96.0
    assert packet["identity"]["generation_id"] == "GEN-1"
    assert packet["targets"][1]["price"] == 111.0
    assert packet["market"]["availability"] == "AVAILABLE_EXACT_DETECTION_JOIN"
    assert packet["sop_10pct_candidate"] is True
    assert packet["provenance"]["outcome_sources_read"] is False
    assert packet["provenance"]["p2_sources_read"] is False


def test_decision_packet_reproducible(tmp_path):
    root = _runtime(tmp_path)
    first = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    second = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    assert first == second
    assert first["provenance"]["packet_sha256"] == second["provenance"]["packet_sha256"]


def test_missing_market_and_flow_are_not_synthesized(tmp_path):
    root = _runtime(tmp_path, with_macro=False)
    packet = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    assert packet["market"]["availability"] == "NOT_AVAILABLE_EXACT_JOIN"
    assert packet["flow"]["funding"]["value"] is None
    assert (
        packet["flow"]["funding"]["availability"]
        == "NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE"
    )
    assert packet["sop_10pct_candidate"] is False
    assert "btc_usdt_d_not_fail" in packet["room_10pct"]["not_candidate_reasons"]


def test_decision_fails_closed_on_outcome_field_in_ready(tmp_path):
    root = _runtime(tmp_path)
    path = root / "paper/ready_feed.json"
    rows = json.loads(path.read_text())
    rows[0]["mfe_pct"] = 9.9
    path.write_text(json.dumps(rows))
    with pytest.raises(RuntimeError, match="DECISION_OUTCOME_LEAKAGE"):
        MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")


def test_decision_does_not_read_settlement(tmp_path, monkeypatch):
    root = _runtime(tmp_path)
    (root / "paper/settlements/P4F-1.json").write_text(
        json.dumps({"canonical_outcome": "STOP_FIRST"})
    )
    original = MOD._load_json

    def guarded(path):
        assert "/paper/settlements/" not in str(path)
        return original(path)

    monkeypatch.setattr(MOD, "_load_json", guarded)
    packet = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    assert packet["packet_class"] == "DECISION_PACKET"


def test_update_packet_is_separate_and_can_read_settlement(tmp_path):
    root = _runtime(tmp_path)
    decision = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    settlement = {
        "evaluated_at": "2026-09-19T05:00:00Z",
        "state": "FINAL_TP1_FIRST",
        "canonical_resolution": {
            "state": "TP1_FIRST",
            "event_at": "2026-09-19T02:00:00Z",
        },
        "policies": {},
    }
    (root / "paper/settlements/P4F-1.json").write_text(json.dumps(settlement))
    update = MOD.build_update_packet(
        runtime_root=root,
        signal_id="SIG-1",
        decision_packet=decision,
    )
    assert update["packet_class"] == "UPDATE_PACKET"
    assert update["monitoring"]["tp_reached"] == ["TP1"]
    assert update["provenance"]["can_feed_decision_packet"] is False
    assert (
        update["identity"]["decision_packet_sha256"]
        == decision["provenance"]["packet_sha256"]
    )


def test_sop_view_has_no_send_authority(tmp_path):
    root = _runtime(tmp_path)
    decision = MOD.build_decision_packet(runtime_root=root, signal_id="SIG-1")
    view = MOD.build_sop_view(decision)
    assert view["sop_10pct_candidate"] is True
    assert view["telegram_send_allowed"] is False
    assert view["authority"] == "PRESENTATION_ONLY"


def _write_msp_decision_snapshot(root: Path, *, signal_id: str = "MSP-TEST"):
    decisions = root / "research/spot_v4_multi_strategy_paper_v1/decisions"
    decisions.mkdir(parents=True, exist_ok=True)
    lifecycle = root / "research/spot_v4_multi_strategy_paper_v1/signals"
    lifecycle.mkdir(parents=True, exist_ok=True)

    signal = {
        "model": "SPOT_V4_MULTI_STRATEGY_PAPER_LIFECYCLE_V1",
        "schema_version": "1.0.0",
        "execution_effect": "PAPER_ONLY",
        "live_order_eligible": False,
        "historical_backfill": False,
        "outcome_used_for_selection": False,
        "strategy_id": "MACRO_SCALP_V1",
        "strategy_version": "1.2.1-paper",
        "signal_id": signal_id,
        "strategy_signal_key": "MACRO_SCALP_V1|TESTUSDT|DET-MSP-1",
        "symbol": "TESTUSDT",
        "source_identity_type": "detection_id",
        "source_identity": "DET-MSP-1",
        "generation_id": None,
        "detection_id": "DET-MSP-1",
        "decision_at": "2026-09-19T03:00:00Z",
        "entry_model": "FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_STRATEGY_DECISION",
        "lane": "FAST",
        "lane_source": "MACRO_SCALP_STRATEGY_CONTRACT_V1",
        "lane_native": True,
        "entry_type": "CURRENT_PRICE",
        "entry_type_source": "MACRO_SCALP_FORWARD_FILL_CONTRACT_V1",
        "entry_type_native": True,
        "entry_reference": 100.0,
        "invalid_below": 98.0,
        "targets": [
            {
                "level": 1, "label": "TP1", "price": 104.0,
                "raw_price": 104.02, "return_pct": 4.0, "rr": 2.0,
                "kind": "CANONICAL", "source": "MACRO_SCALP_CANONICAL_TP1",
            },
            {
                "level": 2, "label": "TP2", "price": 111.0,
                "raw_price": 111.04, "return_pct": 11.0, "rr": 5.5,
                "kind": "RESEARCH_EXTENSION", "source": "RESEARCH_EXTENSION_5R_OR_4PCT",
            },
        ],
        "target_count": 2,
        "targets_frozen_at": "2026-09-19T03:00:00Z",
        "targets_sha256": "test",
        "provenance": {
            "adapter": "MACRO_SCALP_V1_ADAPTER_V2",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "execution_policy_id": "MACRO_SCALP_QUALIFICATION_INVALIDATION_V2",
        },
        "structure_provenance": {
            "model": "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1",
            "schema_version": "1.1.0",
            "structure_provenance_complete": True,
            "entry_trigger_at": "2026-09-19T03:00:00Z",
            "first_bos_at": "2026-09-19T02:55:00Z",
            "first_bos_price": 100.0,
            "first_bos_level": 99.5,
            "first_bos_tf": "15m",
            "first_bos_event_id": "BOS-MSP",
            "first_choch_at": "2026-09-19T02:30:00Z",
            "first_choch_price": 98.5,
            "first_choch_level": 98.0,
            "first_choch_tf": "15m",
            "first_choch_event_id": "CHOCH-MSP",
        },
    }
    context = {
        "context_model": "SPOT_V4_MACRO_SCALP_DECISION_CONTEXT_V1",
        "context_schema_version": "1.0.0",
        "source_kind": "MACRO_SCALP_EXACT_DECISION_INPUTS",
        "early_detection": {
            "detection_id": "DET-MSP-1",
            "symbol": "TESTUSDT",
            "checkpoint_price": 99.0,
            "features_at_detection": {
                "ema13_hold_5m_closed": 5,
                "ema13_hold_15m_closed": 8,
            },
        },
        "macro_context": {
            "detection_id": "DET-MSP-1",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "btc": {
                "btc_closed_bar_cutoff_at": "2026-09-19T02:59:59Z",
                "btc_stress_state": "NEUTRAL",
            },
            "usdt_d": {
                "usdt_d_sample_at": "2026-09-19T02:58:00Z",
                "usdt_d_delta_1h_pct_points": -0.02,
            },
            "relative_strength": {
                "coin_closed_bar_cutoff_at": "2026-09-19T02:59:59Z",
                "coin_vs_btc_1h_pct_points": 1.5,
            },
        },
        "causal_geometry": {
            "model": "SPOT_V4_MACRO_SCALP_CAUSAL_GEOMETRY_V2",
            "plan": {
                "state": "MACRO_SCALP_POLICY_READY",
                "risk_pct": 2.0,
                "local_chase_pct_at_trigger": 0.5,
                "local_chase_limit_pct": 1.5,
                "room_pass": True,
                "room_available_pct": 12.0,
                "room_required_pct": 4.0,
                "inside_active_resistance": False,
            },
            "support_resistance": {
                "available": True,
                "inside_active_resistance": False,
                "by_timeframe": {
                    "15m": {
                        "timeframe": "15m",
                        "latest_at": "2026-09-19T02:59:59Z",
                        "latest_close": 100.0,
                        "atr": 1.0,
                        "zones": [],
                    }
                },
            },
        },
    }
    snapshot = {
        "model": "SPOT_V4_MULTI_STRATEGY_DECISION_SNAPSHOT_V1",
        "schema_version": "1.0.0",
        "execution_effect": "NONE",
        "immutable": True,
        "historical_reconstruction": False,
        "signal_id": signal_id,
        "symbol": "TESTUSDT",
        "strategy_id": "MACRO_SCALP_V1",
        "strategy_version": "1.2.1-paper",
        "source_identity_type": "detection_id",
        "source_identity": "DET-MSP-1",
        "generation_id": None,
        "detection_id": "DET-MSP-1",
        "decision_at": "2026-09-19T03:00:00Z",
        "decision_state": "AUTHORITATIVE_READY",
        "authoritative_ready": True,
        "ready_source": "MULTI_STRATEGY_PAPER",
        "ready_owner_contract": "MACRO_SCALP_V1",
        "canonical_ready": None,
        "canonical_ready_applicability": "NOT_APPLICABLE_MULTI_STRATEGY_OWNER",
        "causal_signal": signal,
        "decision_context": context,
        "outcome_fields_present": [],
    }
    snapshot["snapshot_sha256"] = MOD._canonical_hash(snapshot)
    (decisions / f"{signal_id}.json").write_text(json.dumps(snapshot))

    lifecycle_row = dict(signal)
    lifecycle_row.update({
        "state": "TP1_HIT",
        "fill_price": 100.1,
        "fill_at": "2026-09-19T03:01:00Z",
        "mfe_pct": 6.0,
        "mae_pct": -1.0,
        "first_hit_at": {"TP1": "2026-09-19T04:00:00Z", "TP2": None},
        "highest_tp_hit": 1,
        "invalid_at": None,
        "observed_at": "2026-09-19T04:00:00Z",
    })
    (lifecycle / f"{signal_id}.json").write_text(json.dumps(lifecycle_row))
    return snapshot


def test_msp_decision_packet_uses_immutable_snapshot_not_lifecycle(tmp_path, monkeypatch):
    root = _runtime(tmp_path)
    snapshot = _write_msp_decision_snapshot(root)
    original = MOD._load_json

    def guarded(path):
        assert "/signals/MSP-" not in str(path)
        return original(path)

    monkeypatch.setattr(MOD, "_load_json", guarded)
    packet = MOD.build_decision_packet(runtime_root=root, signal_id="MSP-TEST")
    assert packet["packet_version"] == "SOP_ANALYSIS_PACKET_V1_1"
    assert packet["qualification"]["authoritative_ready"] is True
    assert packet["qualification"]["canonical_ready"] is None
    assert packet["qualification"]["ready_owner_contract"] == "MACRO_SCALP_V1"
    assert packet["targets"][0]["target_authority"] == "CANONICAL"
    assert packet["targets"][1]["target_authority"] == "RESEARCH_EXTENSION"
    assert packet["targets"][1]["raw_price"] == 111.04
    assert packet["market"]["availability"] == "AVAILABLE_EXACT_DETECTION_JOIN"
    assert packet["room_10pct"]["checks"]["authoritative_ready_by_source_owner"] is True
    assert packet["provenance"]["lifecycle_source_read"] is False
    assert packet["source_decision"]["snapshot"]["snapshot_sha256"] == snapshot["snapshot_sha256"]


def test_msp_decision_packet_requires_prospective_snapshot(tmp_path):
    root = _runtime(tmp_path)
    lifecycle = root / "research/spot_v4_multi_strategy_paper_v1/signals"
    lifecycle.mkdir(parents=True, exist_ok=True)
    (lifecycle / "MSP-LEGACY.json").write_text(json.dumps({
        "signal_id": "MSP-LEGACY",
        "mfe_pct": 9.0,
        "fill_at": "2026-09-19T04:00:00Z",
    }))
    with pytest.raises(RuntimeError, match="MSP_DECISION_SNAPSHOT_NOT_FOUND"):
        MOD.build_decision_packet(runtime_root=root, signal_id="MSP-LEGACY")


def test_msp_update_still_reads_lifecycle_only_after_decision(tmp_path):
    root = _runtime(tmp_path)
    _write_msp_decision_snapshot(root)
    decision = MOD.build_decision_packet(runtime_root=root, signal_id="MSP-TEST")
    update = MOD.build_update_packet(
        runtime_root=root,
        signal_id="MSP-TEST",
        decision_packet=decision,
    )
    assert update["monitoring"]["mfe_pct"]["value"] == 6.0
    assert update["monitoring"]["tp_reached"] == ["TP1"]
    assert update["provenance"]["can_feed_decision_packet"] is False
