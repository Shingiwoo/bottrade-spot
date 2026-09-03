from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

from screener_v33.spot_v4.entry_planner_outcome import apply_observation, new_outcome
from screener_v33.spot_v4.entry_planner_shadow import build_entry_plan
from screener_v33.spot_v4.persistent_setup_episode import (
    find_compatible_episode,
    open_episode,
    strategy_id_for_cell,
    update_episode,
)
from scripts.spot_v4_entry_planner_persistent_episode_shadow_v1 import run


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _early(detection_id: str, at: datetime, symbol: str = "TESTUSDT") -> dict:
    return {
        "detection_id": detection_id,
        "symbol": symbol,
        "checkpoint_at": _iso(at - timedelta(minutes=30)),
        "checkpoint_price": 100.0,
        "detection_executable_fill_at": _iso(at),
        "detection_executable_fill_price": 101.0,
        "detection_fill_move_from_checkpoint_pct": 1.0,
        "first_discovered_at": _iso(at - timedelta(minutes=1)),
        "observer_detection_age_min": 0.5,
        "observer_market_price": 101.0,
        "observer_registered_at": _iso(at + timedelta(seconds=20)),
        "features_at_detection": {
            "closed_bar_cutoff_at": _iso(at - timedelta(seconds=1)),
            "complete": True,
            "cp_dist_ema13_5m_pct": 0.25,
            "cp_vs_prev1h_high_pct": 0.5,
            "cp_vs_prev4h_high_pct": 0.5,
            "ema13_hold_15m_closed": 10,
            "ema13_hold_5m_closed": 10,
            "higher_low_5m_proxy": True,
            "latest_closed_5m_above_ema13": True,
        },
    }


def _macro(detection_id: str) -> dict:
    return {
        "detection_id": detection_id,
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "relative_strength": {
            "coin_ret_15m_pct": 1.0,
            "coin_ret_1h_pct": 4.0,
            "coin_ret_4h_pct": 8.0,
            "coin_vs_btc_15m_pct_points": 2.0,
            "coin_vs_btc_1h_pct_points": 4.0,
            "coin_vs_btc_4h_pct_points": 5.0,
        },
        "btc": {"btc_stress_state": "NEUTRAL"},
        "usdt_d": {
            "usdt_d_delta_1h_pct_points": -0.2,
            "usdt_d_delta_4h_pct_points": -0.4,
        },
    }


def _write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_episode_reuses_same_hypothesis_but_not_symbol_only() -> None:
    t0 = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    strategy = strategy_id_for_cell("FAST_MOMENTUM")
    episode = open_episode(
        strategy_id=strategy,
        symbol="AAAUSDT",
        side="LONG",
        family="MOMENTUM",
        lane="FAST",
        detection_id="DET-1",
        detected_at=t0,
    )
    match = find_compatible_episode(
        [episode],
        strategy_id=strategy,
        symbol="AAAUSDT",
        side="LONG",
        family="MOMENTUM",
        lane="FAST",
        detected_at=t0 + timedelta(minutes=30),
    )
    assert match and match["episode_id"] == episode["episode_id"]
    updated = update_episode(
        match,
        detection_id="DET-2",
        detected_at=t0 + timedelta(minutes=30),
        family="MOMENTUM",
        lane="FAST",
    )
    assert updated["generation_count"] == 2

    different_strategy = strategy_id_for_cell("FAST_BREAKOUT")
    no_match = find_compatible_episode(
        [updated],
        strategy_id=different_strategy,
        symbol="AAAUSDT",
        side="LONG",
        family="BREAKOUT",
        lane="FAST",
        detected_at=t0 + timedelta(minutes=31),
    )
    assert no_match is None


def test_complete_fast_momentum_plan_uses_only_causal_geometry() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    decision = detected + timedelta(minutes=1)
    early = _early("DET-PLAN", detected)
    macro = _macro("DET-PLAN")
    geometry = {
        "observed_at": _iso(detected + timedelta(seconds=30)),
        "execution_invalid": 95.0,
        "invalidation_source": "EXISTING_STRUCTURE_PROVIDER",
        "thesis_invalid": 92.0,
        "thesis_invalidation_source": "EXISTING_STRUCTURE_PROVIDER",
        "targets": [
            {"price": 110.0, "source": "EXISTING_TARGET_PROVIDER"},
            {"price": 120.0, "source": "EXISTING_TARGET_PROVIDER"},
        ],
    }
    plan = build_entry_plan(
        early_registration=early,
        macro_registration=macro,
        matrix_cell="FAST_MOMENTUM",
        decision_at=decision,
        causal_geometry=geometry,
    )
    assert plan["entry_plan_state"] == "WAITING_FOR_FILL"
    assert plan["entry_type"] == "CURRENT_PRICE"
    assert plan["entry_reference_price"] == 101.0
    assert plan["execution_invalid"] == 95.0
    assert [row["price"] for row in plan["targets"]] == [110.0, 120.0]
    assert plan["selection_uses_outcome"] is False


