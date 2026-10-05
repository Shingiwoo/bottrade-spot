#!/usr/bin/env bash
set -Eeuo pipefail
umask 0077

[[ "$(id -u)" -eq 0 ]] || {
  echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"
  exit 77
}
[[ "$#" -eq 1 ]] || {
  echo "EXACT_GIT_SHA_REQUIRED"
  exit 78
}
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || {
  echo "EXACT_GIT_SHA_REQUIRED"
  exit 78
}

# Resolve repository path without invoking Git first. This follows the
# repository's sudo/worktree safe-directory contract.
REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=safe.directory
export GIT_CONFIG_VALUE_0="$REPO"

[[ "$(git -C "$REPO" rev-parse --show-toplevel)" == "$REPO" ]] || {
  echo "SOURCE_REPO_MISMATCH"
  exit 79
}
[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]] || {
  echo "SOURCE_HEAD_MISMATCH"
  exit 79
}
git -C "$REPO" diff --quiet || {
  echo "SOURCE_WORKTREE_DIRTY"
  exit 79
}
git -C "$REPO" diff --cached --quiet || {
  echo "SOURCE_INDEX_DIRTY"
  exit 79
}

BASE=/home/coin_screener_v4_0_0_rc1_1
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
CUSTOM_CURRENT="$BASE/custom_signal/current"
FOCUSED_ROOT="$BASE/research/spot_v4_focused_position_intelligence_v1"
FOCUSED_EVENT_FILE="$FOCUSED_ROOT/live_alert_events.json"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%.8s' "$SHA")"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_fpi8_focused_events_live_alert_${SHORT}_${STAMP}"
OLD="$(readlink -f "$CURRENT" || true)"
OLD_CUSTOM="$(readlink -f "$CUSTOM_CURRENT" || true)"
CUTOVER_STARTED=0
EVENT_FILE_EXISTED=0
EVENT_FILE_ORPHANED=0

mkdir -p "$DEPLOY_DIR"
if [[ -f "$FOCUSED_EVENT_FILE" ]]; then
  cp -a "$FOCUSED_EVENT_FILE" "$DEPLOY_DIR/live_alert_events.before.json"
  if [[ -f "$OLD/spot_v4_web/focused_position_events.py" ]]; then
    EVENT_FILE_EXISTED=1
  else
    # A pre-existing event store is not production-owned when the active
    # presentation does not contain FPI-8. Preserve it for audit, but treat
    # it as failed-cutover residue rather than valid rollback state.
    EVENT_FILE_ORPHANED=1
  fi
fi
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

