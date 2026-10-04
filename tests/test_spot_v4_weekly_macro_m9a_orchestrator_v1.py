from __future__ import annotations

from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
import json
from pathlib import Path

from screener_v33.spot_v4.macro_automation_v1 import (
    AutomationConfig,
    automation_tick,
    build_due_job,
    classify_overdue_checkpoint,
    local_datetime_to_utc,
    persist_due_job,
    recover_pending_jobs,
    schedule_retry,
    week_id_for_wib,
)

NOW = datetime(2026, 10, 4, 10, 0, tzinfo=UTC)  # Sunday 17:00 WIB


def enabled_config(**kwargs):
    base = dict(enabled=True)
    base.update(kwargs)
    return AutomationConfig(**base)


def test_feature_flags_default_disabled():
    cfg = AutomationConfig.from_environ({})
    assert cfg.enabled is False
    assert all(value is False for value in cfg.flags().values())


def test_disabled_tick_is_side_effect_free_and_network_free(tmp_path: Path):
    root = tmp_path / "weekly"
    result = automation_tick(state_root=root, now=NOW, config=AutomationConfig())
    assert result["status"] == "DISABLED"
    assert result["network_call_count"] == 0
    assert result["external_work_executed"] is False
    assert result["pointer_mutation"] is False
    assert not root.exists()


def test_enabled_idle_tick_writes_only_automation_control_plane(tmp_path: Path):
    root = tmp_path / "weekly"
    result = automation_tick(
        state_root=root,
        now=datetime(2026, 10, 5, 1, 0, tzinfo=UTC),
        config=enabled_config(),
    )
    assert result["status"] == "NOOP_NOT_DUE"
    assert result["network_call_count"] == 0
    assert result["due_job_count"] == 0
    assert (root / "automation" / "latest_automation_state.json").exists()
    assert len(list((root / "automation" / "runs").glob("*.json"))) == 1
    for forbidden in (
        "macro_baseline_active.json",
        "macro_revision_active.json",
        "latest_event_state.json",
        "latest_reaction_snapshot.json",
        "latest_accuracy_audit.json",
    ):
        assert not (root / forbidden).exists()


def test_weekly_preflight_due_detection_targets_next_week(tmp_path: Path):
    root = tmp_path / "weekly"
    result = automation_tick(
        state_root=root,
        now=NOW,
        config=enabled_config(weekly_auto=True),
    )
    assert result["status"] == "PASS"
    assert result["jobs_created"] == 1
    assert result["due_job_count"] == 1
    assert result["week_id"] == "2026-10-05/2026-10-11"
    jobs = list((root / "automation" / "due_jobs").glob("*.json"))
    assert len(jobs) == 1
    job = json.loads(jobs[0].read_text())
    assert job["job_type"] == "WEEKLY_PREFLIGHT"
    assert job["week_id"] == "2026-10-05/2026-10-11"
    assert job["due_at"] == "2026-10-04T10:00:00Z"
    assert job["expires_at"] == "2026-10-04T16:30:00Z"
    assert job["decision_authority"] == "NONE"
    assert job["ready_effect"] == "NONE"
    assert job["execution_effect"] == "NONE"


def test_week_rollover_is_deterministic():
    assert week_id_for_wib(NOW, upcoming_on_sunday=True) == "2026-10-05/2026-10-11"
    next_sunday = datetime(2026, 10, 11, 10, 0, tzinfo=UTC)
    assert week_id_for_wib(next_sunday, upcoming_on_sunday=True) == "2026-10-12/2026-10-18"


def test_timezone_conversion_honors_us_dst():
    winter = local_datetime_to_utc("2026-01-15T08:30:00", "America/New_York")
    summer = local_datetime_to_utc("2026-07-15T08:30:00", "America/New_York")
    assert winter == datetime(2026, 1, 15, 13, 30, tzinfo=UTC)
    assert summer == datetime(2026, 7, 15, 12, 30, tzinfo=UTC)


def test_single_writer_lock_returns_noop_lock_held(tmp_path: Path):
    root = tmp_path / "weekly"
    lock_path = root / "automation" / "locks" / "orchestrator.lock"
    lock_path.parent.mkdir(parents=True)
    with lock_path.open("a+") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = automation_tick(state_root=root, now=NOW, config=enabled_config())
        assert result["status"] == "NOOP_LOCK_HELD"
        assert result["execution_effect"] == "NONE"
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def test_duplicate_tick_bucket_is_idempotent(tmp_path: Path):
    root = tmp_path / "weekly"
    first = automation_tick(
        state_root=root,
        now=NOW + timedelta(seconds=5),
        config=enabled_config(),
    )
    second = automation_tick(
        state_root=root,
        now=NOW + timedelta(minutes=4, seconds=40),
        config=enabled_config(),
    )
    assert first["run_id"] == second["run_id"]
    assert first["idempotent"] is False
    assert second["idempotent"] is True
    assert len(list((root / "automation" / "runs").glob("*.json"))) == 1


def test_retry_backoff_and_dead_letter_are_persisted(tmp_path: Path):
    root = tmp_path / "weekly"
    job = build_due_job(
        job_type="TEST_JOB",
        week_id="2026-10-05/2026-10-11",
        due_at=NOW,
        expires_at=NOW + timedelta(hours=1),
        max_attempts=2,
    )
    persist_due_job(root, job)
    first = schedule_retry(
        root,
        job_id=job["job_id"],
        now=NOW,
        reason="NETWORK_TIMEOUT",
        error_class="TimeoutError",
        base_delay_seconds=30,
    )
    assert first["status"] == "RETRY_SCHEDULED"
    assert first["attempt"] == 1
    assert first["not_before"] == "2026-10-04T10:00:30Z"

    second = schedule_retry(
        root,
        job_id=job["job_id"],
        now=NOW + timedelta(seconds=31),
        reason="NETWORK_TIMEOUT",
        error_class="TimeoutError",
        base_delay_seconds=30,
    )
    assert second["status"] == "DEAD_LETTER"
    assert second["attempt"] == 2
    dead = list((root / "automation" / "dead_letter").glob("*.json"))
    assert len(dead) == 1
    body = json.loads(dead[0].read_text())
    assert len(body["attempt_history"]) == 2
    assert body["decision_authority"] == "NONE"


