#!/usr/bin/env bash
set -Eeuo pipefail

BACKUP="${1:-}"
[[ -n "$BACKUP" && -d "$BACKUP" ]] || {
  echo "USAGE=$0 <deployment-backup-dir>" >&2
  exit 64
}
[[ "$(id -u)" -eq 0 ]] || { echo "ROLLBACK_FATAL=ROOT_REQUIRED" >&2; exit 77; }

RUNTIME="/home/coin_screener_v4_0_0_rc1_1"
APP="$RUNTIME/app"
STATE="$RUNTIME/research/spot_v4_multi_strategy_paper_v1"

while IFS=$'\t' read -r f state; do
  [[ -n "$f" ]] || continue
  if [[ "$state" == EXISTED ]]; then
    mkdir -p "$APP/$(dirname "$f")"
    cp -a "$BACKUP/runtime/$f" "$APP/$f"
  else
    rm -f "$APP/$f"
  fi
done <"$BACKUP/runtime_manifest.tsv"

for unit in   spot-v4-multi-strategy-paper-v1.service   spot-v4-major-mover-telegram-v1.service   spot-v4-major-mover-telegram-v1.timer   spot-v4-signal-performance-report-v1.service   spot-v4-signal-performance-report-v1.timer
do
  if [[ -f "$BACKUP/systemd/$unit" ]]; then
    cp -a "$BACKUP/systemd/$unit" "/etc/systemd/system/$unit"
  else
    rm -f "/etc/systemd/system/$unit"
  fi
done

if [[ -f "$BACKUP/telegram_presentation_v2_activation.json" ]]; then
  cp -a "$BACKUP/telegram_presentation_v2_activation.json"     "$STATE/telegram_presentation_v2_activation.json"
else
  rm -f "$STATE/telegram_presentation_v2_activation.json"
fi

systemctl disable --now spot-v4-signal-performance-report-v1.timer >/dev/null 2>&1 || true
systemctl daemon-reload
systemctl enable --now spot-v4-major-mover-telegram-v1.timer >/dev/null 2>&1 || true

echo "FINAL_STATUS=ROLLED_BACK"
echo "BACKUP=$BACKUP"
echo "MAJOR_MOVER_TIMER_ACTIVE=$(systemctl is-active spot-v4-major-mover-telegram-v1.timer 2>/dev/null || true)"
echo "REPORT_TIMER_ACTIVE=$(systemctl is-active spot-v4-signal-performance-report-v1.timer 2>/dev/null || true)"
