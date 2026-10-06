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
OBS_FILE="$FOCUSED_ROOT/intelligence_latest.json"
DEMAND_FILE="$FOCUSED_ROOT/mi_demand_latest.json"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%.8s' "$SHA")"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_FASTAPI_LIFESPAN_V1-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_fastapi_lifespan_v1-$SHORT-$STAMP"
OLD="$(readlink -f "$CURRENT" || true)"
CUTOVER_STARTED=0
START_EPOCH="$(date +%s)"
OBS_MTIME_BEFORE="$("$PY" - "$OBS_FILE" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
print(p.stat().st_mtime_ns if p.exists() else 0)
PY
)"

mkdir -p "$DEPLOY_DIR"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

wait_health() {
  for _ in $(seq 1 45); do
    curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  echo
  echo "=== AUTO ROLLBACK ==="
  if [[ "$CUTOVER_STARTED" -eq 1 && -n "$OLD" && -d "$OLD" ]]; then
    ln -sfn "$OLD" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service || true
    wait_health || true
    echo "FINAL_STATUS=FAIL_FASTAPI_LIFESPAN_V1_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD"
  else
    echo "FINAL_STATUS=FAIL_FASTAPI_LIFESPAN_V1_PRECUTOVER_NO_RUNTIME_CHANGE"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_FASTAPI_LIFESPAN_V1_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "SOURCE_REPO=$REPO"
echo "OLD_PRESENTATION=$OLD"
echo "NEW_PRESENTATION=$RELEASE"
echo "CHANGE_TYPE=WEB_LIFECYCLE_MAINTENANCE"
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
SCRIPT_REL=deploy/fastapi_lifespan_v1/cutover.sh
GUARD_REL=deploy/fastapi_lifespan_v1/provenance_guard.py
EXPECTED_SCRIPT_BLOB="$(git -C "$REPO" rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL_SCRIPT_BLOB="$(git -C "$REPO" hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
EXPECTED_GUARD_BLOB="$(git -C "$REPO" rev-parse "$SHA:$GUARD_REL")"
ACTUAL_GUARD_BLOB="$(git -C "$REPO" hash-object "$REPO/$GUARD_REL")"
[[ "$EXPECTED_GUARD_BLOB" == "$ACTUAL_GUARD_BLOB" ]]
"$PY" "$REPO/$GUARD_REL" \
  --repo "$REPO" \
  --sha "$SHA" \
  --current-ref origin/main \
  --scope-tree spot_v4_web \
  --required-path "$SCRIPT_REL" \
  --required-path "$GUARD_REL"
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

echo
echo "=== 3. FINAL PREDEPLOY REGRESSION ==="
find "$REPO/tests" -maxdepth 1 -type f \
  \( -name 'test_spot_v4_focused*.py' \
     -o -name 'test_spot_v4_fpi6_focused_store_systemd_write_v1.py' \
     -o -name 'test_spot_v4_wof6_cutover_v1.py' \
     -o -name 'test_spot_v4_fastapi_lifespan_v1.py' \) \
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
echo "=== 5. LIFESPAN PREFLIGHT ==="
APP="$STAGE/spot_v4_web/app.py"
grep -Fq -- 'from contextlib import asynccontextmanager' "$APP"
grep -Fq -- 'lifespan=_app_lifespan' "$APP"
! grep -Fq -- '@app.on_event("startup")' "$APP"
! grep -Fq -- '@app.on_event("shutdown")' "$APP"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE:/home/market-intelligence-research/fresh-rotation-ui-venv/lib/python3.14/site-packages" \
  "$PY" -W error::DeprecationWarning - <<'PY'
import spot_v4_web.app as app_module
assert app_module.app.router.lifespan_context is app_module._app_lifespan
print("FASTAPI_LIFESPAN_IMPORT_WITH_DEPRECATION_ERROR_FILTER=PASS")
PY
"$PY" -m py_compile "$STAGE/spot_v4_web/app.py"
echo "FASTAPI_ON_EVENT_DECORATORS=0"
echo "FASTAPI_LIFESPAN_PREFLIGHT=PASS"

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

cat > "$ROLLBACK" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
OLD="$OLD"
CURRENT="$CURRENT"
[[ -d "\$OLD" ]]
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
systemctl restart fresh-rotation-web.service
for _ in \$(seq 1 45); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "\$(readlink -f "\$CURRENT")" == "\$OLD" ]]
echo "ROLLBACK_FASTAPI_LIFESPAN_V1=PASS"
echo "RESTORED_PRESENTATION=\$OLD"
EOF
chmod 0700 "$ROLLBACK"

