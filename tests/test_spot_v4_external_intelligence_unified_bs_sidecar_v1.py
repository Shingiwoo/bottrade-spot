from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_external_intelligence_runs_from_existing_unified_bs_cycle():
    source = (ROOT / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(encoding="utf-8")
    assert "def _run_external_intelligence_shadow_sidecar" in source
    assert "EXTERNAL_INTELLIGENCE_SHADOW_SIDECAR=" in source
    assert "spot_v4_external_intelligence_shadow_v1.py" in source
    assert '"status": "FAIL_OPEN"' in source
    assert '"decision_authority": "NONE"' in source
    assert '"execution_effect": "NONE"' in source


def test_no_dedicated_external_intelligence_timer_is_shipped():
    assert not (ROOT / "ops/systemd/spot-v4-external-intelligence-shadow-v1.timer").exists()
    assert not (ROOT / "ops/systemd/spot-v4-external-intelligence-shadow-v1.service").exists()