wait_health() {
  for _ in $(seq 1 30); do
    curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

wait_fpi8_event_store() {
  for _ in $(seq 1 30); do
    if [[ -f "$FOCUSED_EVENT_FILE" ]] && "$PY" - "$FOCUSED_EVENT_FILE" <<'PY_EVENT_READY'
import json,sys
try:
    x=json.load(open(sys.argv[1]))
except (OSError, json.JSONDecodeError):
    raise SystemExit(1)
if x.get("model") != "SPOT_V4_FOCUSED_POSITION_EVENT_PROJECTION_SHADOW_V1":
    raise SystemExit(1)
if x.get("shadow_only") is not True:
    raise SystemExit(1)
if x.get("decision_authority") != "NONE_CANONICAL":
    raise SystemExit(1)
if x.get("execution_effect") != "NONE":
    raise SystemExit(1)
raise SystemExit(0)
PY_EVENT_READY
    then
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
    # Kill the FPI-8 writer before restoring/removing event state. Otherwise
    # the old observer thread can recreate live_alert_events.json after cleanup.
    systemctl restart fresh-rotation-web.service
    if [[ "$EVENT_FILE_EXISTED" -eq 1 && -f "$DEPLOY_DIR/live_alert_events.before.json" ]]; then
      cp -a "$DEPLOY_DIR/live_alert_events.before.json" "$FOCUSED_EVENT_FILE"
    else
      rm -f "$FOCUSED_EVENT_FILE"
    fi
    wait_health || true
    echo "FINAL_STATUS=FAIL_FPI8_FOCUSED_EVENTS_LIVE_ALERT_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_FPI8_FOCUSED_EVENTS_LIVE_ALERT_PRECUTOVER_NO_RUNTIME_CHANGE"
    echo "CURRENT_PRESENTATION=$OLD"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "SOURCE_REPO=$REPO"
echo "OLD_PRESENTATION=$OLD"
echo "NEW_PRESENTATION=$RELEASE"
echo "CHANGE_TYPE=MANUAL_ADVISORY_PRESENTATION"
echo "BS_CHANGE=NO"
echo "READY_CHANGE=NO"
echo "PAPER_CHANGE=NO"
echo "CANONICAL_TELEGRAM_CHANGE=NO"
echo "BE_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "NEW_SCHEDULER=NO"
echo "GATE_CHANGE=NO"

echo
echo "=== 1. EXACT SHA / DEPLOY-SCOPE PROVENANCE ==="
git -C "$REPO" fetch origin main
git -C "$REPO" cat-file -e "$SHA^{commit}"

SCRIPT_REL=deploy/fpi8_focused_events_live_alert/cutover.sh
GUARD_REL=deploy/fpi8_focused_events_live_alert/provenance_guard.py
EXPECTED_SCRIPT_BLOB="$(git -C "$REPO" rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL_SCRIPT_BLOB="$(git -C "$REPO" hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]] || {
  echo "CUTOVER_SCRIPT_PROVENANCE_FAIL"
  exit 80
}
EXPECTED_GUARD_BLOB="$(git -C "$REPO" rev-parse "$SHA:$GUARD_REL")"
ACTUAL_GUARD_BLOB="$(git -C "$REPO" hash-object "$REPO/$GUARD_REL")"
[[ "$EXPECTED_GUARD_BLOB" == "$ACTUAL_GUARD_BLOB" ]] || {
  echo "PROVENANCE_GUARD_BLOB_FAIL"
  exit 80
}

python3 "$REPO/$GUARD_REL"   --repo "$REPO"   --sha "$SHA"   --current-ref origin/main   --scope-tree spot_v4_web   --required-path "$SCRIPT_REL"   --required-path "$GUARD_REL"

echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"
echo "SCRIPT_BLOB=$ACTUAL_SCRIPT_BLOB"
echo "PROVENANCE_GUARD_EXACT_SHA=PASS"
echo "GUARD_BLOB=$ACTUAL_GUARD_BLOB"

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
echo "BE_TIMERS_ENABLED=0"

curl -fsS --max-time 10 http://127.0.0.1:8877/health > "$DEPLOY_DIR/health.before.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/v3/live-root > "$DEPLOY_DIR/live-root.before.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/latest > "$DEPLOY_DIR/latest.before.json"
curl -fsS --max-time 10 'http://127.0.0.1:8877/api/v2/custom-signal/feed?limit=20' > "$DEPLOY_DIR/live-alert.before.json"

echo
echo "=== 3. STAGE EXACT GIT BLOBS ==="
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
echo "=== 4. READ-ONLY FPI8 PREFLIGHT ==="
mkdir -p "$STAGE/focused-state"
cd "$STAGE"
SPOT_V4_FOCUSED_POSITION_ROOT="$STAGE/focused-state" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" - <<'PY'
import json
from spot_v4_web.app import live_root, focused_positions_compact

root=live_root()
assert root["ui"]["root_read_model"]=="SPOT_V4_LIVE_ROOT_COMPACT_V1"
assert root["ui"]["decision_authority"]=="NONE"
assert root["ui"]["execution_effect"]=="NONE"

focused=focused_positions_compact()
assert focused["model"]=="SPOT_V4_FOCUSED_POSITION_LIST_V1"
assert focused["status"]=="EMPTY"
assert focused["active_count"]==0
assert focused["deep_evidence_loaded"] is False
assert focused["browser_binance_connections"]==0
assert focused["decision_authority"]=="MANUAL_ADVISORY"
assert focused["execution_effect"]=="NONE"
assert focused["canonical_ready_mutation"] is False
assert focused["paper_mutation"] is False
assert focused["be_mutation"] is False
assert focused["live_order_change"] is False

print("READ_ONLY_FPI8_PREFLIGHT=PASS")
print("ROOT_COMPACT_BYTES="+str(len(json.dumps(root,separators=(",",":")).encode())))
PY

HTML="$STAGE/spot_v4_web/static/index.html"
JS="$STAGE/spot_v4_web/static/app.js"
CSS="$STAGE/spot_v4_web/static/app.css"
"$PY" - "$HTML" <<'PY'
from pathlib import Path
import sys
html=Path(sys.argv[1]).read_text(encoding="utf-8")
live=html.index("<h2>Live Alert / Signal Notifications</h2>")
focused=html.index("<h2>Focused Positions</h2>")
priority=html.index("<h2>Four Priority Candidates</h2>")
assert live < focused < priority
assert html.count("<h2>Live Alert / Signal Notifications</h2>")==1
assert html.count("<h2>Focused Positions</h2>")==1
assert 'class="alert-focused-grid"' in html
wrapper=html.index('class="alert-focused-grid"')
funnel=html.index('<section class="panel live-funnel-panel"', wrapper)
assert wrapper < live < focused < funnel < priority
assert "/static/app.js?v=fpi8e1" in html
assert "/static/app.css?v=fpi8e1" in html
assert "+ Add Position" in html
assert 'id="focusedPositionTypeHelp"' in html
assert 'id="focusedPositionModeHelp"' in html
assert '<th>Action</th>' in html
assert 'id="focusedPositionEditDialog"' in html
assert 'id="focusedPositionStopDialog"' in html
assert 'id="focusedPositionDetailDialog"' in html
assert 'id="focusedPositionDetailWorkspaceBtn"' in html
assert 'No SELL · No CLOSE ORDER · No SEND TO BE' in html
print("FPI8_ROOT_LAYOUT_CONTRACT=PASS")
PY
grep -Fq -- 'fetch("/api/v2/focused-positions"' "$JS"
grep -Fq -- 'deep_evidence_loaded !== false' "$JS"
grep -Fq -- 'syncFocusedSelectHelp' "$JS"
grep -Fq -- 'focusedPositionModeHelp' "$JS"
grep -Fq -- 'submitFocusedPositionEdit' "$JS"
grep -Fq -- 'submitFocusedPositionStop' "$JS"
grep -Fq -- 'ROTATE_TO_STRONGER_COIN' "$JS"
! grep -Fq -- 'stream.binance.com' "$JS"
grep -Fq -- '.focused-position-panel' "$CSS"
grep -Fq -- '.alert-focused-grid' "$CSS"
grep -Fq -- 'grid-template-columns: repeat(2, minmax(0, 1fr));' "$CSS"
grep -Fq -- '@media (max-width: 980px)' "$CSS"
grep -Fq -- '.focused-field-help::after' "$CSS"
grep -Fq -- '.focused-edit-btn' "$CSS"
grep -Fq -- '.focused-stop-btn' "$CSS"
grep -Fq -- 'overflow-x: hidden;' "$CSS"
grep -Fq -- 'min-width: 0;' "$CSS"
grep -Fq -- '.focused-position-actions' "$CSS"
grep -Fq -- 'flex-direction: column;' "$CSS"
grep -Fq -- 'min-width: 24px;' "$CSS"
! grep -Fq -- 'min-width: 660px;' "$CSS"
! grep -Fq -- 'min-width: 620px;' "$CSS"
grep -Fq -- '.focused-updated-cell' "$CSS"
grep -Fq -- '.focused-updated-date' "$CSS"
grep -Fq -- '.focused-updated-time' "$CSS"
grep -Fq -- 'focusedUpdatedParts' "$JS"
grep -Fq -- 'join(".") + " WIB"' "$JS"
grep -Fq -- 'shadow_ui_state' "$JS"
grep -Fq -- 'SHADOW · WARMING UP' "$JS"
grep -Fq -- 'openFocusedPositionDetailDialog' "$JS"
grep -Fq -- 'payload?.deep_evidence_loaded !== true' "$JS"
grep -Fq -- 'focusedPositionDetailWorkspaceBtn' "$JS"
grep -Fq -- '.focused-detail-sections' "$CSS"
test -f "$STAGE/spot_v4_web/focused_position_detail.py"
"$PY" -m py_compile "$STAGE/spot_v4_web/focused_position_detail.py"
! grep -Fq -- 'badge.textContent = "MONITORING"' "$JS"
grep -Fq -- '.focused-shadow-state' "$CSS"
grep -Fq -- '[data-state="EXTEND"]' "$CSS"
grep -Fq -- '[data-state="EXIT_WARN"]' "$CSS"
test -f "$STAGE/spot_v4_web/focused_position_observer.py"
"$PY" -m py_compile "$STAGE/spot_v4_web/focused_position_observer.py"
test -f "$STAGE/spot_v4_web/focused_position_events.py"
"$PY" -m py_compile "$STAGE/spot_v4_web/focused_position_events.py"
node --check "$JS"
"$PY" -m py_compile "$STAGE/spot_v4_web/app.py" "$STAGE/spot_v4_web/focused_position_store.py"
grep -Fq -- 'FOCUSED POSITION · MANUAL' "$JS"
grep -Fq -- 'FOCUSED_POSITION_EVENT' "$JS"
grep -Fq -- 'return "UI ONLY"' "$JS"
grep -Fq -- '.live-alert-family-focused' "$CSS"
SPOT_V4_FOCUSED_POSITION_ROOT="$STAGE/focused-state" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" - "$STAGE/focused-event-smoke.json" <<'PY_FPI8_EVENT'
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

from spot_v4_web.focused_position_events import record_material_events

path=Path(sys.argv[1])
now=datetime(2026,10,5,13,30,tzinfo=timezone.utc)

def snap(state, when):
    observed=when.isoformat().replace("+00:00","Z")
    row={
        "focused_position_id":"FP-PREFLIGHT-AAAUSDT-1",
        "symbol":"AAAUSDT",
        "position_type":"ACTIVE_MANUAL_POSITION",
        "observed_at":observed,
        "data_quality":"FRESH",
        "internal_state":state,
        "ui_state_shadow":"EXTEND" if state=="SECOND_IGNITION_ACTIVE" else "HOLD",
        "intelligence_summary":state.replace("_"," "),
        "confidence":"MEDIUM",
        "reason_codes":["PREFLIGHT"],
        "shadow_only":True,
        "automatic_promotion":False,
        "recommendation":None,
        "user_visible_action":None,
        "decision_authority":"NONE_CANONICAL",
        "execution_effect":"NONE",
        "ready_mutation":False,
        "paper_mutation":False,
        "canonical_telegram_signal_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
    }
    return {
        "observed_at":observed,
        "rows":[row],
        "shadow_only":True,
        "automatic_promotion":False,
        "decision_authority":"NONE_CANONICAL",
        "execution_effect":"NONE",
        "ready_mutation":False,
        "paper_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
    }

baseline=record_material_events(path,snap("HOLD_HEALTHY",now),now=now)
assert baseline["event_count"]==0
assert baseline["new_event_count"]==0
later=now+timedelta(minutes=1)
transition=record_material_events(path,snap("SECOND_IGNITION_ACTIVE",later),now=later)
assert transition["event_count"]==1
assert transition["new_event_count"]==1
event=transition["rows"][0]
assert event["event_type"]=="FOCUSED_SECOND_IGNITION"
assert event["badge"]=="FOCUSED POSITION · MANUAL"
assert event["telegram"]["action"]=="DISABLED"
assert event["canonical_signal"] is False
assert event["signal_dev_signal"] is False
assert event["ready_mutation"] is False
assert event["paper_mutation"] is False
assert event["canonical_telegram_signal_mutation"] is False
assert event["be_mutation"] is False
assert event["live_order_change"] is False
print("FPI8_EVENT_TRANSITION_PREFLIGHT=PASS")
PY_FPI8_EVENT
rm -f "$STAGE/focused-event-smoke.json"
echo "FPI8_STATIC_AND_COMPILE=PASS"

echo
echo "=== 5. BUILD IMMUTABLE RELEASE ==="
rm -rf "$STAGE/focused-state"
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

cat > "$ROLLBACK" <<EOF2
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
OLD="$OLD"
CURRENT="$CURRENT"
FOCUSED_EVENT_FILE="$FOCUSED_EVENT_FILE"
EVENT_FILE_EXISTED="$EVENT_FILE_EXISTED"
EVENT_BACKUP="$DEPLOY_DIR/live_alert_events.before.json"
[[ -d "\$OLD" ]]
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
systemctl restart fresh-rotation-web.service
if [[ "\$EVENT_FILE_EXISTED" -eq 1 && -f "\$EVENT_BACKUP" ]]; then
  cp -a "\$EVENT_BACKUP" "\$FOCUSED_EVENT_FILE"
else
  rm -f "\$FOCUSED_EVENT_FILE"
fi
for _ in \$(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "\$(readlink -f "\$CURRENT")" == "\$OLD" ]]
echo "ROLLBACK_FPI8_FOCUSED_EVENTS_LIVE_ALERT=PASS"
echo "RESTORED_PRESENTATION=\$OLD"
EOF2
chmod 0700 "$ROLLBACK"

