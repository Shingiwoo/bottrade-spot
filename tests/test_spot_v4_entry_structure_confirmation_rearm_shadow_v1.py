from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path

from screener_v33.spot_v4.entry_structure_confirmation import (
    aggregate_bars,
    build_confirmation,
    confirmation_contract,
)
from screener_v33.spot_v4.persistent_episode_rearm_shadow import (
    apply_confirmation,
    new_rearm_watch,
    rearm_contract,
    terminalize_watch,
)

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "scripts" / "spot_v4_entry_structure_confirmation_rearm_shadow_v1.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "entry_confirmation_rearm_runner_v1", RUNNER_PATH
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _bar(
    at: datetime,
    close: float,
    *,
    high: float | None = None,
    low: float | None = None,
    volume: float = 100.0,
):
    return {
        "open_time": (at - timedelta(minutes=5)).isoformat(),
        "close_time": at.isoformat(),
        "open": close - 0.1,
        "high": high if high is not None else close + 0.2,
        "low": low if low is not None else close - 0.2,
        "close": close,
        "volume": volume,
    }


def _frames_confirmed(anchor: datetime):
    bars5 = []
    for idx in range(-8, 13):
        at = anchor + timedelta(minutes=5 * idx)
        close = 99.0 + idx * 0.05 if idx <= 0 else 100.0 + idx * 0.35
        bars5.append(_bar(at, close, volume=100 + max(idx, 0) * 10))

    bars15 = [
        _bar(anchor - timedelta(minutes=60), 98.0, high=98.5),
        _bar(anchor - timedelta(minutes=45), 98.5, high=99.0),
        _bar(anchor - timedelta(minutes=30), 99.0, high=99.5),
        _bar(anchor - timedelta(minutes=15), 99.5, high=100.0),
        _bar(anchor + timedelta(minutes=15), 101.0, high=101.2, volume=180),
        _bar(anchor + timedelta(minutes=30), 101.5, high=101.7, volume=170),
        _bar(anchor + timedelta(minutes=45), 102.0, high=102.2, volume=160),
        _bar(anchor + timedelta(minutes=60), 102.5, high=102.7, volume=150),
    ]
    bars1h = [
        _bar(anchor - timedelta(hours=3), 96.0, high=96.5),
        _bar(anchor - timedelta(hours=2), 97.0, high=97.5),
        _bar(anchor - timedelta(hours=1), 98.0, high=98.5),
        _bar(anchor + timedelta(hours=2), 101.0, high=101.5, volume=180),
    ]
    return {"5m": bars5, "15m": bars15, "1h": bars1h}


class _EmptyClient:
    def get_klines_between_paginated(self, *args, **kwargs):
        return []


def test_aggregate_bars_uses_open_time_bucket_alignment():
    base = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    bars = [
        {
            "open_time": (base + timedelta(minutes=offset)).isoformat(),
            "close_time": (base + timedelta(minutes=offset + 5)).isoformat(),
            "open": 100.0 + offset,
            "high": 101.0 + offset,
            "low": 99.0 + offset,
            "close": 100.5 + offset,
            "volume": 10.0,
        }
        for offset in (0, 5, 10)
    ]
    aggregated = aggregate_bars(bars, minutes=15)
    assert len(aggregated) == 1
    assert aggregated[0]["open_time"].startswith("2026-09-04T00:00:00")
    assert aggregated[0]["close_time"].startswith("2026-09-04T00:15:00")
    assert aggregated[0]["volume"] == 30.0


def test_confirmation_core_and_high_confidence_are_shadow_only():
    anchor = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    result = build_confirmation(
        context="POST_INVALID",
        anchor_at=anchor,
        frames=_frames_confirmed(anchor),
        stop_price=99.0,
        entry_price=100.5,
        observed_at=anchor + timedelta(hours=3),
    )
    assert result["core_confirmed"] is True
    assert result["high_confidence_confirmed"] is True
    assert result["confirmation_state"] == "HIGH_CONFIDENCE_SHADOW"
    assert result["shadow_trigger_at"] is not None
    assert result["direct_entry_allowed"] is False
    assert result["canonical_ready_allowed"] is False
    assert result["requires_geometry_rebuild"] is True


