#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || { echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"; exit 77; }
[[ "$#" -ge 1 ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }

BASE=/home/coin_screener_v4_0_0_rc1_1
GIT=/home/bottrade-spot-sync
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
SHORT="$(printf '%.8s' "$SHA")"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_comparison_noscroll_equal_movers_$SHORT-$STAMP"
OLD="$(readlink -f "$CURRENT" || true)"
CUTOVER=0

mkdir -p "$DEPLOY_DIR"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1
gitc() { git -c safe.directory="$GIT" -C "$GIT" "$@"; }

wait_health() {
  for _ in $(seq 1 30); do
    curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

fail() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$CUTOVER" -eq 1 && -n "$OLD" && -d "$OLD" ]]; then
    ln -sfn "$OLD" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service
    wait_health || true
    echo "FINAL_STATUS=FAIL_COMPARISON_NOSCROLL_EQUAL_MOVERS_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_COMPARISON_NOSCROLL_EQUAL_MOVERS_PRECUTOVER_NO_RUNTIME_CHANGE"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap fail ERR INT TERM

echo "SPOT_V4_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "OLD_PRESENTATION=$OLD"
echo "NEW_PRESENTATION=$RELEASE"
echo "CHANGE_TYPE=PRESENTATION_ONLY"
echo "BS_CHANGE=NO"
echo "READY_CHANGE=NO"
echo "PAPER_CHANGE=NO"
echo "BE_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"

echo "=== 1. PROVENANCE ==="
gitc fetch origin main
gitc cat-file -e "$SHA^{commit}"
SCRIPT_REL=deploy/comparison_noscroll_equal_movers_v1/cutover.sh
EXPECTED="$(gitc rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL="$(gitc hash-object "$0")"
[[ "$EXPECTED" == "$ACTUAL" ]]
echo "SCRIPT_PROVENANCE=PASS"
echo "SCRIPT_BLOB=$ACTUAL"

echo "=== 2. SAFETY BEFORE ==="
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
echo "BE_TIMERS_ENABLED=0"

echo "=== 3. STAGE EXACT SHA ==="
rm -rf "$STAGE"
mkdir -p "$STAGE"
gitc archive "$SHA" spot_v4_web | tar -x -C "$STAGE"
pass=0
total=0
while IFS= read -r rel; do
  total=$((total+1))
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  pass=$((pass+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
echo "STAGE_PARITY=$pass/$total PASS"

echo "=== 4. SOURCE PREFLIGHT ==="
CSS="$STAGE/spot_v4_web/static/app.css"
HTML="$STAGE/spot_v4_web/static/index.html"
JS="$STAGE/spot_v4_web/static/app.js"
grep -Fq -- '/static/app.css?v=10a35' "$HTML"
grep -Fq -- '.comparison-panel {' "$CSS"
grep -Fq -- 'height:auto;' "$CSS"
grep -Fq -- 'overflow-x:hidden;' "$CSS"
grep -Fq -- 'overflow-y:visible;' "$CSS"
grep -Fq -- 'min-width:0 !important;' "$CSS"
grep -Fq -- 'table-layout:fixed;' "$CSS"
grep -Fq -- '.mover-table tbody tr { height:27px; }' "$CSS"
grep -Fq -- 'max-height:360px;' "$CSS"
grep -Fq -- 'const rows = validRows.slice(0, 10);' "$JS"
grep -Fq -- 'return rows.slice(0,8);' "$JS"
grep -Fq -- 'href="/sonar-v2"' "$HTML"
echo "LAYOUT_VIEW_CONTRACT=PASS"

echo "=== 5. IMMUTABLE RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +

pass=0
total=0
while IFS= read -r rel; do
  total=$((total+1))
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  pass=$((pass+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
echo "RELEASE_PARITY=$pass/$total PASS"

cat > "$ROLLBACK" <<EOF2
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
OLD="$OLD"
CURRENT="$CURRENT"
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
systemctl restart fresh-rotation-web.service
for _ in \$(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(readlink -f "\$CURRENT")" == "\$OLD" ]]
echo "ROLLBACK_COMPARISON_NOSCROLL_EQUAL_MOVERS=PASS"
EOF2
chmod 0700 "$ROLLBACK"

echo "=== 6. CUTOVER ==="
CUTOVER=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service
wait_health

echo "=== 7. ACCEPTANCE ==="
"$PY" - <<'PY'
import json,time,urllib.request
base="http://127.0.0.1:8877"
def read(path):
    with urllib.request.urlopen(base+path,timeout=20) as r:
        assert r.status==200
        return r.read()
html=read("/").decode()
css=read("/static/app.css?v=10a35").decode()
assert "/static/app.css?v=10a35" in html
for token in [
    "height:auto;",
    "overflow-x:hidden;",
    "overflow-y:visible;",
    "min-width:0 !important;",
    "table-layout:fixed;",
    ".mover-table tbody tr { height:27px; }",
]:
    assert token in css
assert read("/sonar-v2")
root=json.loads(read("/api/v3/live-root"))
assert len(root.get("rotation_candidates") or []) <= 10
assert root["ui"]["decision_authority"]=="NONE"
m=None
for _ in range(40):
    m=json.loads(read("/api/v2/market-movers/live?top_n=10"))["market_movers"]
    f=m.get("freshness") or {}
    if f.get("connected") and not f.get("stale") and f.get("max_event_age_ms") is not None and f.get("max_event_age_ms")<5000:
        break
    time.sleep(.5)
f=m.get("freshness") or {}
assert f.get("connected") and not f.get("stale")
assert f.get("backend_connections")==1
assert f.get("browser_binance_connections")==0
for w in ("1h","4h","24h"):
    d=(m.get("windows") or {}).get(w) or {}
    assert len(d.get("gainers") or [])==10
    assert len(d.get("losers") or [])==10
print("HTTP_ACCEPTANCE=PASS")
print("ROTATION_ROWS="+str(len(root.get("rotation_candidates") or [])))
print("MOVER_EVENT_AGE_MS="+str(f.get("max_event_age_ms")))
print("MOVER_BACKEND_CONNECTIONS="+str(f.get("backend_connections")))
print("MOVER_BROWSER_BINANCE_CONNECTIONS="+str(f.get("browser_binance_connections")))
PY

echo "=== 8. FINAL SAFETY ==="
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]
echo "CURRENT_RELEASE=$RELEASE"
echo "ROLLBACK_SCRIPT=$ROLLBACK"
echo "FRESH_ROTATION_WEB_RESTART=YES"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "BE_TIMERS_ENABLED=0"
echo "FINAL_STATUS=PASS_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER=0
trap - ERR INT TERM