if [[ "$EVENT_FILE_ORPHANED" -eq 1 ]]; then
  rm -f "$FOCUSED_EVENT_FILE"
  echo "PREEXISTING_FPI8_EVENT_RESIDUE_CLEANED=YES"
fi

echo
echo "=== 6. ATOMIC PRESENTATION CUTOVER ==="
CUTOVER_STARTED=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service
wait_health
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl show fresh-rotation-web.service -p Result --value)" == success ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]

echo
echo "=== 7. HTTP / FPI8 ACCEPTANCE ==="
curl -fsS --max-time 10 http://127.0.0.1:8877/ > "$DEPLOY_DIR/index.after.html"
curl -fsS --max-time 10 'http://127.0.0.1:8877/static/app.js?v=fpi8e1' > "$DEPLOY_DIR/app.after.js"
curl -fsS --max-time 10 'http://127.0.0.1:8877/static/app.css?v=fpi8e1' > "$DEPLOY_DIR/app.after.css"

FOCUSED_OBSERVER_READY=0
for _i in $(seq 1 45); do
  if curl -fsS --max-time 10 http://127.0.0.1:8877/api/v2/focused-positions > "$DEPLOY_DIR/focused.after.json"; then
    if "$PY" - "$DEPLOY_DIR/focused.after.json" <<'PY_FOCUSED_WAIT'
