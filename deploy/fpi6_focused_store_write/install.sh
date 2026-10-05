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

REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=safe.directory
export GIT_CONFIG_VALUE_0="$REPO"

[[ "$(git -C "$REPO" rev-parse --show-toplevel)" == "$REPO" ]]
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

git -C "$REPO" fetch origin main
[[ "$(git -C "$REPO" rev-parse origin/main)" == "$SHA" ]] || {
  echo "SOURCE_NOT_CURRENT_MAIN"
  exit 80
}

SCRIPT_REL=deploy/fpi6_focused_store_write/install.sh
CONF_REL=deploy/spot-v4-focused-position-web-write.conf
[[ "$(git -C "$REPO" rev-parse "$SHA:$SCRIPT_REL")" == "$(git -C "$REPO" hash-object "$0")" ]] || {
  echo "INSTALL_SCRIPT_PROVENANCE_FAIL"
  exit 80
}

BASE=/home/coin_screener_v4_0_0_rc1_1
FOCUSED_ROOT="$BASE/research/spot_v4_focused_position_intelligence_v1"
DROPIN_DIR=/etc/systemd/system/fresh-rotation-web.service.d
DROPIN="$DROPIN_DIR/97-focused-position-write.conf"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%.8s' "$SHA")"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_FPI6_FOCUSED_STORE_WRITE-${SHORT}-${STAMP}"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK="$DEPLOY_DIR/rollback.sh"
BACKUP="$DEPLOY_DIR/97-focused-position-write.conf.before"
TMP_CONF="$DEPLOY_DIR/97-focused-position-write.conf.stage"
OLD_EXISTS=0
CUTOVER_STARTED=0

mkdir -p "$DEPLOY_DIR"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$CUTOVER_STARTED" -eq 1 ]]; then
    if [[ "$OLD_EXISTS" -eq 1 ]]; then
      install -m 0644 "$BACKUP" "$DROPIN"
    else
      rm -f "$DROPIN"
    fi
    systemctl daemon-reload || true
    systemctl restart fresh-rotation-web.service || true
  fi
  echo "FINAL_STATUS=FAIL_FPI6_FOCUSED_STORE_WRITE"
  echo "FAILED_RC=$rc"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_FPI6_FOCUSED_STORE_SYSTEMD_WRITE"
echo "DEPLOY_SHA=$SHA"
echo "SOURCE_REPO=$REPO"
echo "FOCUSED_ROOT=$FOCUSED_ROOT"
echo "DROPIN=$DROPIN"
echo "CHANGE_TYPE=SYSTEMD_WRITE_PATH_HOTFIX"
echo "READY_CHANGE=NO"
echo "PAPER_CHANGE=NO"
echo "CANONICAL_TELEGRAM_CHANGE=NO"
echo "BE_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"

echo
echo "=== 1. EXACT SHA / SOURCE ==="
git -C "$REPO" cat-file -e "$SHA^{commit}"
git -C "$REPO" show "$SHA:$CONF_REL" > "$TMP_CONF"
[[ "$(git -C "$REPO" show "$SHA:$CONF_REL" | sha256sum | awk '{print $1}')" == "$(sha256sum "$TMP_CONF" | awk '{print $1}')" ]]
echo "DROPIN_SOURCE_PARITY=PASS"

echo
echo "=== 2. PRECHANGE SAFETY ==="
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
echo "BE_TIMERS_ENABLED=0"

mkdir -p "$FOCUSED_ROOT"
chown root:root "$FOCUSED_ROOT"
chmod 0755 "$FOCUSED_ROOT"

if [[ -f "$DROPIN" ]]; then
  cp -a "$DROPIN" "$BACKUP"
  OLD_EXISTS=1
fi

cat > "$ROLLBACK" <<EOF2
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
DROPIN="$DROPIN"
BACKUP="$BACKUP"
OLD_EXISTS="$OLD_EXISTS"
if [[ "\$OLD_EXISTS" -eq 1 ]]; then
  install -m 0644 "\$BACKUP" "\$DROPIN"
else
  rm -f "\$DROPIN"
fi
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
systemctl is-active fresh-rotation-web.service
echo "ROLLBACK_FPI6_FOCUSED_STORE_WRITE=PASS"
EOF2
chmod 0700 "$ROLLBACK"

echo
echo "=== 3. INSTALL DROP-IN ==="
CUTOVER_STARTED=1
mkdir -p "$DROPIN_DIR"
install -m 0644 "$TMP_CONF" "$DROPIN"
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
sleep 2
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl show fresh-rotation-web.service -p Result --value)" == success ]]

echo
echo "=== 4. SYSTEMD SANDBOX ACCEPTANCE ==="
RW="$(systemctl show fresh-rotation-web.service -p ReadWritePaths --value)"
echo "READ_WRITE_PATHS=$RW"
[[ "$RW" == *"/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_custom_signal_v1/intake"* ]]
[[ "$RW" == *"$FOCUSED_ROOT"* ]]

PID="$(systemctl show fresh-rotation-web.service -p MainPID --value)"
[[ "$PID" =~ ^[0-9]+$ && "$PID" -gt 1 ]]
PROBE="$FOCUSED_ROOT/.fpi6-systemd-write-probe"
nsenter -t "$PID" -m -- /bin/bash -c "set -e; printf 'ok\n' > '$PROBE'; test -s '$PROBE'; rm -f '$PROBE'"
echo "SERVICE_NAMESPACE_WRITE_PROBE=PASS"

echo
echo "=== 5. API / SAFETY ACCEPTANCE ==="
curl -fsS --max-time 10 http://127.0.0.1:8877/api/v2/focused-positions > "$DEPLOY_DIR/focused.after.json"
python3 - "$DEPLOY_DIR/focused.after.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert x["model"]=="SPOT_V4_FOCUSED_POSITION_LIST_V1"
assert x["decision_authority"]=="MANUAL_ADVISORY"
assert x["execution_effect"]=="NONE"
assert x["canonical_ready_mutation"] is False
assert x["paper_mutation"] is False
assert x["be_mutation"] is False
assert x["live_order_change"] is False
print("FOCUSED_API_READ=PASS")
PY

[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]

echo "WEB_RESTART=YES"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "CUSTOM_SIGNAL_RESTART=NO"
echo "MI_RESTART=NO"
echo "BE_TIMERS_ENABLED=0"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "CANONICAL_TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "ROLLBACK_SCRIPT=$ROLLBACK"
echo "FINAL_STATUS=PASS_FPI6_FOCUSED_STORE_SYSTEMD_WRITE"

CUTOVER_STARTED=0
trap - ERR INT TERM
