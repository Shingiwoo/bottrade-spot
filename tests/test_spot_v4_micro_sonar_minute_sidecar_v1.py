from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v3.py"


def test_micro_sonar_minute_sidecar_is_after_primary_and_fail_open():
    text = SOURCE.read_text(encoding="utf-8")
    assert "MICRO_SONAR_EXPECTED_SHA" in text
    assert "994abf0419d26959135771616f858107d65877b7" in text
    assert "def _run_micro_sonar_sidecar()" in text
    assert '"status": "FAIL_OPEN_SHA_MISMATCH"' in text
    assert '"decision_authority": "NONE"' in text
    assert '"execution_effect": "NONE"' in text
    main = text.split("def main() -> int:", 1)[1]
    assert main.index("primary_rc = int(BASE.main())") < main.index("_run_micro_sonar_sidecar()")
    assert "return primary_rc" in main


def test_micro_sonar_sidecar_does_not_mutate_primary_returncode():
    text = SOURCE.read_text(encoding="utf-8")
    main = text.split("def main() -> int:", 1)[1]
    assert "primary_returncode" in main
    assert "SKIP_PRIMARY_NONZERO" in main
    assert "return primary_rc" in main
