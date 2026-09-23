#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>" >&2
  exit 77
fi

SOURCE_SHA="${1:-}"
if [[ ! "$SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "EXACT_GIT_SHA_REQUIRED" >&2
  exit 78
fi

ROOT="/home/coin_screener_v4_0_0_rc1_1"
APP="$ROOT/app"
PY="$ROOT/.venv/bin/python"
CLEANUP="$APP/scripts/spot_v4_phase9e0_telegram_legacy_cleanup_v1.py"
ROUTE="$ROOT/research/spot_v4_signal_dev_paper_v1/telegram/route.json"
ENV0="$ROOT/.env"
ENV1="$APP/.env"
ENV2="/etc/spot-v4-major-mover-telegram-v1.env"
INITIAL_STATE="$ROOT/paper/telegram_initial_detection_v1.json"
LEGACY_ROOT="/home/market-intelligence-research/fresh_rotation_signal_dev_runtime"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEPLOY_DIR="$ROOT/research/sentinelx/deployments/SPOT_V4_PHASE9E0_TELEGRAM_CLEANUP-$STAMP"
ARCHIVE="$DEPLOY_DIR/archive"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"

mkdir -p "$ARCHIVE"
exec > >(tee -a "$RECEIPT") 2>&1

TIMER_WAS_ENABLED=0
if [[ "$(systemctl is-enabled spot-v4-canonical-signal-dev-paper-v1.timer 2>/dev/null || true)" == "enabled" ]]; then
  TIMER_WAS_ENABLED=1
fi

restore_timer() {
  local rc=$?
  trap - EXIT
  systemctl stop spot-v4-canonical-signal-dev-paper-v1.service >/dev/null 2>&1 || true
  if [[ "$TIMER_WAS_ENABLED" -eq 1 ]]; then
    systemctl enable --now spot-v4-canonical-signal-dev-paper-v1.timer >/dev/null 2>&1 || true
  fi
  if [[ "$rc" -ne 0 ]]; then
    echo "FINAL_STATUS=FAIL_PHASE9E0_CLEANUP"
    echo "RC=$rc"
    echo "SOURCE_SHA=$SOURCE_SHA"
    echo "DEPLOY_DIR=$DEPLOY_DIR"
    echo "NOTE=Canonical Signal Dev timer restored; inspect receipt before retry."
  fi
  exit "$rc"
}
trap restore_timer EXIT

echo "SPOT_V4_PHASE9E0_TELEGRAM_LEGACY_CLEANUP_V1"
echo "SOURCE_SHA=$SOURCE_SHA"
echo "STARTED_AT=$STAMP"
echo "CHANGE_TYPE=TELEGRAM_TRANSPORT_AND_HISTORY_CLEANUP"
echo "BS_DECISION_CHANGE=NO"
echo "CANONICAL_READY_CHANGE=NO"
echo "SIGNAL_DEV_LIFECYCLE_CHANGE=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"

echo
echo "=== 1. SOURCE / CONTROL-PLANE PREFLIGHT ==="
[[ -f "$CLEANUP" ]]
[[ -f "$ROUTE" ]]
[[ -x "$PY" ]]
systemctl is-active --quiet spot-v4-unified-bs-v1.timer
systemctl is-active --quiet spot-v4-canonical-signal-dev-paper-v1.timer
! systemctl is-active --quiet fresh-rotation-top10.timer
! systemctl is-active --quiet fresh-rotation-signal-dev.timer

ROOT_SPOT_CRON="$(crontab -l 2>/dev/null | grep -E '# SPOT_V4_|spot_v4_|spot-v4-' || true)"
SENTINELX_SPOT_CRON="$(crontab -u sentinelx -l 2>/dev/null | grep -E '# SPOT_V4_|spot_v4_|spot-v4-' || true)"
[[ -z "$ROOT_SPOT_CRON" ]]
[[ -z "$SENTINELX_SPOT_CRON" ]]

BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]

OLD_THREAD="$("$PY" - "$ROUTE" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d.get("generic_general_fallback") is False
thread=int(d.get("message_thread_id") or 0)
assert thread > 1
print(thread)
PY
)"
echo "CANONICAL_SIGNAL_DEV_ROUTE=PASS"
echo "GENERAL_FALLBACK=FORBIDDEN"
echo "LEGACY_SCHEDULERS=INACTIVE"
echo "BE_TIMERS_ENABLED=0"

echo
echo "=== 2. PAUSE CANONICAL SIGNAL DEV CONSUMER ==="
systemctl disable --now spot-v4-canonical-signal-dev-paper-v1.timer
systemctl stop spot-v4-canonical-signal-dev-paper-v1.service >/dev/null 2>&1 || true
echo "SIGNAL_DEV_TIMER_PAUSED=YES"

