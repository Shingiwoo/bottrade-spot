from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from screener_v33.high_mover_continuation import (  # noqa: E402
    assess_continuation,
    canonical_continuation_observations,
    continuation_classification,
    process_continuation_cycle,
)


def row(
    symbol: str,
    *,
    checkpoint: str,
    price: float,
    change: float,
    first_discovered: str,
    max_return: float,
    current_return: float,
    first4: str | None = None,
    first_watch: str | None = None,
    first_armed: str | None = None,
    volume: float = 2_000_000,
    blocker: str | None = None,
) -> dict:
    return {
        "observation_id": f"{symbol}:{checkpoint}",
        "symbol": symbol,
        "checkpoint_at": checkpoint,
        "checkpoint_price": price,
        "checkpoint_change_24h_pct": change,
        "checkpoint_quote_volume_usdt": volume,
        "checkpoint_stage": "DISCOVERY",
        "first_discovered_at": first_discovered,
        "first_watch_at": first_watch,
        "first_armed_at": first_armed,
        "first_ready_at": None,
        "first_4pct_at": first4,
        "max_forward_return_pct": max_return,
        "min_forward_return_pct": -2.0,
        "last_observed_at": "2026-08-07T10:00:00+00:00",
        "last_price": price * (1 + current_return / 100),
        "last_forward_return_pct": current_return,
        "latest_primary_blocker": blocker,
        "gainer_diagnostic_member": True,
    }


def test_c98_early_armed_is_carried_into_mature_continuation():
    rows = [
        row(
            "C98USDT",
            checkpoint="2026-08-05T10:00:00+00:00",
            price=0.01286,
            change=5.583,
            first_discovered="2026-08-05T10:09:58+00:00",
            first_watch="2026-08-05T11:07:35+00:00",
            first_armed="2026-08-05T11:07:35+00:00",
            first4="2026-08-05T12:00:00+00:00",
            max_return=40.7,
            current_return=37.8,
        )
    ]
    obs = canonical_continuation_observations(rows)["C98USDT"]
    decision = assess_continuation(obs, None)
    assert decision.eligible is True
    assert decision.classification == "MATURE_CONTINUATION"
    assert decision.lifecycle_stage == "CONTINUATION_ARMED"
    assert "HISTORICAL_ARMED_OR_READY" in decision.reasons


def test_ace_armed_episode_remains_visible_after_early_range():
    rows = [
        row(
            "ACEUSDT",
            checkpoint="2026-08-05T12:00:00+00:00",
            price=0.0717,
            change=6.065,
            first_discovered="2026-08-05T12:05:35+00:00",
            first_watch="2026-08-05T14:01:56+00:00",
            first_armed="2026-08-05T14:01:56+00:00",
            first4="2026-08-05T14:30:00+00:00",
            max_return=93.0,
            current_return=92.0,
            volume=3_311_376,
        )
    ]
    obs = canonical_continuation_observations(rows)["ACEUSDT"]
    decision = assess_continuation(obs, None)
    assert decision.eligible is True
    assert decision.classification == "EXTREME_CONTINUATION"
    assert decision.lifecycle_stage == "CONTINUATION_ARMED"


def test_coti_discovery_only_is_not_dropped_after_14pct_expansion():
    rows = [
        row(
            "COTIUSDT",
            checkpoint="2026-08-05T16:00:00+00:00",
            price=0.013,
            change=-6.069,
            first_discovered="2026-08-05T17:17:35+00:00",
            first4="2026-08-06T03:42:34+00:00",
            max_return=14.538462,
            current_return=14.538462,
            volume=7_098_314,
            blocker="CHANGE_24H_BELOW_5",
        )
    ]
    obs = canonical_continuation_observations(rows)["COTIUSDT"]
    decision = assess_continuation(obs, None)
    assert decision.eligible is True
    assert decision.classification == "EARLY_CONTINUATION"
    assert decision.lifecycle_stage == "CONTINUATION_DISCOVERY"
    assert "DISCOVERY_ONLY_CARRY_FORWARD" in decision.reasons


def test_late_discovery_after_first4_is_rejected():
    obs = canonical_continuation_observations([
        row(
            "LATEUSDT",
            checkpoint="2026-08-05T12:00:00+00:00",
            price=1.0,
            change=10.0,
            first_discovered="2026-08-05T13:00:00+00:00",
            first4="2026-08-05T12:30:00+00:00",
            max_return=25.0,
            current_return=20.0,
        )
    ])["LATEUSDT"]
    decision = assess_continuation(obs, None)
    assert decision.eligible is False
    assert decision.classification == "LATE_DISCOVERY"


def test_origin_over_20pct_is_not_misrepresented_as_early_detected():
    obs = canonical_continuation_observations([
        row(
            "LATEORIGINUSDT",
            checkpoint="2026-08-05T12:00:00+00:00",
            price=1.0,
            change=29.0,
            first_discovered="2026-08-05T12:05:00+00:00",
            max_return=30.0,
            current_return=25.0,
        )
    ])["LATEORIGINUSDT"]
    decision = assess_continuation(obs, None)
    assert decision.eligible is False
    assert decision.classification == "LATE_ORIGIN"


