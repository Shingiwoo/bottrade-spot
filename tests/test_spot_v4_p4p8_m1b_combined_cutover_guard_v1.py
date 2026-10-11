"""P4/P8 M1B controlled Web-only cutover: exact-SHA safety contract."""
from pathlib import Path

SCRIPT=Path(__file__).resolve().parents[1]/"scripts/ops/p4_p8_m1b_combined_controlled_web_cutover_20261011.sh"
S=SCRIPT.read_text()
OLD="d664c3428b4a3a5be096d33f5d6ea4ae2ae645be"
NEW="cee42cc16e7e41e54b0a9df23cf5c53f38c09354"

def test_exact_release_receipt_53_closure_and_six_assets():
    assert "OLD_SHA="+OLD in S and "NEW_SHA="+NEW in S
    assert "P4_P8_M1B_ROOT_STAGE_RECEIPT.json" in S
    assert "PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER" in S
    assert "PASS_P4_P8_M1B_PREDEPLOY_ROOT_PARITY_53_SOURCE_6_STATIC_DELTA_APP_AND_PYC_UNCHANGED" in S
    for name in ("app.js","app.css","candidate.html","candidate-workspace.js",
                 "candidate-workspace.css","index.html"):
        assert "'static/"+name+"'" in S
    assert "len(a)==len(b)==53" in S
    assert "a['app.py']==b['app.py']" in S
    assert "app.cpython-314.pyc" in S

def test_fail_closed_root_exact_current_and_dual_fresh_health():
    assert '[[ "$(id -u)" == 0 ]] || fail ROOT_REQUIRED' in S
    assert '[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ACTIVE_RELEASE_CHANGED' in S
    assert "check_trust" in S
    assert '[[ "$UNIT_DIR" == "$CURRENT" ]]' in S
    assert 'check_health || fail OLD_HEALTH_CHECK_1_FAILED' in S
    assert 'check_health || fail OLD_HEALTH_CHECK_2_FAILED' in S
    assert "PASS_TWO_CONSECUTIVE_OLD_FRESH_HEALTH" in S
    assert "FINAL_STATUS=PASS_P4_P8_M1B_WEB_CUTOVER_PREFLIGHT_NO_MUTATION" in S
    for lock in ("spot-v4-macro-p1-deploy.lock","spot-v4-macro-health-ui-v1.lock",
                 "spot-v4-p4-web-stage.lock","spot-v4-p4-web-cutover.lock"):
        assert lock in S

def test_atomic_cutover_and_manual_automatic_rollback():
    assert 'mv -Tf "$CURRENT.p4-p8-m1b-next.$$" "$CURRENT"' in S
    assert 'CURRENT.p4-p8-m1b-auto-rollback.$$' in S
    assert 'CURRENT.p4-p8-m1b-operator-rollback.$$' in S
    assert 'trap rollback_failure ERR INT TERM' in S
    assert "AUTOMATIC_ROLLBACK_OLD_HEALTH" in S
    assert "PASS_WEB_ONLY_ROLLBACK_TO_D664C34" in S
    assert "FINAL_STATUS=ROLLBACK_P4_P8_M1B_WEB" in S
    assert "systemctl restart \"$SERVICE\"" in S
    assert "PASS_NEW_WEB_HEALTH_TWO_CONSECUTIVE_FRESH" in S

def test_post_cutover_pass_three_fixture_history_and_no_trading():
    for coin in ("MBL","STRK","CHIP","CETUS","ACT","ROSE","BB","MAGIC","KAIA"):
        assert "'"+coin+"'" in S
    assert "candidate-workspace/CHIPUSDT" in S
    assert "candidate-workspace.js" in S and "candidate-workspace.css" in S
    assert 'TRADING_MUTATION=NO' in S
    assert "FINAL_STATUS=PASS_P4_P8_M1B_CONTROLLED_WEB_CUTOVER" in S
    assert "spot-v4-unified-bs-v1.timer" in S
    assert "spot-v4-canonical-signal-dev-paper-v1.timer" in S
    assert S.count('NEW_SHA='+NEW)==1
