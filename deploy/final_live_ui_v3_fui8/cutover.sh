#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || {
  echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"
  exit 77
}
[[ "$#" -ge 1 ]] || {
  echo "EXACT_GIT_SHA_REQUIRED"
  exit 78
}
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || {
  echo "EXACT_GIT_SHA_REQUIRED"
  exit 78
}

BASE=/home/coin_screener_v4_0_0_rc1_1
GIT=/home/bottrade-spot-sync
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
RELEASE="$PRES/releases/$SHA"
CURRENT="$PRES/current"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%.8s' "$SHA")"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_FINAL_LIVE_UI_V3_FUI8-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_final_live_ui_v3_fui8_$SHORT-$STAMP"
OLD="$(readlink -f "$CURRENT" || true)"
CUTOVER_STARTED=0

mkdir -p "$DEPLOY_DIR"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

gitc() { git -c safe.directory="$GIT" -C "$GIT" "$@"; }

wait_health() {
  for _ in $(seq 1 30); do
    if curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  return 1
}

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$CUTOVER_STARTED" -eq 1 && -n "$OLD" && -d "$OLD" ]]; then
    echo
    echo "=== AUTO ROLLBACK ==="
    ln -sfn "$OLD" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service
    wait_health || true
    echo "FINAL_STATUS=FAIL_FINAL_LIVE_UI_V3_FUI8_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_FINAL_LIVE_UI_V3_FUI8_PRECUTOVER_NO_RUNTIME_CHANGE"
    echo "CURRENT_PRESENTATION=$OLD"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_FINAL_LIVE_UI_V3_FUI8_EXACT_SHA_CUTOVER"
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
SCRIPT_REL=deploy/final_live_ui_v3_fui8/cutover.sh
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
import statistics, time, urllib.request
base="http://127.0.0.1:8877"
for path in ["/", "/api/latest", "/live-v2", "/api/v2/market-movers/live?top_n=10"]:
    vals=[]; size=0
    for _ in range(6):
        t=time.perf_counter()
        raw=urllib.request.urlopen(base+path, timeout=20).read()
        vals.append((time.perf_counter()-t)*1000)
        size=len(raw)
    print(
        "PRE_LATENCY", path,
        "bytes="+str(size),
        "min_ms="+str(round(min(vals),2)),
        "p50_ms="+str(round(statistics.median(vals),2)),
        "max_ms="+str(round(max(vals),2)),
    )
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
[[ "$STAGE_TOTAL" -gt 0 ]]
echo "STAGE_PARITY=$STAGE_PASS/$STAGE_TOTAL PASS"

echo
echo "=== 5. READ-ONLY PREFLIGHT ==="
cd "$STAGE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" - <<'PY'
import json
from spot_v4_web.app import latest, live_root, candidate_deep_detail, external_intel