echo
echo "=== 3. TELEGRAM ADMIN / ROUTE PREFLIGHT ==="
ARGS=(
  --route "$ROUTE"
  --archive-dir "$ARCHIVE"
  --expected-old-signal-thread "$OLD_THREAD"
  --initial-detection-state "$INITIAL_STATE"
)
[[ -f "$ENV0" ]] && ARGS+=(--env-file "$ENV0")
[[ -f "$ENV1" ]] && ARGS+=(--env-file "$ENV1")
[[ -f "$ENV2" ]] && ARGS+=(--env-file "$ENV2")
"$PY" "$CLEANUP" "${ARGS[@]}"
echo "TELEGRAM_PREFLIGHT=PASS"

echo
echo "=== 4. CLEAN-SLATE SIGNAL DEV + LEGACY TOPIC DELETE ==="
"$PY" "$CLEANUP" "${ARGS[@]}" --apply
echo "TELEGRAM_CLEANUP_APPLY=PASS"

echo
echo "=== 5. MARK LEGACY LOCAL RUNTIME RETIRED ==="
mkdir -p "$LEGACY_ROOT"
"$PY" - "$LEGACY_ROOT/RETIRED_PHASE9E0.json" "$SOURCE_SHA" "$ARCHIVE" <<'PY'
import json,os,sys,tempfile
from datetime import UTC, datetime
from pathlib import Path
p=Path(sys.argv[1])
payload={
  "model":"LEGACY_SIGNAL_DEV_V1_RETIREMENT",
  "retired_at":datetime.now(UTC).isoformat().replace("+00:00","Z"),
  "source_sha":sys.argv[2],
  "telegram_public_authority":False,
  "scheduler_active":False,
  "historical_state_preserved":True,
  "archive_dir":sys.argv[3],
  "replacement":"SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1",
}
p.parent.mkdir(parents=True,exist_ok=True)
fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".retired.",text=True)
with os.fdopen(fd,"w") as h:
    json.dump(payload,h,indent=2,sort_keys=True); h.write("\n")
os.replace(tmp,p)
os.chmod(p,0o644)
PY
echo "LEGACY_LOCAL_RUNTIME_MARKED_RETIRED=YES"

echo
echo "=== 6. FIRST CANONICAL SIGNAL DEV CYCLE ON NEW TOPIC ==="
systemctl start spot-v4-canonical-signal-dev-paper-v1.service
[[ "$(systemctl show spot-v4-canonical-signal-dev-paper-v1.service -p Result --value)" == "success" ]]
[[ "$(systemctl show spot-v4-canonical-signal-dev-paper-v1.service -p ExecMainStatus --value)" == "0" ]]

"$PY" - "$ROUTE" "$OLD_THREAD" "$ROOT/research/spot_v4_signal_dev_paper_v1/latest_summary.json" <<'PY'
import json,sys
route=json.load(open(sys.argv[1]))
old=int(sys.argv[2])
summary=json.load(open(sys.argv[3]))
new=int(route.get("message_thread_id") or 0)
assert new > 1 and new != old
assert route.get("topic_name") == "Signal Dev"
assert route.get("source") == "PHASE9E0_CLEAN_SLATE_SIGNAL_DEV_ROUTE"
assert route.get("generic_general_fallback") is False
assert summary.get("decision_owner") == "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
assert summary.get("be_mutation") is False
assert summary.get("live_order_change") is False
print("NEW_SIGNAL_DEV_ROUTE=PASS")
print("SIGNAL_DEV_FIRST_CYCLE=PASS")
print("RETROACTIVE_ADMISSION="+str(summary.get("retroactive_admission")))
print("SIGNAL_DEV_STATUS="+str(summary.get("status")))
PY

echo
echo "=== 7. RESTORE TIMER / FINAL BOUNDARY ==="
systemctl enable --now spot-v4-canonical-signal-dev-paper-v1.timer
systemctl is-active --quiet spot-v4-canonical-signal-dev-paper-v1.timer
systemctl is-active --quiet spot-v4-unified-bs-v1.timer
! systemctl is-active --quiet fresh-rotation-top10.timer
! systemctl is-active --quiet fresh-rotation-signal-dev.timer

BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]

echo "UNIFIED_BS_TIMER=UNCHANGED_ACTIVE"
echo "CANONICAL_SIGNAL_DEV_TIMER=ACTIVE"
echo "DETEKSI_AWAL=RETIRED"
echo "PEMANTAUAN_AWAL=RETIRED"
echo "OLD_SIGNAL_DEV_TOPIC=RETIRED"
echo "GENERAL_FALLBACK=FORBIDDEN"
echo "BE_TIMERS_ENABLED=0"
echo "LIVE_ORDER_CHANGE=NO"
echo "ARCHIVE_DIR=$ARCHIVE"
echo "DEPLOYMENT_RECEIPT=$RECEIPT"
echo "FINAL_STATUS=PASS_PHASE9E0_TELEGRAM_LEGACY_CLEANUP"

trap - EXIT
