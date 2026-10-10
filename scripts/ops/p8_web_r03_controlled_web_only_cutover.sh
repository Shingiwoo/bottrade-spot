#!/usr/bin/env bash
# P8 WEB R03: operator-approved, ONLY fresh-rotation-web.service.
# Source SHA is frozen. No BS / Sonar / PAPER / BE / LIVE changes.
set -Eeuo pipefail
umask 077

BASE=/home/coin_screener_v4_0_0_rc1_1/presentation
NEW=795a8f571ffe66ce267432ee8cd6cab103c1815b
OLD=b6d970054fa7012ebe23d7b2bb9a1a2232fb5277
V=193178f394036911d61d45efb8ad2b256afa468c
APP_SHA=7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62
RELEASE="$BASE/releases/$NEW"
BACK="$BASE/releases/$OLD"
PY="$BASE/trusted-web-venvs/$V/bin/python"
UNIT=fresh-rotation-web.service
DROPIN_DIR=/etc/systemd/system/fresh-rotation-web.service.d
OVERRIDE="$DROPIN_DIR/98-p8-web-r03-trusted-runtime.conf"
RECEIPT=/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_cutover_receipt.txt
ROOT_BACKUP=""
TOUCHED=0
COMMITTED=0

die() { echo "BLOCKED_P8_R03: $*" >&2; exit 1; }
current() { readlink -f "$BASE/current"; }
root_guard() {
  [[ "$1" == "--deploy" || "$1" == "--preflight" ]] || die "expected --preflight or --deploy"
  if [[ "$1" == "--deploy" ]]; then
    [[ "$EUID" -eq 0 ]] || die "deployment requires root"
  fi
}
verify_staged() {
  [[ -f "$RELEASE/R03_REVISED_SOURCE_RECEIPT.json" ]] || die "release receipt missing"
  [[ -f "$BACK/spot_v4_web/app.py" && -x "$PY" ]] || die "rollback release or trusted python missing"
  [[ "$(current)" == "$BACK" ]] || die "production baseline moved"
  [[ "$(systemctl show "$UNIT" -p ActiveState --value)" == active ]] || die "Web service inactive before cutover"
  [[ "$(systemctl show "$UNIT" -p MainPID --value)" != 0 ]] || die "Web service has no main PID"
  [[ ! -e "$OVERRIDE" && ! -L "$OVERRIDE" ]] || die "unexpected existing 98 drop-in"
  [[ "$(sha256sum "$RELEASE/spot_v4_web/app.py" | awk '{print $1}')" == "$APP_SHA" ]] || die "new app hash changed"
  "$PY" -m pip check >/dev/null || die "trusted environment pip check failed"
  # Avoid introducing any nonroot writable Python code during root execution.
  [[ -z "$(find "$RELEASE" "$BASE/trusted-web-venvs/$V" -xdev \( -type f -o -type d \) \( ! -user root -o -perm /022 \) -print -quit)" ]] || die "root code trust path invalid"
  for name in 90-canonical-presentation.conf 95-custom-signal-write.conf 96-account-performance-v2.conf 97-focused-position-write.conf; do
    [[ -f "$DROPIN_DIR/$name" ]] || die "missing existing service drop-in $name"
  done
  # The production /health route refreshes the canonical BS snapshot and
  # may legitimately spend ~18s on bounded transient-source retries.
  # Require TWO consecutive actually FRESH responses rather than merely
  # accepting HTTP 200 (which can also carry status=UPDATING).
  "$PY" -B - <<'PY' || die "old snapshot-backed health not stably FRESH"
import json, time, urllib.request, urllib.error
endpoint = 'http://127.0.0.1:8877/health'
consecutive = 0
for attempt in range(4):
    started = time.monotonic()
    try:
        with urllib.request.urlopen(endpoint, timeout=30) as r:
            payload = json.load(r)
            assert r.status == 200
            assert payload.get('ok') is True
            if payload.get('status') != 'FRESH':
                raise ValueError('HEALTH_NOT_FRESH:' + str(payload.get('status')))
        consecutive += 1
        print('PREFLIGHT_HEALTH_FRESH', consecutive, round(time.monotonic() - started, 3), flush=True)
        if consecutive >= 2:
            print('PASS_OLD_HEALTH_TWO_CONSECUTIVE_FRESH', flush=True)
            break
    except (OSError, ValueError, AssertionError, TimeoutError) as e:
        consecutive = 0
        print('PREFLIGHT_HEALTH_RETRY', attempt + 1, type(e).__name__, flush=True)
    if attempt == 3:
        raise SystemExit('BLOCKED_UNSTABLE_OLD_HEALTH')
    time.sleep(1)
PY
  [[ "$(curl --noproxy '*' --connect-timeout 2 -sS -m 12 -o /dev/null -w '%{http_code}' http://127.0.0.1:8877/candidate)" == 200 ]] || die "old candidate not 200"
  [[ "$(curl --noproxy '*' --connect-timeout 2 -sS -m 12 -o /dev/null -w '%{http_code}' http://127.0.0.1:8877/api/v2/candidate-workspace/MAGICUSDT/history)" == 404 ]] || die "unexpected old history status"
  [[ "$(systemctl show "$UNIT" -p ExecStart --value)" == *"/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python"* ]] || die "original service ExecStart changed"
  echo "PASS_EXACT_SHA_PREFLIGHT"
}
safe_link() {
  local target="$1" temp="$BASE/.p8-r03-current.$$"
  [[ ! -e "$temp" && ! -L "$temp" ]] || return 1
  ln -s "$target" "$temp"
  mv -Tf "$temp" "$BASE/current"
}
restore_on_error() {
  local exitcode=$?
  trap - EXIT
  if [[ "$TOUCHED" == 1 && "$COMMITTED" != 1 ]]; then
    set +e
    echo "R03_DEPLOY_FAIL_ROLLBACK_START" >&2
    safe_link "$BACK"
    local link_rc=$?
    systemctl daemon-reload
    local reload_rc=$?
    systemctl restart "$UNIT"
    local restart_rc=$?
    sleep 2
    local active; active="$(systemctl show "$UNIT" -p ActiveState --value 2>/dev/null)"
    local status; status="$(curl -sS -m 15 -o /dev/null -w '%{http_code}' http://127.0.0.1:8877/health 2>/dev/null)"
    if [[ "$link_rc" -eq 0 && "$reload_rc" -eq 0 && "$restart_rc" -eq 0 && "$active" == active && "$status" == 200 ]]; then
      echo "FINAL_STATUS=R03_AUTO_ROLLBACK_PASS"
      printf 'FINAL_STATUS=R03_AUTO_ROLLBACK_PASS\nSOURCE_GIT_SHA=%s\nPRODUCTION_RELEASE=%s\n' "$NEW" "$OLD" > "$RECEIPT"
    else
      echo "FINAL_STATUS=R03_AUTO_ROLLBACK_FAILED_MANUAL_ROOT_INTERVENTION_REQUIRED link=$link_rc reload=$reload_rc restart=$restart_rc active=$active health=$status" >&2
      printf 'FINAL_STATUS=R03_AUTO_ROLLBACK_FAILED_MANUAL_ROOT_INTERVENTION_REQUIRED\n' > "$RECEIPT"
    fi
    chmod 0644 "$RECEIPT" 2>/dev/null || true
  fi
  exit "$exitcode"
}
trap restore_on_error EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

