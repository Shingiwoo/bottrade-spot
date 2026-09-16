from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "research" / "spot_v4_p3_p4_shadow_intake_run_v1_5.sh"


def test_v15_orders_fresh_generation_observer_after_causal_audit():
    text = PATH.read_text(encoding="utf-8")
    audit = text.index("spot_v4_planner_causal_geometry_audit_v1/observer.py")
    fresh = text.index("spot_v4_fresh_generation_clearance_observer_v1/observer.py")
    assert audit < fresh
    assert "forward_not_before.txt" in text
    assert "--forward-not-before" in text
    assert "spot_v4_incremental_generation_paper_owner_canary_v1/checkpoints" in text


def test_v15_keeps_existing_p4_chain_and_no_execution_command():
    text = PATH.read_text(encoding="utf-8")
    assert "spot_v4_planner_evidence_refresh_v1_2/observer.py" in text
    assert "spot_v4_p3_p4_timing_refresh_v1/observer_v1_1.py" in text
    assert "spot_v4_p3_p4_shadow_intake_v1/observer_v1_2.py" in text
    lowered = text.lower()
    assert "create_order" not in lowered
    assert "systemctl" not in lowered
    assert "telegram" not in lowered
