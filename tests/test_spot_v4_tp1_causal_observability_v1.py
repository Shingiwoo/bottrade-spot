from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path

from screener_v33.spot_v4.multi_strategy_paper import build_frozen_signal
from screener_v33.spot_v4.structure_provenance_observability_v1 import (
    build_structure_provenance,
)
from screener_v33.spot_v4.tp1_causal_feature_snapshot_v1 import (
    build_tp1_causal_snapshot,
)


def _event(kind: str, at: str, close: float, level: float) -> dict:
    return {
        "direction": "BULLISH",
        "kind": kind,
        "event_at": at,
        "close": close,
        "level": level,
        "break_pct": 0.5,
        "pivot_confirmed_at": "2026-09-08T09:55:00Z",
    }


def _smc() -> dict:
    return {
        "internal_execution": {
            "fresh_bullish_choch_then_bos": True,
            "bullish_choch": _event("CHOCH", "2026-09-08T10:00:00Z", 101.0, 100.5),
            "bullish_bos_after_choch": _event("BOS", "2026-09-08T10:05:00Z", 102.0, 101.5),
        },
        "setup_structure": {
            "fresh_bullish_choch_then_bos": True,
            "bullish_choch": _event("CHOCH", "2026-09-08T10:15:00Z", 102.5, 102.0),
            "bullish_bos_after_choch": _event("BOS", "2026-09-08T10:30:00Z", 103.0, 102.8),
        },
    }


def test_structure_provenance_preserves_explicit_tf_and_secondary_semantics() -> None:
    result = build_structure_provenance(
        smc_confluence=_smc(),
        decision_at="2026-09-08T10:40:00Z",
        execution_tf="5m",
        setup_tf="15m",
        entry_trigger_tf="5m",
        secondary_configured_tf="1h",
        secondary_confirmation_confirmed=False,
        waited_for_secondary_confirmation=False,
        identity={"detection_id": "DET-X"},
    )
    assert result["first_choch_tf"] == "5m"
    assert result["first_choch_at"] == "2026-09-08T10:00:00Z"
    assert result["first_choch_price"] == 101.0
    assert result["first_choch_level"] == 100.5
    assert result["first_bos_tf"] == "5m"
    assert result["first_bos_at"] == "2026-09-08T10:05:00Z"
    assert result["entry_trigger_tf"] == "5m"
    assert result["secondary_configured_tf"] == "1h"
    assert result["secondary_confirmation_tf"] is None
    assert result["waited_for_secondary_confirmation"] is False
    assert result["structure_provenance_complete"] is True
    assert result["ready_mutation"] is False
    assert result["paper_execution_mutation"] is False
    assert result["live_order_change"] is False


def test_structure_event_after_decision_fails_closed() -> None:
    smc = _smc()
    smc["internal_execution"]["bullish_bos_after_choch"]["event_at"] = "2026-09-08T10:45:00Z"
    result = build_structure_provenance(
        smc_confluence=smc,
        decision_at="2026-09-08T10:40:00Z",
        execution_tf="5m",
        setup_tf="15m",
    )
    assert "INTERNAL_EXECUTION_EVENT_AFTER_DECISION" in result["provenance_errors"]
    # Any future-stamped structural evidence fails the aggregate completeness claim.
    assert result["structure_provenance_complete"] is False


def _bars(start_minute: int, count: int, base: float, after_jump: bool = False) -> list[dict]:
    rows = []
    for i in range(count):
        minute = start_minute + i
        hour = 10 + minute // 60
        mm = minute % 60
        close = base + 0.20 * i
        if after_jump and i == count - 1:
            close = base * 3
        rows.append({
            "open_time": f"2026-09-08T{hour:02d}:{mm:02d}:00Z",
            "open": close - 0.05,
            "high": close + 0.10,
            "low": close - 0.10,
            "close": close,
            "volume": 100 + i * 5,
        })
    return rows


