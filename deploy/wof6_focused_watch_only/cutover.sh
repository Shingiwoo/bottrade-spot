#!/usr/bin/env bash
set -Eeuo pipefail
umask 0077

[[ "$(id -u)" -eq 0 ]] || {
  echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"
  exit 77
}
[[ "$#" -eq 1 ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }

REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=safe.directory
export GIT_CONFIG_VALUE_0="$REPO"

[[ "$(git -C "$REPO" rev-parse --show-toplevel)" == "$REPO" ]] || { echo "SOURCE_REPO_MISMATCH"; exit 79; }
[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]] || { echo "SOURCE_HEAD_MISMATCH"; exit 79; }
git -C "$REPO" diff --quiet || { echo "SOURCE_WORKTREE_DIRTY"; exit 79; }
git -C "$REPO" diff --cached --quiet || { echo "SOURCE_INDEX_DIRTY"; exit 79; }

BASE=/home/coin_screener_v4_0_0_rc1_1
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PYTEST=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_rearm_policy_parity_v1_staging/.pytest-venv/bin/pytest
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
FOCUSED_ROOT="$BASE/research/spot_v4_focused_position_intelligence_v1"
EVENT_FILE="$FOCUSED_ROOT/live_alert_events.json"
DEMAND_FILE="$FOCUSED_ROOT/mi_demand_latest.json"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%.8s' "$SHA")"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_WOF6_FOCUSED_WATCH_ONLY-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_wof6_focused_watch_only-$SHORT-$STAMP"
OLD="$(readlink -f "$CURRENT" || true)"
CUTOVER_STARTED=0
SERVICE_STOPPED=0
EVENT_EXISTED=0
DEMAND_EXISTED=0

mkdir -p "$DEPLOY_DIR"
if [[ -f "$EVENT_FILE" ]]; then
  cp -a "$EVENT_FILE" "$DEPLOY_DIR/live_alert_events.before.json"
  EVENT_EXISTED=1
fi
if [[ -f "$DEMAND_FILE" ]]; then
  cp -a "$DEMAND_FILE" "$DEPLOY_DIR/mi_demand_latest.before.json"
  DEMAND_EXISTED=1
fi
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

