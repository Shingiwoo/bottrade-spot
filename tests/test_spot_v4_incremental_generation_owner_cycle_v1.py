from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from screener_v33.spot_v4 import incremental_generation_owner as owner
from screener_v33.spot_v4 import incremental_generation_owner_cycle as cycle

BASE = datetime(2026, 8, 21, 10, 30, tzinfo=UTC)


class FakeLiveIdentity:
    @staticmethod
    def stable_lineage_id(**kwargs):
        return "L-TUT"

    @staticmethod
    def discovery_anchor(observation, cutover):
        return BASE - timedelta(hours=2)

    @staticmethod
    def stable_id(prefix, *parts):
        return prefix + "|" + "|".join(str(item) for item in parts)


def test_status_contract_is_isolated_and_policy_neutral():
    status = cycle.status_payload()
    assert status["model"] == cycle.MODEL
    assert status["execution_effect"] == "ISOLATED_RESEARCH_OWNER_CANDIDATE"
    assert status["production_installed"] is False
    assert status["live_owner"] is False
    assert status["isolated_research_state"] is True
    assert status["paper_freeze_called"] is False
    assert status["settlement_called"] is False
    assert status["telegram_called"] is False
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
        "max_symbols_changed",
        "live_order_changed",
    ):
        assert status[key] is False


def test_execute_symbol_candidate_persists_isolated_checkpoint_and_reuses_it(tmp_path, monkeypatch):
    research = tmp_path / "research"
    seen = []

    def fake_execute_symbol(**kwargs):
        seen.append(kwargs.get("checkpoint"))
        return owner.OwnerResult(
            mode="FULL_REPLAY_FALLBACK" if len(seen) == 1 else "INCREMENTAL_REPLAY",
            fallback_reason="CHECKPOINT_MISSING" if len(seen) == 1 else None,
            result={
                "latest_stage": None,
                "latest_feed": None,
                "prior_after": {},
                "strategy_ready": False,
                "qualified": False,
                "rearm_state": None,
                "accepted_at": None,
                "generation_id": None,
                "plan_snapshot_id": None,
            },
            checkpoint={"model": "TEST", "generation": len(seen)},
            counters={"finalized_generation_skipped": len(seen) - 1},
        )

    monkeypatch.setattr(cycle.OWNER, "execute_symbol", fake_execute_symbol)

    common = dict(
        live=FakeLiveIdentity(),
        target_root=tmp_path,
        research_root=research,
        observed_at=BASE,
        cutover=BASE - timedelta(days=1),
        max_candidate_age_minutes=12.0,
        acceptance_window_minutes=180,
        horizon_hours=168.0,
        client=None,
        config={},
        symbol="TUTUSDT",
        observation={"first_discovered_at": (BASE - timedelta(hours=2)).isoformat()},
        start_at=BASE - timedelta(hours=2),
        previous_terminal_at=None,
        detections=[],
        frames={},
    )

    first = cycle.execute_symbol_candidate(**common)
    checkpoint_path = research / "checkpoints" / "TUTUSDT.json"
    assert first["mode"] == "FULL_REPLAY_FALLBACK"
    assert checkpoint_path.is_file()
    assert seen[0] is None

    second = cycle.execute_symbol_candidate(**common)
    assert second["mode"] == "INCREMENTAL_REPLAY"
    assert seen[1]["model"] == "TEST"
    assert seen[1]["generation"] == 1


def test_full_candidate_replay_starts_at_zero_and_uses_shared_replay(monkeypatch, tmp_path):
    captured = {}

    class Outcome:
        def as_dict(self):
            return {"result": {}, "records": [], "counters": {}}

    def fake_tail(**kwargs):
        captured.update(kwargs)
        return Outcome()

    monkeypatch.setattr(cycle.REPLAY, "replay_incremental_tail", fake_tail)
    baseline = {
        "generation_id": "G0",
        "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
        "blockers": [],
    }
    result = cycle._full_candidate_replay(
        live=object(),
        target_root=tmp_path,
        observed_at=BASE,
        cutover=BASE - timedelta(days=1),
        max_candidate_age_minutes=12.0,
        acceptance_window_minutes=180,
        horizon_hours=168.0,
        client=None,
        config={},
        symbol="TUTUSDT",
        observation={},
        lineage_id="L-TUT",
        detections=[{"trigger_at": BASE.isoformat()}],
        frames={},
        baseline=baseline,
    )
    assert result["result"] == {}
    plan = captured["plan"]
    assert plan.start_index == 0
    assert plan.finalized_generation_skipped == 0
    assert plan.pending_generation_rechecked == 0
    assert plan.new_generation_count == 1


def test_empty_candidate_cycle_writes_only_isolated_research_status(tmp_path):
    target = tmp_path / "git"
    target.mkdir()
    runtime = tmp_path / "runtime"
    state_dir = runtime / "state"
    state_dir.mkdir(parents=True)
    tracker = state_dir / "forward_high_mover_v4.json"
    tracker.write_text("{}\n", encoding="utf-8")
    cutover_file = runtime / "CUTOVER_AT"
    cutover_file.write_text((BASE - timedelta(days=1)).isoformat() + "\n", encoding="utf-8")

    class V4:
        @staticmethod
        def _load_core(_target):
            return {"BinancePublicClient": lambda: object(), "CONFIG": {}}

    class V5:
        v4 = V4()

        @staticmethod
        def _clear_client_kline_cache(_client):
            return None

    class V6:
        v5 = V5()

    class ReplayTree:
        v6 = V6()

    class FakeLive:
        REPLAY = ReplayTree()

        @staticmethod
        def read_cutover(path):
            return datetime.fromisoformat(path.read_text(encoding="utf-8").strip())

        @staticmethod
        def tracker_rows(_tracker):
            return []

        @staticmethod
        def canonical_continuation_observations(_rows):
            return {}

        @staticmethod
        def build_live_universe(*args, **kwargs):
            return []

    rc, status = cycle.run_candidate_cycle(
        live=FakeLive(),
        target_root=target,
        tracker=tracker,
        state_dir=state_dir,
        cutover_file=cutover_file,
        observed_at=BASE,
    )
    assert rc == 0
    assert status["completed_symbol_count"] == 0
    assert status["frame_or_symbol_error_count"] == 0
    research_root = runtime / "research" / cycle.RESEARCH_DIRNAME
    assert (research_root / "latest.json").is_file()
    assert (research_root / "cycles.jsonl").is_file()
    assert not (runtime / "paper").exists()


def test_source_forbids_paper_freeze_settlement_telegram_and_live_orders():
    source = (
        Path(__file__).resolve().parents[1]
        / "screener_v33"
        / "spot_v4"
        / "incremental_generation_owner_cycle.py"
    ).read_text(encoding="utf-8")
    for forbidden in (
        "HARNESS.freeze_feed(",
        "HARNESS.settle_all(",
        "send_stage_events(",
        "create_order(",
        "place_order(",
    ):
        assert forbidden not in source
    assert 'PRODUCTION_INSTALLED = False' in source
    assert 'LIVE_OWNER = False' in source