def _signal() -> dict:
    return {
        "signal_id": "MSP-X",
        "symbol": "TESTUSDT",
        "strategy_id": "MACRO_SCALP_V1",
        "detection_id": "DET-X",
        "fill_at": "2026-09-08T10:00:00Z",
        "fill_price": 100.0,
        "entry_reference": 100.0,
        "invalid_below": 98.0,
        "targets": [{"label": "TP1", "level": 1, "price": 104.0}],
        "target_count": 1,
        "first_hit_at": {"TP1": "2026-09-08T10:20:00Z"},
        "provenance": {},
    }


def test_tp1_snapshot_is_invariant_to_future_append_and_rejects_future_context() -> None:
    base_1m = _bars(1, 20, 100.0)
    future = {
        "open_time": "2026-09-08T10:59:00Z",
        "open": 50.0, "high": 500.0, "low": 1.0, "close": 400.0, "volume": 999999.0,
    }
    bars5 = [
        {"open_time": f"2026-09-08T10:{m:02d}:00Z", "open": 100+m/10, "high": 101+m/10, "low": 99+m/10, "close": 100.5+m/10, "volume": 1000+m}
        for m in (0, 5, 10, 15, 20)
    ]
    bars15 = [
        {"open_time": f"2026-09-08T10:{m:02d}:00Z", "open": 100+m/10, "high": 101+m/10, "low": 99+m/10, "close": 100.5+m/10, "volume": 3000+m}
        for m in (0, 15)
    ]
    structure = build_structure_provenance(
        smc_confluence=_smc(), decision_at="2026-09-08T10:19:00Z", execution_tf="5m", setup_tf="15m"
    )
    common = dict(
        signal=_signal(),
        bars_5m=bars5,
        bars_15m=bars15,
        structure_provenance=structure,
        identity_context={"lane": "FAST", "entry_type": "CURRENT_PRICE", "rise_profile": "FAST_EXPLOSIVE"},
        decision_context={"observed_at": "2026-09-08T10:00:00Z", "btc": {"state": "NEUTRAL"}},
        tp1_event_context={"observed_at": "2026-09-08T10:19:59Z", "btc": {"state": "UP"}},
        support_resistance_at_tp1={"nearest_resistance_price": 108.0, "nearest_resistance_room_pct": 3.8461538},
    )
    first = build_tp1_causal_snapshot(bars_1m=base_1m, **common)
    second = build_tp1_causal_snapshot(bars_1m=base_1m + [future], **common)
    assert first["path"] == second["path"]
    assert first["volume_persistence"] == second["volume_persistence"]
    assert first["future_bars_used"] is False
    assert second["future_bars_used"] is False

    bad = deepcopy(common)
    bad["tp1_event_context"] = {"observed_at": "2026-09-08T10:21:00Z", "btc": {"state": "FUTURE"}}
    rejected = build_tp1_causal_snapshot(bars_1m=base_1m, **bad)
    assert rejected["tp1_event_context"] is None
    assert rejected["future_leakage_detected"] is True
    assert "TP1_EVENT_CONTEXT_AFTER_TP1" in rejected["causal_errors"]


def test_build_frozen_signal_additive_provenance_does_not_change_trade_geometry() -> None:
    provenance = build_structure_provenance(
        smc_confluence=_smc(), decision_at="2026-09-08T10:40:00Z", execution_tf="5m", setup_tf="15m"
    )
    kwargs = dict(
        strategy_id="MACRO_SCALP_V1",
        strategy_version="1.1.0-paper",
        symbol="TESTUSDT",
        source_identity_type="detection_id",
        source_identity="DET-X",
        decision_at="2026-09-08T10:40:00Z",
        entry_reference=100.0,
        invalid_below=98.0,
        targets=[{"price": 104.0}, {"price": 108.0}],
        canonical_tp1=104.0,
        entry_model="TEST",
        provenance={"adapter": "TEST"},
    )
    before = build_frozen_signal(**kwargs)
    after = build_frozen_signal(**kwargs, structure_provenance=provenance)
    for field in ("signal_id", "strategy_signal_key", "entry_reference", "invalid_below", "targets", "targets_sha256", "state"):
        assert before[field] == after[field]
    assert before["structure_provenance"] is None
    assert after["structure_provenance"]["model"] == "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1"


