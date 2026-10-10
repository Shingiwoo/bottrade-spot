#!/usr/bin/env bash
# P4/P8 S6 Historical Timeline six static UI-only cutover; rollback pinned.
# Never deploys BS/Sonar/READY/PAPER/BE/LIVE or modifies macro backend.
set -Eeuo pipefail
umask 077
PRES=/home/coin_screener_v4_0_0_rc1_1/presentation
OLD_SHA=bfe8d3f3294b5b4186daf2ec3e7660015ab85abd
NEW_SHA=d664c3428b4a3a5be096d33f5d6ea4ae2ae645be
OLD="$PRES/releases/$OLD_SHA"
NEW="$PRES/releases/$NEW_SHA"
CURRENT="$PRES/current"
SERVICE=fresh-rotation-web.service
PY="$PRES/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python"
MODE="$1"
CHANGED=0
BACKUP=''
fail(){ echo "BLOCKED_P4_P8_S6_CUTOVER=$1" >&2;exit 1; }
[[ "$(id -u)" == 0 ]] || fail ROOT_REQUIRED
[[ "$#" == 1 ]] || fail ONE_MODE_REQUIRED
[[ "$MODE" == "--preflight" || "$MODE" == "--deploy" || "$MODE" == "--rollback" ]] || fail INVALID_MODE
exec 9>/run/lock/spot-v4-macro-p1-deploy.lock
flock -n 9 || fail MACRO_P1_DEPLOY_BUSY
exec 8>/run/lock/spot-v4-macro-health-ui-v1.lock
flock -n 8 || fail MACRO_HEALTH_DEPLOY_BUSY
exec 7>/run/lock/spot-v4-p4-web-stage.lock
flock -n 7 || fail WEB_STAGE_BUSY
exec 6>/run/lock/spot-v4-p4-web-cutover.lock
flock -n 6 || fail WEB_CUTOVER_BUSY
[[ -d "$OLD/spot_v4_web" && -d "$NEW/spot_v4_web" && -x "$PY" ]] || fail PINNED_RELEASE_OR_PYTHON_MISSING
if [[ "$MODE" != "--rollback" ]]; then
  [[ "$(systemctl show "$SERVICE" -p ActiveState --value)" == active ]] || fail WEB_NOT_ACTIVE
fi
UNIT_CMD="$(systemctl show "$SERVICE" -p ExecStart --value)"
[[ "$UNIT_CMD" == *"$PY -m uvicorn spot_v4_web.app:app"* ]] || fail WEB_SERVICE_INTERPRETER_NOT_TRUSTED
UNIT_DIR="$(systemctl show "$SERVICE" -p WorkingDirectory --value)"
[[ "$UNIT_DIR" == "$CURRENT" ]] || fail WEB_WORKING_DIRECTORY_NOT_CURRENT
[[ "$(systemctl show "$SERVICE" -p User --value)" == "" ]] || fail WEB_USER_CHANGED
[[ ! -e /etc/systemd/system/fresh-rotation-web.service.d/99-p4-web-ui-release.conf ]] || fail UNEXPECTED_CUTOVER_OVERRIDE
INITIAL_PID="$(systemctl show "$SERVICE" -p MainPID --value)"
if [[ "$MODE" != "--rollback" ]]; then
  [[ "$INITIAL_PID" =~ ^[1-9][0-9]*$ ]] || fail INVALID_WEB_PID
