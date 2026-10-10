"""Safeguards for exact-SHA P4-only Web cutover; never invokes root actions."""
from pathlib import Path
S=(Path(__file__).resolve().parents[1]/
   'scripts/ops/p4_macro_p1_controlled_web_cutover_20261010.sh').read_text()
def test_exact_web_only_source_and_old_release():
    assert 'OLD_SHA=dc44f6c469858cfd9b3bde4f53fbb198f5c7beae' in S
    assert 'NEW_SHA=89243a2f9f27f6c7e86fc985bb492da0b6b53e0e' in S
    assert 'PASS_PREDEPLOY_ROOT_PARITY_53_SOURCE_6_STATIC_DELTA_APP_AND_PYC_UNCHANGED' in S
    assert "'app.py']=='2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e'" in S
    assert 'P4_MACRO_P1_ROOT_STAGE_RECEIPT.json' in S
    assert '/home/coin_screener_v4_0_0_rc1_1/app/screener_v33' not in S

def test_exact_preflight_and_concurrent_deploy_locks():
    assert '[[ "$(id -u)" == 0 ]] || fail ROOT_REQUIRED' in S
    for marker in ['spot-v4-macro-p1-deploy.lock','spot-v4-macro-health-ui-v1.lock',
                   'spot-v4-p4-web-stage.lock','spot-v4-p4-web-cutover.lock',
                   'check_trust "$NEW"', 'check_trust "$OLD"',
                   'PASS_TWO_CONSECUTIVE_OLD_FRESH_HEALTH',
                   'PASS_EXACT_SOURCE_WEB_CUTOVER_PREFLIGHT']:
        assert marker in S
    assert 'FINAL_STATUS=PASS_P4_MACRO_P1_WEB_CUTOVER_PREFLIGHT_NO_MUTATION' in S
    assert 'DEPLOYMENT=NO' in S

def test_failure_rollback_and_emergency_manual_rollback():
    assert 'if [[ "$MODE" == "--rollback" ]]; then' in S
    manual=S.split('if [[ "$MODE" == "--rollback" ]]; then',1)[1].split('if [[ "$MODE" == "--preflight" ]]',1)[0]
    assert 'ROLLBACK_PRE_HEALTH_FAILED' not in manual
    assert 'ln -s "$OLD" "$CURRENT.p4-operator-rollback.$$"' in manual
    assert 'systemctl restart "$SERVICE"' in manual
    assert 'FINAL_STATUS=PASS_WEB_ONLY_ROLLBACK_TO_DC44' in manual
    assert 'trap rollback_failure ERR INT TERM' in S
    assert 'CURRENT.p4-auto-rollback.$$' in S
    assert 'AUTOMATIC_ROLLBACK_OLD_HEALTH' in S

def test_post_cutover_readonly_http_checks():
    assert "for coin in ('MAGIC','KAIA','BAT','ZK','RLC','PIXEL','C98','ALT','LUMIA')" in S
    assert "'current_ready_authority']=='NONE'" in S
    assert "'execution_effect']=='NONE'" in S
    assert "'decision_authority')=='NONE'" in S
    assert "FINAL_STATUS=PASS_P4_MACRO_P1_CONTROLLED_WEB_CUTOVER" in S
    assert 'TRADING_MUTATION=NO' in S
