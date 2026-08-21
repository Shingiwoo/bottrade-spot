from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from screener_v33.spot_v4 import incremental_generation_shadow as shadow


def test_status_contract_keeps_full_replay_owner_and_policy_neutral():
    status = shadow.status_payload()
    assert status["model"] == shadow.MODEL
    assert status["execution_effect"] == "RESEARCH_SHADOW_ONLY"
    assert status["output_owner"] == "FULL_REPLAY"
    assert status["live_owner"] is False
    assert status["full_replay_source_of_truth"] is True
    assert status["isolated_research_state"] is True
    assert status["second_full_replay_per_cycle"] is False
    assert status["second_market_data_fetch_per_cycle"] is False
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
        "max_symbols_changed",
        "paper_output_changed",
        "telegram_changed",
        "live_order_changed",
    ):
        assert status[key] is False


def test_captured_frames_finalizes_before_owner_clear():
    seen = []
    frames = shadow.CapturedFrames(
        {"5m": object(), "15m": object()},
        finalize=lambda current: seen.append(sorted(current)),
    )
    frames.clear()
    assert seen == [["15m", "5m"]]
    assert frames == {}
    frames.clear()
    assert len(seen) == 1


def test_result_projection_uses_checkpoint_parity_contract():
    result = shadow._result_projection(
        latest_stage={"state": "V4_ARMED", "generation_id": "G2"},
        latest_feed=None,
        prior_after={
            "generation_id": "G2",
            "state": "V4_ARMED_SHADOW",
            "observed_at": datetime(2026, 8, 21, 7, 0, tzinfo=UTC),
            "blockers": ["X"],
            "debug": "discarded",
        },
        strategy_ready=False,
        qualified=False,
        rearm_state="V4_ARMED_SHADOW",
        accepted_at="2026-08-21T07:00:00+00:00",
        generation_id="G2",
        plan_snapshot_id="P2",
    )
    projected = shadow.STATE.parity_projection(result)
    assert projected["prior_after"]["generation_id"] == "G2"
    assert "debug" not in projected["prior_after"]
    assert set(projected) == set(shadow.STATE.PARITY_KEYS)


def test_bounded_history_keeps_only_configured_tail(tmp_path, monkeypatch):
    monkeypatch.setattr(shadow, "MAX_COMPACT_HISTORY_ROWS", 3)
    path = tmp_path / "cycles.jsonl"
    for index in range(5):
        shadow._append_bounded_jsonl(path, {"index": index})
    rows = path.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 3
    assert '"index": 2' in rows[0]
    assert '"index": 4' in rows[-1]


def test_install_is_idempotent_and_observer_prep_failure_is_fail_open():
    calls = []

    def owner_run_cycle(*args, **kwargs):
        calls.append((args, kwargs))
        return 0, {"owner": "UNCHANGED"}

    live = SimpleNamespace(run_cycle=owner_run_cycle)
    first = shadow.install(live)
    wrapped = live.run_cycle
    second = shadow.install(live)

    assert first["output_owner"] == "FULL_REPLAY"
    assert second["live_owner"] is False
    assert live.run_cycle is wrapped

    rc, status = live.run_cycle()
    assert rc == 0
    assert status["owner"] == "UNCHANGED"
    research = status["incremental_generation_shadow"]
    assert research["status"] == "PREP_ERROR_FAIL_OPEN"
    assert research["output_owner"] == "FULL_REPLAY"
    assert research["observer_error_count"] == 1
    assert len(calls) == 1


def test_source_has_no_owner_side_effect_calls():
    source = (
        Path(__file__).resolve().parents[1]
        / "screener_v33"
        / "spot_v4"
        / "incremental_generation_shadow.py"
    ).read_text(encoding="utf-8")
    assert "HARNESS.freeze_feed(" not in source
    assert "HARNESS.settle_all(" not in source
    assert "send_stage_events(" not in source
    assert "live.run_cycle =" in source
    assert 'OUTPUT_OWNER = "FULL_REPLAY"' in source
    assert 'EXECUTION_EFFECT = "RESEARCH_SHADOW_ONLY"' in source
    assert "CHECKPOINT_REFRESH_ONLY" in source
    assert "ERROR_FAIL_OPEN" in source