def test_sidecar_reuses_existing_snapshot_before_market_fetch(tmp_path, monkeypatch) -> None:
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_tp1_causal_feature_snapshot_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_tp1_causal_feature_snapshot_v1_testmod", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    signal_root = tmp_path / "signals-root"
    output_root = tmp_path / "output-root"
    macro_root = tmp_path / "macro"
    rise_root = tmp_path / "rise"
    (signal_root / "signals").mkdir(parents=True)
    (output_root / "snapshots").mkdir(parents=True)

    sid = "MSP-REUSE-TEST"
    signal = {
        "signal_id": sid,
        "symbol": "TESTUSDT",
        "fill_at": "2026-09-08T10:00:00Z",
        "first_hit_at": {"TP1": "2026-09-08T10:20:00Z"},
    }
    (signal_root / "signals" / f"{sid}.json").write_text(json.dumps(signal), encoding="utf-8")
    existing = {
        "model": "SPOT_V4_TP1_CAUSAL_FEATURE_SNAPSHOT_V1",
        "rich_feature_complete": True,
        "missing_feature_groups": [],
    }
    (output_root / "snapshots" / f"{sid}.json").write_text(json.dumps(existing), encoding="utf-8")

    def _must_not_fetch(**kwargs):
        raise AssertionError("build_one called for immutable existing snapshot")

    monkeypatch.setattr(module, "build_one", _must_not_fetch)
    summary = module.run(
        signal_root=signal_root,
        output_root=output_root,
        macro_root=macro_root,
        rise_root=rise_root,
        usdt_d_history=tmp_path / "usdt_d_history.jsonl",
        signal_id=None,
        snapshot_mode="NATIVE_FORWARD",
        forward_not_before=module._ts("2026-09-08T09:00:00Z"),
    )
    assert summary["created"] == 0
    assert summary["reused"] == 1
    assert summary["errors"] == []
    assert summary["snapshots"][0]["created"] is False


def test_native_forward_requires_activation_watermark(tmp_path) -> None:
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_tp1_causal_feature_snapshot_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_tp1_causal_feature_snapshot_v1_watermark", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.run(
            signal_root=tmp_path / "signals",
            output_root=tmp_path / "output",
            macro_root=tmp_path / "macro",
            rise_root=tmp_path / "rise",
            usdt_d_history=tmp_path / "usdt_d_history.jsonl",
            signal_id=None,
            snapshot_mode="NATIVE_FORWARD",
        )
    except ValueError as exc:
        assert str(exc) == "NATIVE_FORWARD_REQUIRES_FORWARD_NOT_BEFORE"
    else:
        raise AssertionError("NATIVE_FORWARD accepted without activation watermark")


def test_native_forward_skips_pre_activation_tp1_without_fetch(tmp_path, monkeypatch) -> None:
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_tp1_causal_feature_snapshot_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_tp1_causal_feature_snapshot_v1_preforward", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    signal_root = tmp_path / "signals-root"
    (signal_root / "signals").mkdir(parents=True)
    sid = "MSP-PRE-FORWARD"
    signal = {
        "signal_id": sid,
        "symbol": "TESTUSDT",
        "fill_at": "2026-09-08T10:00:00Z",
        "first_hit_at": {"TP1": "2026-09-08T10:20:00Z"},
    }
    (signal_root / "signals" / f"{sid}.json").write_text(json.dumps(signal), encoding="utf-8")

    def _must_not_fetch(**kwargs):
        raise AssertionError("build_one called for pre-forward signal")

    monkeypatch.setattr(module, "build_one", _must_not_fetch)
    summary = module.run(
        signal_root=signal_root,
        output_root=tmp_path / "output",
        macro_root=tmp_path / "macro",
        rise_root=tmp_path / "rise",
        usdt_d_history=tmp_path / "usdt_d_history.jsonl",
        signal_id=None,
        snapshot_mode="NATIVE_FORWARD",
        forward_not_before=module._ts("2026-09-08T10:21:00Z"),
    )
    assert summary["created"] == 0
    assert summary["reused"] == 0
    assert summary["skipped_pre_forward_start"] == 1
    assert summary["errors"] == []



