#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || { echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"; exit 77; }
SHA="${1:-}"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }

BASE=/home/coin_screener_v4_0_0_rc1_1
GIT=/home/bottrade-spot-sync
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
RELEASE="$PRES/releases/$SHA"
CURRENT="$PRES/current"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_LIVE_UI_R2_UI8-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_live_ui_r2_ui8_${SHORT}_$STAMP"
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
    for _ in $(seq 1 20); do
      curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
      sleep 1
    done
    echo "FINAL_STATUS=FAIL_UI8_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_UI8_PRECUTOVER_NO_RUNTIME_CHANGE"
    echo "CURRENT_PRESENTATION=$OLD"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_LIVE_UI_R2_UI8_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "OLD_PRESENTATION=$OLD"
echo "NEW_PRESENTATION=$RELEASE"
echo "CHANGE_TYPE=PRESENTATION_ONLY"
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
SCRIPT_REL=deploy/live_ui_r2_ui8/cutover.sh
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
echo "=== 3. PRE-CUTOVER LATENCY ==="
"$PY" - <<'PY'
import statistics,time,urllib.request
for path in ["/","/api/latest","/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true"]:
    vals=[]; size=0
    for _ in range(8):
        t=time.perf_counter()
        raw=urllib.request.urlopen("http://127.0.0.1:8877"+path,timeout=15).read()
        vals.append((time.perf_counter()-t)*1000); size=len(raw)
    vals.sort()
    print("PRE_LATENCY",path,"bytes="+str(size),"min_ms="+str(round(vals[0],2)),
          "p50_ms="+str(round(statistics.median(vals),2)),"max_ms="+str(round(vals[-1],2)))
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
from spot_v4_web.app import latest, candidate_deep_detail
d=latest()
assert d["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
assert d["ui"]["status"] in {"FRESH","DEGRADED"}
assert d["ui"]["legacy_fallback"] is False
assert d["ui"]["be_connected"] is False
assert d["ui"]["decision_authority"]=="NONE"
rows=d.get("rotation_candidates") or []
for row in rows:
    bs=row.get("bs_dev") or {}
    assert bs.get("canonical_gate_bypassed") is False
if rows:
    detail=candidate_deep_detail(rows[0]["symbol"])
    assert detail["model"]=="SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"
    assert detail["ui"]["decision_authority"]=="NONE"
    assert detail["ui"]["execution_effect"]=="NONE"
    assert detail["ui"]["max_sections"]==4
print("READ_ONLY_PREFLIGHT=PASS")
print("CANDIDATES="+str(len(rows)))
print("OPEN_POSITIONS="+str(len(d.get("open_positions") or [])))
PY

grep -q 'Sonar · Recent Strong Detections' "$STAGE/spot_v4_web/static/index.html"
grep -q 'Rotation / Replacement Review' "$STAGE/spot_v4_web/static/index.html"
grep -q 'Load Deep Detail' "$STAGE/spot_v4_web/static/index.html"
grep -q 'Expand All' "$STAGE/spot_v4_web/static/index.html"
grep -q '/static/app.js?v=10a28' "$STAGE/spot_v4_web/static/index.html"
grep -q '/api/v2/market-movers/live?top_n=10' "$STAGE/spot_v4_web/static/app.js"
grep -q '/api/v2/candidate-detail/' "$STAGE/spot_v4_web/static/app.js"
grep -q 'candidateHumanReadableDetailText' "$STAGE/spot_v4_web/static/app.js"
echo "UI_R2_CONTRACT=PASS"

echo
echo "=== 6. BUILD IMMUTABLE RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
chmod -R a+rX,go-w "$RELEASE"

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

cat > "$ROLLBACK_SCRIPT" <<EOF2
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
OLD="$OLD"
CURRENT="$CURRENT"
[[ -d "\$OLD" ]]
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
systemctl restart fresh-rotation-web.service
for _ in \$(seq 1 20); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
echo "ROLLBACK_PRESENTATION=PASS"
echo "RESTORED_PRESENTATION=\$OLD"
EOF2
chmod 0700 "$ROLLBACK_SCRIPT"

echo
echo "=== 7. ATOMIC PRESENTATION CUTOVER ==="
CUTOVER_STARTED=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service

for _ in $(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]

echo
echo "=== 8. HTTP / FEATURE ACCEPTANCE ==="
"$PY" - <<'PY'
import json,time,urllib.request
base="http://127.0.0.1:8877"
def read(path, timeout=15):
    with urllib.request.urlopen(base+path,timeout=timeout) as r:
        raw=r.read()
    return raw
d=json.loads(read("/api/latest"))
assert d["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
assert d["ui"]["legacy_fallback"] is False
assert d["ui"]["be_connected"] is False
assert d["ui"]["decision_authority"]=="NONE"
html=read("/").decode()
for token in [
    "Sonar · Recent Strong Detections",
    "Rotation / Replacement Review",
    "Load Deep Detail",
    "Expand All",
    "/static/app.js?v=10a28",
]:
    assert token in html
js=read("/static/app.js?v=10a28").decode()
assert "/api/v2/market-movers/live?top_n=10" in js
assert "/api/v2/candidate-detail/" in js
assert "candidateHumanReadableDetailText" in js

recent=json.loads(read("/api/v2/sonar/recent-strong?limit=12&min_peak_score=44&exclude_current_top=true"))
assert recent["model"]=="SPOT_V4_WEB_SONAR_RECENT_STRONG_V1"
assert recent["ui"]["decision_authority"]=="NONE"

movers=None
for _ in range(25):
    movers=json.loads(read("/api/v2/market-movers/live?top_n=10"))
    f=movers["market_movers"]["freshness"]
    if f["ready"] and not f["stale"] and f["connected"]:
        break
    time.sleep(.4)
f=movers["market_movers"]["freshness"]
assert f["ready"] and not f["stale"] and f["connected"]
assert f["backend_connections"]==1
assert f["browser_binance_connections"]==0
assert f["max_event_age_ms"] is not None and f["max_event_age_ms"] < 5000

rows=d.get("rotation_candidates") or []
if rows:
    detail=json.loads(read("/api/v2/candidate-detail/"+rows[0]["symbol"]))
    assert detail["model"]=="SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"
    assert detail["ui"]["decision_authority"]=="NONE"
    assert detail["ui"]["execution_effect"]=="NONE"
    assert detail["ui"]["max_sections"]==4
    assert len(detail["extended_targets"]["targets"]) <= 10

for route in ["/observation","/performance","/research","/sonar"]:
    assert read(route)
print("HTTP_UI8_ACCEPTANCE=PASS")
print("UI_STATUS="+str(d["ui"]["status"]))
print("CANDIDATES="+str(len(rows)))
print("OPEN_POSITIONS="+str(len(d.get("open_positions") or [])))
print("MOVER_MAX_EVENT_AGE_MS="+str(f["max_event_age_ms"]))
PY

echo
echo "=== 9. POST-CUTOVER LATENCY ==="
"$PY" - <<'PY'
import json,statistics,time,urllib.request
base="http://127.0.0.1:8877"
paths=[
    "/",
    "/api/latest",
    "/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true",
    "/api/v2/market-movers/live?top_n=10",
]
latest=json.load(urllib.request.urlopen(base+"/api/latest",timeout=15))
rows=latest.get("rotation_candidates") or []
if rows:
    paths.append("/api/v2/candidate-detail/"+rows[0]["symbol"])
for path in paths:
    vals=[]; size=0
    for _ in range(8):
        t=time.perf_counter()
        raw=urllib.request.urlopen(base+path,timeout=15).read()
        vals.append((time.perf_counter()-t)*1000); size=len(raw)
    vals.sort()
    print("POST_LATENCY",path,"bytes="+str(size),"min_ms="+str(round(vals[0],2)),
          "p50_ms="+str(round(statistics.median(vals),2)),"max_ms="+str(round(vals[-1],2)))
PY

echo
echo "=== 10. FINAL SAFETY / PARITY ==="
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]

echo "RUNTIME_SOURCE_PARITY=PASS"
echo "FRESH_ROTATION_WEB_RESTART=YES"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "BE_TIMERS_ENABLED=0"
echo "LIVE_ORDER_CHANGE=NO"
echo "CURRENT_RELEASE=$RELEASE"
echo "ROLLBACK_SCRIPT=$ROLLBACK_SCRIPT"
echo "FINAL_STATUS=PASS_LIVE_UI_R2_UI8_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER_STARTED=0
trap - ERR INT TERM
