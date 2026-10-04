#!/usr/bin/env bash
set -euo pipefail
umask 0077

EXPECTED_SHA="${1:?usage: cutover.sh <exact-git-sha>}"
REPO_ROOT=$(git rev-parse --show-toplevel)
ACTUAL_SHA=$(git -C "$REPO_ROOT" rev-parse HEAD)
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]] || { echo "ERROR=SHA_MISMATCH actual=$ACTUAL_SHA expected=$EXPECTED_SHA"; exit 64; }

ROOT=/home/coin_screener_v4_0_0_rc1_1
APP="$ROOT/app"
STATE="$ROOT/research/spot_v4_binance_account_performance_v2"
PRESENT="$ROOT/presentation"
DROPIN=/etc/systemd/system/fresh-rotation-web.service.d/96-account-performance-v2.conf
BACK=/mnt/spot/backup/account-performance-v2-p7/${EXPECTED_SHA}
RELEASE="$PRESENT/releases/account-performance-v2-${EXPECTED_SHA}"
ACTIVE="$STATE/p7-active.env"
RECEIPT="$STATE/receipts/p7-cutover-${EXPECTED_SHA}.txt"

[[ -s "$STATE/account_performance_v2.sqlite3" ]] || { echo ERROR=V2_DB_MISSING; exit 65; }
python3 - "$STATE/health.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d["status"]=="PASS_NIGHTLY_BOUNDED_RECONCILIATION", d
assert d["full_replay_required"] is False, d
PY

mkdir -p "$BACK" "$STATE/receipts"
PREV=$(readlink -f "$PRESENT/current")
printf '%s\n' "$PREV" > "$BACK/previous-presentation-target.txt"
if [[ -f "$DROPIN" && ! -f "$ACTIVE" ]]; then
  echo "ERROR=UNRECORDED_WEB_DROPIN_PRESENT:$DROPIN" >&2
  exit 66
fi
if [[ -f "$DROPIN" ]]; then cp -a "$DROPIN" "$BACK/previous-web-dropin.conf"; fi

APP_FILES=(
 screener_v33/spot_v4/binance_account_performance_v2_store.py
 screener_v33/spot_v4/binance_account_performance_v2_incremental_rest.py
 screener_v33/spot_v4/binance_account_performance_v2_user_stream.py
 screener_v33/spot_v4/binance_account_performance_v2_accounting.py
 screener_v33/spot_v4/binance_account_performance_v2_daily.py
 screener_v33/spot_v4/binance_account_performance_v2_read_model.py
 screener_v33/spot_v4/binance_account_performance_v2_reconciliation.py
 scripts/spot_v4_binance_account_performance_v2_incremental_rest.py
 scripts/spot_v4_binance_account_performance_v2_accounting.py
 scripts/spot_v4_binance_account_performance_v2_opening_basis_guard.py
 scripts/spot_v4_binance_account_performance_v2_read_model.py
 scripts/spot_v4_binance_account_performance_v2_reconciliation.py
 ops/run_spot_v4_binance_account_performance_v2.sh
 ops/run_spot_v4_binance_account_performance_v2_reconcile.sh
)
for f in "${APP_FILES[@]}"; do
 mkdir -p "$APP/$(dirname "$f")"
 cp "$REPO_ROOT/$f" "$APP/$f"
 chmod --reference="$REPO_ROOT/$f" "$APP/$f" 2>/dev/null || true
done

install -m 0644 "$REPO_ROOT/ops/systemd/spot-v4-account-performance-v2.service" /etc/systemd/system/
install -m 0644 "$REPO_ROOT/ops/systemd/spot-v4-account-performance-v2.timer" /etc/systemd/system/
install -m 0644 "$REPO_ROOT/ops/systemd/spot-v4-account-performance-v2-reconcile.service" /etc/systemd/system/
install -m 0644 "$REPO_ROOT/ops/systemd/spot-v4-account-performance-v2-reconcile.timer" /etc/systemd/system/

systemctl daemon-reload
systemctl start spot-v4-account-performance-v2.service
systemctl start spot-v4-account-performance-v2-reconcile.service
systemctl is-active spot-v4-account-performance-v2.service >/dev/null 2>&1 || true

python3 - "$STATE/latest.json" "$STATE/health.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1])); h=json.load(open(sys.argv[2]))
assert r["status"]=="PASS_ACCOUNT_PERFORMANCE_V2_READ_MODEL", r.get("status")
assert r["ui"]["status"] in {"FRESH","DEGRADED"}, r["ui"]
assert h["status"]=="PASS_NIGHTLY_BOUNDED_RECONCILIATION", h
assert h["full_replay_required"] is False, h
PY

rm -rf "$RELEASE"
cp -a "$PREV" "$RELEASE"
cp "$REPO_ROOT/spot_v4_web/app.py" "$RELEASE/spot_v4_web/app.py"
cp "$REPO_ROOT/spot_v4_web/static/account.js" "$RELEASE/spot_v4_web/static/account.js"

mkdir -p "$(dirname "$DROPIN")"
cat > "$DROPIN" <<EOF
[Service]
Environment=BS_ACCOUNT_PERFORMANCE_V2_ENABLED=1
Environment=BS_ACCOUNT_PERFORMANCE_V2_FILE=$STATE/latest.json
EOF

systemctl daemon-reload
ln -sfn "$RELEASE" "$PRESENT/current"
systemctl restart fresh-rotation-web.service
systemctl enable --now spot-v4-account-performance-v2.timer
systemctl enable --now spot-v4-account-performance-v2-reconcile.timer

sleep 2
curl -fsS http://127.0.0.1:8877/api/v2/account/performance > "$BACK/web-v2.json"
python3 - "$BACK/web-v2.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d["source_model"]=="SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL", d.get("source_model")
assert d["ui"]["source_gate"]=="V2_SHADOW_GATED", d["ui"]
PY

cat > "$ACTIVE" <<EOF
DEPLOY_SHA=$EXPECTED_SHA
PREVIOUS_PRESENTATION_TARGET=$PREV
RELEASE=$RELEASE
BACKUP=$BACK
EOF

{
 echo FINAL_STATUS=PASS_P7_CUTOVER
 echo DEPLOY_SHA="$EXPECTED_SHA"
 echo PREVIOUS_PRESENTATION_TARGET="$PREV"
 echo RELEASE="$RELEASE"
 echo V2_TIMER_ENABLED="$(systemctl is-enabled spot-v4-account-performance-v2.timer)"
 echo RECON_TIMER_ENABLED="$(systemctl is-enabled spot-v4-account-performance-v2-reconcile.timer)"
 echo WEB_SERVICE_ACTIVE="$(systemctl is-active fresh-rotation-web.service)"
 echo FULL_REPLAY_EXECUTED=NO
} > "$RECEIPT"
cat "$RECEIPT"