full=latest()
assert full["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
assert full["ui"]["status"] in {"FRESH","DEGRADED"}
assert full["ui"]["legacy_fallback"] is False
assert full["ui"]["be_connected"] is False
assert full["ui"]["decision_authority"]=="NONE"

root=live_root()
assert root["ui"]["root_read_model"]=="SPOT_V4_LIVE_ROOT_COMPACT_V1"
assert root["ui"]["decision_authority"]=="NONE"
assert root["ui"]["execution_effect"]=="NONE"
assert len(json.dumps(root,separators=(",",":")).encode()) < 500000
for forbidden in ("signal_history","active_signals","observation_monitoring"):
    assert forbidden not in root
assert "rank_index" not in (root.get("market_movers") or {})
assert len(root.get("rotation_candidates") or []) <= 10

rows=full.get("rotation_candidates") or []
for row in rows:
    bs=row.get("bs_dev") or {}
    assert bs.get("canonical_gate_bypassed") is False

symbols=[]
for group in ("open_positions","ready_pending_positions","rotation_candidates"):
    for row in full.get(group) or []:
        symbol=row.get("symbol")
        if symbol and symbol not in symbols:
            symbols.append(symbol)
if symbols:
    detail=candidate_deep_detail(symbols[0])
    assert detail["model"]=="SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"
    assert detail["ui"]["decision_authority"]=="NONE"
    assert detail["ui"]["execution_effect"]=="NONE"
    assert detail["ui"]["max_sections"]==3
    assert detail["ui"]["deep_actions"]==["detection","structure","targets"]
    assert len(detail["extended_targets"]["targets"]) <= 10

ext=external_intel()
assert ext["model"]=="SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1"
assert ext["ui"]["decision_authority"]=="NONE"
assert ext["ui"]["execution_effect"]=="NONE"
assert ext["ui"]["market_fetch"] is False
assert ext["source"]["authority"]["decision_authority"]=="NONE"

print("READ_ONLY_PREFLIGHT=PASS")
print("ROOT_COMPACT_BYTES="+str(len(json.dumps(root,separators=(",",":")).encode())))
print("CANDIDATES="+str(len(rows)))
print("READY_PENDING="+str(len(full.get("ready_pending_positions") or [])))
print("OPEN_POSITIONS="+str(len(full.get("open_positions") or [])))
PY

HTML="$STAGE/spot_v4_web/static/index.html"
JS="$STAGE/spot_v4_web/static/app.js"
grep -q 'Market Movers · Gainer / Loser' "$HTML"
grep -q 'Trade Decision Board' "$HTML"
grep -q 'Rotation Candidates' "$HTML"
grep -q 'Open PAPER Positions' "$HTML"
grep -q 'Candidate Detail' "$HTML"
grep -q 'Show Detection Evidence' "$HTML"
grep -q 'Show Full Structure' "$HTML"
grep -q 'Show Extended Targets' "$HTML"
grep -q 'Live Monitor V2' "$HTML"
grep -q '/static/app.js?v=10a37' "$HTML"
grep -q '/static/app.css?v=10a33' "$HTML"
! grep -q 'Sonar · Recent Strong Detections' "$HTML"
! grep -q 'Rotation / Replacement Review' "$HTML"
grep -q 'fetch("/api/v3/live-root"' "$JS"
! grep -q 'fetch("/api/latest"' "$JS"
grep -q '/api/v2/market-movers/live?top_n=10' "$JS"
grep -q '/api/v2/candidate-detail/' "$JS"
grep -q 'candidateHumanReadableDetailText' "$JS"
! grep -q 'stream.binance.com' "$JS"
echo "FINAL_UI_V3_CONTRACT=PASS"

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
for _ in \$(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "\$(readlink -f "\$CURRENT")" == "\$OLD" ]]
echo "ROLLBACK_FINAL_LIVE_UI_V3=PASS"
echo "RESTORED_PRESENTATION=\$OLD"
EOF2
chmod 0700 "$ROLLBACK_SCRIPT"

echo
echo "=== 7. ATOMIC PRESENTATION CUTOVER ==="
CUTOVER_STARTED=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service
wait_health
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]

echo
echo "=== 8. HTTP / FEATURE / PERFORMANCE ACCEPTANCE ==="
"$PY" - <<'PY'
import json, statistics, time, urllib.request

base="http://127.0.0.1:8877"
def read(path, timeout=20):
    with urllib.request.urlopen(base+path, timeout=timeout) as r:
        raw=r.read()
        status=r.status
    assert status == 200
    return raw

health=json.loads(read("/health"))
assert health["decision_authority"]=="NONE"

html=read("/").decode()
for token in [
    "Market Movers · Gainer / Loser",
    "Trade Decision Board",
    "Rotation Candidates",
    "Open PAPER Positions",
    "Candidate Detail",
    "Show Detection Evidence",
    "Show Full Structure",
    "Show Extended Targets",
    "Live Monitor V2",
    "/static/app.js?v=10a37",
    "/static/app.css?v=10a33",
]:
    assert token in html
for forbidden in [
    "Sonar · Recent Strong Detections",
    "Rotation / Replacement Review",
]:
    assert forbidden not in html

js=read("/static/app.js?v=10a37").decode()
assert 'fetch("/api/v3/live-root"' in js
assert 'fetch("/api/latest"' not in js
assert "/api/v2/market-movers/live?top_n=10" in js
assert "/api/v2/candidate-detail/" in js
assert "candidateHumanReadableDetailText" in js
assert "stream.binance.com" not in js