def test_current_fatal_market_state_downgrades_but_does_not_hide_episode():
    obs = canonical_continuation_observations([
        row(
            "RISKUSDT",
            checkpoint="2026-08-05T12:00:00+00:00",
            price=1.0,
            change=3.0,
            first_discovered="2026-08-05T12:05:00+00:00",
            first4="2026-08-05T13:00:00+00:00",
            first_watch="2026-08-05T12:10:00+00:00",
            max_return=12.0,
            current_return=8.0,
        )
    ])["RISKUSDT"]
    decision = assess_continuation(obs, {"status": "NON_EXECUTABLE_MARKET"})
    assert decision.eligible is True
    assert decision.lifecycle_stage == "CONTINUATION_RISK"
    assert any(reason.startswith("CURRENT_FATAL:") for reason in decision.reasons)


def test_pullback_classification_preserves_peak_class():
    assert continuation_classification(42.0, 20.0) == "MATURE_CONTINUATION_PULLBACK"
    assert continuation_classification(22.0, 21.0) == "MATURE_CONTINUATION"


def test_canonicalization_preserves_earliest_origin_and_highest_historical_stage():
    rows = [
        row(
            "TESTUSDT",
            checkpoint="2026-08-05T10:00:00+00:00",
            price=1.0,
            change=2.0,
            first_discovered="2026-08-05T10:10:00+00:00",
            max_return=5.0,
            current_return=5.0,
        ),
        row(
            "TESTUSDT",
            checkpoint="2026-08-05T12:00:00+00:00",
            price=1.05,
            change=8.0,
            first_discovered="2026-08-05T10:10:00+00:00",
            first_watch="2026-08-05T11:00:00+00:00",
            first_armed="2026-08-05T11:30:00+00:00",
            first4="2026-08-05T10:50:00+00:00",
            max_return=25.0,
            current_return=22.0,
        ),
    ]
    obs = canonical_continuation_observations(rows)["TESTUSDT"]
    assert obs["origin_price"] == 1.0
    assert obs["origin_change_24h_pct"] == 2.0
    assert obs["first_armed_at"] == "2026-08-05T11:30:00+00:00"
    assert obs["max_forward_return_pct"] == 25.0


def test_process_cycle_dry_run_catches_all_three_positive_controls(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    shadow = tmp_path / "shadow"
    run_dir = shadow / "run_20260807T100000Z"
    run_dir.mkdir(parents=True)
    (shadow / "runs.jsonl").write_text(json.dumps({
        "exit_code": 0,
        "output_dir": str(run_dir),
    }) + "\n", encoding="utf-8")

    tracker = shadow / "forward_high_mover_v3335.json"
    active = {}
    controls = [
        row("C98USDT", checkpoint="2026-08-05T10:00:00+00:00", price=0.01286, change=5.583,
            first_discovered="2026-08-05T10:09:58+00:00", first_watch="2026-08-05T11:07:35+00:00",
            first_armed="2026-08-05T11:07:35+00:00", first4="2026-08-05T12:00:00+00:00",
            max_return=40.7, current_return=37.8),
        row("ACEUSDT", checkpoint="2026-08-05T12:00:00+00:00", price=0.0717, change=6.065,
            first_discovered="2026-08-05T12:05:35+00:00", first_watch="2026-08-05T14:01:56+00:00",
            first_armed="2026-08-05T14:01:56+00:00", first4="2026-08-05T14:30:00+00:00",
            max_return=93.0, current_return=92.0),
        row("COTIUSDT", checkpoint="2026-08-05T16:00:00+00:00", price=0.013, change=-6.069,
            first_discovered="2026-08-05T17:17:35+00:00", first4="2026-08-06T03:42:34+00:00",
            max_return=14.538462, current_return=14.538462),
    ]
    for item in controls:
        active[item["observation_id"]] = item
    tracker.write_text(json.dumps({"active": active}), encoding="utf-8")

    result = process_continuation_cycle(
        shadow_root=shadow,
        tracker_path=tracker,
        state_path=tmp_path / "state.json",
        library_path=tmp_path / "library.jsonl",
        dry_run=True,
    )
    assert result["eligible"] == 3
    assert result["tracking_only"] == 3
    assert result["sent"] == 0
    assert result["errors"] == []
    assert not (tmp_path / "state.json").exists()
    assert not (tmp_path / "library.jsonl").exists()


def test_process_cycle_no_top_n_truncation(tmp_path: Path):
    shadow = tmp_path / "shadow"
    run_dir = shadow / "run_20260807T100000Z"
    run_dir.mkdir(parents=True)
    (shadow / "runs.jsonl").write_text(json.dumps({"exit_code": 0, "output_dir": str(run_dir)}) + "\n", encoding="utf-8")
    active = {}
    for i in range(12):
        symbol = f"T{i}USDT"
        item = row(symbol, checkpoint="2026-08-05T12:00:00+00:00", price=1.0, change=2.0,
                   first_discovered="2026-08-05T12:05:00+00:00", first4="2026-08-05T13:00:00+00:00",
                   max_return=10.0 + i, current_return=8.0 + i)
        active[item["observation_id"]] = item
    tracker = shadow / "forward_high_mover_v3335.json"
    tracker.write_text(json.dumps({"active": active}), encoding="utf-8")
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=tmp_path / "state.json",
                                        library_path=tmp_path / "library.jsonl", dry_run=True)
    assert result["eligible"] == 12
    assert result["tracking_only"] == 12
    assert result["sent"] == 0


def test_exact_4pct_is_inclusive():
    obs = canonical_continuation_observations([
        row("EDGEUSDT", checkpoint="2026-08-05T12:00:00+00:00", price=1.0, change=1.0,
            first_discovered="2026-08-05T12:05:00+00:00", first4="2026-08-05T13:00:00+00:00",
            max_return=4.0, current_return=4.0)
    ])["EDGEUSDT"]
    assert assess_continuation(obs, None).eligible is True
