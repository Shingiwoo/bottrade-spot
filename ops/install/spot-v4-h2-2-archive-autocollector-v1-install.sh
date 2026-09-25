#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "ROOT_REQUIRED"
  exit 77
fi

R="/home/coin_screener_v4_0_0_rc1_1"
SERVICE_SRC="$R/app/ops/systemd/spot-v4-h2-2-archive-autocollector-v1.service"
TIMER_SRC="$R/app/ops/systemd/spot-v4-h2-2-archive-autocollector-v1.timer"
ENV="$R/research/h2_2_archive_autocollector_v1/autocollector.env"

test -f "$SERVICE_SRC"
test -f "$TIMER_SRC"
test -f "$ENV"
test -x "$R/app/scripts/spot_v4_h2_2_archive_autocollector_v1.py"
test -f "$R/app/config/spot_v4_h2_2_anchor_cohort_v1.json"

install -m 0644 "$SERVICE_SRC" /etc/systemd/system/spot-v4-h2-2-archive-autocollector-v1.service
install -m 0644 "$TIMER_SRC" /etc/systemd/system/spot-v4-h2-2-archive-autocollector-v1.timer

systemctl daemon-reload
systemctl enable --now spot-v4-h2-2-archive-autocollector-v1.timer

echo "SERVICE_LOAD=$(systemctl show -p LoadState --value spot-v4-h2-2-archive-autocollector-v1.service)"
echo "TIMER_LOAD=$(systemctl show -p LoadState --value spot-v4-h2-2-archive-autocollector-v1.timer)"
echo "TIMER_ACTIVE=$(systemctl is-active spot-v4-h2-2-archive-autocollector-v1.timer)"
echo "TIMER_ENABLED=$(systemctl is-enabled spot-v4-h2-2-archive-autocollector-v1.timer)"
echo "NEXT=$(systemctl show -p NextElapseUSecRealtime --value spot-v4-h2-2-archive-autocollector-v1.timer)"
echo "SERVICE_ACTIVE=$(systemctl is-active spot-v4-h2-2-archive-autocollector-v1.service || true)"
echo "FINAL_STATUS=PASS_H2_2_AUTOCOLLECTOR_TIMER_ARMED"
