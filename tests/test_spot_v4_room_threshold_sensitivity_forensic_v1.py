from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_room_threshold_sensitivity_forensic_v1.py"

spec = importlib.util.spec_from_file_location("room_sensitivity_v1_test", SCRIPT)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def lane(*, blockers, room_valid, room_pct, outcome="TP1_FIRST", acceptance=True):
    return {
        "acceptance_found": acceptance,
        "accepted_at": "2026-08-06T03:00:00+00:00",
        "blockers": list(blockers),
        "room": {
            "room_valid": room_valid,
            "room_pct": room_pct,
            "minimum_room_pct": 4.0,
        },
        "ordered_tp1_replay": {"state": outcome},
        "strategy_ready_executable_shadow": False,
        "counterfactual_ready": False,
    }


def generation(number, lane_value):
    return {
        "generation_number": number,
        "original_trigger_at": f"2026-08-06T0{number}:00:00+00:00",
        "current": lane_value,
    }


def source_report(rows):
    return {
        "model": mod.SOURCE_MODEL,
        "summary": {"primary_identity_integrity_pass": True},
        "frame_errors": [],
        "symbols": rows,
    }


def symbol(symbol, generations):
    return {
        "symbol": symbol,
        "observation_id": f"{symbol}:OBS",
        "first_4pct_at": "2026-08-06T10:00:00+00:00",
        "generations": generations,
    }


def full_primary(extra=None):
    rows = [symbol(s, []) for s in mod.PRIMARY]
    if extra:
        by = {row["symbol"]: row for row in rows}
        for row in extra:
            by[row["symbol"]] = row
        rows = list(by.values())
    return rows


def test_parse_thresholds_preserves_order_and_uniqueness():
    assert mod.parse_thresholds("4,3,2,3") == (4.0, 3.0, 2.0)


def test_open_room_adapter_mismatch_is_cleared_without_lowering_threshold():
    blockers = ["ROOM_PCT_REQUIRED", "ROOM_INVALID_CURRENT_GENERATION"]
    result = mod._adjust_blockers(blockers, {"room_valid": True, "room_pct": None, "minimum_room_pct": 4.0}, threshold=4.0)
    assert result["adapter_mismatch_candidate"] is True
    assert result["source_contract_pass_without_numeric"] is True
    assert result["remaining_blockers"] == []
    assert result["threshold_only_candidate"] is True


def test_missing_numeric_room_stays_fail_closed_when_source_room_invalid():
    blockers = ["ROOM_PCT_REQUIRED", "ROOM_INVALID_CURRENT_GENERATION"]
    result = mod._adjust_blockers(blockers, {"room_valid": False, "room_pct": None}, threshold=2.0)
    assert result["threshold_only_candidate"] is False
    assert "ROOM_PCT_REQUIRED" in result["remaining_blockers"]


def test_numeric_room_3pct_passes_three_not_four():
    blockers = ["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:3.250000<4.000000"]
    room = {"room_valid": False, "room_pct": 3.25, "minimum_room_pct": 4.0}
    at4 = mod._adjust_blockers(blockers, room, threshold=4.0)
    at3 = mod._adjust_blockers(blockers, room, threshold=3.0)
    assert at4["threshold_only_candidate"] is False
    assert at3["threshold_only_candidate"] is True


def test_numeric_room_2pct_passes_two_not_three():
    blockers = ["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:2.500000<4.000000"]
    room = {"room_valid": False, "room_pct": 2.5, "minimum_room_pct": 4.0}
    assert mod._adjust_blockers(blockers, room, threshold=3.0)["threshold_only_candidate"] is False
    assert mod._adjust_blockers(blockers, room, threshold=2.0)["threshold_only_candidate"] is True


def test_non_room_blocker_is_never_removed():
    blockers = ["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:3.250000<4.000000", "TRIGGER_CONFIRMATION_REQUIRED"]
    room = {"room_valid": False, "room_pct": 3.25, "minimum_room_pct": 4.0}
    result = mod._adjust_blockers(blockers, room, threshold=3.0)
    assert result["threshold_only_candidate"] is False
    assert result["remaining_blockers"] == ["TRIGGER_CONFIRMATION_REQUIRED"]


def test_room_provenance_blocker_is_preserved_even_if_numeric_passes():
    blockers = ["ROOM_RECOMPUTE_REQUIRED", "ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:3.500000<4.000000"]
    room = {"room_valid": False, "room_pct": 3.5, "minimum_room_pct": 4.0}
    result = mod._adjust_blockers(blockers, room, threshold=3.0)
    assert result["provenance_blocked"] is True
    assert result["threshold_only_candidate"] is False
    assert "ROOM_RECOMPUTE_REQUIRED" in result["remaining_blockers"]


def test_build_report_counts_incremental_three_and_two_percent_candidates():
    tut = symbol("TUTUSDT", [
        generation(1, lane(blockers=["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:3.200000<4.000000"], room_valid=False, room_pct=3.2)),
    ])
    red = symbol("REDUSDT", [
        generation(1, lane(blockers=["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:2.400000<4.000000"], room_valid=False, room_pct=2.4, outcome="STOP_FIRST")),
    ])
    report = mod.build_report(source_report(full_primary([tut, red])), (4.0, 3.0, 2.0))
    thresholds = report["summary"]["thresholds"]
    assert thresholds["4"]["primary_candidate_symbol_count"] == 0
    assert thresholds["3"]["primary_candidate_symbol_count"] == 1
    assert thresholds["2"]["primary_candidate_symbol_count"] == 2
    assert thresholds["3"]["incremental_primary_symbols_vs_first_threshold"] == 1
    assert thresholds["2"]["incremental_primary_symbols_vs_first_threshold"] == 2


def test_candidate_selection_is_earliest_not_best_future_outcome():
    tut = symbol("TUTUSDT", [
        generation(1, lane(blockers=["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:3.500000<4.000000"], room_valid=False, room_pct=3.5, outcome="STOP_FIRST")),
        generation(2, lane(blockers=["ROOM_INVALID_CURRENT_GENERATION", "ROOM_BELOW_MIN:3.500000<4.000000"], room_valid=False, room_pct=3.5, outcome="TP1_FIRST")),
    ])
    # Ensure generation 2 is later.
    tut["generations"][1]["current"]["accepted_at"] = "2026-08-06T04:00:00+00:00"
    report = mod.build_report(source_report(full_primary([tut])), (3.0,))
    row = report["summary"]["thresholds"]["3"]
    assert row["primary_candidate_symbol_count"] == 1
    assert row["earliest_primary_outcomes"] == {"STOP_FIRST": 1}
    assert row["earliest_primary_candidates"][0]["generation_number"] == 1


def test_source_identity_must_pass():
    source = source_report(full_primary())
    source["summary"]["primary_identity_integrity_pass"] = False
    try:
        mod.build_report(source, (4.0, 3.0, 2.0))
    except RuntimeError as exc:
        assert str(exc) == "SOURCE_PRIMARY_IDENTITY_INTEGRITY_NOT_PASS"
    else:
        raise AssertionError("expected fail closed")
