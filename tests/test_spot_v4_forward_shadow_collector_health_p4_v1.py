from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_spot_v4_forward_shadow_collector_health_p4_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_forward_shadow_collector_health_p4_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

NOW = datetime(2026, 8, 10, 14, 20, tzinfo=UTC)
CUTOVER = "2026-08-10T14:00:17+00:00"


def _write_state(tmp_path: Path, *, cycle_at: str = "2026-08-10T14:18:30+00:00", freeze_rejected: int = 0, settlement_errors: int = 0) -> Path:
    state = tmp_path / "state"
    state.mkdir()
    (state / "CUTOVER_AT").write_text("2026-08-10T14:00:17Z\n", encoding="utf-8")
    (state / "CUTOVER_LOCK.json").write_text(
        json.dumps({"cutover_at": CUTOVER, "immutable": True, "locked_at": "2026-08-10T14:10:19+00:00"}),
        encoding="utf-8",
    )
    (state / "collector_status.json").write_text(
        json.dumps({
            "cycle_status": "PASS",
            "cycle_at": cycle_at,
            "cutover_at": CUTOVER,
            "read_only": True,
            "execution_effect": "NONE",
            "production_gate_change": "NO",
            "freeze": {"freeze_rejected_count": freeze_rejected},
            "settle": {"settlement_error_count": settlement_errors},
            "cohort": {"finalized_scored_snapshot_count": 3},
        }),
        encoding="utf-8",
    )
    return state


def test_health_passes_for_fresh_clean_cycle(tmp_path) -> None:
    state = _write_state(tmp_path)
    report = MOD.evaluate_health(state_dir=state, now=NOW, max_cycle_age_minutes=6)
    assert report["health"] == "PASS"
    assert report["violations"] == []
    assert report["finalized_scored_snapshot_count"] == 3


def test_health_fails_when_cycle_is_stale(tmp_path) -> None:
    state = _write_state(tmp_path, cycle_at="2026-08-10T14:10:00+00:00")
    report = MOD.evaluate_health(state_dir=state, now=NOW, max_cycle_age_minutes=6)
    assert report["health"] == "FAIL"
    assert "COLLECTOR_CYCLE_STALE" in report["violations"]


def test_health_fails_on_cutover_mismatch(tmp_path) -> None:
    state = _write_state(tmp_path)
    (state / "CUTOVER_AT").write_text("2026-08-10T14:01:00Z\n", encoding="utf-8")
    report = MOD.evaluate_health(state_dir=state, now=NOW)
    assert report["health"] == "FAIL"
    assert "CUTOVER_STATUS_MISMATCH" in report["violations"]
    assert "CUTOVER_LOCK_MISMATCH" in report["violations"]


def test_health_fails_on_freeze_or_settlement_errors(tmp_path) -> None:
    state = _write_state(tmp_path, freeze_rejected=1, settlement_errors=2)
    report = MOD.evaluate_health(state_dir=state, now=NOW)
    assert report["health"] == "FAIL"
    assert "FREEZE_REJECTED_NONZERO" in report["violations"]
    assert "SETTLEMENT_ERROR_NONZERO" in report["violations"]


def test_health_fails_closed_when_status_missing(tmp_path) -> None:
    state = tmp_path / "state"
    state.mkdir()
    (state / "CUTOVER_AT").write_text("2026-08-10T14:00:17Z\n", encoding="utf-8")
    (state / "CUTOVER_LOCK.json").write_text(json.dumps({"cutover_at": CUTOVER, "immutable": True}), encoding="utf-8")
    report = MOD.evaluate_health(state_dir=state, now=NOW)
    assert report["health"] == "FAIL"
    assert "COLLECTOR_STATUS_MISSING_OR_INVALID" in report["violations"]