echo
echo "=== 7. ATOMIC PRESENTATION CUTOVER ==="
CUTOVER_STARTED=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service
wait_health
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl show fresh-rotation-web.service -p Result --value)" == success ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
echo "FRESH_ROTATION_WEB_RESTART=PASS"

echo
echo "=== 8. NATURAL LIFESPAN / OBSERVER ACCEPTANCE ==="
OBSERVER_READY=0
for _ in $(seq 1 60); do
  AFTER="$("$PY" - "$OBS_FILE" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
print(p.stat().st_mtime_ns if p.exists() else 0)
PY
)"
  if [[ "$AFTER" -gt "$OBS_MTIME_BEFORE" ]]; then
    OBSERVER_READY=1
    break
  fi
  sleep 1
done
[[ "$OBSERVER_READY" -eq 1 ]]
echo "FOCUSED_OBSERVER_POST_LIFESPAN_CYCLE=PASS"

curl -fsS --max-time 10 http://127.0.0.1:8877/api/v2/focused-positions > "$DEPLOY_DIR/focused.after.json"
"$PY" - "$DEPLOY_DIR/focused.after.json" "$DEMAND_FILE" <<'PY'
import json,sys
focused=json.load(open(sys.argv[1]))
assert focused["intelligence_snapshot_status"]=="FRESH"
assert focused["decision_authority"]=="MANUAL_ADVISORY"
assert focused["execution_effect"]=="NONE"

demand=json.load(open(sys.argv[2]))
assert demand["model"]=="SPOT_V4_FOCUSED_POSITION_DEMAND_V1"
assert demand["decision_authority"]=="NONE"
assert demand["execution_effect"]=="NONE"
assert demand["ready_mutation"] is False
assert demand["paper_mutation"] is False
assert demand["be_mutation"] is False
assert demand["live_order_change"] is False
print("WOF4_DEMAND_POST_LIFESPAN=PASS")
print("FOCUSED_ACTIVE_COUNT="+str(focused.get("active_count")))
PY

echo
echo "=== 9. HTTP / WARNING ACCEPTANCE ==="
curl -fsS --max-time 10 http://127.0.0.1:8877/health > "$DEPLOY_DIR/health.after.json"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/latest > "$DEPLOY_DIR/latest.after.json"
"$PY" - "$DEPLOY_DIR/health.after.json" "$DEPLOY_DIR/latest.after.json" <<'PY'
import json,sys
health=json.load(open(sys.argv[1]))
latest=json.load(open(sys.argv[2]))
assert health["status"]=="FRESH"
assert health["decision_authority"]=="NONE"
assert latest["ui"]["decision_authority"]=="NONE"
assert latest["ui"]["be_connected"] is False
print("FASTAPI_LIFESPAN_HTTP_ACCEPTANCE=PASS")
PY

journalctl -u fresh-rotation-web.service --since "@$START_EPOCH" --no-pager -o cat > "$DEPLOY_DIR/fresh-rotation-web.after.log" || true
! grep -Fq -- 'on_event is deprecated' "$DEPLOY_DIR/fresh-rotation-web.after.log"
! grep -Fq -- 'DeprecationWarning' "$DEPLOY_DIR/fresh-rotation-web.after.log"
echo "FASTAPI_ON_EVENT_DEPRECATION_WARNING=0"

echo
echo "=== 10. FINAL SAFETY / SOURCE PARITY ==="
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
echo "MI_ACTIVE_AFTER=$MI_ACTIVE_AFTER"
echo "MI_ENABLED_AFTER=$MI_ENABLED_AFTER"
echo "BE_TIMERS_ENABLED=0"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "CANONICAL_TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "FINAL_STATUS=PASS_FASTAPI_LIFESPAN_V1_EXACT_SHA_CUTOVER"

rm -rf "$STAGE"
CUTOVER_STARTED=0
trap - ERR INT TERM