root_guard "${1:-}"
verify_staged
if [[ "$1" == "--preflight" ]]; then
  echo "FINAL_STATUS=PASS_R03_DEPLOY_PREFLIGHT_NO_CUTOVER"
  exit 0
fi

# Backup restricted material in /root only; never publish the root-only 96 drop-in.
ROOT_BACKUP="$(mktemp -d /root/p8-web-r03-deploy-backup.XXXXXXXX)"
chmod 0700 "$ROOT_BACKUP"
cp -a "$DROPIN_DIR/." "$ROOT_BACKUP/dropins"
systemctl cat "$UNIT" > "$ROOT_BACKUP/effective-unit-before.txt"
systemctl show "$UNIT" -p ExecStart -p Environment -p ActiveState -p WorkingDirectory -p ReadWritePaths -p DropInPaths > "$ROOT_BACKUP/effective-show-before.txt"
printf '%s\n' "$(current)" > "$ROOT_BACKUP/current-before.txt"
echo "PASS_ROOT_BACKUP_CREATED"
echo "BACKUP=$ROOT_BACKUP"

# Write only the new Web service ExecStart. Preserve all 90/95/96/97 drop-ins.
TEMP_OVERRIDE="$(mktemp "$DROPIN_DIR/.98-p8-web-r03.XXXXXXXX")"
cat > "$TEMP_OVERRIDE" <<EOF
[Service]
ExecStart=
ExecStart=$PY -m uvicorn spot_v4_web.app:app --host 127.0.0.1 --port 8877 --no-access-log
EOF
chmod 0644 "$TEMP_OVERRIDE"
chown root:root "$TEMP_OVERRIDE"
mv -T "$TEMP_OVERRIDE" "$OVERRIDE"
TOUCHED=1
safe_link "$RELEASE"
[[ "$(current)" == "$RELEASE" ]] || die "atomic current link failed"
systemctl daemon-reload
[[ "$(systemctl show "$UNIT" -p ExecStart --value)" == *"$PY"* ]] || die "override missing in effective unit"
systemctl restart "$UNIT"
echo "PASS_WEB_SERVICE_RESTART_REQUESTED"

