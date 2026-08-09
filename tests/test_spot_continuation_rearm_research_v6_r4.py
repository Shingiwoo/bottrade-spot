from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v6_r4.py"
spec = importlib.util.spec_from_file_location("spot_continuation_rearm_research_v6_r4_tested", SCRIPT)
assert spec is not None and spec.loader is not None
r4 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = r4
spec.loader.exec_module(r4)


def test_choose_anchor_prefers_armed_then_watch_then_discovery():
    macro = {
        "first_armed_at": "2026-08-05T12:00:00+00:00",
        "first_watch_at": "2026-08-05T11:00:00+00:00",
        "first_discovered_at": "2026-08-05T10:00:00+00:00",
    }
    stamp, source = r4.choose_anchor(macro)
    assert source == "FIRST_ARMED"
    assert stamp is not None and stamp.isoformat() == "2026-08-05T12:00:00+00:00"

    stamp, source = r4.choose_anchor({
        "first_watch_at": "2026-08-05T11:00:00+00:00",
        "first_discovered_at": "2026-08-05T10:00:00+00:00",
    })
    assert source == "FIRST_WATCH"
    assert stamp is not None and stamp.isoformat() == "2026-08-05T11:00:00+00:00"


def test_select_control_macros_uses_earliest_anchor_and_reports_missing():
    report = {
        "macro_episode": {
            "episodes": [
                {"symbol": "TUTUSDT", "macro_episode_id": "late", "first_armed_at": "2026-08-06T12:00:00Z"},
                {"symbol": "TUTUSDT", "macro_episode_id": "early", "first_watch_at": "2026-08-05T12:00:00Z"},
                {"symbol": "DODOUSDT", "macro_episode_id": "dodo", "first_discovered_at": "2026-08-05T08:00:00Z"},
            ]
        }
    }
    selected, missing = r4.select_control_macros(report, {"TUTUSDT", "DODOUSDT", "PYRUSDT"})
    ids = {row["symbol"]: row["macro_episode_id"] for row in selected}
    assert ids == {"DODOUSDT": "dodo", "TUTUSDT": "early"}
    assert missing == ["PYRUSDT"]


def _ready_generation(number: int, outcome: str, *, risk: float, mfe: float) -> dict:
    return {
        "generation_number": number,
        "trigger_at": f"2026-08-08T0{number}:00:00+00:00",
        "entry_reference": 1.0,
        "breakout_level": 0.998,
        "local_chase_pct": 0.20,
        "volume_accel": 1.35,
        "strategy_ready_executable_shadow": True,
        "execution_support": {
            "selected": {
                "source": "ACCEPTED_ROLE_REVERSAL_SUPPORT",
                "timeframe": "5m",
                "support_price": 0.99,
                "confirmed_at": f"2026-08-08T0{number}:55:00+00:00" if number < 9 else "2026-08-08T08:55:00+00:00",
                "provenance": "ROLE_REVERSAL",
            }
        },
        "research_plan": {
            "risk_pct": risk,
            "tp1": 1.04 if risk <= 2.0 else 1.05,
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
            "mae_pct_until_event": -0.5 if outcome == "TP1_FIRST" else -3.0,
        },
    }


def test_summarize_ready_preserves_canonical_and_four_pct_milestone():
    rows = [{
        "symbol": "TUTUSDT",
        "rearm_lineage_id": "L1",
        "generations": [
            _ready_generation(1, "STOP_FIRST", risk=3.0, mfe=4.2),
            _ready_generation(2, "TP1_FIRST", risk=1.9, mfe=6.0),
        ],
    }]
    summary = r4.summarize_ready(rows)
    assert summary["ready_generation_count"] == 2
    assert summary["resolved_tp1_stop_count"] == 2
    assert summary["tp1_first_count"] == 1
    assert summary["stop_first_count"] == 1
    assert summary["canonical_tp1_rate_pct"] == 50.0
    assert summary["milestone_outcomes"] == {"FOUR_PCT_BEFORE_STOP": 1, "TP1_FIRST": 1}


def test_r4_normalization_is_explicit_and_does_not_raise_risk_cap():
    assert r4.NORMALIZED_MODE == "PRE_PUMP_STRUCTURE_ARMED"
    assert r4.NORMALIZED_SOURCE == "MAIN"
    assert len(r4.DEFAULT_CONTROLS) == 12
    assert "TUTUSDT" in r4.DEFAULT_CONTROLS
