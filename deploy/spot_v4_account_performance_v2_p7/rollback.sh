#!/usr/bin/env bash
set -euo pipefail
ROOT=/home/coin_screener_v4_0_0_rc1_1
STATE="$ROOT/research/spot_v4_binance_account_performance_v2"
ACTIVE="$STATE/p7-active.env"
[[ -f "$ACTIVE" ]] || { echo ERROR=P7_ACTIVE_RECEIPT_MISSING; exit 65; }
# shellcheck disable=SC1090
source "$ACTIVE"

systemctl disable --now spot-v4-account-performance-v2.timer || true
systemctl disable --now spot-v4-account-performance-v2-reconcile.timer || true
rm -f /etc/systemd/system/fresh-rotation-web.service.d/96-account-performance-v2.conf
if [[ -f "$BACKUP/previous-web-dropin.conf" ]]; then
 cp "$BACKUP/previous-web-dropin.conf" /etc/systemd/system/fresh-rotation-web.service.d/96-account-performance-v2.conf
fi
ln -sfn "$PREVIOUS_PRESENTATION_TARGET" "$ROOT/presentation/current"
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
sleep 2
curl -fsS http://127.0.0.1:8877/api/v2/account/performance > "$BACKUP/web-rollback.json"
python3 - "$BACKUP/web-rollback.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d["source_model"]!="SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL", d.get("source_model")
PY
rm -f "$ACTIVE"
echo FINAL_STATUS=PASS_P7_ROLLBACK
echo RESTORED_PRESENTATION="$PREVIOUS_PRESENTATION_TARGET"
