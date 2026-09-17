from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_fair_admission_scheduler_shadow_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_fair_admission_scheduler_shadow_v1", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

NOW = datetime(2026, 8, 17, 15, 0, tzinfo=UTC)


def observation(*, watch=False, armed=False, move=0.0, minutes_old=0):
    discovered = NOW - timedelta(minutes=minutes_old)
    return {
        "first_discovered_at": discovered.isoformat(),
        "last_observed_at": NOW.isoformat(),
        "last_forward_return_pct": move,
        "max_forward_return_pct": move,
        "first_watch_at": NOW.isoformat() if watch else None,
        "first_armed_at": NOW.isoformat() if armed else None,
    }


def test_current_priority_exposes_watch_rank_dominance_over_large_unwatched_mover():
    pool = MOD.build_eligible_pool({"WATCHED": observation(watch=True, move=1.0), "UNWATCHED": observation(move=100.0)}, now=NOW, active_hours=8)
    assert MOD.select_current_priority(pool, 1)[0]["symbol"] == "WATCHED"


def test_recent_discovery_pool_does_not_require_watch_or_armed():
    pool = MOD.build_eligible_pool({"WATCHED": observation(watch=True), "UNWATCHED": observation()}, now=NOW, active_hours=8)
    assert {row["symbol"] for row in pool} == {"WATCHED", "UNWATCHED"}


def test_stale_discovery_is_removed_by_active_window():
    pool = MOD.build_eligible_pool({"FRESH": observation(minutes_old=5), "STALE": {**observation(minutes_old=600), "last_observed_at": (NOW - timedelta(hours=9)).isoformat()}}, now=NOW, active_hours=8)
    assert [row["symbol"] for row in pool] == ["FRESH"]


def test_474_symbols_require_32_fair_slots_for_75_minute_target():
    assert MOD.required_fairness_slots(pool_count=474, max_symbols=60, cadence_minutes=5, target_coverage_minutes=75) == 32


def test_pool_within_budget_requires_no_fairness_reservation():
    assert MOD.required_fairness_slots(pool_count=50, max_symbols=60, cadence_minutes=5, target_coverage_minutes=75) == 0


def test_fair_selection_preserves_budget_and_has_no_duplicates():
    observations = {f"S{i}": observation(watch=i < 60, move=float(100 - i), minutes_old=i) for i in range(100)}
    pool = MOD.build_eligible_pool(observations, now=NOW, active_hours=8)
    fair, meta = MOD.select_fair_shadow(pool, state={"symbols": {}}, max_symbols=60, cadence_minutes=5, target_coverage_minutes=75)
    symbols = [row["symbol"] for row in fair]
    assert len(symbols) == 60
    assert len(set(symbols)) == 60
    assert meta["fairness_slots"] == 7
    assert meta["priority_slots"] == 53


def test_never_selected_symbol_is_prioritized_by_fair_lane():
    pool = MOD.build_eligible_pool({"OLD_SELECTED": observation(watch=True, move=10.0, minutes_old=100), "NEVER_SELECTED": observation(move=0.1, minutes_old=90), "OTHER": observation(watch=True, move=9.0, minutes_old=80)}, now=NOW, active_hours=8)
    state = {"symbols": {"OLD_SELECTED": {"last_selected_at": (NOW - timedelta(minutes=5)).isoformat()}, "OTHER": {"last_selected_at": (NOW - timedelta(minutes=10)).isoformat()}}}
    ranked = sorted(pool, key=lambda row: MOD.fairness_key(row, state))
    assert ranked[0]["symbol"] == "NEVER_SELECTED"


def test_state_updates_only_shadow_selection_history():
    pool = MOD.build_eligible_pool({"A": observation(), "B": observation()}, now=NOW, active_hours=8)
    state = MOD.update_selection_state({}, [pool[0]], observed_at=NOW)
    assert set(state["symbols"]) == {"A"}
    assert state["symbols"]["A"]["selected_count"] == 1


def test_cycle_report_explicitly_has_zero_execution_effect():
    pool = MOD.build_eligible_pool({"A": observation(), "B": observation()}, now=NOW, active_hours=8)
    current = MOD.select_current_priority(pool, 1)
    fair, meta = MOD.select_fair_shadow(pool, state={"symbols": {}}, max_symbols=1, cadence_minutes=5, target_coverage_minutes=75)
    report = MOD.build_cycle_report(pool=pool, current=current, fair=fair, meta=meta, observed_at=NOW)
    assert report["market_data_requests_added"] == 0
    assert report["ready_created"] == 0
    assert report["paper_state_mutated"] is False
    assert report["strategy_change"] == "NO"
    assert report["cohort_reset"] == "NO"
    assert report["live_order_change"] == "NO"
    assert report["production_gate_change"] == "NO"


def test_pool_enforces_canonical_crypto_only_gate_before_current_or_fair_selection():
    pool = MOD.build_eligible_pool(
        {
            "RDDTBUSDT": observation(watch=True, move=100.0),
            "ONEUSDT": observation(move=1.0),
            "ARBUSDT": observation(move=2.0),
        },
        now=NOW, active_hours=8,
    )
    assert {row["symbol"] for row in pool} == {"ONEUSDT", "ARBUSDT"}
    current = MOD.select_current_priority(pool, 60)
    fair, _ = MOD.select_fair_shadow(
        pool, state={"symbols": {}}, max_symbols=60,
        cadence_minutes=5, target_coverage_minutes=75,
    )
    assert not any(MOD.is_excluded_spot_symbol(row["symbol"]) for row in current)
    assert not any(MOD.is_excluded_spot_symbol(row["symbol"]) for row in fair)
