from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load():
    name = "mtf_structure_entry_abcd_replay_v1"
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "research/mtf_structure_entry_abcd_replay_v1.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


MOD = _load()


def test_select_cohort_is_earliest_plan_bearing_and_does_not_need_outcome():
    dataset = {
        "rows": [
            {
                "symbol": "XUSDT",
                "cluster_id": "B",
                "decision_anchor_at": "2026-01-01T00:00:00Z",
                "owner_plans": [{
                    "decision_at": "2026-01-01T02:00:00Z",
                    "entry_price": 10,
                    "invalidation_price": 9,
                    "targets": [{"price": 12}],
                    "owner_strategy_id": "MACRO_SCALP_V1",
                }],
            },
            {
                "symbol": "XUSDT",
                "cluster_id": "A",
                "decision_anchor_at": "2026-01-01T00:00:00Z",
                "owner_plans": [{
                    "decision_at": "2026-01-01T01:00:00Z",
                    "entry_price": 8,
                    "invalidation_price": 7,
                    "targets": [{"price": 9}],
                    "owner_strategy_id": "CONTINUATION_V4",
                }],
            },
        ]
    }
    row = MOD.select_cohort(dataset, symbols=("XUSDT",))[0]
    assert row.cluster_id == "A"
    assert row.baseline_decision_at == "2026-01-01T01:00:00Z"
    assert row.baseline_entry == 8.0


def test_first_touch_marks_ambiguous_same_bar_fail_closed():
    frame = pd.DataFrame([
        {
            "close_time": pd.Timestamp("2026-01-01T00:05:00Z"),
            "high": 12.0,
            "low": 8.0,
        }
    ])
    result = MOD._first_touch(frame, tp1=11.0, stop=9.0)
    assert result["first_event"] == "AMBIGUOUS_SAME_5M_BAR"


def test_anti_chase_matches_ema13_extension_contract():
    close15 = [100.0] * 20 + [105.0]
    close5 = [100.0] * 20 + [105.0]
    frames = {
        "15m": pd.DataFrame({"close": close15}),
        "5m": pd.DataFrame({"close": close5}),
    }
    result = MOD._anti_chase(frames, 110.0)
    assert "ema13_extension_15m_pct" in result
    assert result["source_semantics"] == "SONAR_FAST_EMA13_CHASE_COMPAT"


def test_summary_keeps_variants_separate():
    base = {
        "TP1_first": True,
        "direct_SL": False,
        "chase": False,
        "false_early_validation": None,
        "hit_plus_4": True,
        "hit_plus_8": False,
        "hit_plus_10": False,
        "hit_plus_20": False,
        "entry_lead_minutes_vs_baseline": 0,
        "entry_price_improvement_pct": 0,
        "RR_at_entry": 2,
        "MFE_24h": 5,
        "MAE_24h": -1,
    }
    rows = [
        {"variant": "A", **base},
        {
            "variant": "B",
            **base,
            "entry_lead_minutes_vs_baseline": 30,
            "false_early_validation": False,
        },
    ]
    summary = MOD.summarize(rows)
    assert summary["A"]["entry_count"] == 1
    assert summary["B"]["entry_count"] == 1
    assert summary["B"]["median_entry_lead_minutes_vs_baseline"] == 30.0
    assert summary["C"]["entry_count"] == 0


def test_safety_contract_remains_research_only():
    assert MOD.SAFETY["entry_authority_change"] is False
    assert MOD.SAFETY["ready_mutation"] is False
    assert MOD.SAFETY["paper_mutation"] is False
    assert MOD.SAFETY["canonical_snr_replacement"] is False
    assert MOD.SAFETY["be_mutation"] is False
    assert MOD.SAFETY["live_order_change"] is False
    assert MOD.SAFETY["selection_uses_outcome"] is False


def test_frozen_preregister_matches_point_in_time_dataset():
    import json

    dataset = json.loads(
        (ROOT / "research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json").read_text()
    )
    prereg = json.loads(
        (ROOT / "research/fixtures/spot_v4_mtf_structure_entry_abcd_replay_v1_preregister.json").read_text()
    )
    cohort = MOD.select_cohort(dataset)
    rows = [{
        "symbol": x.symbol,
        "cluster_id": x.cluster_id,
        "decision_anchor_at": x.decision_anchor_at,
        "baseline_decision_at": x.baseline_decision_at,
        "baseline_entry": x.baseline_entry,
        "baseline_invalid": x.baseline_invalid,
        "baseline_tp1": x.baseline_tp1,
        "lane": x.lane,
        "strategy": x.strategy,
        "signal_id": x.signal_id,
        "regime": x.regime,
    } for x in cohort]

    assert MOD._json_hash(rows) == prereg["cohort_sha256"]
    assert [row["symbol"] for row in rows] == list(MOD.DEFAULT_SYMBOLS)
    assert prereg["selection_uses_outcome"] is False
    assert "NO_NEW_PRICE_THRESHOLD" in prereg["variant_contract"]["D"]


def test_first_touch_time_is_measured_from_entry_timestamp():
    frame = pd.DataFrame([
        {
            "close_time": pd.Timestamp("2026-01-01T00:05:00Z"),
            "high": 11.5,
            "low": 9.5,
        }
    ])
    result = MOD._first_touch(
        frame,
        tp1=11.0,
        stop=9.0,
        entry_at=pd.Timestamp("2026-01-01T00:00:00Z"),
    )
    assert result["first_event"] == "TP1"
    assert result["time_to_tp1_min"] == 5.0


def test_first_touch_keeps_both_independent_times_and_orders_first_event():
    frame = pd.DataFrame([
        {
            "close_time": pd.Timestamp("2026-01-01T00:05:00Z"),
            "high": 11.5,
            "low": 9.5,
        },
        {
            "close_time": pd.Timestamp("2026-01-01T00:10:00Z"),
            "high": 10.5,
            "low": 8.5,
        },
    ])
    result = MOD._first_touch(
        frame,
        tp1=11.0,
        stop=9.0,
        entry_at=pd.Timestamp("2026-01-01T00:00:00Z"),
    )
    assert result["first_event"] == "TP1"
    assert result["time_to_tp1_min"] == 5.0
    assert result["time_to_sl_min"] == 10.0


def test_anchor_plus10_mover_is_independent_of_variant_entry():
    item = MOD.CohortItem(
        symbol="XUSDT",
        cluster_id="X",
        decision_anchor_at="2026-01-01T00:00:00Z",
        baseline_decision_at="2026-01-01T01:00:00Z",
        baseline_entry=100.0,
        baseline_invalid=95.0,
        baseline_tp1=104.0,
        lane="FAST",
        strategy="MACRO_SCALP_V1",
        signal_id="SIG",
        regime=None,
        row={},
        plan={},
    )
    frame = pd.DataFrame([
        {
            "close_time": pd.Timestamp("2026-01-01T00:00:00Z"),
            "close": 100.0,
            "high": 100.0,
            "low": 99.0,
        },
        {
            "close_time": pd.Timestamp("2026-01-01T01:00:00Z"),
            "close": 109.0,
            "high": 111.0,
            "low": 99.0,
        },
    ])
    assert MOD._anchor_plus10_mover({"5m": frame}, item) is True
