from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT
REPLAY_PATH = ROOT / "research" / "spot_v4_p4_historical_causal_replay_v1.py"


def _load_path(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mods(repo_root: Path, replay_path: Path):
    replay = _load_path("p4_hist_replay", replay_path)
    p3_path = repo_root / "research" / "spot_v4_causal_provenance_gate_v1.py"
    p4_path = repo_root / "research" / "spot_v4_p3_p4_shadow_intake_v1.py"
    if not p4_path.is_file():
        p4_path = repo_root / "research" / "spot_v4_p3_p4_shadow_intake_v1" / "observer.py"
    p3 = _load_path("p4_hist_p3", p3_path)
    p4 = _load_path("p4_hist_p4", p4_path)
    return replay, p3, p4


def _arb(observed: str, *, cell: str = "FAST_MOMENTUM", detection_id: str = "DET-1") -> dict:
    lane = cell.split("_", 1)[0]
    return {
        "model": "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2",
        "integrity": "PASS",
        "observed_at": observed,
        "outcome_used_for_arbitration": False,
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "live_order_change": False,
        "ready_allowed": False,
        "routes": [{"detection_id": detection_id, "symbol": "AAAUSDT", "primary_cell": cell, "primary_lane": lane, "primary_strategy": "MOMENTUM", "promotable": True, "detection_at": "2026-09-01T00:00:00Z"}],
    }


def _provenance(*, outcome_leak: bool = False) -> dict:
    row = {
        "model": "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1", "schema_version": "1.1.0",
        "identity": {"detection_id": "DET-1", "symbol": "AAAUSDT"},
        "execution_effect": "NONE", "selection_uses_outcome": False, "native_forward_observability": True,
        "historical_reconstruction": False, "production_mutation": False, "strategy_mutation": False,
        "ready_mutation": False, "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False,
        "first_choch_tf": "15m", "first_choch_at": "2026-09-01T00:15:00Z", "first_choch_price": 1.0,
        "first_bos_tf": "15m", "first_bos_at": "2026-09-01T00:30:00Z", "first_bos_price": 1.02,
        "entry_trigger_tf": "5m", "entry_trigger_type": "BOS", "entry_trigger_at": "2026-09-01T00:35:00Z",
        "decision_at": "2026-09-01T00:36:00Z", "missing_provenance_fields": [], "provenance_errors": [], "provenance_sha256": "provsha",
    }
    if outcome_leak:
        row["mfe_pct"] = 12.0
    return row


def _signal(*, decision_at: str = "2026-09-01T00:36:00Z", provenance: dict | None = None) -> dict:
    return {"detection_id": "DET-1", "signal_id": "SIG-1", "symbol": "AAAUSDT", "decision_at": decision_at, "lane": "FAST", "strategy_id": "TEST", "structure_provenance": _provenance() if provenance is None else provenance}


def _write_sources(tmp_path: Path, *, signal: dict | None = None, arb_rows: list[dict] | None = None):
    arb_log = tmp_path / "arb.log"
    arb_log.write_text("\n".join(json.dumps(x) for x in (arb_rows or [_arb("2026-09-01T00:10:00Z")])) + "\n", encoding="utf-8")
    signal_dir = tmp_path / "signals"; signal_dir.mkdir()
    if signal is not None:
        (signal_dir / "SIG-1.json").write_text(json.dumps(signal), encoding="utf-8")
    planner_root = tmp_path / "planner"; (planner_root / "plan_attempts").mkdir(parents=True)
    timing_root = tmp_path / "timing"; (timing_root / "pairs").mkdir(parents=True)
    return arb_log, signal_dir, planner_root, timing_root


def _write_p4_dependencies(planner_root: Path, timing_root: Path):
    planner = {
        "model": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_1", "schema_version": "1.1.0", "current_generation_id": "DET-1",
        "symbol": "AAAUSDT", "matrix_cell": "FAST_MOMENTUM", "lane": "FAST", "execution_effect": "NONE",
        "selection_uses_outcome": False, "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "telegram_mutation": False, "live_order_change": False, "paper_execution_mutation": False, "plan_sha256": "plansha",
        "entry_plan_state": "COMPLETE", "status": "COMPLETE", "entry_type": "CURRENT_PRICE", "evidence_missing": [],
    }
    (planner_root / "plan_attempts" / "DET-1__FAST_MOMENTUM.json").write_text(json.dumps(planner), encoding="utf-8")
    timing = {
        "model": "SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1", "schema_version": "1.0.0",
        "identity": {"detection_id": "DET-1", "signal_id": "SIG-1", "symbol": "AAAUSDT"}, "lane": "FAST",
        "provenance_sha256": "provsha", "shadow_sha256": "shadowsha", "execution_effect": "NONE", "selection_uses_outcome": False,
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False, "paper_execution_mutation": False,
        "telegram_mutation": False, "live_order_change": False,
        "alternative": {"state": "ENTRY_WINDOW_OPEN", "candidate_entry_at": "2026-09-01T00:35:00Z", "candidate_entry_price": 1.03, "candidate_entry_source": "STRUCTURE_PROVENANCE_5M"},
    }
    (timing_root / "pairs" / "SIG-1.json").write_text(json.dumps(timing), encoding="utf-8")


def test_first_observed_arbitrator_route_is_frozen(tmp_path: Path):
    replay = _load_path("p4_hist_replay_freeze", REPLAY_PATH)
    log = tmp_path / "arb.log"
    log.write_text(json.dumps(_arb("2026-09-01T00:10:00Z", cell="FAST_MOMENTUM")) + "\n" + json.dumps(_arb("2026-09-01T00:20:00Z", cell="MEDIUM_MOMENTUM")) + "\n", encoding="utf-8")
    routes, audit = replay.load_first_observed_routes(log)
    assert audit["unique_detection_routes"] == 1
    assert routes["DET-1"]["primary_cell"] == "FAST_MOMENTUM"
    assert routes["DET-1"]["first_owner_observed_at"] == "2026-09-01T00:10:00Z"


def test_missing_historical_signal_waits_without_reconstruction(tmp_path: Path):
    replay, p3, p4 = _mods(REPO_ROOT, REPLAY_PATH)
    arb_log, signal_dir, planner_root, timing_root = _write_sources(tmp_path)
    result = replay.build_replay(arbitrator_log=arb_log, signal_dir=signal_dir, planner_root=planner_root, timing_root=timing_root, p3mod=p3, p4mod=p4, observed_at="2026-09-02T00:00:00Z")
    assert result["summary"]["strict_p4_reviewable"] == 0
    assert result["strict_rows"][0]["state"] == "WAIT_NATIVE_SIGNAL_ARTIFACT"
    assert result["historical_structure_reconstruction"] is False
    assert result["canonical_ready_eligible"] is False


def test_complete_point_in_time_generation_reaches_p4_reviewable(tmp_path: Path):
    replay, p3, p4 = _mods(REPO_ROOT, REPLAY_PATH)
    arb_log, signal_dir, planner_root, timing_root = _write_sources(tmp_path, signal=_signal())
    _write_p4_dependencies(planner_root, timing_root)
    result = replay.build_replay(arbitrator_log=arb_log, signal_dir=signal_dir, planner_root=planner_root, timing_root=timing_root, p3mod=p3, p4mod=p4, observed_at="2026-09-02T00:00:00Z")
    row = result["strict_rows"][0]
    assert row["p3_pass"] is True and row["p4_intake_accepted"] is True and row["p4_reviewable"] is True
    assert row["state"] == "P4_SHADOW_INTAKE_REVIEWABLE"


def test_owner_snapshot_after_signal_decision_is_not_backfilled(tmp_path: Path):
    replay, p3, p4 = _mods(REPO_ROOT, REPLAY_PATH)
    arb_log, signal_dir, planner_root, timing_root = _write_sources(tmp_path, signal=_signal(decision_at="2026-09-01T00:05:00Z"), arb_rows=[_arb("2026-09-01T00:10:00Z")])
    result = replay.build_replay(arbitrator_log=arb_log, signal_dir=signal_dir, planner_root=planner_root, timing_root=timing_root, p3mod=p3, p4mod=p4, observed_at="2026-09-02T00:00:00Z")
    row = result["strict_rows"][0]
    assert row["state"] == "WAIT_OWNER_NOT_YET_OBSERVED_AT_SIGNAL"
    assert row["p3_pass"] is False and row["p4_reviewable"] is False


def test_outcome_leak_in_provenance_is_rejected_before_p4(tmp_path: Path):
    replay, p3, p4 = _mods(REPO_ROOT, REPLAY_PATH)
    arb_log, signal_dir, planner_root, timing_root = _write_sources(tmp_path, signal=_signal(provenance=_provenance(outcome_leak=True)))
    _write_p4_dependencies(planner_root, timing_root)
    result = replay.build_replay(arbitrator_log=arb_log, signal_dir=signal_dir, planner_root=planner_root, timing_root=timing_root, p3mod=p3, p4mod=p4, observed_at="2026-09-02T00:00:00Z")
    row = result["strict_rows"][0]
    assert row["p3_pass"] is False
    assert "OUTCOME_FIELDS_PRESENT_IN_PROVENANCE:mfe_pct" in row["p3_errors"]
    assert row["state"] == "UPSTREAM_BLOCKED" and row["p4_reviewable"] is False


def test_replay_contract_is_diagnostic_only(tmp_path: Path):
    replay, p3, p4 = _mods(REPO_ROOT, REPLAY_PATH)
    arb_log, signal_dir, planner_root, timing_root = _write_sources(tmp_path, signal=_signal())
    _write_p4_dependencies(planner_root, timing_root)
    result = replay.build_replay(arbitrator_log=arb_log, signal_dir=signal_dir, planner_root=planner_root, timing_root=timing_root, p3mod=p3, p4mod=p4, observed_at="2026-09-02T00:00:00Z")
    assert result["research_only"] is True and result["authority"] == "DIAGNOSTIC_REPLAY_ONLY"
    assert result["selection_uses_outcome"] is False and result["production_mutation"] is False and result["ready_mutation"] is False
    assert result["paper_execution_mutation"] is False and result["live_order_change"] is False and result["live_execution"] == "HARD_BLOCKED"
    assert all(row.get("canonical_ready_eligible") is False for row in result["strict_rows"])
