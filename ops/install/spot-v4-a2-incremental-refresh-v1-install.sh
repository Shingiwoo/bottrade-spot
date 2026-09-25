#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: run as root (sudo)." >&2
  exit 2
fi

APP_ROOT="/home/coin_screener_v4_0_0_rc1_1/app"
UNIT_SRC="$APP_ROOT/ops/systemd"
SERVICE="spot-v4-a2-incremental-refresh-v1.service"
TIMER="spot-v4-a2-incremental-refresh-v1.timer"

install -m 0644 "$UNIT_SRC/$SERVICE" "/etc/systemd/system/$SERVICE"
install -m 0644 "$UNIT_SRC/$TIMER" "/etc/systemd/system/$TIMER"

systemctl daemon-reload
systemctl enable --now "$TIMER"

echo "A2_INCREMENTAL_TIMER_ENABLED=$(systemctl is-enabled "$TIMER")"
echo "A2_INCREMENTAL_TIMER_ACTIVE=$(systemctl is-active "$TIMER")"
systemctl list-timers "$TIMER" --no-pager