def test_one_hour_bos_is_overlay_and_does_not_move_15m_entry_trigger():
    anchor = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    result = build_confirmation(
        context="POST_INVALID",
        anchor_at=anchor,
        frames=_frames_confirmed(anchor),
        stop_price=99.0,
        entry_price=100.5,
        observed_at=anchor + timedelta(hours=3),
    )
    one_hour_bos = result["timeframes"]["1h"]["bos_at"]
    assert one_hour_bos is not None
    assert result["high_confidence_confirmed"] is True
    assert result["shadow_trigger_at"] != one_hour_bos
    assert result["shadow_trigger_at"] in {
        result["timeframes"]["15m"]["bos_at"],
        result["timeframes"]["15m"]["ema13_hold4_at"],
        result["timeframes"]["15m"]["reclaim_entry_at"],
    }


def test_confirmation_does_not_look_past_observed_at():
    anchor = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    frames = _frames_confirmed(anchor)
    result = build_confirmation(
        context="INITIAL_ENTRY",
        anchor_at=anchor,
        frames=frames,
        entry_price=100.5,
        observed_at=anchor + timedelta(minutes=10),
    )
    assert result["core_confirmed"] is False
    assert result["high_confidence_confirmed"] is False
    assert result["shadow_trigger_at"] is None


def test_confirmation_contract_keeps_htf_as_context_not_trigger():
    contract = confirmation_contract()
    assert contract["htf_support_role"] == "CONTEXT_NOT_TRIGGER"
    assert contract["primary_confirmation_tf"] == "15m"
    assert contract["high_confidence_tf_changes_entry_trigger"] is False
    assert contract["forensic_thresholds_are_shadow_only"] is True
    assert contract["ready_mutation"] is False
    assert contract["live_order_change"] is False


def test_post_invalid_watch_never_turns_stop_into_direct_buy():
    anchor = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    watch = new_rearm_watch(
        snapshot_id="P4F-test",
        signal_id="V4R1-test",
        symbol="TESTUSDT",
        stop_at=anchor,
        stop_price=99.0,
        entry_price=100.5,
    )
    confirmation = build_confirmation(
        context="POST_INVALID",
        anchor_at=anchor,
        frames=_frames_confirmed(anchor),
        stop_price=99.0,
        entry_price=100.5,
        observed_at=anchor + timedelta(hours=3),
    )
    updated = apply_confirmation(watch, confirmation)
    assert updated["canonical_position_state"] == "CLOSED_STOP_FIRST"
    assert updated["canonical_stop_first_preserved"] is True
    assert updated["rearm_state"] == "HANDOFF_PENDING_GEOMETRY_SHADOW"
    assert updated["direct_entry_allowed"] is False
    assert updated["handoff"]["requires_geometry_rebuild"] is True
    assert updated["handoff"]["requires_new_execution_invalidation"] is True
    assert updated["handoff"]["reuse_old_stop_as_new_stop"] is False
    assert rearm_contract()["stop_first_is_direct_buy"] is False


def test_terminal_watch_is_not_reactivated():
    anchor = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    watch = new_rearm_watch(
        snapshot_id="P4F-test",
        signal_id="V4R1-test",
        symbol="TESTUSDT",
        stop_at=anchor,
        stop_price=99.0,
        entry_price=100.5,
    )
    terminal = terminalize_watch(
        watch,
        reason="RESEARCH_MANUAL_CLOSE",
        terminal_at=anchor + timedelta(hours=1),
    )
    confirmation = build_confirmation(
        context="POST_INVALID",
        anchor_at=anchor,
        frames=_frames_confirmed(anchor),
        stop_price=99.0,
        entry_price=100.5,
        observed_at=anchor + timedelta(hours=3),
    )
    assert apply_confirmation(terminal, confirmation)["rearm_state"] == "TERMINAL_SHADOW"


