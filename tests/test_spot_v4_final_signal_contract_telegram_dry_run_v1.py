import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]

def load_module(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

c = load_module("final_contract", "research/spot_v4_final_signal_contract_v1.py")
d = load_module("dry_renderer", "research/spot_v4_telegram_dry_run_renderer_v1.py")


def safe_flags():
    return {
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False,
        "selection_uses_outcome": False,
    }


def acceptance(status="REVIEW"):
    return {
        "model": c.ACCEPTANCE_MODEL, "integrity": "PASS", "status": status,
        "decision_effect": "NONE", "ready_allowed": False, "automatic_promotion": False,
        "cohort_reset": False, "watermark_reset": False, "historical_backfill": False,
        "descriptive_ready": status != "WAIT_SAMPLE", "observed_at": "2026-09-11T14:00:00Z", **safe_flags(),
    }


def funnel(reviewable=True):
    route = {
        "route_key": "rk", "symbol": "TESTUSDT", "detection_id": "DET-1", "signal_id": "MSP-1",
        "primary_cell": "FAST_MOMENTUM", "p4_reviewable": reviewable,
    }
    return {
        "model": c.FUNNEL_MODEL, "integrity": "PASS", "decision_effect": "NONE",
        "cohort_reset": False, "watermark_reset": False, "historical_backfill": False,
        "snapshot_sha256": "funnel-sha", "routes": [route], **safe_flags(),
    }


def p4(reviewable=True):
    return {
        "model": c.P4_MODEL, "integrity": "PASS", "execution_effect": "NONE", "ready_allowed": False,
        "canonical_ready_eligible": False, "historical_structure_reconstruction": False,
        "existing_p4_cohort_mutation": False, "existing_p4_watermark_mutation": False,
        "intake_sha256": "p4-sha", "routes": [{
            "symbol": "TESTUSDT", "detection_id": "DET-1", "signal_id": "MSP-1",
            "primary_cell": "FAST_MOMENTUM", "primary_lane": "FAST", "primary_strategy": "MOMENTUM",
            "p3_provenance_sha256": "prov-sha", "p4_intake_accepted": reviewable,
            "p4_reviewable": reviewable, "canonical_ready_eligible": False, "execution_effect": "NONE",
            "state": "P4_SHADOW_INTAKE_REVIEWABLE" if reviewable else "P4_SHADOW_INTAKE_WAIT_TIMING_EVIDENCE",
            "timing": {"alternative_state": "ENTRY_WINDOW_OPEN", "candidate_entry_at": "2026-09-11T13:55:00Z", "candidate_entry_price": 1.001, "candidate_entry_source": "5M_REFINEMENT"},
        }], **safe_flags(),
    }


def planner():
    return {
        "model": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_1", "schema_version": "1.1.0",
        "current_generation_id": "DET-1", "symbol": "TESTUSDT", "matrix_cell": "FAST_MOMENTUM",
        "lane": "FAST", "mode": "FAST", "strategy_family": "MOMENTUM",
        "strategy_subtype": "FAST_MOMENTUM", "entry_plan_id": "EPL-1",
        "entry_plan_state": "WAITING_FOR_FILL", "status": "WAITING_FOR_FILL", "entry_type": "PENDING_RETEST",
        "entry_condition": "TEST_CAUSAL_RETEST", "entry_reference": 1.0, "entry_zone_low": 0.999,
        "entry_zone_high": 1.001, "invalidation_price": 0.98, "risk_pct": 2.0, "rr_to_tp1": 2.0,
        "targets": [{"level": 1, "label": "TP1", "price": 1.04, "source": "TEST"}, {"level": 2, "label": "TP2", "price": 1.08, "source": "TEST"}],
        "plan_sha256": "plan-sha", "evidence_missing": [], "execution_effect": "NONE", **safe_flags(),
    }


def signal(schema="1.1.0"):
    return {
        "signal_id": "MSP-1", "detection_id": "DET-1", "source_identity": "DET-1", "symbol": "TESTUSDT",
        "lane": "FAST", "historical_backfill": False, "outcome_used_for_selection": False,
        "live_order_eligible": False, "structure_provenance": {
            "model": c.PROVENANCE_MODEL, "schema_version": schema, "structure_provenance_complete": True,
            "native_forward_observability": True, "historical_reconstruction": False,
            "selection_uses_outcome": False, "missing_provenance_fields": [], "provenance_errors": [],
            "provenance_sha256": "prov-sha", "identity": {"detection_id": "DET-1", "symbol": "TESTUSDT"},
            "decision_at": "2026-09-11T13:54:00Z", "entry_trigger_at": "2026-09-11T13:54:00Z",
            "entry_trigger_tf": "5m", "entry_trigger_type": "CLOSED_5M_BREAKOUT",
            "first_choch_at": "2026-09-11T13:00:00Z", "first_choch_tf": "15m",
            "first_bos_at": "2026-09-11T13:45:00Z", "first_bos_tf": "5m",
        },
    }


def prepare(tmp_path, sig_schema="1.1.0"):
    planner_root = tmp_path / "planner"
    attempts = planner_root / "plan_attempts"
    attempts.mkdir(parents=True)
    (attempts / "DET-1__FAST_MOMENTUM.json").write_text(json.dumps(planner()))
    signal_dir = tmp_path / "signals"
    signal_dir.mkdir()
    (signal_dir / "MSP-1.json").write_text(json.dumps(signal(sig_schema)))
    return planner_root, signal_dir


def build_valid(tmp_path):
    planner_root, signal_dir = prepare(tmp_path)
    return c.build(acceptance(), funnel(), p4(), planner_root=planner_root, signal_dir=signal_dir, observed_at="2026-09-11T14:01:00Z")


def test_c_wait_sample_is_clean_and_authority_blocked(tmp_path):
    planner_root, signal_dir = prepare(tmp_path)
    out = c.build(acceptance("WAIT_SAMPLE"), funnel(False), p4(False), planner_root=planner_root, signal_dir=signal_dir)
    assert out["status"] == "WAIT_SAMPLE"
    assert out["integrity"] == "PASS"
    assert out["contract_count"] == 0
    assert out["ready_allowed"] is False and out["canonical_ready"] is False
    assert out["telegram_send_allowed"] is False and out["execution_effect"] == "NONE"


def test_c_builds_research_contract_from_exact_pre_entry_evidence(tmp_path):
    out = build_valid(tmp_path)
    assert out["status"] == "CONTRACT_READY_RESEARCH"
    assert out["contract_count"] == 1
    contract = out["contracts"][0]
    assert contract["identity"]["signal_id"] == "MSP-1"
    assert contract["causal_provenance"]["schema_version"] == "1.1.0"
    assert [x["label"] for x in contract["entry_plan"]["targets"]] == ["TP1", "TP2"]
    assert contract["ready_allowed"] is False and contract["telegram_send_allowed"] is False


def test_c_rejects_old_provenance_schema(tmp_path):
    planner_root, signal_dir = prepare(tmp_path, sig_schema="1.0.0")
    out = c.build(acceptance(), funnel(), p4(), planner_root=planner_root, signal_dir=signal_dir)
    assert out["status"] == "INTEGRITY_FAIL"
    assert "PROVENANCE_SCHEMA_1_1_REQUIRED" in out["route_errors"][0]["errors"]


def test_c_rejects_funnel_identity_not_reviewable(tmp_path):
    planner_root, signal_dir = prepare(tmp_path)
    out = c.build(acceptance(), funnel(False), p4(True), planner_root=planner_root, signal_dir=signal_dir)
    assert out["status"] == "INTEGRITY_FAIL"
    assert "FUNNEL_REVIEWABLE_IDENTITY_MISMATCH" in out["route_errors"][0]["errors"]


def test_c_rejects_unsafe_upstream_mutation(tmp_path):
    planner_root, signal_dir = prepare(tmp_path)
    a = acceptance(); a["ready_mutation"] = True
    out = c.build(a, funnel(), p4(), planner_root=planner_root, signal_dir=signal_dir)
    assert out["status"] == "INTEGRITY_FAIL"
    assert "ACCEPTANCE_READY_MUTATION_UNSAFE_OR_MISSING" in out["integrity_errors"]


def test_c_rejects_bad_target_geometry(tmp_path):
    planner_root, signal_dir = prepare(tmp_path)
    path = planner_root / "plan_attempts" / "DET-1__FAST_MOMENTUM.json"
    data = json.loads(path.read_text()); data["targets"][1]["price"] = 1.03; path.write_text(json.dumps(data))
    out = c.build(acceptance(), funnel(), p4(), planner_root=planner_root, signal_dir=signal_dir)
    assert out["status"] == "INTEGRITY_FAIL"
    assert "TARGET_2_NOT_ASCENDING" in out["route_errors"][0]["errors"]


def test_d_wait_sample_never_renders_or_sends(tmp_path):
    planner_root, signal_dir = prepare(tmp_path)
    source = c.build(acceptance("WAIT_SAMPLE"), funnel(False), p4(False), planner_root=planner_root, signal_dir=signal_dir)
    out = d.build(source)
    assert out["status"] == "WAIT_SAMPLE" and out["preview_count"] == 0
    assert out["telegram_send_allowed"] is False and out["network_client_imported"] is False


def test_d_renders_watermarked_preview_without_canonical_topic(tmp_path):
    source = build_valid(tmp_path)
    out = d.build(source, observed_at="2026-09-11T14:02:00Z")
    assert out["status"] == "PREVIEW_READY" and out["preview_count"] == 1
    text = out["previews"][0]["preview_text"]
    assert d.WATERMARK in text
    assert "🔥 SIAP ENTRY" not in text
    assert "Telegram send: BLOCKED" in text and "Canonical READY: FALSE" in text


def test_d_rejects_source_with_ready_authority(tmp_path):
    source = build_valid(tmp_path); source["ready_allowed"] = True
    out = d.build(source)
    assert out["status"] == "INTEGRITY_FAIL"
    assert "CONTRACT_READY_ALLOWED_UNSAFE" in out["integrity_errors"]


def test_d_contract_level_authority_is_fail_closed(tmp_path):
    source = build_valid(tmp_path); source["contracts"][0]["telegram_send_allowed"] = True
    out = d.build(source)
    assert out["status"] == "INTEGRITY_FAIL"
    assert "CONTRACT_TELEGRAM_OR_EXECUTION_UNSAFE" in out["integrity_errors"]
