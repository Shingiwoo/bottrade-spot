"""Web-only exact-source S4 cutover safety; no root deployment executed."""
from pathlib import Path
S=(Path(__file__).resolve().parents[1]/
 "scripts/ops/p4_s4_compact_alert_pager_controlled_web_cutover_20261010.sh").read_text()

def test_source_sha_release_receipt_and_four_hashes():
    assert "OLD_SHA=89243a2f9f27f6c7e86fc985bb492da0b6b53e0e" in S
    assert "NEW_SHA=e57ccb9c890efd6165e9f8552bc154d92e6f27ce" in S
    assert "P4_S4_ROOT_STAGE_RECEIPT.json" in S
    assert "PASS_P4_S4_PREDEPLOY_ROOT_PARITY_53_SOURCE_4_STATIC_DELTA_APP_AND_PYC_UNCHANGED" in S
    for v in ("4049ee3f4c7455f03cc1b63424348cfb916f20ea3707eb61dcc623494731a025",
              "6b3a97b50adbf7cfdc2c8eb22e014047ec59987d1238d65883f416a0291f0c89",
              "edb0c894a5a9db9f9550b6b90848ca31275f256eb4ea2d6d75096dc7807e4a62",
              "f0ef656663e33c9cbbca94f09d17322f4988757cd5ed14878eda0c3b0a325196"):
        assert v in S

def test_preflight_is_fail_closed_and_not_auto_cutover():
    assert '[[ "$(id -u)" == 0 ]] || fail ROOT_REQUIRED' in S
    assert '[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ACTIVE_RELEASE_CHANGED' in S
    assert "FINAL_STATUS=PASS_P4_S4_WEB_CUTOVER_PREFLIGHT_NO_MUTATION" in S
    assert "PASS_TWO_CONSECUTIVE_OLD_FRESH_HEALTH" in S
    for lock in ("spot-v4-macro-p1-deploy.lock", "spot-v4-macro-health-ui-v1.lock",
                 "spot-v4-p4-web-stage.lock","spot-v4-p4-web-cutover.lock"):
        assert lock in S
    assert "check_trust \"$OLD\"" in S and "check_trust \"$NEW\"" in S

def test_manual_emergency_and_auto_rollback():
    manual=S.split('if [[ "$MODE" == "--rollback" ]]; then',1)[1].split(
      'if [[ "$MODE" == "--preflight" ]]; then',1)[0]
    assert "ROLLBACK_PRE_HEALTH_FAILED" not in manual
    assert 'CURRENT.p4-s4-operator-rollback.$$' in manual
    assert "PASS_WEB_ONLY_ROLLBACK_TO_89243A2" in manual
    assert "systemctl restart \"$SERVICE\"" in manual
    assert "trap rollback_failure ERR INT TERM" in S
    assert "CURRENT.p4-s4-auto-rollback.$$" in S
    assert "AUTOMATIC_ROLLBACK_OLD_HEALTH" in S

def test_postcutover_web_gets_and_no_trading_mutation():
    for route in ("'/api/v3/live-root'", "'/api/v2/candidate-workspace/MAGICUSDT'",
                  "'/static/'+name","'MAGIC','KAIA','BAT','ZK','RLC','PIXEL','C98','ALT','LUMIA'"):
        assert route in S
    assert "'current_ready_authority']=='NONE'" in S
    assert "'decision_authority')=='NONE'" in S
    assert 'TRADING_MUTATION=NO' in S
    assert 'FINAL_STATUS=PASS_P4_S4_CONTROLLED_WEB_CUTOVER' in S
    assert 'app/screener_v33/spot_v4/current_macro_context_v1.py' not in S