def test_lookahead_timestamp_fails_closed() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    early = _early("DET-LOOK", detected)
    decision = detected + timedelta(seconds=10)
    plan = build_entry_plan(
        early_registration=early,
        macro_registration=_macro("DET-LOOK"),
        matrix_cell="FAST_MOMENTUM",
        decision_at=decision,
        causal_geometry={
            "execution_invalid": 95.0,
            "targets": [{"price": 110.0}],
        },
    )
    assert plan["entry_plan_state"] == "EVIDENCE_MISSING"
    assert "LOOKAHEAD_BLOCKED:observer_registered_at" in plan["evidence_missing"]


def test_pending_retest_requires_break_then_forward_retest() -> None:
    t0 = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    plan = {
        "entry_plan_id": "EPL-X",
        "setup_episode_id": "EP-X",
        "strategy_candidate_id": "DET-X::FAST_BREAKOUT",
        "matrix_cell": "FAST_BREAKOUT",
        "symbol": "AAAUSDT",
        "entry_type": "PENDING_RETEST",
        "entry_plan_state": "WAITING_FOR_FILL",
        "entry_reference_price": 100.0,
        "max_entry_ceiling": 100.0,
        "execution_invalid": 90.0,
        "plan_frozen_at": _iso(t0),
        "targets": [{"price": 110.0}],
    }
    outcome = new_outcome(plan)
    outcome = apply_observation(
        plan, outcome, observed_at=t0 + timedelta(minutes=1), current_price=101.0
    )
    assert outcome["fill_state"] == "WAITING"
    assert outcome["breakout_armed"] is False
    outcome = apply_observation(
        plan, outcome, observed_at=t0 + timedelta(minutes=2), current_price=102.0
    )
    assert outcome["breakout_armed"] is True
    outcome = apply_observation(
        plan, outcome, observed_at=t0 + timedelta(minutes=3), current_price=100.0
    )
    assert outcome["fill_state"] == "FILLED"
    assert outcome["fill_at"] == _iso(t0 + timedelta(minutes=3))
    assert outcome["fill_price"] == 100.0


def test_runner_first_cycle_sets_watermark_and_never_backfills(tmp_path: Path) -> None:
    early_root = tmp_path / "early"
    macro_root = tmp_path / "macro"
    out = tmp_path / "out"
    t0 = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)

    old = _early("DET-OLD", t0 - timedelta(minutes=5))
    _write(early_root / "registrations" / "DET-OLD.json", old)
    _write(macro_root / "registrations" / "DET-OLD.json", _macro("DET-OLD"))

    first = run(
        early_root=early_root,
        macro_root=macro_root,
        output_root=out,
        observed_at=t0,
    )
    assert first["status"] == "ACTIVATED_NO_BACKFILL"
    assert not (out / "episodes").exists()

    new = _early("DET-NEW", t0 + timedelta(minutes=1))
    _write(early_root / "registrations" / "DET-NEW.json", new)
    _write(macro_root / "registrations" / "DET-NEW.json", _macro("DET-NEW"))

    second = run(
        early_root=early_root,
        macro_root=macro_root,
        output_root=out,
        observed_at=t0 + timedelta(minutes=2),
    )
    assert second["counts"]["source_after_watermark"] == 1
    assert second["counts"]["matched_candidate_count"] >= 1
    assert second["counts"]["evidence_missing_plan_attempt_count"] >= 1
    assert second["counts"]["complete_plan_count"] == 0
    episode_files = list((out / "episodes").glob("*.json"))
    assert episode_files
    text = "\n".join(path.read_text(encoding="utf-8") for path in episode_files)
    assert "DET-OLD" not in text
    assert "DET-NEW" in text
