from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_shadow_acceptance_v3335_final_v1.py"
SPEC = importlib.util.spec_from_file_location("check_shadow_acceptance_v3335_final_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _write(root: Path, *, exit_codes=(0, 0, 0), post_deadline=False, gap_minutes=20) -> Path:
    root.mkdir(parents=True)
    start = MOD._ts("2026-08-05T09:47:24+00:00")
    deadline = MOD._ts("2026-08-12T09:47:24+00:00")
    metadata = {
        "shadow_started_at": start.isoformat(),
        "shadow_deadline": deadline.isoformat(),
    }
    (root / "shadow_metadata_v3335.json").write_text(json.dumps(metadata), encoding="utf-8")

    rows = []
    base = start
    for index, code in enumerate(exit_codes):
        run_start = base + MOD.timedelta(minutes=index * gap_minutes) if hasattr(MOD, "timedelta") else None
        if run_start is None:
            from datetime import timedelta
            run_start = base + timedelta(minutes=index * gap_minutes)
        from datetime import timedelta
        run_complete = run_start + timedelta(minutes=5)
        rows.append({
            "started_at": run_start.isoformat(),
            "completed_at": run_complete.isoformat(),
            "exit_code": code,
        })
    if post_deadline:
        from datetime import timedelta
        rows[-1]["started_at"] = (deadline + timedelta(minutes=1)).isoformat()
        rows[-1]["completed_at"] = (deadline + timedelta(minutes=6)).isoformat()
    else:
        from datetime import timedelta
        rows[-1]["started_at"] = (deadline - timedelta(minutes=5)).isoformat()
        rows[-1]["completed_at"] = (deadline + timedelta(minutes=1)).isoformat()

    with (root / "runs.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")

    ready = {
        "r1": {
            "symbol": "AAAUSDT",
            "signal_id": "S1",
            "mode": "CONTINUATION_RECLAIM",
            "plan": {"ready_at": "2026-08-10T00:00:00+00:00"},
            "outcome": {"outcome": "TARGET_FIRST", "classification": "TARGET_FIRST"},
        },
        "r2": {
            "symbol": "BBBUSDT",
            "signal_id": "S2",
            "mode": "CONTINUATION_RECLAIM",
            "plan": {"ready_at": "2026-08-10T01:00:00+00:00"},
            "outcome": {"outcome": "STOP_FIRST", "classification": "STOP_CONTINUED_DOWN"},
        },
    }
    summary = {
        "run_count": len(rows),
        "historical_ready_ignored": 0,
        "current_window_ready_total": 2,
        "ready_states_current_window": ready,
    }
    (root / "shadow_summary_v3335.json").write_text(json.dumps(summary), encoding="utf-8")
    (root / "ready_state_v3335.json").write_text(json.dumps(ready), encoding="utf-8")
    return root


def test_valid_acceptance_passes(tmp_path, monkeypatch) -> None:
    root = _write(tmp_path / "acceptance")
    monkeypatch.setattr(MOD, "datetime", _FakeDateTimeAfterDeadline)
    report = MOD.audit(root, max_run_gap_minutes=10080)
    assert report["operational_acceptance_status"] == "PASS"
    assert report["terminal_ready_count"] == 2
    assert report["terminal_tp1_rate_pct"] == 50.0
    assert report["violations"] == []


class _FakeDateTimeAfterDeadline:
    @classmethod
    def now(cls, tz=None):
        return MOD._ts("2026-08-13T00:00:00+00:00")

    @classmethod
    def fromisoformat(cls, value):
        from datetime import datetime
        return datetime.fromisoformat(value)


def test_nonzero_exit_fails(tmp_path, monkeypatch) -> None:
    root = _write(tmp_path / "acceptance", exit_codes=(0, 2, 0))
    monkeypatch.setattr(MOD, "datetime", _FakeDateTimeAfterDeadline)
    report = MOD.audit(root, max_run_gap_minutes=10080)
    assert report["operational_acceptance_status"] == "FAIL"
    assert "NONZERO_RUN_EXIT_PRESENT" in report["violations"]


def test_post_deadline_start_fails(tmp_path, monkeypatch) -> None:
    root = _write(tmp_path / "acceptance", post_deadline=True)
    monkeypatch.setattr(MOD, "datetime", _FakeDateTimeAfterDeadline)
    report = MOD.audit(root, max_run_gap_minutes=10080)
    assert "RUN_STARTED_AFTER_DEADLINE" in report["violations"]


def test_coverage_gap_limit_fails(tmp_path, monkeypatch) -> None:
    root = _write(tmp_path / "acceptance", gap_minutes=120)
    monkeypatch.setattr(MOD, "datetime", _FakeDateTimeAfterDeadline)
    report = MOD.audit(root, max_run_gap_minutes=60)
    assert "RUN_COVERAGE_GAP_EXCEEDS_LIMIT" in report["violations"]


def test_summary_count_mismatch_fails(tmp_path, monkeypatch) -> None:
    root = _write(tmp_path / "acceptance")
    summary_path = root / "shadow_summary_v3335.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["run_count"] = 999
    summary_path.write_text(json.dumps(summary), encoding="utf-8")
    monkeypatch.setattr(MOD, "datetime", _FakeDateTimeAfterDeadline)
    report = MOD.audit(root, max_run_gap_minutes=10080)
    assert "SUMMARY_RUN_COUNT_MISMATCH" in report["violations"]