import json,sys
x=json.load(open(sys.argv[1]))
rows=x.get("rows") or []
if not rows:
    raise SystemExit(0)
if x.get("intelligence_snapshot_status") != "FRESH":
    raise SystemExit(1)
if any(r.get("intelligence_status") != "SHADOW_FRESH" for r in rows):
    raise SystemExit(1)
raise SystemExit(0)
PY_FOCUSED_WAIT
    then
      FOCUSED_OBSERVER_READY=1
      break
    fi
  fi
  sleep 1
done
[[ "$FOCUSED_OBSERVER_READY" -eq 1 ]]
echo "FOCUSED_COMPACT_OBSERVER_FIRST_CYCLE=PASS"
wait_fpi8_event_store
echo "FPI8_EVENT_STORE_FIRST_CYCLE_READY=PASS"
cp -a "$FOCUSED_EVENT_FILE" "$DEPLOY_DIR/focused-events.after.json"
"$PY" - "$DEPLOY_DIR/focused-events.after.json" "$EVENT_FILE_EXISTED" <<'PY_FPI8_EVENTS'
import json,sys
events=json.load(open(sys.argv[1]))
existed=int(sys.argv[2])
assert events["model"]=="SPOT_V4_FOCUSED_POSITION_EVENT_PROJECTION_SHADOW_V1"
assert events["shadow_only"] is True
assert events["automatic_promotion"] is False
assert events["decision_authority"]=="NONE_CANONICAL"
assert events["execution_effect"]=="NONE"
assert events["telegram_delivery"] is False
assert events["ready_mutation"] is False
assert events["paper_mutation"] is False
assert events["canonical_telegram_signal_mutation"] is False
assert events["be_mutation"] is False
assert events["live_order_change"] is False
if not existed:
    assert events["event_count"]==0
    assert events["new_event_count"]==0
