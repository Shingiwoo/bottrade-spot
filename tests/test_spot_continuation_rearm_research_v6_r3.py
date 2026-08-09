from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v6_r3.py"
spec = importlib.util.spec_from_file_location("spot_continuation_rearm_research_v6_r3_tested", SCRIPT)
assert spec is not None and spec.loader is not None
r3 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = r3
spec.loader.exec_module(r3)


def _generation(number: int, risk: float, age_minutes: int, outcome: str, mfe: float, *, chase: float, vol: float, entry: float = 1.0):
    support_confirmed = f"2026-08-08T07:{55-age_minutes:02d}:00+00:00"
    return {
        "generation_number": number,
        "trigger_at": "2026-08-08T07:55:00+00:00",
        "entry_reference": entry,
        "breakout_level": entry / (1.0 + chase / 100.0),
        "local_chase_pct": chase,
        "volume_accel": vol,
        "strategy_ready_executable_shadow": True,
        "execution_support": {
            "selected": {
                "source": "ACCEPTED_ROLE_REVERSAL_SUPPORT",
                "timeframe": "5m",
                "support_price": entry * (1.0 - risk / 200.0),
                "confirmed_at": support_confirmed,
                "provenance": "ROLE_REVERSAL",
            }
        },
        "research_plan": {
            "risk_pct": risk,
            "tp1": entry * (1.0 + max(4.0, risk * 2.0) / 100.0),
        },
        "smc": {
            "structure_score": 2,
            "execution_readiness_score": 4,
            "production_confluence": True,
        },
        "support_resistance": {"room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE"},
        "ordered_tp1_replay": {
            "state": outcome,
            "mfe_pct_until_event": mfe,
            "mae_pct_until_event": -1.0,
        },
    }


def test_generation_features_keeps_canonical_and_separate_four_pct_milestone():
    generation = _generation(3, 3.75, 20, "STOP_FIRST", 4.36, chase=0.20, vol=3.48)
    row = r3.generation_features("TUTUSDT", "LINEAGE-X", generation)
    assert row["canonical_outcome"] == "STOP_FIRST"
    assert row["milestone_outcome"] == "FOUR_PCT_BEFORE_STOP"
    assert row["four_pct_before_terminal"] is True
    assert row["tp1_distance_pct"] > 7.0


def test_quality_rules_select_compact_balanced_generation_only():
    losing = r3.generation_features(
        "TUTUSDT", "LINEAGE-X",
        _generation(11, 2.50, 15, "STOP_FIRST", 1.19, chase=0.657, vol=1.05),
    )
    winner = r3.generation_features(
        "TUTUSDT", "LINEAGE-X",
        _generation(24, 1.95, 5, "TP1_FIRST", 7.76, chase=0.266, vol=1.36),
    )
    losing_flags = r3.rule_flags(losing)
    winner_flags = r3.rule_flags(winner)
    assert losing_flags["BALANCED_REACCELERATION"] is False
    assert winner_flags["BALANCED_REACCELERATION"] is True
    assert winner_flags["RISK_LE_2P0"] is True


def test_rule_summary_reports_small_sample_and_does_not_relabel_stop():
    stop = r3.generation_features(
        "TUTUSDT", "LINEAGE-X",
        _generation(3, 3.75, 20, "STOP_FIRST", 4.36, chase=0.20, vol=3.48),
    )
    win = r3.generation_features(
        "TUTUSDT", "LINEAGE-X",
        _generation(24, 1.95, 5, "TP1_FIRST", 7.76, chase=0.266, vol=1.36),
    )
    for row in (stop, win):
        row["rule_flags"] = r3.rule_flags(row)
    summary = r3.summarize_rule([stop, win], "RISK_LE_2P0")
    assert summary["selected_count"] == 1
    assert summary["tp1_first_count"] == 1
    assert summary["canonical_tp1_rate_pct"] == 100.0
    assert summary["small_sample_warning"] is True
    assert stop["canonical_outcome"] == "STOP_FIRST"


def test_build_report_reads_v6_style_json(tmp_path: Path):
    payload = {
        "model": "SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6",
        "generation_audit": {
            "rows": [
                {
                    "symbol": "TUTUSDT",
                    "rearm_lineage_id": "LINEAGE-X",
                    "generations": [
                        _generation(24, 1.95, 5, "TP1_FIRST", 7.76, chase=0.266, vol=1.36)
                    ],
                }
            ]
        },
    }
    path = tmp_path / "report.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    report = r3.build_report([path])
    assert report["read_only"] is True
    assert report["ready_generation_count"] == 1
    assert report["symbol_count"] == 1
    assert report["canonical_outcomes"] == {"TP1_FIRST": 1}
    assert report["safety"]["core_thresholds_changed"] is False
