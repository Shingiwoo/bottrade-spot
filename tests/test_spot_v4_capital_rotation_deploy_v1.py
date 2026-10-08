from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "spot_v4_capital_rotation_v1" / "cutover.sh"


def test_cutover_requires_exact_sha_and_verifies_script_blob():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "EXACT_GIT_SHA_REQUIRED" in text
    assert 'EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in text
    assert '[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]' in text


def test_cutover_is_shadow_only_and_reuses_existing_timer():
    text = CUTOVER.read_text(encoding="utf-8")
    for token in (
        "DECISION_AUTHORITY=NONE",
        "READY_MUTATION=NO",
        "PAPER_MUTATION=NO",
        "TELEGRAM_MUTATION=NO",
        "BE_MUTATION=NO",
        "LIVE_ORDER_CHANGE=NO",
        "NEW_SCHEDULER=NO",
        "EXISTING_PAPER_SCHEDULER_REUSED=YES",
        "NEW_CAPITAL_ROTATION_TIMER=NO",
    ):
        assert token in text
    assert "spot-v4-canonical-signal-dev-paper-v1.timer" in text




def test_cutover_allows_only_hard_blocked_demo_be_intake_timer():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'SAFE_DEMO_BE_TIMER="bottrade-execute-custom-signal-intake.timer"' in text
    assert 'SAFE_DEMO_BE_SERVICE="bottrade-execute-custom-signal-intake.service"' in text
    assert 'EXECUTION_ENV=demo' in text
    assert 'SPOT_LIVE_ENABLED=false' in text
    assert 'FUTURES_LIVE_ENABLED=false' in text
    assert 'BLOCK_SPOT_LIVE_ORDER=true' in text
    assert 'BLOCK_FUTURES_LIVE_ORDER=true' in text
    assert 'PrivateNetwork --value)" == yes' in text
    assert 'RestrictAddressFamilies --value)" == AF_UNIX' in text
    assert '[[ "${#UNSAFE_BE_ENABLED[@]}" -eq 0 ]]' in text
    assert 'LIVE_CAPABLE_BE_TIMERS_ENABLED=0' in text
    assert 'SAFE_DEMO_BE_LIVE_ORDER_BLOCK=PASS' in text
    assert 'echo "BE_TIMERS_ENABLED=0"' not in text
def test_cutover_has_transactional_backup_and_rollback():
    text = CUTOVER.read_text(encoding="utf-8")
    assert "APP_BACKUP=PASS" in text
    assert "AUTO ROLLBACK" in text
    assert "ROLLBACK_CAPITAL_ROTATION_V1=PASS" in text
    assert "FINAL_STATUS=PASS_CAPITAL_ROTATION_V1_SHADOW_CUTOVER" in text


def test_cutover_stages_full_exact_sha_for_dependency_complete_regression():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'gitc archive "$SHA" | tar -x -C "$STAGE"' in text
    assert 'ARCHIVE_PATHS=(' not in text


def test_cutover_http_acceptance_tracks_served_assets_not_fixed_cache_buster():
    text = CUTOVER.read_text(encoding="utf-8")
    assert 'capital-rotation.js?v=1' not in text
    assert 'asset_refs=re.findall' in text
    assert 'js_ref=next((x for x in asset_refs if "capital-rotation.js?v=" in x),None)' in text
    assert 'css_ref=next((x for x in asset_refs if "capital-rotation.css?v=" in x),None)' in text
    assert 'assert "Global Taxonomy" in html' in text
    assert 'assert \'id="coinSearch"\' in html' in text
    assert 'assert "component_coverage" in js' in text
    assert 'assert "Member coverage" in js' in text
    assert 'coinSearch").addEventListener("input",renderCandidates)' in text
    assert 'assert \'id="copyCandidateBtn"\' in html' in text
    assert 'assert \'id="copyReplayBtn"\' in html' in text
    assert 'assert \'id="termsModal"\' in html' in text
    assert 'assert "function candidateCopyText(row)" in js' in text
    assert 'assert "function replayCopyText(p)" in js' in text


def test_cutover_asset_regex_matches_current_capital_rotation_html():
    import re

    script = CUTOVER.read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web" / "static" / "capital-rotation.html").read_text(encoding="utf-8")
    pattern = r'(?:src|href)="(/static/capital-rotation\.(?:js|css)\?v=[^"]+)"'
    refs = re.findall(pattern, html)
    assert "/static/capital-rotation.js?v=6" in refs
    assert "/static/capital-rotation.css?v=6" in refs
    assert "capital-rotation\\\\." not in script
    assert "capital-rotation\\.(?:js|css)\\?v=" in script