fi
check_trust(){
  local src="$1"
  [[ "$(stat -c %u "$src")" == 0 && "$(stat -c %g "$src")" == 0 ]] || fail OWNER_NOT_ROOT
  getfacl -R -c "$src" 2>/dev/null > /dev/null || fail ACL_READ_FAILED
  local bad
  bad="$(getfacl -R -c "$src" 2>/dev/null | grep -E '^(default:|user:sentinelx:|group:sentinelx:)' | head -n 1 || true)"
  [[ -z "$bad" ]] || fail UNTRUSTED_ACL
}
check_trust "$OLD"
check_trust "$NEW"
/usr/bin/python3 - "$OLD" "$NEW" <<'PY'
from pathlib import Path
import json,hashlib,sys
old,new=map(Path,sys.argv[1:])
receipt=json.loads((new/'P4_P8_S6_ROOT_STAGE_RECEIPT.json').read_text())
assert receipt['final_status']=='PASS_P4_P8_S6_ROOT_STAGED_NO_CUTOVER'
assert receipt['source_git_sha']==new.name and receipt['baseline_rollback_sha']==old.name
expected={
'static/app.css':'324374f6d96848b92b30fb26df45e56b7c0a907ee177810f0fcc3dd2d6d2e52b',
'static/app.js':'f3dc2f74e83c6ec4967cc420fa4362612cf1bda33651a82dfb0608d41559b1cb',
'static/candidate-workspace.css':'e46d43eee90935c6baff2e4a2bc8ca339cec4981b58f5892d8df5cc4acef8d4d',
'static/candidate-workspace.js':'b61aa0d566e2b9249d6ea340e793117085e4070708cb1265e4f86704c9fcac94',
'static/candidate.html':'949099a944151b870a851ddfb623e3dc6ca4f38bf1c64fff1dd9c37db2865f07',
'static/index.html':'38729ebd520a0a44176afbd781bb0f5e8b12523aa6ce551058e7fe89371bf9d2'}
assert receipt['code_hashes']==expected
def sha(b):return hashlib.sha256(b).hexdigest()
def closure(r):return {str(p.relative_to(r)):sha(p.read_bytes())
  for p in r.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
a,b=closure(old/'spot_v4_web'),closure(new/'spot_v4_web')
assert len(a)==len(b)==53 and set(a)==set(b)
assert {k for k in a if a[k]!=b[k]}==set(expected)
assert all(b[k]==h for k,h in expected.items())
assert a['app.py']==b['app.py']=='2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e'
assert sha((old/'spot_v4_web/__pycache__/app.cpython-314.pyc').read_bytes())==sha((new/'spot_v4_web/__pycache__/app.cpython-314.pyc').read_bytes())=='92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db'
for root in (old,new):
  for p in (root,*root.rglob('*')):
    if p.is_symlink():raise AssertionError('RELEASE_SYMLINK:'+str(p))
    st=p.stat()
    if st.st_uid or st.st_gid or st.st_mode & 0o022:
      raise AssertionError('RELEASE_NOT_ROOT_CONTROLLED:'+str(p))
print('PASS_P4_P8_S6_PREDEPLOY_ROOT_PARITY_53_SOURCE_6_STATIC_DELTA_APP_AND_PYC_UNCHANGED')
PY
check_health(){
  local result
  result="$(curl --noproxy '*' -fsS --max-time 18 --header 'Cache-Control: no-cache' http://127.0.0.1:8877/health)" || return 1
  printf '%s' "$result" | /usr/bin/python3 -c 'import json,sys; x=json.load(sys.stdin); assert x.get("ok") is True and x.get("status")=="FRESH" and x.get("decision_authority")=="NONE"' || return 1
}
if [[ "$MODE" == "--rollback" ]]; then
  [[ "$(readlink -f "$CURRENT")" == "$NEW" ]] || fail NOT_RUNNING_NEW_RELEASE
  # Emergency rollback MUST work even if the new Web endpoint is unhealthy.
  ln -s "$OLD" "$CURRENT.p4-p8-s6-operator-rollback.$$"
  mv -Tf "$CURRENT.p4-p8-s6-operator-rollback.$$" "$CURRENT"
  systemctl restart "$SERVICE"
  ok=0
  for i in $(seq 1 25);do
    if check_health;then ok=$((ok+1));else ok=0;fi
    if [[ "$ok" -ge 2 ]];then break;fi
    sleep 1
  done
  [[ "$ok" -ge 2 ]] || fail ROLLBACK_HEALTH_FAILED
  [[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ROLLBACK_SYMLINK_WRONG
  echo "FINAL_STATUS=PASS_WEB_ONLY_ROLLBACK_TO_BFE8D3F"
  echo "PRODUCTION_RELEASE=$OLD"
  echo "TRADING_MUTATION=NO"
  exit 0
fi
[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ACTIVE_RELEASE_CHANGED
check_health || fail OLD_HEALTH_CHECK_1_FAILED
check_health || fail OLD_HEALTH_CHECK_2_FAILED
echo "PASS_TWO_CONSECUTIVE_OLD_FRESH_HEALTH"
[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail ACTIVE_RELEASE_CHANGED_DURING_HEALTH
echo "PASS_EXACT_SOURCE_WEB_CUTOVER_PREFLIGHT"
if [[ "$MODE" == "--preflight" ]]; then
  echo "FINAL_STATUS=PASS_P4_P8_S6_WEB_CUTOVER_PREFLIGHT_NO_MUTATION"
  echo "CURRENT=$OLD"
  echo "STAGED=$NEW"
  echo "DEPLOYMENT=NO"
  exit 0
fi
# Back up the exact current target, without modifying macro backend.
BACKUP="$(mktemp -d /root/p4-p8-s6-web-cutover-backup.XXXXXXXX)"
printf '%s\n' "$OLD" > "$BACKUP/rollback_release"
printf '%s\n' "$NEW" > "$BACKUP/candidate_release"
printf '%s\n' "$INITIAL_PID" > "$BACKUP/previous_web_pid"
[[ "$(readlink -f "$CURRENT")" == "$OLD" ]] || fail CURRENT_CHANGED_BEFORE_CUTOVER
rollback_failure(){
  local code="$?"
  trap - ERR INT TERM
  set +e
  if [[ "$CHANGED" == 1 && "$(readlink -f "$CURRENT")" == "$NEW" ]];then
    ln -s "$OLD" "$CURRENT.p4-p8-s6-auto-rollback.$$"
    mv -Tf "$CURRENT.p4-p8-s6-auto-rollback.$$" "$CURRENT"
    systemctl restart "$SERVICE" || true
    if check_health;then
      echo "AUTOMATIC_ROLLBACK_OLD_HEALTH=PASS"
    else
      echo "AUTOMATIC_ROLLBACK_OLD_HEALTH=FAILED_REQUIRES_OPERATOR"
    fi
  fi
  echo "FINAL_STATUS=ROLLBACK_P4_P8_S6_WEB"
  echo "ORIGINAL_FAILURE_CODE=$code"
  echo "ROLLBACK_TARGET=$OLD"
  echo "CURRENT_AFTER_ROLLBACK=$(readlink -f "$CURRENT")"
  echo "BACKUP=$BACKUP"
  exit "$code"
}
trap rollback_failure ERR INT TERM
ln -s "$NEW" "$CURRENT.p4-p8-s6-next.$$"
mv -Tf "$CURRENT.p4-p8-s6-next.$$" "$CURRENT"
CHANGED=1
systemctl restart "$SERVICE"
ok=0
for i in $(seq 1 25);do
  if check_health;then ok=$((ok+1));else ok=0;fi
  if [[ "$ok" -ge 2 ]];then break;fi
  sleep 1
done
[[ "$ok" -ge 2 ]] || { false; }
echo "PASS_NEW_WEB_HEALTH_TWO_CONSECUTIVE_FRESH"
[[ "$(readlink -f "$CURRENT")" == "$NEW" ]] || { false; }
/usr/bin/python3 - "$NEW" <<'PY'
from pathlib import Path
import urllib.request,hashlib,json,sys
root=Path(sys.argv[1])/'spot_v4_web'
base='http://127.0.0.1:8877'
def get(path,timeout=65):
 req=urllib.request.Request(base+path,headers={'Cache-Control':'no-cache'})
 with urllib.request.urlopen(req,timeout=timeout) as r:
  assert r.status==200,(path,r.status)
  return r.read()
for name in ('index.html','app.js','app.css','candidate.html','candidate-workspace.js','candidate-workspace.css'):
 v=get('/static/'+name)
 assert hashlib.sha256(v).digest()==hashlib.sha256((root/'static'/name).read_bytes()).digest(),name
 print('PASS_NEW_RUNTIME_STATIC',name,flush=True)
live=json.loads(get('/api/v3/live-root'))
assert live.get('ui',{}).get('decision_authority')=='NONE'
print('PASS_NEW_RUNTIME_LIVE_ROOT_READONLY')
for coin in ('MBL','STRK','CHIP','MAGIC','KAIA','BAT','ZK','RLC','LUMIA'):
 symbol=coin+'USDT'
 data=json.loads(get('/api/v2/candidate-workspace/'+symbol+'/history?source=ALL&limit=40'))
 assert data['symbol']==symbol and data['read_only'] and data['execution_effect']=='NONE' and data['current_ready_authority']=='NONE'
 print('PASS_NEW_RUNTIME_HISTORY',symbol,len(data['events']),flush=True)
ws=json.loads(get('/api/v2/candidate-workspace/CHIPUSDT'))
assert ws['symbol']=='CHIPUSDT' and ws.get('ui',{}).get('execution_effect')=='NONE'
print('PASS_NEW_RUNTIME_WORKSPACE_GET')
PY
for unit in spot-v4-unified-bs-v1.timer spot-v4-canonical-signal-dev-paper-v1.timer;do
  [[ "$(systemctl is-active "$unit")" == active ]] || { false; }
done
[[ "$(systemctl show "$SERVICE" -p ActiveState --value)" == active ]] || { false; }
[[ "$(readlink -f "$CURRENT")" == "$NEW" ]] || { false; }
trap - ERR INT TERM
echo "FINAL_STATUS=PASS_P4_P8_S6_CONTROLLED_WEB_CUTOVER"
echo "PRODUCTION_RELEASE=$NEW"
echo "ROLLBACK_RELEASE=$OLD"
echo "BACKUP=$BACKUP"
echo "SERVICE=$(systemctl show "$SERVICE" -p ActiveState --value)"
echo "TRADING_MUTATION=NO"
echo "NOTE=POST_CUTOVER_BROWSER_MONITORING_REQUIRED"