for row in events.get("rows") or []:
    assert row["alert_type"]=="FOCUSED_POSITION_EVENT"
    assert row["badge"]=="FOCUSED POSITION · MANUAL"
    assert row["telegram"]["action"]=="DISABLED"
    assert row["canonical_signal"] is False
    assert row["signal_dev_signal"] is False
print("FPI8_EVENT_STORE_BASELINE=PASS")
print("FPI8_EVENT_COUNT="+str(events.get("event_count")))
PY_FPI8_EVENTS

"$PY" - "$DEPLOY_DIR/focused.after.json" "$DEPLOY_DIR" <<'PY_FPI8_DETAIL'
import json,sys,urllib.parse,urllib.request
focused=json.load(open(sys.argv[1]))
rows=focused.get("rows") or []
if rows:
    fid=str(rows[0]["focused_position_id"])
    url="http://127.0.0.1:8877/api/v2/focused-positions/"+urllib.parse.quote(fid,safe="")
    with urllib.request.urlopen(url,timeout=15) as r:
        detail=json.load(r)
    assert detail["model"]=="SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1"
    assert detail["shadow_only"] is True
    assert detail["automatic_promotion"] is False
    assert detail["deep_evidence_loaded"] is True
    assert detail["raw_candles_returned"] is False
    assert detail["browser_binance_connections"]==0
    assert detail["decision_authority"]=="NONE_CANONICAL"
    assert detail["execution_effect"]=="NONE"
    assert detail["canonical_ready_mutation"] is False
    assert detail["paper_mutation"] is False
    assert detail["canonical_telegram_signal_mutation"] is False
    assert detail["be_mutation"] is False
    assert detail["live_order_change"] is False
    json.dump(detail,open(sys.argv[2]+"/focused-detail.after.json","w"),indent=2)