wait_health() {
  for _ in $(seq 1 45); do
    curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

wait_inactive() {
  local state
  for _ in $(seq 1 30); do
    state="$(systemctl show fresh-rotation-web.service -p ActiveState --value 2>/dev/null || true)"
    if [[ "$state" == inactive ]]; then
      return 0
    fi
    sleep 1
  done
  state="$(systemctl show fresh-rotation-web.service -p ActiveState --value 2>/dev/null || true)"
  echo "FRESH_ROTATION_WEB_STOP_TIMEOUT_ACTIVE_STATE=$state"
  return 1
}

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  echo
  echo "=== AUTO ROLLBACK ==="
  if [[ "$CUTOVER_STARTED" -eq 1 && -n "$OLD" && -d "$OLD" ]]; then
    systemctl stop fresh-rotation-web.service || true
    ln -sfn "$OLD" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    if [[ "$EVENT_EXISTED" -eq 1 && -f "$DEPLOY_DIR/live_alert_events.before.json" ]]; then
      cp -a "$DEPLOY_DIR/live_alert_events.before.json" "$EVENT_FILE"
    else
      rm -f "$EVENT_FILE"
    fi
    if [[ "$DEMAND_EXISTED" -eq 1 && -f "$DEPLOY_DIR/mi_demand_latest.before.json" ]]; then
      cp -a "$DEPLOY_DIR/mi_demand_latest.before.json" "$DEMAND_FILE"
    else
      rm -f "$DEMAND_FILE"
    fi
    systemctl start fresh-rotation-web.service || true
    wait_health || true
    echo "FINAL_STATUS=FAIL_WOF6_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    if [[ "$SERVICE_STOPPED" -eq 1 ]]; then
      systemctl start fresh-rotation-web.service || true
      wait_health || true
    fi
    echo "FINAL_STATUS=FAIL_WOF6_PRECUTOVER_NO_RUNTIME_CHANGE"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_WOF6_FOCUSED_WATCH_ONLY_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "SOURCE_REPO=$REPO"
echo "OLD_PRESENTATION=$OLD"
echo "NEW_PRESENTATION=$RELEASE"
echo "READY_CHANGE=NO"
echo "PAPER_CHANGE=NO"
echo "CANONICAL_TELEGRAM_CHANGE=NO"
echo "BE_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "NEW_SCHEDULER=NO"
echo "NEW_MARKET_COLLECTOR=NO"

echo
echo "=== 1. EXACT SHA / PROVENANCE ==="
git -C "$REPO" fetch origin main
git -C "$REPO" cat-file -e "$SHA^{commit}"
SCRIPT_REL=deploy/wof6_focused_watch_only/cutover.sh
GUARD_REL=deploy/wof6_focused_watch_only/provenance_guard.py
EXPECTED_SCRIPT_BLOB="$(git -C "$REPO" rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL_SCRIPT_BLOB="$(git -C "$REPO" hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
EXPECTED_GUARD_BLOB="$(git -C "$REPO" rev-parse "$SHA:$GUARD_REL")"
ACTUAL_GUARD_BLOB="$(git -C "$REPO" hash-object "$REPO/$GUARD_REL")"
[[ "$EXPECTED_GUARD_BLOB" == "$ACTUAL_GUARD_BLOB" ]]
"$PY" "$REPO/$GUARD_REL" --repo "$REPO" --sha "$SHA" --current-ref origin/main --scope-tree spot_v4_web --required-path "$SCRIPT_REL" --required-path "$GUARD_REL"
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"
echo "PROVENANCE_GUARD_EXACT_SHA=PASS"

echo
echo "=== 2. SAFETY BOUNDARY BEFORE ==="
[[ -n "$OLD" && -d "$OLD" ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-canonical-signal-dev-paper-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
MI_ACTIVE_BEFORE="$(systemctl is-active market-intelligence-live-provider.service 2>/dev/null || true)"
MI_ENABLED_BEFORE="$(systemctl is-enabled market-intelligence-live-provider.service 2>/dev/null || true)"
echo "BE_TIMERS_ENABLED=0"
echo "MI_ACTIVE_BEFORE=$MI_ACTIVE_BEFORE"
echo "MI_ENABLED_BEFORE=$MI_ENABLED_BEFORE"

curl -fsS --max-time 10 http://127.0.0.1:8877/health > "$DEPLOY_DIR/health.before.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/v2/focused-positions > "$DEPLOY_DIR/focused.before.json"
curl -fsS --max-time 10 'http://127.0.0.1:8877/api/v2/custom-signal/feed?limit=100' > "$DEPLOY_DIR/live-alert.before.json"

echo
echo "=== 3. FINAL PREDEPLOY REGRESSION ==="
find "$REPO/tests" -maxdepth 1 -type f \
  \( -name 'test_spot_v4_focused*.py' \
     -o -name 'test_spot_v4_fpi6_focused_store_systemd_write_v1.py' \
     -o -name 'test_spot_v4_wof6_cutover_v1.py' \) \
  -print0 | sort -z | \
  xargs -0 env PYTHONPATH="$REPO:/home/market-intelligence-research/fresh-rotation-ui-venv/lib/python3.14/site-packages" "$PYTEST" -q
echo "FINAL_PREDEPLOY_REGRESSION=PASS"

echo
echo "=== 4. STAGE EXACT GIT BLOBS ==="
rm -rf "$STAGE"
mkdir -p "$STAGE"
git -C "$REPO" archive "$SHA" spot_v4_web | tar -x -C "$STAGE"
STAGE_PASS=0
STAGE_TOTAL=0
while IFS= read -r rel; do
  STAGE_TOTAL=$((STAGE_TOTAL+1))
  exp="$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  STAGE_PASS=$((STAGE_PASS+1))
done < <(git -C "$REPO" ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$STAGE_PASS" -eq "$STAGE_TOTAL" && "$STAGE_TOTAL" -gt 0 ]]
echo "STAGE_PARITY=$STAGE_PASS/$STAGE_TOTAL PASS"

echo
echo "=== 5. WOF6 READ-ONLY PREFLIGHT ==="
mkdir -p "$STAGE/focused-state"
SPOT_V4_FOCUSED_POSITION_ROOT="$STAGE/focused-state" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" - <<'PY_WOF6_PREFLIGHT'
from datetime import datetime, timezone
from spot_v4_web.focused_position_adapter import build_focused_demand
from spot_v4_web.focused_position_events import HOLDER_EVENT_LABELS, WATCH_EVENT_LABELS
from spot_v4_web.focused_position_observer import WATCH_UI_STATE_MAP

assert WATCH_UI_STATE_MAP == {
    "WATCHING": "WATCH",
    "SETUP_BUILDING": "BUILDING",
    "IGNITION_READY": "IGNITION READY",
    "IGNITION_ACTIVE": "IGNITION ACTIVE",
    "SETUP_DEGRADED": "DEGRADED",
    "DATA_STALE": "DATA STALE",
}
assert WATCH_EVENT_LABELS == {
    "FOCUSED_WATCH_IGNITION_READY": "IGNITION READY",
    "FOCUSED_WATCH_IGNITION_ACTIVE": "IGNITION ACTIVE",
    "FOCUSED_WATCH_SETUP_DEGRADED": "SETUP DEGRADED",
    "FOCUSED_WATCH_DATA_STALE": "WATCH DATA STALE",
}
assert set(HOLDER_EVENT_LABELS) == {
    "FOCUSED_SECOND_IGNITION",
    "FOCUSED_PROTECT",
    "FOCUSED_EXIT_WARNING",
    "FOCUSED_EXIT_RECOMMENDED",
    "FOCUSED_DATA_STALE",
}
demand=build_focused_demand([], now=datetime(2026,10,6,11,0,tzinfo=timezone.utc))
assert demand["model"]=="SPOT_V4_FOCUSED_POSITION_DEMAND_V1"
assert demand["symbols"]==[]
assert demand["decision_authority"]=="NONE"
assert demand["execution_effect"]=="NONE"
assert demand["ready_mutation"] is False
assert demand["paper_mutation"] is False
assert demand["be_mutation"] is False
assert demand["live_order_change"] is False
print("WOF6_WATCH_CONTRACT_PREFLIGHT=PASS")
PY_WOF6_PREFLIGHT
rm -rf "$STAGE/focused-state"

HTML="$STAGE/spot_v4_web/static/index.html"
JS="$STAGE/spot_v4_web/static/app.js"
grep -Fq -- '/static/app.js?v=wof5v1' "$HTML"
grep -Fq -- '/static/app.css?v=wof5v1' "$HTML"
grep -Fq -- 'WATCH ONLY · OBSERVER STALE' "$JS"
grep -Fq -- 'liveAlertDetailItem("Position Type", row.position_type)' "$JS"
! grep -Fq -- 'stream.binance.com' "$JS"
node --check "$JS"
"$PY" -m py_compile "$STAGE/spot_v4_web/app.py" "$STAGE/spot_v4_web/focused_position_observer.py" "$STAGE/spot_v4_web/focused_position_events.py" "$STAGE/spot_v4_web/focused_position_watch_state.py"
echo "WOF6_STATIC_AND_COMPILE=PASS"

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
  exp="$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  RELEASE_PASS=$((RELEASE_PASS+1))
done < <(git -C "$REPO" ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$RELEASE_PASS" -eq "$RELEASE_TOTAL" && "$RELEASE_TOTAL" -eq "$STAGE_TOTAL" ]]
echo "RELEASE_PARITY=$RELEASE_PASS/$RELEASE_TOTAL PASS"

mkdir -p "$FOCUSED_ROOT"
chown root:root "$FOCUSED_ROOT"
chmod 0755 "$FOCUSED_ROOT"

cat > "$ROLLBACK" <<EOF_ROLLBACK
#!/usr/bin/env bash
set -Eeuo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
OLD="$OLD"
CURRENT="$CURRENT"
EVENT_FILE="$EVENT_FILE"
DEMAND_FILE="$DEMAND_FILE"
EVENT_EXISTED="$EVENT_EXISTED"
DEMAND_EXISTED="$DEMAND_EXISTED"
DEPLOY_DIR="$DEPLOY_DIR"
systemctl stop fresh-rotation-web.service || true
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
if [[ "\$EVENT_EXISTED" -eq 1 ]]; then
  cp -a "\$DEPLOY_DIR/live_alert_events.before.json" "\$EVENT_FILE"
else
  rm -f "\$EVENT_FILE"
fi
if [[ "\$DEMAND_EXISTED" -eq 1 ]]; then
  cp -a "\$DEPLOY_DIR/mi_demand_latest.before.json" "\$DEMAND_FILE"
else
  rm -f "\$DEMAND_FILE"
fi
systemctl start fresh-rotation-web.service
for _ in \$(seq 1 45); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "\$(readlink -f "\$CURRENT")" == "\$OLD" ]]
echo "ROLLBACK_WOF6_FOCUSED_WATCH_ONLY=PASS"
echo "RESTORED_PRESENTATION=\$OLD"
EOF_ROLLBACK
chmod 0700 "$ROLLBACK"

echo
echo "=== 7. STOP WRITER / MIGRATE LEGACY FALSE WATCH EVENTS ==="
CUTOVER_STARTED=1
SERVICE_STOPPED=1
systemctl stop fresh-rotation-web.service
wait_inactive
echo "FRESH_ROTATION_WEB_STOPPED=PASS"

LEGACY_REMOVED=0
if [[ -f "$EVENT_FILE" ]]; then
  LEGACY_REMOVED="$("$PY" - "$EVENT_FILE" <<'PY_MIGRATE'
from pathlib import Path
import json, os, sys, tempfile
path=Path(sys.argv[1])
x=json.loads(path.read_text(encoding="utf-8"))
rows=list(x.get("rows") or [])

def legacy_false_watch(row):
    if not isinstance(row, dict):
        return False
    return (
        row.get("event_type")=="FOCUSED_DATA_STALE"
        and row.get("event_label")=="DATA STALE"
        and row.get("internal_state") in (None,"")
        and row.get("ui_state_shadow")=="WATCH"
        and row.get("intelligence_summary")=="WATCH ONLY"
        and row.get("current_return_pct") is None
        and row.get("mfe_pct") is None
        and row.get("mae_pct") is None
        and row.get("profit_giveback_pp") is None
        and "WATCH_ONLY_HAS_NO_POSITION_TRUTH" in list(row.get("reason_codes") or [])
    )

kept=[r for r in rows if not legacy_false_watch(r)]
removed=len(rows)-len(kept)
x["rows"]=kept
x["event_count"]=len(kept)
fd,tmp=tempfile.mkstemp(prefix=".wof6-events.",suffix=".tmp",dir=str(path.parent))
try:
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        json.dump(x,f,ensure_ascii=False,sort_keys=True,indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp,0o600)
    os.replace(tmp,path)
finally:
    if os.path.exists(tmp):
        os.unlink(tmp)
print(removed)
PY_MIGRATE
)"
fi
echo "LEGACY_FALSE_WATCH_EVENTS_REMOVED=$LEGACY_REMOVED"

echo
echo "=== 8. ATOMIC PRESENTATION CUTOVER ==="
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl start fresh-rotation-web.service
SERVICE_STOPPED=0
wait_health
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl show fresh-rotation-web.service -p Result --value)" == success ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]

echo
echo "=== 9. NATURAL OBSERVER / DEMAND / EVENT ACCEPTANCE ==="
FOCUSED_READY=0
for _ in $(seq 1 60); do
  if curl -fsS --max-time 10 http://127.0.0.1:8877/api/v2/focused-positions > "$DEPLOY_DIR/focused.after.json"; then
    if "$PY" - "$DEPLOY_DIR/focused.after.json" <<'PY_FOCUSED_READY'
import json,sys
x=json.load(open(sys.argv[1]))
if x.get("model")!="SPOT_V4_FOCUSED_POSITION_LIST_V1":
    raise SystemExit(1)
if x.get("intelligence_snapshot_status")!="FRESH":
    raise SystemExit(1)
for row in x.get("rows") or []:
    if row.get("intelligence_status")!="SHADOW_FRESH":
        raise SystemExit(1)
raise SystemExit(0)
PY_FOCUSED_READY
    then
      FOCUSED_READY=1
      break
    fi
  fi
  sleep 1
done
[[ "$FOCUSED_READY" -eq 1 ]]
echo "FOCUSED_OBSERVER_NATURAL_CYCLE=PASS"

DEMAND_READY=0
for _ in $(seq 1 30); do
  if [[ -f "$DEMAND_FILE" ]] && "$PY" - "$DEMAND_FILE" <<'PY_DEMAND'
import json,sys
x=json.load(open(sys.argv[1]))
assert x["model"]=="SPOT_V4_FOCUSED_POSITION_DEMAND_V1"
assert x["schema_version"]=="1.0.0"
assert x["decision_authority"]=="NONE"
assert x["execution_effect"]=="NONE"
assert x["ready_mutation"] is False
assert x["paper_mutation"] is False
assert x["be_mutation"] is False
assert x["live_order_change"] is False
for row in x.get("rows") or []:
    assert row["source_name"]=="SPOT_FOCUSED_POSITIONS"
    assert row["priority_class"]=="CURRENT_MONITORED"
    assert row["priority_hint"]==20
    assert row["position_type"] in {"WATCH_ONLY","ACTIVE_MANUAL_POSITION"}
print("WOF4_DEMAND_RUNTIME_CONTRACT=PASS")
print("WOF4_DEMAND_SYMBOL_COUNT="+str(len(x.get("symbols") or [])))
PY_DEMAND
  then
    DEMAND_READY=1
    break
  fi
  sleep 1
done
[[ "$DEMAND_READY" -eq 1 ]]

EVENT_READY=0
for _ in $(seq 1 30); do
  if [[ -f "$EVENT_FILE" ]] && "$PY" - "$EVENT_FILE" <<'PY_EVENT'
import json,sys
x=json.load(open(sys.argv[1]))
assert x["model"]=="SPOT_V4_FOCUSED_POSITION_EVENT_PROJECTION_SHADOW_V1"
assert x["schema_version"]=="1.1.0"
assert x["shadow_only"] is True
assert x["automatic_promotion"] is False
assert x["decision_authority"]=="NONE_CANONICAL"
assert x["execution_effect"]=="NONE"
for r in x.get("rows") or []:
    false_watch=(
        r.get("event_type")=="FOCUSED_DATA_STALE"
        and r.get("intelligence_summary")=="WATCH ONLY"
        and "WATCH_ONLY_HAS_NO_POSITION_TRUTH" in list(r.get("reason_codes") or [])
    )
    assert not false_watch
    if r.get("position_type")=="WATCH_ONLY":
        assert r.get("event_type") in {
            "FOCUSED_WATCH_IGNITION_READY",
            "FOCUSED_WATCH_IGNITION_ACTIVE",
            "FOCUSED_WATCH_SETUP_DEGRADED",
            "FOCUSED_WATCH_DATA_STALE",
        }
        assert r.get("current_return_pct") is None
        assert r.get("mfe_pct") is None
        assert r.get("mae_pct") is None
        assert r.get("profit_giveback_pp") is None
print("WOF5_EVENT_STORE_RUNTIME_CONTRACT=PASS")
print("WOF5_EVENT_COUNT="+str(x.get("event_count")))
PY_EVENT
  then
    EVENT_READY=1
    break
  fi
  sleep 1
done
[[ "$EVENT_READY" -eq 1 ]]

echo
echo "=== 10. HTTP / UI ACCEPTANCE ==="
curl -fsS --max-time 10 http://127.0.0.1:8877/ > "$DEPLOY_DIR/index.after.html"
curl -fsS --max-time 10 'http://127.0.0.1:8877/static/app.js?v=wof5v1' > "$DEPLOY_DIR/app.after.js"
curl -fsS --max-time 10 'http://127.0.0.1:8877/static/app.css?v=wof5v1' > "$DEPLOY_DIR/app.after.css"
curl -fsS --max-time 10 'http://127.0.0.1:8877/api/v2/custom-signal/feed?limit=100' > "$DEPLOY_DIR/live-alert.after.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/latest > "$DEPLOY_DIR/latest.after.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/health > "$DEPLOY_DIR/health.after.json"

"$PY" - "$DEPLOY_DIR/index.after.html" "$DEPLOY_DIR/app.after.js" "$DEPLOY_DIR/focused.after.json" "$DEPLOY_DIR/live-alert.after.json" "$DEPLOY_DIR/latest.after.json" "$DEPLOY_DIR/health.after.json" <<'PY_HTTP'
from pathlib import Path
import json,sys
html=Path(sys.argv[1]).read_text(encoding="utf-8")
js=Path(sys.argv[2]).read_text(encoding="utf-8")
focused=json.load(open(sys.argv[3]))
alerts=json.load(open(sys.argv[4]))
latest=json.load(open(sys.argv[5]))
health=json.load(open(sys.argv[6]))

assert "/static/app.js?v=wof5v1" in html
assert "/static/app.css?v=wof5v1" in html
assert "WATCH ONLY · OBSERVER STALE" in js
assert 'liveAlertDetailItem("Position Type", row.position_type)' in js

assert focused["decision_authority"]=="MANUAL_ADVISORY"
assert focused["execution_effect"]=="NONE"
assert focused["shadow_only"] is True
assert focused["automatic_promotion"] is False
allowed_holder={"HOLD","EXTEND","WATCH","PROTECT","EXIT WARN","EXIT"}
allowed_watch={"WATCH","BUILDING","IGNITION READY","IGNITION ACTIVE","DEGRADED","DATA STALE"}
for row in focused.get("rows") or []:
    state=row.get("shadow_ui_state")
    if row.get("position_type")=="WATCH_ONLY":
        assert state in allowed_watch
        assert row.get("return_pct") is None
    else:
        assert state in allowed_holder

assert alerts["decision_authority"]=="NONE"
assert alerts["execution_effect"]=="NONE"
assert alerts["signal_dev_mixed"] is False
for r in alerts.get("rows") or []:
    if r.get("alert_type")!="FOCUSED_POSITION_EVENT":
        continue
    assert not (
        r.get("event_type")=="FOCUSED_DATA_STALE"
        and r.get("intelligence_summary")=="WATCH ONLY"
        and "WATCH_ONLY_HAS_NO_POSITION_TRUTH" in list(r.get("reason_codes") or [])
    )

assert latest["ui"]["decision_authority"]=="NONE"
assert latest["ui"]["be_connected"] is False
assert health["decision_authority"]=="NONE"
print("WOF6_HTTP_UI_ACCEPTANCE=PASS")
print("FOCUSED_ACTIVE_COUNT="+str(focused.get("active_count")))
print("LIVE_ALERT_SCHEMA="+str(alerts.get("schema_version")))
PY_HTTP

echo
echo "=== 11. FINAL SAFETY / SOURCE PARITY ==="
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-canonical-signal-dev-paper-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]
MI_ACTIVE_AFTER="$(systemctl is-active market-intelligence-live-provider.service 2>/dev/null || true)"
MI_ENABLED_AFTER="$(systemctl is-enabled market-intelligence-live-provider.service 2>/dev/null || true)"
[[ "$MI_ACTIVE_AFTER" == "$MI_ACTIVE_BEFORE" ]]
[[ "$MI_ENABLED_AFTER" == "$MI_ENABLED_BEFORE" ]]

FINAL_PASS=0
FINAL_TOTAL=0
while IFS= read -r rel; do
  FINAL_TOTAL=$((FINAL_TOTAL+1))
  exp="$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  FINAL_PASS=$((FINAL_PASS+1))
done < <(git -C "$REPO" ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$FINAL_PASS" -eq "$FINAL_TOTAL" && "$FINAL_TOTAL" -eq "$RELEASE_TOTAL" ]]

echo "RUNTIME_SOURCE_PARITY=$FINAL_PASS/$FINAL_TOTAL PASS"
echo "CURRENT_RELEASE=$RELEASE"
echo "DEPLOYMENT_RECEIPT=$RECEIPT"
echo "ROLLBACK_SCRIPT=$ROLLBACK"
echo "LEGACY_FALSE_WATCH_EVENTS_REMOVED=$LEGACY_REMOVED"
echo "FRESH_ROTATION_WEB_RESTART=YES"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "CUSTOM_SIGNAL_RESTART=NO"
echo "MI_RUNTIME_CHANGE=NO"
echo "MI_ACTIVE_AFTER=$MI_ACTIVE_AFTER"
echo "MI_ENABLED_AFTER=$MI_ENABLED_AFTER"
echo "BE_TIMERS_ENABLED=0"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "CANONICAL_TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "FINAL_STATUS=PASS_WOF6_FOCUSED_WATCH_ONLY_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER_STARTED=0
trap - ERR INT TERM