def test_usdt_d_tp1_join_is_point_in_time_and_ignores_future_sample(tmp_path) -> None:
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_tp1_causal_feature_snapshot_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_tp1_usdtd_testmod", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    history = tmp_path / "usdt_d_history.jsonl"
    rows = [
        {"available": True, "observed_at": "2026-09-08T09:00:00Z", "usdt_d_pct": 6.90, "usdt_d_pct_ema": 6.90, "source": "TEST"},
        {"available": True, "observed_at": "2026-09-08T09:15:00Z", "usdt_d_pct": 6.88, "usdt_d_pct_ema": 6.89, "source": "TEST"},
        {"available": True, "observed_at": "2026-09-08T10:00:00Z", "usdt_d_pct": 6.84, "usdt_d_pct_ema": 6.86, "source": "TEST"},
        {"available": True, "observed_at": "2026-09-08T10:05:00Z", "usdt_d_pct": 1.00, "usdt_d_pct_ema": 1.00, "source": "FUTURE_MUST_NOT_BE_USED"},
    ]
    history.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    ctx = module._load_usdt_d_context(history, module._ts("2026-09-08T10:02:00Z"))
    assert ctx["available"] is True
    assert ctx["usdt_d_sample_at"] == "2026-09-08T10:00:00Z"
    assert ctx["source"] == "TEST"
    assert abs(ctx["usdt_d_delta_15m_pct_points"] - (-0.04)) < 1e-9
    assert abs(ctx["usdt_d_delta_1h_pct_points"] - (-0.06)) < 1e-9


def test_continuation_feed_persists_structure_provenance_and_identity_bridge() -> None:
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_live_rearm_shadow_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_live_rearm_obs_testmod", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    smc = _smc()
    evaluated = {
        "entry_reference": 100.0,
        "trigger_valid": True,
        "structure_valid": True,
        "research_plan": {"entry_reference": 100.0, "entry_zone": [99.7, 100.3], "invalid_below": 98.0, "tp1": 104.0, "state": "COUNTERFACTUAL_READY"},
        "execution_support": {"selected": {"invalid_below": 98.0}},
        "support_resistance": {},
        "target_intelligence_v2_features": {},
        "smc": {**smc, "production_confluence": True, "structure_score": 2, "execution_readiness_score": 4, "ready_direction_gate": {"passed": True}},
        "ema13_15m_acceptance": {"accepted": True, "observed_at": "2026-09-08T10:30:00Z", "price": 102.2, "timeframe": "15m"},
    }
    decision = {"qualified": True, "state": "V4_READY_CANDIDATE_SHADOW", "blockers": []}
    observation = {"first_discovered_at": "2026-09-08T09:00:00Z"}
    row = module._generation_feed_record(
        symbol="TESTUSDT",
        generation_id="SG-TEST",
        plan_snapshot_id="PLAN-TEST",
        accepted_at="2026-09-08T10:40:00Z",
        evaluated=evaluated,
        decision=decision,
        observation=observation,
    )
    assert row["lane"] == "FAST"
    assert row["lane_native"] is False
    assert row["entry_type"] == "CURRENT_PRICE"
    assert row["entry_type_native"] is False
    provenance = row["structure_provenance"]
    assert provenance["first_choch_tf"] == "5m"
    assert provenance["first_bos_tf"] == "5m"
    assert provenance["entry_trigger_tf"] == "5m"
    assert provenance["entry_trigger_type"] == "CLOSED_5M_BREAKOUT"
    assert provenance["secondary_confirmation_tf"] == "15m"
    assert provenance["secondary_confirmation_type"] == "EMA13_15M_ACCEPTANCE"
    assert provenance["waited_for_secondary_confirmation"] is True
    assert provenance["structure_provenance_complete"] is True
