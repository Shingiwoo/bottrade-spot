#!/usr/bin/env bash
set -Eeuo pipefail

EXPECTED_SHA="${1:-}"
[[ -n "$EXPECTED_SHA" ]] || { echo "USAGE=$0 <exact-merged-git-sha>" >&2; exit 64; }
[[ "$(id -u)" -eq 0 ]] || { echo "DEPLOY_FATAL=ROOT_REQUIRED" >&2; exit 77; }

ROOT="$(git rev-parse --show-toplevel)"
HEAD="$(git -C "$ROOT" rev-parse HEAD)"
[[ "$HEAD" == "$EXPECTED_SHA" ]] || {
  echo "DEPLOY_FATAL=EXACT_SHA_MISMATCH HEAD=$HEAD EXPECTED=$EXPECTED_SHA" >&2
  exit 2
}

RUNTIME="/home/coin_screener_v4_0_0_rc1_1"
APP="$RUNTIME/app"
STATE="$RUNTIME/research/spot_v4_multi_strategy_paper_v1"
EVIDENCE="$RUNTIME/research/spot_v4_sop_telegram_report_v1"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${EXPECTED_SHA:0:12}"
BACKUP="/mnt/spot/ext/backups/spot_v4_sop_tg_report_v1/${STAMP}-${SHORT}"
RECEIPT="$EVIDENCE/deployments/${STAMP}-${SHORT}.receipt.txt"
REPORT_STATE="$RUNTIME/research/spot_v4_signal_performance_report_v1"
PY="$RUNTIME/.venv/bin/python"

mkdir -p "$BACKUP/runtime" "$BACKUP/systemd" "$EVIDENCE/deployments"
install -d -m 0775 "$REPORT_STATE"

FILES=(
  "screener_v33/spot_v4/sop_analysis_packet_v1_2.py"
  "screener_v33/spot_v4/telegram_presentation_v2.py"
  "screener_v33/spot_v4/signal_performance_report_v1.py"
  "screener_v33/spot_v4/telegram_signal_lifecycle_v3.py"
  "screener_v33/spot_v4/telegram_public_episode_v1.py"
  "scripts/spot_v4_sop_analysis_packet_v1_2.py"
  "scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v3.py"
  "scripts/spot_v4_signal_performance_report_v1.py"
)

for f in "${FILES[@]}"; do
  [[ -f "$ROOT/$f" ]] || { echo "DEPLOY_FATAL=SOURCE_MISSING:$f" >&2; exit 2; }
done

"$PY" -B -m py_compile   "$ROOT/screener_v33/spot_v4/sop_analysis_packet_v1_2.py"   "$ROOT/screener_v33/spot_v4/telegram_presentation_v2.py"   "$ROOT/screener_v33/spot_v4/signal_performance_report_v1.py"   "$ROOT/screener_v33/spot_v4/telegram_signal_lifecycle_v3.py"   "$ROOT/screener_v33/spot_v4/telegram_public_episode_v1.py"   "$ROOT/scripts/spot_v4_sop_analysis_packet_v1_2.py"   "$ROOT/scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v3.py"   "$ROOT/scripts/spot_v4_signal_performance_report_v1.py"

# Back up exact runtime files. Missing files are recorded explicitly.
: >"$BACKUP/runtime_manifest.tsv"
for f in "${FILES[@]}"; do
  dest="$APP/$f"
  if [[ -f "$dest" ]]; then
    mkdir -p "$BACKUP/runtime/$(dirname "$f")"
    cp -a "$dest" "$BACKUP/runtime/$f"
    printf '%s\tEXISTED\n' "$f" >>"$BACKUP/runtime_manifest.tsv"
  else
    printf '%s\tMISSING\n' "$f" >>"$BACKUP/runtime_manifest.tsv"
  fi
done

for unit in   spot-v4-multi-strategy-paper-v1.service   spot-v4-major-mover-telegram-v1.service   spot-v4-major-mover-telegram-v1.timer   spot-v4-signal-performance-report-v1.service   spot-v4-signal-performance-report-v1.timer
do
  if [[ -f "/etc/systemd/system/$unit" ]]; then
    cp -a "/etc/systemd/system/$unit" "$BACKUP/systemd/$unit"
  fi
done

if [[ -f "$STATE/telegram_presentation_v2_activation.json" ]]; then
  cp -a "$STATE/telegram_presentation_v2_activation.json" "$BACKUP/telegram_presentation_v2_activation.json"
fi

