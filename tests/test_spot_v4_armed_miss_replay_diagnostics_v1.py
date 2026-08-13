from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def load_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_armed_miss_replay_diagnostics_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_armed_miss_replay_diagnostics_v1_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def source_report():
    return {
        "model": "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1",
        "symbols": [
            {
                "symbol": "AAAUSDT",
                "anchor_at": "2026-08-01T00:00:00+00:00",
                "primary_candidate": {
                    "candidate_at": "2026-08-01T00:30:00+00:00",
                    "generation_number": 1,
                    "candidate_before_first_4": True,
                    "lead_minutes_before_4pct": 60.0,
                    "ordered_tp1_replay": {"state": "TP1_FIRST"},
                    "room": {"room_state": "PASS", "room_pct": 5.0, "open_room_policy_equivalent_proxy_used": False},
                    "generation_rearm": {"acceptance": {"ema13_hold_5m": 4, "ema13_hold_15m": 5}},
                },
            },
            {
                "symbol": "BBBUSDT",
                "anchor_at": "2026-08-01T01:00:00+00:00",
                "primary_candidate": {
                    "candidate_at": "2026-08-01T04:00:00+00:00",
                    "generation_number": 4,
                    "candidate_before_first_4": False,
                    "lead_minutes_before_4pct": -30.0,
                    "ordered_tp1_replay": {"state": "STOP_FIRST"},
                    "room": {"room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE", "room_pct": 4.0, "open_room_policy_equivalent_proxy_used": True},
                    "generation_rearm": {"acceptance": {"ema13_hold_5m": 4, "ema13_hold_15m": 4}},
                },
            },
            {
                "symbol": "CCCUSDT",
                "anchor_at": "2026-08-01T05:00:00+00:00",
                "primary_candidate": None,
            },
        ],
    }


def test_candidate_rows_preserve_fixed_source_candidates() -> None:
    m = load_module()
    rows = m.candidate_rows(source_report())
    assert [row["symbol"] for row in rows] == ["AAAUSDT", "BBBUSDT"]
    assert rows[0]["delay_from_anchor_minutes"] == 30.0
    assert rows[1]["delay_from_anchor_minutes"] == 180.0
    assert rows[0]["ema13_hold_max"] == 5
    assert rows[1]["open_room_proxy"] is True


def test_build_report_separates_hindsight_first4_from_ex_ante_rules() -> None:
    m = load_module()
    report = m.build_report(source_report())
    assert report["overall"]["count"] == 2
    assert report["overall"]["tp1_first"] == 1
    assert report["overall"]["stop_first"] == 1
    assert report["overall"]["tp1_rate_pct"] == 50.0
    assert report["by_before_first_4_hindsight_only"]["BEFORE_FIRST_4"]["tp1_rate_pct"] == 100.0
    assert report["by_before_first_4_hindsight_only"]["AFTER_FIRST_4"]["tp1_rate_pct"] == 0.0
    assert report["methodology"]["rule_sweep_status"] == "EXPLORATORY_SAME_COHORT_NOT_PROMOTION_EVIDENCE"
    assert report["safety"]["strategy_changed"] is False


def test_rule_sweep_uses_only_ex_ante_fields() -> None:
    m = load_module()
    rows = m.candidate_rows(source_report())
    rules = {row["rule"]: row for row in m.rule_sweep(rows)}
    assert rules["DELAY_LE_60M"]["count"] == 1
    assert rules["DELAY_LE_60M"]["tp1_rate_pct"] == 100.0
    assert rules["GEN_LE_2"]["count"] == 1
    assert rules["ROOM_EXPLICIT_RESISTANCE"]["count"] == 1
    assert all("FIRST_4" not in name for name in rules)


def test_temporal_split_is_deterministic() -> None:
    m = load_module()
    rows = m.candidate_rows(source_report())
    split = m.temporal_split(rows)
    assert split["split_index"] == 1
    assert split["train"]["symbols"] == ["AAAUSDT"]
    assert split["holdout"]["symbols"] == ["BBBUSDT"]