# Production HTTP smoke. Stay within strict read-only GET endpoints.
"$PY" -B - <<'PY'
import json,time,urllib.error,urllib.request
base='http://127.0.0.1:8877'
for attempt in range(8):
 try:
  with urllib.request.urlopen(base+'/health',timeout=30) as resp:
   health_data=json.load(resp)
   if resp.status==200 and health_data.get('ok') is True and health_data.get('status')=='FRESH':
    print('PASS_NEW_WEB_HEALTH_FRESH',attempt+1,flush=True)
    break
 except (OSError, ValueError, TimeoutError):
  pass
 time.sleep(1)
else:raise SystemExit('WEB_HEALTH_NOT_FRESH_AFTER_RESTART')
def request(path,timeout=45):
 with urllib.request.urlopen(base+path,timeout=timeout) as resp:
  assert resp.status==200,(path,resp.status)
  return json.load(resp)
with urllib.request.urlopen(base+'/candidate',timeout=10) as r:
 assert r.status==200 and b'Histori Deteksi' in r.read(), 'CANDIDATE_HTML_NOT_UPDATED'
status=request('/health',10)
assert isinstance(status,dict)
symbols='MAGICUSDT KAIAUSDT BATUSDT ZKUSDT RLCUSDT PIXELUSDT C98USDT ALTUSDT LUMIAUSDT'.split()
for s in symbols:
 obj=request(f'/api/v2/candidate-workspace/{s}/history?limit=1&source=ALL',35)
 assert obj['symbol']==s
 assert obj['read_only'] is True and obj['execution_effect']=='NONE' and obj['current_ready_authority']=='NONE'
 assert obj['historical_price_status']=='HISTORICAL_PRICE_UNAVAILABLE'
 assert len(obj['coverage'])==6
 assert all(e.get('exact_cross_source_link') is False for e in obj['events'])
 print('PASS_HISTORY',s,obj['total_retained_in_projection'])
obj=request('/api/v2/candidate-workspace/MAGICUSDT',60)
assert obj['symbol']=='MAGICUSDT'
assert obj['ui']['execution_effect']=='NONE'
assert isinstance(obj['bs']['current_reconciliation_member'],(bool,type(None)))
assert obj['bs']['current_reconciliation_evaluated_at'], 'MISSING_ASOF'
print('PASS_PRODUCTION_WORKSPACE_RECONCILIATION',obj['bs']['current_reconciliation_member'])
print('PASS_PRODUCTION_9_SYMBOL_HISTORY_AND_WORKSPACE_GET')
PY

[[ "$(systemctl show "$UNIT" -p ActiveState --value)" == active ]] || die "new service no longer active"
[[ "$(systemctl show "$UNIT" -p ExecStart --value)" == *"$PY"* ]] || die "new service ExecStart did not persist"
[[ "$(current)" == "$RELEASE" ]] || die "symlink changed during smoke"
echo "PASS_EXACT_WEB_SOURCE_SERVICE_PARITY"
COMMITTED=1
printf 'FINAL_STATUS=PASS_R03_CONTROLLED_WEB_CUTOVER\nSOURCE_GIT_SHA=%s\nPRODUCTION_RELEASE=%s\nROLLBACK_RELEASE=%s\nTRUSTED_PYTHON=%s\nBACKUP=%s\n' "$NEW" "$RELEASE" "$BACK" "$PY" "$ROOT_BACKUP" > "$RECEIPT"
chmod 0644 "$RECEIPT"
echo "FINAL_STATUS=PASS_R03_CONTROLLED_WEB_CUTOVER"
echo "SOURCE_GIT_SHA=$NEW"
echo "PRODUCTION_RELEASE=$RELEASE"
echo "ROLLBACK_RELEASE=$BACK"
echo "TRUSTED_PYTHON=$PY"
echo "BACKUP=$ROOT_BACKUP"
echo "NOTE=POST_CUTOVER_BROWSER_AND_OBSERVER_MONITORING_STILL_REQUIRED"
