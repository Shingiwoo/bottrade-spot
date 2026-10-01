from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy/sonar_v2_coinsonar_v1/cutover.sh"


def test_sonar_v2_cutover_stage_path_uses_bound_variables():
    text = SCRIPT.read_text(encoding="utf-8")
    assert '$SHORT_$STAMP' not in text
    assert '${SHORT}_${STAMP}' in text


def test_sonar_v2_cutover_preserves_exact_sha_and_safety_boundaries():
    text = SCRIPT.read_text(encoding="utf-8")
    for token in (
        "EXACT_GIT_SHA_REQUIRED",
        "CUTOVER_SCRIPT_EXACT_SHA=PASS",
        "EXTERNAL_INTEL_PREFLIGHT=PASS",
        "HTTP_SONAR_V2_ACCEPTANCE=PASS",
        "FINAL_STATUS=PASS_SONAR_V2_COINSONAR_EXACT_SHA_CUTOVER",
        "NEW_SCHEDULER=NO",
        "LIVE_ORDER_CHANGE=NO",
    ):
        assert token in text


def test_sonar_v2_cutover_acceptance_files_are_not_fixed_tmp_names():
    text = SCRIPT.read_text(encoding="utf-8")
    assert '>/tmp/sonar-v2-root.html' not in text
    assert '>/tmp/sonar-v2-page.html' not in text
    assert '>/tmp/sonar-v2-alias.html' not in text
    assert '>/tmp/sonar-v2-api.json' not in text
    assert 'ACCEPTANCE_DIR="$DEPLOY_DIR/acceptance"' in text
    assert 'external-intel.json' in text
