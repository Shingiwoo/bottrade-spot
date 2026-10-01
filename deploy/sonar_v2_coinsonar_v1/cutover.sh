#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || { echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"; exit 77; }
[[ "$#" -eq 1 ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }

BASE=/home/coin_screener_v4_0_0_rc1_1
GIT=/home/bottrade-spot-sync
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%s' "$SHA" | cut -c1-8)"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_SONAR_V2_COINSONAR_UI-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_sonar_v2_coinsonar_${SHORT}_${STAMP}"
OLD="$(readlink -f "$CURRENT" || true)"
CUTOVER_STARTED=0

mkdir -p "$DEPLOY_DIR"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

gitc() { git -c safe.directory="$GIT" -C "$GIT" "$@"; }

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$CUTOVER_STARTED" -eq 1 && -n "$OLD" && -d "$OLD" ]]; then
    echo "=== AUTO ROLLBACK ==="
    ln -sfn "$OLD" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service
    for _ in $(seq 1 30); do
      curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
      sleep 1
    done
    echo "FINAL_STATUS=FAIL_SONAR_V2_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_SONAR_V2_PRECUTOVER_NO_RUNTIME_CHANGE"
    echo "CURRENT_PRESENTATION=$OLD"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_SONAR_V2_COINSONAR_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "OLD_PRESENTATION=$OLD"
echo "NEW_PRESENTATION=$RELEASE"
echo "CHANGE_TYPE=PRESENTATION_ONLY"
echo "COLLECTOR_SCHEMA_REQUIRED=1.1.0"
echo "BS_CHANGE=NO"
echo "READY_CHANGE=NO"
echo "PAPER_CHANGE=NO"
echo "TELEGRAM_CHANGE=NO"
echo "BE_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "NEW_SCHEDULER=NO"
echo "GATE_CHANGE=NO"

echo
echo "=== 1. EXACT SHA / SCRIPT PROVENANCE ==="
gitc fetch origin main
gitc cat-file -e "$SHA^{commit}"
SCRIPT_REL=deploy/sonar_v2_coinsonar_v1/cutover.sh
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL_SCRIPT_BLOB="$(gitc hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"
echo "SCRIPT_BLOB=$ACTUAL_SCRIPT_BLOB"

echo
echo "=== 2. SAFETY BOUNDARY BEFORE ==="
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
echo "BE_TIMERS_ENABLED=0"

echo
echo "=== 3. EXTERNAL INTEL PREFLIGHT ==="
python3 - <<'PY'
import json
p='/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_external_intelligence_shadow_v1/latest.json'
d=json.load(open(p))
assert d['model']=='SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1'
assert d['schema_version']=='1.1.0'
assert d['counts']['sources_total']==9
assert d['authority']['decision_authority']=='NONE'
assert d['authority']['execution_effect']=='NONE'
cs=next(x for x in d['source_health'] if x['source_key']=='COINSONAR_V2')
assert cs['status']=='FRESH'
print('EXTERNAL_INTEL_PREFLIGHT=PASS')
print('COINSONAR_EVENTS='+str(cs['parsed_event_count']))
PY

echo
echo "=== 4. STAGE EXACT GIT BLOBS ==="
rm -rf "$STAGE"
mkdir -p "$STAGE"
gitc archive "$SHA" spot_v4_web | tar -x -C "$STAGE"

STAGE_PASS=0
STAGE_TOTAL=0
while IFS= read -r rel; do
  STAGE_TOTAL=$((STAGE_TOTAL+1))
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  STAGE_PASS=$((STAGE_PASS+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$STAGE_PASS" -eq "$STAGE_TOTAL" ]]
echo "STAGE_PARITY=$STAGE_PASS/$STAGE_TOTAL PASS"

echo
echo "=== 5. READ-ONLY PREFLIGHT ==="
cd "$STAGE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" - <<'PY'
import spot_v4_web.app as m
d=m.external_intel()
assert d['model']=='SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1'
assert d['schema_version']=='1.1.0'
assert d['source']['schema_version']=='1.1.0'
assert d['source']['counts']['sources_total']==9
assert d['ui']['decision_authority']=='NONE'
assert d['ui']['execution_effect']=='NONE'
assert d['ui']['market_fetch'] is False
print('READ_ONLY_PREFLIGHT=PASS')
PY
grep -q '<h1>SonarV2</h1>' "$STAGE/spot_v4_web/static/live-v2.html"
grep -q 'href="/sonar-v2">SonarV2</a>' "$STAGE/spot_v4_web/static/index.html"
grep -q 'MICRO_ACCELERATION' "$STAGE/spot_v4_web/static/live-v2.html"
echo "SONAR_V2_UI_CONTRACT=PASS"

echo
echo "=== 6. BUILD IMMUTABLE RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +

RELEASE_PASS=0
RELEASE_TOTAL=0
while IFS= read -r rel; do
  RELEASE_TOTAL=$((RELEASE_TOTAL+1))
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  RELEASE_PASS=$((RELEASE_PASS+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$RELEASE_PASS" -eq "$RELEASE_TOTAL" ]]
[[ "$RELEASE_TOTAL" -eq "$STAGE_TOTAL" ]]
echo "RELEASE_PARITY=$RELEASE_PASS/$RELEASE_TOTAL PASS"

cat > "$ROLLBACK_SCRIPT" <<EOF
#!/usr/bin/env bash
set -euo pipefail
OLD="$OLD"
CURRENT="$CURRENT"
[[ -d "\$OLD" ]]
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
systemctl restart fresh-rotation-web.service
for _ in \$(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
echo "ROLLBACK_SONAR_V2=PASS"
echo "RESTORED_PRESENTATION=\$OLD"
EOF
chmod 0700 "$ROLLBACK_SCRIPT"

echo
echo "=== 7. ATOMIC PRESENTATION CUTOVER ==="
CUTOVER_STARTED=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service

for _ in $(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]

echo
echo "=== 8. HTTP ACCEPTANCE ==="
ACCEPTANCE_DIR="$DEPLOY_DIR/acceptance"
mkdir -p "$ACCEPTANCE_DIR"
chmod 0700 "$ACCEPTANCE_DIR"
curl -fsS http://127.0.0.1:8877/ >"$ACCEPTANCE_DIR/root.html"
curl -fsS http://127.0.0.1:8877/sonar-v2 >"$ACCEPTANCE_DIR/sonar-v2.html"
curl -fsS http://127.0.0.1:8877/live-v2 >"$ACCEPTANCE_DIR/live-v2-alias.html"
curl -fsS http://127.0.0.1:8877/api/v2/external-intel >"$ACCEPTANCE_DIR/external-intel.json"
ACCEPTANCE_DIR="$ACCEPTANCE_DIR" python3 - <<'PY'
import json
import os
from pathlib import Path
acceptance = Path(os.environ['ACCEPTANCE_DIR'])
root=(acceptance / 'root.html').read_text()
page=(acceptance / 'sonar-v2.html').read_text()
alias=(acceptance / 'live-v2-alias.html').read_text()
api=json.load(open(acceptance / 'external-intel.json'))
assert 'href="/sonar-v2">SonarV2</a>' in root
assert '<h1>SonarV2</h1>' in page
assert '<h1>SonarV2</h1>' in alias
assert 'Live Monitor V2' not in page
assert api['model']=='SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1'
assert api['schema_version']=='1.1.0'
assert api['source']['schema_version']=='1.1.0'
assert api['source']['counts']['sources_total']==9
assert api['ui']['decision_authority']=='NONE'
assert api['ui']['execution_effect']=='NONE'
assert api['ui']['market_fetch'] is False
cs=next(x for x in api['source']['source_health'] if x['source_key']=='COINSONAR_V2')
assert cs['status']=='FRESH'
print('HTTP_SONAR_V2_ACCEPTANCE=PASS')
print('UI_STATUS='+str(api['ui']['status']))
print('COINSONAR_EVENTS='+str(cs['parsed_event_count']))
print('EVENTS_15M='+str(api['source']['counts']['events_15m']))
PY

echo
echo "=== 9. FINAL SAFETY / PARITY ==="
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]
diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"

echo "RUNTIME_SOURCE_PARITY=PASS"
echo "FRESH_ROTATION_WEB_RESTART=YES"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "BE_TIMERS_ENABLED=0"
echo "NEW_SCHEDULER=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "CURRENT_RELEASE=$RELEASE"
echo "ROLLBACK=$ROLLBACK_SCRIPT"
echo "FINAL_STATUS=PASS_SONAR_V2_COINSONAR_EXACT_SHA_CUTOVER"

CUTOVER_STARTED=0
trap - ERR INT TERM
rm -rf "$STAGE"