print("FPI8_LAZY_DETAIL_HTTP=PASS")
PY_FPI8_DETAIL

curl -fsS --max-time 10 'http://127.0.0.1:8877/api/v2/custom-signal/feed?limit=20' > "$DEPLOY_DIR/live-alert.after.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/v3/live-root > "$DEPLOY_DIR/live-root.after.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/latest > "$DEPLOY_DIR/latest.after.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/health > "$DEPLOY_DIR/health.after.json"

"$PY" -   "$DEPLOY_DIR/index.after.html"   "$DEPLOY_DIR/focused.after.json"   "$DEPLOY_DIR/live-alert.before.json"   "$DEPLOY_DIR/live-alert.after.json"   "$DEPLOY_DIR/live-root.before.json"   "$DEPLOY_DIR/live-root.after.json"   "$DEPLOY_DIR/latest.before.json"   "$DEPLOY_DIR/latest.after.json"   "$DEPLOY_DIR/health.after.json" <<'PY'
from pathlib import Path
import json,sys

html=Path(sys.argv[1]).read_text(encoding="utf-8")
focused=json.load(open(sys.argv[2]))
alert_before=json.load(open(sys.argv[3]))
alert_after=json.load(open(sys.argv[4]))
root_before=json.load(open(sys.argv[5]))
root_after=json.load(open(sys.argv[6]))
latest_before=json.load(open(sys.argv[7]))
latest_after=json.load(open(sys.argv[8]))
health=json.load(open(sys.argv[9]))

