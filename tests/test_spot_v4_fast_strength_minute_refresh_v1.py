from pathlib import Path

from screener_v33.spot_v4.fast_strength_first_admission_v1 import (
    FastStrengthFirstConfig,
)


def _runner_text() -> str:
    root = Path(__file__).resolve().parents[1]
    return (
        root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
    ).read_text(encoding="utf-8")


def test_fast_strength_minute_refresh_runs_after_micro_before_qualification():
    text = _runner_text()
    micro = text.index('"MICRO_SONAR_MINUTE_SIDECAR="')
    strength = text.index('"FAST_STRENGTH_MINUTE_SIDECAR="')
    qualification = text.index('"SONAR_FAST_QUALIFICATION_SIDECAR="')
    assert micro < strength < qualification


def test_fast_strength_minute_refresh_is_observational_and_next_cycle_only():
    text = _runner_text()
    assert "def _run_fast_strength_ingress_minute_sidecar()" in text
    assert '"spot_v4_fast_strength_ingress_v1.py"' in text
    assert '"cadence_role": "REFRESH_FOR_NEXT_PAPER_CYCLE"' in text
    assert '"decision_authority": "NONE"' in text
    assert '"execution_effect": "NONE"' in text
    assert '"ready_mutation": False' in text
    assert '"paper_mutation": False' in text
    assert '"live_order_change": False' in text


def test_fast_strength_freshness_contract_is_not_loosened():
    cfg = FastStrengthFirstConfig()
    assert cfg.decision_max_age_seconds == 120


def test_sonar_budget_remains_six():
    text = _runner_text()
    assert '"--max-symbols",' in text
    assert '"6",' in text
