from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_room_semantics_revalidation_r1.py"

spec = importlib.util.spec_from_file_location("spot_v4_room_semantics_revalidation_r1_test", SCRIPT)
assert spec is not None and spec.loader is not None
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def zone(*, direction="RESISTANCE", state="ACTIVE", bottom=104.0, top=105.0, strength=20.0):
    return {
        "direction": direction,
        "state": state,
        "bottom": bottom,
        "top": top,
        "strength_score": strength,
        "timeframe": "X",
        "zone_id": "Z",
    }


def test_open_room_is_explicit_pass_without_numeric_proxy() -> None:
    recomputed = {
        "nearest_resistance": None,
        "nearest_resistance_room_pct": None,
        "inside_active_resistance": False,
        "by_timeframe": {"4h": {"available": True, "zones": [zone(direction="SUPPORT")] }},
    }
    result = MOD.classify_room_semantics(recomputed)
    assert result["room_state"] == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    assert result["room_gate_pass"] is True
    assert result["room_pct"] is None


def test_missing_room_evidence_is_not_open_room() -> None:
    recomputed = {
        "nearest_resistance": None,
        "nearest_resistance_room_pct": None,
        "inside_active_resistance": False,
        "by_timeframe": {"4h": {"available": False, "zones": []}},
    }
    result = MOD.classify_room_semantics(recomputed)
    assert result["room_state"] == "ROOM_EVIDENCE_UNAVAILABLE"
    assert result["room_gate_pass"] is False


def test_numeric_room_threshold_stays_four_percent() -> None:
    base = {
        "nearest_resistance": zone(bottom=103.0, top=104.0),
        "inside_active_resistance": False,
        "by_timeframe": {"4h": {"available": True, "zones": [zone(bottom=103.0, top=104.0)]}},
    }
    fail = MOD.classify_room_semantics({**base, "nearest_resistance_room_pct": 3.999})
    passed = MOD.classify_room_semantics({**base, "nearest_resistance_room_pct": 4.0})
    assert fail["room_state"] == "NUMERIC_ROOM_FAIL"
    assert fail["room_gate_pass"] is False
    assert passed["room_state"] == "NUMERIC_ROOM_PASS"
    assert passed["room_gate_pass"] is True


def test_inside_active_resistance_fails_closed() -> None:
    result = MOD.classify_room_semantics({
        "nearest_resistance": zone(bottom=99.0, top=101.0),
        "nearest_resistance_room_pct": 0.0,
        "inside_active_resistance": True,
        "by_timeframe": {"1h": {"available": True, "zones": [zone(bottom=99.0, top=101.0)]}},
    })
    assert result["room_state"] == "INSIDE_ACTIVE_RESISTANCE"
    assert result["room_gate_pass"] is False


def test_overlay_6h_8h_12h_1d_1w_never_has_gate_effect() -> None:
    payload = {"zones": [zone(bottom=102.0, top=103.0)], "bar_count": 100}
    for timeframe in MOD.COMPARE_TIMEFRAMES:
        result = MOD.compare_resistance_overlay(payload, entry_reference=100.0, timeframe=timeframe)
        assert result["timeframe"] == timeframe
        assert result["gate_effect"] == "NONE"
        assert result["room_pct"] == 2.0
        assert result["within_4pct"] is True


def test_overlay_selects_nearest_active_resistance_only() -> None:
    payload = {
        "zones": [
            zone(bottom=108.0, top=109.0, strength=50.0),
            zone(bottom=103.0, top=104.0, strength=10.0),
            zone(bottom=101.0, top=102.0, state="MITIGATED", strength=99.0),
            zone(direction="SUPPORT", bottom=99.0, top=100.0, strength=99.0),
        ],
        "bar_count": 50,
    }
    result = MOD.compare_resistance_overlay(payload, entry_reference=100.0, timeframe="12h")
    assert result["room_pct"] == 3.0
    assert result["nearest_resistance"]["bottom"] == 103.0


def test_room_blocker_taxonomy_preserves_non_room_blockers() -> None:
    blockers = [
        "ROOM_INVALID_CURRENT_GENERATION",
        "ROOM_BELOW_MIN:1.000000<4.000000",
        "TRIGGER_CONFIRMATION_REQUIRED",
        "SMC_DIRECTION_REVALIDATION_REQUIRED",
    ]
    assert MOD.non_room_blockers(blockers) == [
        "TRIGGER_CONFIRMATION_REQUIRED",
        "SMC_DIRECTION_REVALIDATION_REQUIRED",
    ]


def test_report_constants_do_not_promote_comparison_timeframes() -> None:
    assert MOD.CANONICAL_TIMEFRAMES == ("5m", "15m", "1h", "4h")
    assert MOD.COMPARE_TIMEFRAMES == ("6h", "8h", "12h", "1d", "1w")
    assert MOD.ACTIVE_ROOM_MIN_PCT == 4.0
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.THRESHOLD_CHANGE == "NO"