# Install reviewed source bytes.
for f in "${FILES[@]}"; do
  mkdir -p "$APP/$(dirname "$f")"
  mode=0644
  [[ "$f" == scripts/* ]] && mode=0755
  install -m "$mode" "$ROOT/$f" "$APP/$f"
done

# Activation boundary: no historical mass rewrite.
CUTOVER_AT="$("$PY" - <<'PY'
from datetime import datetime, timezone
print(datetime.now(timezone.utc).isoformat().replace("+00:00","Z"))
PY
)"
cat >"$STATE/telegram_presentation_v2_activation.json.tmp" <<EOF
{
  "model": "SPOT_V4_TELEGRAM_PRESENTATION_V2_ACTIVATION",
  "schema_version": "1.0.0",
  "cutover_at": "$CUTOVER_AT",
  "deploy_sha": "$EXPECTED_SHA",
  "bootstrap_no_backfill": true,
  "pre_cutover_episode_policy": "NOOP_UNLESS_POST_CUTOVER_MATERIAL_EVENT"
}
EOF
chmod 0644 "$STATE/telegram_presentation_v2_activation.json.tmp"
mv -f "$STATE/telegram_presentation_v2_activation.json.tmp" "$STATE/telegram_presentation_v2_activation.json"

install -m 0644 "$ROOT/ops/systemd/spot-v4-multi-strategy-paper-v1.service"   /etc/systemd/system/spot-v4-multi-strategy-paper-v1.service
install -m 0644 "$ROOT/ops/systemd/spot-v4-signal-performance-report-v1.service"   /etc/systemd/system/spot-v4-signal-performance-report-v1.service
install -m 0644 "$ROOT/ops/systemd/spot-v4-signal-performance-report-v1.timer"   /etc/systemd/system/spot-v4-signal-performance-report-v1.timer

# Retire only the public Major Mover delivery timer. The new report dispatcher
# continues its internal research pass with telegram_enabled=False.
systemctl disable --now spot-v4-major-mover-telegram-v1.timer >/dev/null 2>&1 || true
systemctl stop spot-v4-major-mover-telegram-v1.service >/dev/null 2>&1 || true

systemctl daemon-reload
systemctl enable --now spot-v4-signal-performance-report-v1.timer >/dev/null

# Verify exact runtime source parity.
PARITY=PASS
: >"$BACKUP/runtime_hashes.tsv"
for f in "${FILES[@]}"; do
  src_sha="$(sha256sum "$ROOT/$f" | awk '{print $1}')"
  dst_sha="$(sha256sum "$APP/$f" | awk '{print $1}')"
  printf '%s\t%s\t%s\n' "$f" "$src_sha" "$dst_sha" >>"$BACKUP/runtime_hashes.tsv"
  [[ "$src_sha" == "$dst_sha" ]] || PARITY=FAIL
done
[[ "$PARITY" == PASS ]] || { echo "DEPLOY_FATAL=RUNTIME_PARITY_FAIL" >&2; exit 3; }

OLD_TIMER_ACTIVE="$(systemctl is-active spot-v4-major-mover-telegram-v1.timer 2>/dev/null || true)"
OLD_TIMER_ENABLED="$(systemctl is-enabled spot-v4-major-mover-telegram-v1.timer 2>/dev/null || true)"
REPORT_TIMER_ACTIVE="$(systemctl is-active spot-v4-signal-performance-report-v1.timer 2>/dev/null || true)"
REPORT_TIMER_ENABLED="$(systemctl is-enabled spot-v4-signal-performance-report-v1.timer 2>/dev/null || true)"
SPOT_TIMER_COUNT="$(systemctl list-timers --all --no-legend --no-pager | grep -c 'spot-v4-' || true)"
SOP_TIMER_COUNT="$(systemctl list-timers --all --no-legend --no-pager | grep -Ec 'sop-analysis|sop_analysis' || true)"

cat >"$RECEIPT" <<EOF
SPOT_V4_SOP_TELEGRAM_REPORT_V1_DEPLOYMENT
DEPLOYED_AT=$STAMP
DEPLOY_GIT_SHA=$EXPECTED_SHA
CUTOVER_AT=$CUTOVER_AT
BACKUP=$BACKUP
RUNTIME_HASH_PARITY=$PARITY

SOP_ANALYSIS_PACKET_V1_2=DEPLOYED
TELEGRAM_PRESENTATION_V2=DEPLOYED
TELEGRAM_SIGNAL_LIFECYCLE_V3=DEPLOYED
SIGNAL_PERFORMANCE_REPORT_V1=DEPLOYED

PUBLIC_EPISODE=FIRST_PUBLICATION_WINS
ONE_PUBLIC_EPISODE_ONE_MESSAGE=YES
TP_UPDATE_NEW_MESSAGE=FORBIDDEN
BOOTSTRAP_NO_BACKFILL=YES

MAJOR_MOVER_INTERNAL_RESEARCH=PRESERVED
MAJOR_MOVER_PUBLIC_TELEGRAM=RETIRED
OLD_MAJOR_MOVER_TIMER_ACTIVE=$OLD_TIMER_ACTIVE
OLD_MAJOR_MOVER_TIMER_ENABLED=$OLD_TIMER_ENABLED
REPORT_TIMER_ACTIVE=$REPORT_TIMER_ACTIVE
REPORT_TIMER_ENABLED=$REPORT_TIMER_ENABLED
SPOT_TIMER_COUNT=$SPOT_TIMER_COUNT
SOP_TIMER_COUNT=$SOP_TIMER_COUNT

STRATEGY_CHANGE=NO
ENTRY_CHANGE=NO
TARGET_POLICY_CHANGE=NO
READY_CHANGE=NO
P3_PROMOTION=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
EOF
chmod 0644 "$RECEIPT"

printf '%s\n'   "FINAL_STATUS=DEPLOYED_VALIDATION_PENDING"   "DEPLOY_GIT_SHA=$EXPECTED_SHA"   "CUTOVER_AT=$CUTOVER_AT"   "RUNTIME_HASH_PARITY=$PARITY"   "OLD_MAJOR_MOVER_TIMER_ACTIVE=$OLD_TIMER_ACTIVE"   "REPORT_TIMER_ACTIVE=$REPORT_TIMER_ACTIVE"   "SPOT_TIMER_COUNT=$SPOT_TIMER_COUNT"   "SOP_TIMER_COUNT=$SOP_TIMER_COUNT"   "BACKUP=$BACKUP"   "RECEIPT=$RECEIPT"