live=html.index("<h2>Live Alert / Signal Notifications</h2>")
fpos=html.index("<h2>Focused Positions</h2>")
priority=html.index("<h2>Four Priority Candidates</h2>")
assert live < fpos < priority
assert html.count("<h2>Live Alert / Signal Notifications</h2>")==1
assert html.count("<h2>Focused Positions</h2>")==1
assert 'class="alert-focused-grid"' in html
wrapper=html.index('class="alert-focused-grid"')
funnel=html.index('<section class="panel live-funnel-panel"', wrapper)
assert wrapper < live < fpos < funnel < priority
assert "/static/app.js?v=fpi8e1" in html
assert "/static/app.css?v=fpi8e1" in html
assert 'id="focusedPositionTypeHelp"' in html
assert 'id="focusedPositionModeHelp"' in html
assert '<th>Action</th>' in html
assert 'id="focusedPositionEditDialog"' in html
assert 'id="focusedPositionStopDialog"' in html
assert 'id="focusedPositionDetailDialog"' in html
assert 'id="focusedPositionDetailWorkspaceBtn"' in html
assert 'No SELL · No CLOSE ORDER · No SEND TO BE' in html

assert focused["model"]=="SPOT_V4_FOCUSED_POSITION_LIST_V1"
assert focused["decision_authority"]=="MANUAL_ADVISORY"
assert focused["execution_effect"]=="NONE"
assert focused["shadow_only"] is True
assert focused["automatic_promotion"] is False
assert focused["observer_cadence_seconds"] == 60
assert focused["intelligence_snapshot_status"] in {"FRESH", "WARMING_UP"}
if focused.get("active_count"):
    assert focused["intelligence_snapshot_status"] == "FRESH"
    allowed={"HOLD","EXTEND","WATCH","PROTECT","EXIT WARN","EXIT"}
    for row in focused["rows"]:
        assert row["intelligence_status"] == "SHADOW_FRESH"
        assert row["shadow_only"] is True
        assert row["shadow_ui_state"] in allowed
assert focused["deep_evidence_loaded"] is False
assert focused["browser_binance_connections"]==0
assert focused["canonical_ready_mutation"] is False
assert focused["paper_mutation"] is False
assert focused["be_mutation"] is False
assert focused["live_order_change"] is False

assert alert_after.get("model")==alert_before.get("model")
assert alert_after.get("schema_version")==alert_before.get("schema_version")
assert alert_after.get("decision_authority")=="NONE"
assert alert_after.get("execution_effect")=="NONE"
assert alert_after.get("signal_dev_mixed") is False
assert alert_after.get("focused_events_included") is True
assert alert_after.get("focused_event_badge")=="FOCUSED POSITION · MANUAL"
assert alert_after.get("focused_event_telegram_delivery") is False
assert alert_after.get("focused_event_decision_authority")=="NONE_CANONICAL"
assert alert_after.get("focused_event_execution_effect")=="NONE"
assert alert_after.get("focused_event_canonical_signal_mixed") is False
assert alert_after.get("focused_event_signal_dev_mixed") is False
for row in alert_after.get("rows") or []:
    if row.get("alert_type")!="FOCUSED_POSITION_EVENT":
        continue
    assert row.get("badge")=="FOCUSED POSITION · MANUAL"
    assert row.get("telegram",{}).get("action")=="DISABLED"
    assert row.get("canonical_signal") is False
    assert row.get("signal_dev_signal") is False
    assert row.get("decision_authority")=="NONE_CANONICAL"
    assert row.get("execution_effect")=="NONE"

assert root_after["ui"]["root_read_model"]==root_before["ui"]["root_read_model"]
assert root_after["ui"]["decision_authority"]=="NONE"
assert root_after["ui"]["execution_effect"]=="NONE"

assert latest_after["ui"]["model"]==latest_before["ui"]["model"]
assert latest_after["ui"]["decision_authority"]=="NONE"
assert latest_after["ui"]["be_connected"] is False