def test_runner_activation_is_forward_only(tmp_path: Path):
    runner = _load_runner()
    planner = tmp_path / "planner"
    paper = tmp_path / "paper"
    output = tmp_path / "output"
    planner.mkdir()
    (paper / "frozen").mkdir(parents=True)
    (paper / "settlements").mkdir(parents=True)
    now = datetime(2026, 9, 4, 0, 0, tzinfo=UTC)
    summary = runner.run(
        planner_root=planner,
        paper_root=paper,
        output_root=output,
        observed_at=now,
        client=object(),
    )
    assert summary["status"] == "ACTIVATED_NO_BACKFILL"
    assert summary["historical_backfill"] is False
    assert summary["ready_mutation"] is False
    assert json.loads((output / "activation.json").read_text())[
        "activation_watermark_at"
    ].startswith("2026-09-04T00:00:00")


def test_runner_ignores_stop_first_before_activation(tmp_path: Path):
    runner = _load_runner()
    planner = tmp_path / "planner"
    paper = tmp_path / "paper"
    output = tmp_path / "output"
    planner.mkdir()
    (paper / "frozen").mkdir(parents=True)
    (paper / "settlements").mkdir(parents=True)
    activation = datetime(2026, 9, 4, 1, 0, tzinfo=UTC)
    runner.run(
        planner_root=planner,
        paper_root=paper,
        output_root=output,
        observed_at=activation,
        client=object(),
    )
    frozen = {
        "snapshot_id": "P4F-old",
        "signal_id": "V4R1-old",
        "symbol": "OLDUSDT",
        "entry_reference": 100.0,
        "invalid_below": 98.0,
    }
    settlement = {
        "snapshot_id": "P4F-old",
        "canonical_resolution": {
            "state": "STOP_FIRST",
            "event_at": "2026-09-04T00:30:00Z",
        },
    }
    (paper / "frozen" / "P4F-old.json").write_text(json.dumps(frozen))
    (paper / "settlements" / "P4F-old.json").write_text(json.dumps(settlement))
    summary = runner.run(
        planner_root=planner,
        paper_root=paper,
        output_root=output,
        observed_at=activation + timedelta(hours=1),
        client=object(),
    )
    assert summary["counts"]["new_post_invalid_watch_count"] == 0
    if (output / "post_invalid_watches").exists():
        assert not list((output / "post_invalid_watches").glob("*.json"))


def test_runner_creates_post_activation_stop_watch_without_direct_buy(tmp_path: Path):
    runner = _load_runner()
    planner = tmp_path / "planner"
    paper = tmp_path / "paper"
    output = tmp_path / "output"
    planner.mkdir()
    (paper / "frozen").mkdir(parents=True)
    (paper / "settlements").mkdir(parents=True)
    activation = datetime(2026, 9, 4, 1, 0, tzinfo=UTC)
    runner.run(
        planner_root=planner,
        paper_root=paper,
        output_root=output,
        observed_at=activation,
        client=object(),
    )
    (paper / "frozen" / "P4F-new.json").write_text(
        json.dumps(
            {
                "snapshot_id": "P4F-new",
                "signal_id": "V4R1-new",
                "symbol": "NEWUSDT",
                "entry_reference": 100.0,
                "invalid_below": 98.0,
            }
        )
    )
    (paper / "settlements" / "P4F-new.json").write_text(
        json.dumps(
            {
                "snapshot_id": "P4F-new",
                "canonical_resolution": {
                    "state": "STOP_FIRST",
                    "event_at": "2026-09-04T01:30:00Z",
                },
            }
        )
    )
    summary = runner.run(
        planner_root=planner,
        paper_root=paper,
        output_root=output,
        observed_at=activation + timedelta(hours=1),
        client=_EmptyClient(),
    )
    assert summary["counts"]["new_post_invalid_watch_count"] == 1
    watches = list((output / "post_invalid_watches").glob("*.json"))
    assert len(watches) == 1
    watch = json.loads(watches[0].read_text())
    assert watch["canonical_position_state"] == "CLOSED_STOP_FIRST"
    assert watch["canonical_stop_first_preserved"] is True
    assert watch["direct_entry_allowed"] is False
    assert watch["rearm_state"] == "POST_INVALID_WATCH"