root_raw=read("/api/v3/live-root")
root=json.loads(root_raw)
assert len(root_raw) < 500000
assert root["ui"]["root_read_model"]=="SPOT_V4_LIVE_ROOT_COMPACT_V1"
assert root["ui"]["decision_authority"]=="NONE"
assert root["ui"]["execution_effect"]=="NONE"
for forbidden in ("signal_history","active_signals","observation_monitoring"):
    assert forbidden not in root
assert "rank_index" not in (root.get("market_movers") or {})

full=json.loads(read("/api/latest"))
assert full["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
assert full["ui"]["legacy_fallback"] is False
assert full["ui"]["be_connected"] is False
assert full["ui"]["decision_authority"]=="NONE"

recent=json.loads(read("/api/v2/sonar/recent-strong?limit=12&min_peak_score=44&exclude_current_top=true"))
assert recent["model"]=="SPOT_V4_WEB_SONAR_RECENT_STRONG_V1"
assert recent["ui"]["decision_authority"]=="NONE"

movers=None
for _ in range(40):
    movers=json.loads(read("/api/v2/market-movers/live?top_n=10"))
    f=movers["market_movers"]["freshness"]
    if f["ready"] and f["connected"] and not f["stale"] and f["max_event_age_ms"] is not None and f["max_event_age_ms"] < 5000:
        break
    time.sleep(.5)
f=movers["market_movers"]["freshness"]
assert f["ready"] and f["connected"] and not f["stale"]
assert f["backend_connections"]==1
assert f["browser_binance_connections"]==0
assert f["max_event_age_ms"] is not None and f["max_event_age_ms"] < 5000

symbols=[]
for group in ("open_positions","ready_pending_positions","rotation_candidates"):
    for row in full.get(group) or []:
        symbol=row.get("symbol")
        if symbol and symbol not in symbols:
            symbols.append(symbol)
if symbols:
    detail=json.loads(read("/api/v2/candidate-detail/"+symbols[0]))
    assert detail["model"]=="SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"
    assert detail["ui"]["decision_authority"]=="NONE"
    assert detail["ui"]["execution_effect"]=="NONE"
    assert detail["ui"]["max_sections"]==3
    assert detail["ui"]["deep_actions"]==["detection","structure","targets"]
    assert len(detail["extended_targets"]["targets"]) <= 10

ext=json.loads(read("/api/v2/external-intel"))
assert ext["model"]=="SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1"
assert ext["ui"]["decision_authority"]=="NONE"
assert ext["ui"]["execution_effect"]=="NONE"
assert ext["ui"]["market_fetch"] is False
assert ext["source"]["authority"]["decision_authority"]=="NONE"

for route in ["/live-v2","/observation","/performance","/research","/sonar"]:
    assert read(route)

paths=[
    "/",
    "/api/v3/live-root",
    "/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true",
    "/api/v2/market-movers/live?top_n=10",
]
if symbols:
    paths.append("/api/v2/candidate-detail/"+symbols[0])
for path in paths:
    vals=[]; size=0
    for _ in range(8):
        t=time.perf_counter()
        raw=read(path)
        vals.append((time.perf_counter()-t)*1000)
        size=len(raw)
    print(
        "POST_LATENCY", path,
        "bytes="+str(size),
        "min_ms="+str(round(min(vals),2)),
        "p50_ms="+str(round(statistics.median(vals),2)),
        "max_ms="+str(round(max(vals),2)),
    )

print("HTTP_FINAL_LIVE_UI_V3_ACCEPTANCE=PASS")
print("UI_STATUS="+str(full["ui"]["status"]))
print("ROOT_COMPACT_BYTES="+str(len(root_raw)))
print("CANDIDATES="+str(len(full.get("rotation_candidates") or [])))
print("READY_PENDING="+str(len(full.get("ready_pending_positions") or [])))
print("OPEN_POSITIONS="+str(len(full.get("open_positions") or [])))
print("MOVER_MAX_EVENT_AGE_MS="+str(f["max_event_age_ms"]))
print("MOVER_BACKEND_CONNECTIONS="+str(f["backend_connections"]))
print("MOVER_BROWSER_BINANCE_CONNECTIONS="+str(f["browser_binance_connections"]))
PY

echo
echo "=== 9. FINAL SAFETY / PARITY ==="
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
echo "FINAL_STATUS=PASS_FINAL_LIVE_UI_V3_FUI8_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER_STARTED=0
trap - ERR INT TERM
