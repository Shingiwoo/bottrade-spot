"""P2/P3 S5 exact-4-static UI-only controlled deployment; root operations not invoked."""
from pathlib import Path
S=(Path(__file__).resolve().parents[1]/"scripts/ops/p23_s5_six_column_board_controlled_web_cutover_20261011.sh").read_text()

def test_two_explicit_sha_receipt_source_closure():
    assert "OLD_SHA=e57ccb9c890efd6165e9f8552bc154d92e6f27ce" in S
    assert "NEW_SHA=bfe8d3f3294b5b4186daf2ec3e7660015ab85abd" in S
    assert "P23_S5_ROOT_STAGE_RECEIPT.json" in S
    assert "PASS_P23_S5_PREDEPLOY_ROOT_PARITY_53_SOURCE_4_STATIC_DELTA_APP_AND_PYC_UNCHANGED" in S
    for k in ("4ebe3cf9850a15ad033ba68d6e78d614b714810a3d6f895cda0a767ec48f2e46",
              "dc142ccb32357c99b77f322226d34c8e3cf13fa406cd783e8e7adb2801618cdf",
              "c02cc55b0026db99f19ab4394f140b49880163b35ce87ed93151424367f6572b",
              "090baa1eff56511aeef0665da120bb377134eaca3cda8df741bf04af748337f2"):
        assert k in S
    assert "89243a2f9f27f6c7e86fc985bb492da0b6b53e0e" not in S
    assert "P4_S4_ROOT_STAGE_RECEIPT.json" not in S

def test_fail_closed_preflight_and_lock_collision():
    assert '[[ "$(id -u)" == 0 ]] || fail ROOT_REQUIRED' in S
    assert '[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ACTIVE_RELEASE_CHANGED' in S
    assert "PASS_TWO_CONSECUTIVE_OLD_FRESH_HEALTH" in S
    assert "FINAL_STATUS=PASS_P23_S5_WEB_CUTOVER_PREFLIGHT_NO_MUTATION" in S
    assert "check_trust \"$OLD\"" in S and "check_trust \"$NEW\"" in S
    for marker in ("spot-v4-macro-p1-deploy.lock","spot-v4-macro-health-ui-v1.lock",
                   "spot-v4-p4-web-stage.lock","spot-v4-p4-web-cutover.lock"):
        assert marker in S

def test_operator_and_automatic_rollback_work_when_health_bad():
    assert 'if [[ "$MODE" == "--rollback" ]]; then' in S
    manual=S.split('if [[ "$MODE" == "--rollback" ]]; then',1)[1].split(
       '[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ACTIVE_RELEASE_CHANGED',1)[0]
    assert "ROLLBACK_PRE_HEALTH_FAILED" not in manual
    assert 'CURRENT.p23-s5-operator-rollback.$$' in manual
    assert 'FINAL_STATUS=PASS_WEB_ONLY_ROLLBACK_TO_E57CCB9' in manual
    assert 'systemctl restart "$SERVICE"' in manual
    assert 'trap rollback_failure ERR INT TERM' in S
    assert 'CURRENT.p23-s5-auto-rollback.$$' in S
    assert 'AUTOMATIC_ROLLBACK_OLD_HEALTH' in S

def test_exact_web_restart_api_checks_and_trading_exclusion():
    assert "systemctl restart \"$SERVICE\"" in S
    assert "PASS_NEW_WEB_HEALTH_TWO_CONSECUTIVE_FRESH" in S
    assert "PASS_NEW_RUNTIME_LIVE_ROOT_READONLY" in S
    assert "PASS_NEW_RUNTIME_WORKSPACE_GET" in S
    assert "'MAGIC','KAIA','BAT','ZK','RLC','PIXEL','C98','ALT','LUMIA'" in S
    assert "'current_ready_authority']=='NONE'" in S
    assert 'TRADING_MUTATION=NO' in S
    assert 'FINAL_STATUS=PASS_P23_S5_CONTROLLED_WEB_CUTOVER' in S