def test_cutover_predeploy_includes_current_ui_and_taxonomy_regressions():
    text = CUTOVER.read_text(encoding="utf-8")
    for test_path in (
        "tests/test_spot_v4_capital_rotation_deploy_v1.py",
        "tests/test_spot_v4_capital_rotation_ui_correctness_v2.py",
        "tests/test_spot_v4_capital_rotation_candidate_detail_v2.py",
        "tests/test_spot_v4_capital_rotation_replay_ui_v2.py",
        "tests/test_spot_v4_capital_rotation_taxonomy_infrastructure_v1.py",
    ):
        assert test_path in text


def _cutover_array(script: str, name: str) -> set[str]:
    import re
    import shlex

    match = re.search(rf"(?ms)^{re.escape(name)}=\(\s*(.*?)^\)", script)
    assert match is not None, f"MISSING_ARRAY:{name}"
    result = shlex.split(match.group(1), comments=True)
    assert len(result) == len(set(result)), f"DUPLICATE_ARRAY_ENTRY:{name}"
    return set(result)


def test_cutover_manifest_includes_all_direct_capital_rotation_runner_imports():
    import ast

    from screener_v33.spot_v4 import capital_rotation_sector_map_v1

    script = CUTOVER.read_text(encoding="utf-8")
    manifest = _cutover_array(script, "APP_RELS")
    runner = ROOT / "scripts" / "spot_v4_capital_rotation_shadow_v1.py"
    parsed = ast.parse(runner.read_text(encoding="utf-8"))
    imports = {
        node.module.replace(".", "/") + ".py"
        for node in ast.walk(parsed)
        if isinstance(node, ast.ImportFrom)
        and node.module
        and node.module.startswith("screener_v33.spot_v4.capital_rotation_")
    }
    missing = sorted(imports - manifest)
    assert not missing, f"CUTOVER_IMPORTS_NOT_STAGED:{missing}"
    assert capital_rotation_sector_map_v1.SCHEMA_VERSION == "1.5.0"
    assert len(imports) >= 6


def test_cutover_predeploy_covers_all_new_adapters_and_e5a_e5b_tests():
    script = CUTOVER.read_text(encoding="utf-8")
    manifest = _cutover_array(script, "TEST_RELS")
    wanted = {
        "tests/test_spot_v4_capital_rotation_base_adapter_v1.py",
        "tests/test_spot_v4_capital_rotation_daily_return_cache_v1.py",
        "tests/test_spot_v4_capital_rotation_flow_adapter_v1.py",
        "tests/test_spot_v4_capital_rotation_oi_adapter_v1.py",
        "tests/test_spot_v4_capital_rotation_room_adapter_v1.py",
        "tests/test_spot_v4_capital_rotation_structure_adapter_v1.py",
        "tests/test_spot_v4_capital_rotation_e5a_small_n_audit.py",
        "tests/test_spot_v4_capital_rotation_e5b_small_n_observability.py",
    }
    assert wanted <= manifest
    assert all((ROOT / path).is_file() for path in manifest)


def test_cutover_refuses_non_main_or_missing_exact_sha():
    script = CUTOVER.read_text(encoding="utf-8")
    assert 'gitc fetch --no-tags origin main' in script
    assert 'gitc cat-file -e "$SHA^{commit}"' in script
    assert 'gitc merge-base --is-ancestor "$SHA" FETCH_HEAD' in script
    assert "docs/bs-capital-rotation-v1-20261006" not in script
    assert 'EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in script


def test_cutover_acceptance_requires_e4_e5b_contract_without_trading_change():
    script = CUTOVER.read_text(encoding="utf-8")
    for item in (
        'assert latest["schema_version"]=="1.8.0"',
        'len(latest["sectors"])==20',
        'latest["counts"]["candidates"]==390',
        '"small_n_confidence" in row',
        '"sector_excess_vs_alt_universe" in row',
        '"breadth_velocity" in row',
        'assert latest["authority"]["decision_authority"]=="NONE"',
    ):
        assert item in script
    assert "READY_MUTATION=NO" in script
    assert "BE_MUTATION=NO" in script
