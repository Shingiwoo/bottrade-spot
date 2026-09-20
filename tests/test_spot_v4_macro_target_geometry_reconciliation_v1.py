from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

from screener_v33.spot_v4.multi_strategy_paper import (
    STRATEGY_EXECUTION_POLICIES,
    STRATEGY_REGISTRY,
    SignalStore,
    adapt_macro_scalp,
    normalize_price_to_tick,
)

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research" / "spot_v4_macro_target_geometry_reconciliation_v1.py"
spec = importlib.util.spec_from_file_location("macro_target_recon", PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)

NOW = datetime(2026, 9, 20, 3, 0, tzinfo=UTC)


def _target_builder(record):
    tp1 = record["canonical_signal"]["targets"][0]["price"]
    return {
        "model": "SPOT_DYNAMIC_TARGET_LADDER_V1",
        "valid": True,
        "targets": [
            {"price": tp1, "source": "MACRO_SCALP_CANONICAL_TP1"},
            {"price": tp1 * 1.05, "source": "TEST_LATER"},
        ],
    }


def _geometry():
    return {
        "model": "SPOT_V4_MACRO_SCALP_CAUSAL_GEOMETRY_V2",
        "state": "MACRO_SCALP_POLICY_READY",
        "plan": {
            "state": "MACRO_SCALP_POLICY_READY",
            "entry_reference": 0.0464,
            "invalid_below": 0.0455,
            "tp1": 0.048256,
            "policy_id": "MACRO_SCALP_QUALIFICATION_INVALIDATION_V2",
            "policy_version": "2.1.0",
            "strategy_version": "1.2.1-paper",
        },
        "support_resistance": {},
        "smc": {
            "internal_execution": {
                "fresh_bullish_choch_then_bos": True,
                "bullish_choch": {"event_at": (NOW - timedelta(minutes=20)).isoformat(), "direction": "BULLISH", "kind": "CHOCH", "level": 0.0456, "price": 0.0457},
                "bullish_bos_after_choch": {"event_at": (NOW - timedelta(minutes=10)).isoformat(), "direction": "BULLISH", "kind": "BOS", "level": 0.0460, "price": 0.0461},
            },
            "setup_structure": {
                "fresh_bullish_choch_then_bos": True,
                "bullish_choch": {"event_at": (NOW - timedelta(hours=2)).isoformat(), "direction": "BULLISH", "kind": "CHOCH", "level": 0.0450, "price": 0.0451},
                "bullish_bos_after_choch": {"event_at": (NOW - timedelta(hours=1)).isoformat(), "direction": "BULLISH", "kind": "BOS", "level": 0.0455, "price": 0.0456},
            },
        },
    }


def test_target_minimum_ceil_is_distinct_from_later_target_floor():
    raw = 0.048256
    assert normalize_price_to_tick(raw, "0.0001", role="TARGET") == 0.0482
    assert normalize_price_to_tick(raw, "0.0001", role="TARGET_MINIMUM") == 0.0483


def test_macro_adapter_emits_121_and_preserves_minimum_tp1_after_tick(monkeypatch):
    import screener_v33.spot_v4.multi_strategy_paper as msp

    monkeypatch.setattr(
        msp,
        "build_structure_provenance",
        lambda **kwargs: {
            "structure_provenance_complete": True,
            "model": "TEST_STRUCTURE_PROVENANCE",
            "decision_at": NOW.isoformat(),
        },
    )
    signal = adapt_macro_scalp(
        early_registration={
            "symbol": "AXLUSDT",
            "detection_id": "DET-TEST",
            "detection_executable_fill_price": 0.0460,
            "detection_executable_fill_at": (NOW - timedelta(minutes=30)).isoformat(),
        },
        macro_context={"detection_id": "DET-TEST", "macro_regime": "BTC_NEUTRAL_USDTD_FALLING"},
        geometry=_geometry(),
        decision_at=NOW,
        target_builder=_target_builder,
        price_tick_size="0.0001",
    )
    assert signal["strategy_version"] == "1.2.1-paper"
    assert STRATEGY_REGISTRY["MACRO_SCALP_V1"]["version"] == "1.2.1-paper"
    assert STRATEGY_EXECUTION_POLICIES["MACRO_SCALP_V1"]["strategy_version"] == "1.2.1-paper"
    assert signal["entry_reference"] == 0.0464
    assert signal["invalid_below"] == 0.0455
    assert signal["targets"][0]["price"] == 0.0483
    edge = (signal["targets"][0]["price"] / signal["entry_reference"] - 1.0) * 100.0
    risk = (signal["entry_reference"] - signal["invalid_below"]) / signal["entry_reference"] * 100.0
    assert edge + 1e-9 >= max(4.0, 2.0 * risk)
    assert signal["provenance"]["canonical_tp1_normalization_policy"] == "LONG_MINIMUM_TARGET_CEIL_TO_TICK_V1"


def test_version_bump_does_not_duplicate_existing_source_identity(tmp_path, monkeypatch):
    import screener_v33.spot_v4.multi_strategy_paper as msp

    monkeypatch.setattr(
        msp,
        "build_structure_provenance",
        lambda **kwargs: {
            "structure_provenance_complete": True,
            "model": "TEST_STRUCTURE_PROVENANCE",
            "decision_at": NOW.isoformat(),
        },
    )
    store = SignalStore(tmp_path)
    first = adapt_macro_scalp(
        early_registration={"symbol": "AXLUSDT", "detection_id": "DET-TEST", "detection_executable_fill_price": 0.0460, "detection_executable_fill_at": (NOW - timedelta(minutes=30)).isoformat()},
        macro_context={"detection_id": "DET-TEST", "macro_regime": "BTC_NEUTRAL_USDTD_FALLING"},
        geometry=_geometry(),
        decision_at=NOW,
        target_builder=_target_builder,
        price_tick_size="0.0001",
    )
    old = deepcopy(first)
    old["strategy_version"] = "1.2.0-paper"
    old["signal_id"] = "MSP-OLD"
    frozen, created = store.freeze(old)
    assert created is True
    returned, created2 = store.freeze(first)
    assert created2 is False
    assert returned["signal_id"] == "MSP-OLD"


def test_reconciliation_safety_contract():
    assert MOD.SAFETY["authority"] == "RESEARCH_ONLY"
    assert MOD.SAFETY["historical_signal_mutation"] is False
    assert MOD.SAFETY["outcome_used_for_selection"] is False


def test_frozen_reconciliation_fixture_confirms_narrow_root_cause():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_macro_target_geometry_reconciliation_v1.json"
    )
    data = json.loads(fixture.read_text())
    assert data["model"] == MOD.MODEL
    assert data["dataset_sha256"] == (
        "3f8c36ec7854f4e89d21d4394cd8bc1713ed5efa82b665aa7dcb1b042030426b"
    )
    s = data["summary"]
    assert s["macro_plan_count"] == 209
    assert s["policy_version_counts"] == {"1.0.0": 43, "2.0.0": 3, "2.1.0": 163}
    assert s["current_policy_row_count"] == 163
    assert s["legacy_policy_row_count"] == 46
    assert s["current_policy_raw_contract_pass"] == 163
    assert s["current_policy_floor_contract_pass"] == 3
    assert s["current_policy_min_ceil_contract_pass"] == 163
    assert s["current_policy_entry_unchanged"] == 163
    assert s["current_policy_stop_unchanged"] == 163
    assert s["current_policy_one_tick_or_less"] == 163
    assert data["verdict"]["current_policy_tick_floor_root_cause_confirmed"] is True
    assert data["verdict"]["legacy_signal_rewrite"] is False