def test_reboot_recovery_reads_persisted_due_job(tmp_path: Path):
    root = tmp_path / "weekly"
    job = build_due_job(
        job_type="EVENT_CHECKPOINT",
        week_id="2026-10-05/2026-10-11",
        due_at=NOW - timedelta(minutes=5),
        expires_at=NOW + timedelta(hours=1),
        event_id="EV-1",
        checkpoint="T+5M",
    )
    persist_due_job(root, job)
    recovered = recover_pending_jobs(root, now=NOW)
    assert recovered["status"] == "PASS"
    assert recovered["recovered_due_job_count"] == 1
    assert recovered["recovered_job_ids"] == [job["job_id"]]


def test_overdue_checkpoint_classification_never_fakes_snapshot():
    due = NOW
    observed = NOW + timedelta(minutes=40)
    assert classify_overdue_checkpoint(
        due_at=due, observed_at=observed, timestamped_source_available=True
    ) == "RECOVERABLE_WITH_TIMESTAMPED_SOURCE"
    assert classify_overdue_checkpoint(
        due_at=due, observed_at=observed, timestamped_source_available=False
    ) == "MISSED_NO_CAUSAL_SNAPSHOT"
    assert classify_overdue_checkpoint(
        due_at=due, observed_at=observed, timestamped_source_available=None
    ) == "UNAVAILABLE"


def test_run_ledger_has_required_m9a_fields(tmp_path: Path):
    root = tmp_path / "weekly"
    result = automation_tick(
        state_root=root,
        now=datetime(2026, 10, 5, 1, 0, tzinfo=UTC),
        config=enabled_config(),
    )
    run = json.loads(
        next((root / "automation" / "runs").glob("*.json")).read_text()
    )
    for field in (
        "run_id", "run_type", "started_at", "completed_at", "status",
        "week_id", "baseline_id", "revision_id", "event_id", "checkpoint",
        "input_hashes", "output_hashes", "source_cutoff", "attempt",
        "retry_reason", "error_class", "error_summary",
    ):
        assert field in run
    assert run["run_id"] == result["run_id"]
    assert run["decision_authority"] == "NONE"
    assert run["ready_effect"] == "NONE"
    assert run["execution_effect"] == "NONE"


def test_m9a_module_contains_no_network_client_imports():
    src = (
        Path(__file__).resolve().parents[1]
        / "screener_v33/spot_v4/macro_automation_v1.py"
    ).read_text(encoding="utf-8")
    forbidden = ("import requests", "import httpx", "import urllib", "import socket")
    assert all(token not in src for token in forbidden)


def test_unified_bs_runner_invokes_macro_tick_before_core_run():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts/spot_v4_strategy_matrix_shadow_v1.py"
    )
    src = path.read_text(encoding="utf-8")
    assert "def _run_macro_automation_sidecar" in src
    call = "macro_automation_sidecar = _run_macro_automation_sidecar(args.app_root)"
    core = "summary = run(early_root=early_root"
    assert src.index(call) < src.index(core)
    assert '"status": "FAIL_OPEN"' in src
    assert '"execution_effect": "NONE"' in src


def test_runner_sidecar_disabled_is_local_and_side_effect_free(tmp_path: Path):
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts/spot_v4_strategy_matrix_shadow_v1.py"
    )
    spec = importlib.util.spec_from_file_location("m9a_runner", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    result = module._run_macro_automation_sidecar(tmp_path)
    assert result["status"] == "DISABLED"
    assert result["network_call_count"] == 0
    assert result["pointer_mutation"] is False
    assert not (tmp_path / "research" / "spot_v4_weekly_macro_context_v1").exists()


def test_weekly_preflight_after_last_retry_does_not_create_expired_job(tmp_path: Path):
    root = tmp_path / "weekly"
    late = datetime(2026, 10, 4, 17, 0, tzinfo=UTC)  # Monday 00:00 WIB? Sunday 24:00 boundary; use explicit config below
    result = automation_tick(
        state_root=root,
        now=datetime(2026, 10, 4, 16, 45, tzinfo=UTC),  # Sunday 23:45 WIB
        config=enabled_config(weekly_auto=True),
    )
    assert result["status"] == "NOOP_NOT_DUE"
    assert result["jobs_created"] == 0
    assert result["due_job_count"] == 0
    assert not list((root / "automation" / "due_jobs").glob("*.json"))


def test_expired_job_is_ignored_by_next_due_pointer(tmp_path: Path, monkeypatch):
    from screener_v33.spot_v4 import macro_automation_v1 as m
    root = tmp_path / "weekly"
    job = build_due_job(
        job_type="EVENT_CHECKPOINT",
        week_id="2026-10-05/2026-10-11",
        due_at=NOW - timedelta(hours=2),
        expires_at=NOW - timedelta(hours=1),
        event_id="EV-EXPIRED",
        checkpoint="T+5M",
    )
    persist_due_job(root, job)
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW if tz is not None else NOW.replace(tzinfo=None)
    monkeypatch.setattr(m, "datetime", FrozenDateTime)
    assert m.next_due_job_at(root) is None