assert health["decision_authority"]=="NONE"

print("HTTP_FPI8_ACCEPTANCE=PASS")
print("FOCUSED_ACTIVE_COUNT="+str(focused.get("active_count")))
print("OPEN_PAPER_BEFORE="+str(len(latest_before.get("open_positions") or [])))
print("OPEN_PAPER_AFTER="+str(len(latest_after.get("open_positions") or [])))
print("LIVE_ALERT_SCHEMA="+str(alert_after.get("schema_version")))
PY

grep -Fq -- 'fetch("/api/v2/focused-positions"' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'syncFocusedSelectHelp' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'submitFocusedPositionEdit' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'submitFocusedPositionStop' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'ROTATE_TO_STRONGER_COIN' "$DEPLOY_DIR/app.after.js"
! grep -Fq -- 'stream.binance.com' "$DEPLOY_DIR/app.after.js"
grep -Fq -- '.alert-focused-grid' "$DEPLOY_DIR/app.after.css"
grep -Fq -- 'grid-template-columns: repeat(2, minmax(0, 1fr));' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '@media (max-width: 980px)' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-field-help::after' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-edit-btn' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-stop-btn' "$DEPLOY_DIR/app.after.css"
grep -Fq -- 'overflow-x: hidden;' "$DEPLOY_DIR/app.after.css"
grep -Fq -- 'min-width: 0;' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-position-actions' "$DEPLOY_DIR/app.after.css"
grep -Fq -- 'flex-direction: column;' "$DEPLOY_DIR/app.after.css"
grep -Fq -- 'min-width: 24px;' "$DEPLOY_DIR/app.after.css"
! grep -Fq -- 'min-width: 660px;' "$DEPLOY_DIR/app.after.css"
! grep -Fq -- 'min-width: 620px;' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-updated-cell' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-updated-date' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.focused-updated-time' "$DEPLOY_DIR/app.after.css"
grep -Fq -- 'focusedUpdatedParts' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'join(".") + " WIB"' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'shadow_ui_state' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'SHADOW · WARMING UP' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'FOCUSED POSITION · MANUAL' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'FOCUSED_POSITION_EVENT' "$DEPLOY_DIR/app.after.js"
grep -Fq -- 'return "UI ONLY"' "$DEPLOY_DIR/app.after.js"
! grep -Fq -- 'badge.textContent = "MONITORING"' "$DEPLOY_DIR/app.after.js"
grep -Fq -- '.focused-shadow-state' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '.live-alert-family-focused' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '[data-state="EXTEND"]' "$DEPLOY_DIR/app.after.css"
grep -Fq -- '[data-state="EXIT_WARN"]' "$DEPLOY_DIR/app.after.css"

echo
echo "=== 8. FINAL SAFETY / PARITY ==="
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-canonical-signal-dev-paper-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
if [[ -n "$OLD_CUSTOM" ]]; then
  [[ "$(readlink -f "$CUSTOM_CURRENT")" == "$OLD_CUSTOM" ]]
fi
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]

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
echo "ROLLBACK_SCRIPT=$ROLLBACK"
echo "FRESH_ROTATION_WEB_RESTART=YES"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "CUSTOM_SIGNAL_RESTART=NO"
echo "MI_RESTART=NO"
echo "BE_TIMERS_ENABLED=0"
echo "BROWSER_BINANCE_CONNECTIONS=0"
echo "DEEP_FPI_INITIAL_LOAD=NO"
echo "FOCUSED_EVENT_PROJECTION=SHADOW_UI_ONLY"
echo "FOCUSED_EVENT_BADGE=FOCUSED POSITION · MANUAL"
echo "FOCUSED_EVENT_TELEGRAM_DELIVERY=NO"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "CANONICAL_TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "FINAL_STATUS=PASS_FPI8_FOCUSED_EVENTS_LIVE_ALERT_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER_STARTED=0
trap - ERR INT TERM
