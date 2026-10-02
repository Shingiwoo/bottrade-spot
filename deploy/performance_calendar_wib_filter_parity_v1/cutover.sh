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
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY_V1-$SHORT-$STAMP"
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
    echo "FINAL_STATUS=FAIL_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY_PRECUTOVER_NO_RUNTIME_CHANGE"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap fail ERR INT TERM

echo "SPOT_V4_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY_V1_EXACT_SHA_CUTOVER"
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
SCRIPT_REL=deploy/performance_calendar_wib_filter_parity_v1/cutover.sh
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
APP="$STAGE/spot_v4_web/app.py"
PERF_HTML="$STAGE/spot_v4_web/static/performance.html"
PERF_JS="$STAGE/spot_v4_web/static/performance.js"
OBS_HTML="$STAGE/spot_v4_web/static/observation.html"
RESEARCH_HTML="$STAGE/spot_v4_web/static/research.html"
RESEARCH_JS="$STAGE/spot_v4_web/static/research.js"
grep -Fq 'PERFORMANCE_CALENDAR_PERIOD_DAYS = {"24": 1, "168": 7, "720": 30}' "$APP"
grep -Fq '"basis": "FILL_AT"' "$APP"
grep -Fq '"scope": "FILTERED_COHORT"' "$APP"
grep -Fq '"scope": "FILTERED_POST_EXIT_ROWS"' "$APP"
grep -Fq '"scope": "FILTERED_FALSE_NEGATIVE_ROWS"' "$APP"
grep -Fq 'Hari ini · 00:00–23:59 WIB' "$PERF_HTML"
grep -Fq '/static/performance.js?v=10b4' "$PERF_HTML"
grep -Fq 'Observation Active (global)' "$OBS_HTML"
grep -Fq '/static/observation.js?v=10b4' "$OBS_HTML"
grep -Fq 'Evidence Items (global)' "$RESEARCH_HTML"
grep -Fq '/static/research.js?v=10a32' "$RESEARCH_HTML"
grep -Fq 'function filteredComparisonCohort()' "$RESEARCH_JS"
grep -Fq 'Filtered mature cohort · sebelum row limit' "$RESEARCH_JS"
grep -Fq 'calendar WIB' "$PERF_JS"
echo "FILTER_COHORT_CONTRACT=PASS"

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
echo "ROLLBACK_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY=PASS"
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
import json
from datetime import datetime
from urllib.parse import urlencode
import urllib.request

base="http://127.0.0.1:8877"

def read(path):
    with urllib.request.urlopen(base+path,timeout=30) as r:
        assert r.status==200
        return r.read()

def j(path, params=None):
    if params:
        path = path + "?" + urlencode(params)
    return json.loads(read(path))

assert read("/performance")
assert read("/observation")
assert read("/research")

perf=j("/api/v2/performance",{"period":"24","status":"all","lane":"FAST","page":1,"page_size":100})
meta=perf["period"]
assert meta["mode"]=="CALENDAR_WIB"
assert meta["cohort_basis"]=="FILL_AT"
assert meta["timezone"]=="Asia/Jakarta"
assert perf["summary"]["scope"]=="FILTERED_COHORT"
assert perf["summary"]["total"]==perf["pagination"]["total"]
start=datetime.fromisoformat(meta["start_utc"].replace("Z","+00:00"))
end=datetime.fromisoformat(meta["end_utc_exclusive"].replace("Z","+00:00"))
for row in perf.get("rows") or []:
    assert row.get("lane")=="FAST"
    assert row.get("fill_at")
    fill=datetime.fromisoformat(row["fill_at"].replace("Z","+00:00"))
    assert start <= fill < end

evidence=j("/api/v2/performance/evidence",{"period":"24"})
assert evidence["period"]["mode"]=="CALENDAR_WIB"
assert evidence["period"]["cohort_basis"]=="FILL_AT"
fast=next(row for row in evidence["signal_dev"]["lane_metrics"] if row["lane"]=="FAST")
assert fast["signals"]==perf["summary"]["total"]

obs=j("/api/v2/observation",{"lane":"FAST","state":"CLOSED_TP1","age":"all","counterfactual":"all","page":1,"page_size":100})
assert obs["summary"]["scope"]=="FILTERED_POST_EXIT_ROWS"
assert obs["summary"]["monitoring_rows"]==obs["pagination"]["total"]
assert obs["summary"]["closed_tp1"]==obs["pagination"]["total"]

fn=j("/api/v2/observation/false-negative",{"classification":"WAIT_RETEST","horizon":"360m","outcome":"all","page":1,"page_size":100})
assert fn["summary"]["scope"]=="FILTERED_FALSE_NEGATIVE_ROWS"
assert fn["summary"]["registered"]==fn["pagination"]["total"]
assert set((fn["summary"]["classification_counts"] or {}).keys()) <= {"WAIT_RETEST"}
h=fn["summary"]["horizon"]
if h.get("resolved"):
    for key in ("hit_4pct_rate","hit_6pct_rate","hit_8pct_rate","hit_10pct_rate"):
        value=h.get(key)
        assert value is None or 0 <= float(value) <= 100

perf_html=read("/performance").decode()
obs_html=read("/observation").decode()
research_html=read("/research").decode()
assert "Hari ini · 00:00–23:59 WIB" in perf_html
assert "Observation Active (global)" in obs_html
assert "Evidence Items (global)" in research_html
print("HTTP_FILTER_COHORT_ACCEPTANCE=PASS")
print("FAST_CALENDAR_TOTAL="+str(perf["summary"]["total"]))
print("FAST_TP1_RATE="+str(perf["summary"]["tp1_rate_pct"]))
print("OBS_FILTER_TOTAL="+str(obs["pagination"]["total"]))
print("FN_FILTER_TOTAL="+str(fn["pagination"]["total"]))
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
echo "FINAL_STATUS=PASS_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY_V1_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER=0
trap - ERR INT TERM
