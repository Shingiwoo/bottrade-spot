#!/usr/bin/env bash
# P8 R03 Web-only explicit post-cutover rollback. Root required.
# Keeps trusted Python override; never reopens former nonroot-writable root venv.
set -Eeuo pipefail
umask 077
BASE=/home/coin_screener_v4_0_0_rc1_1/presentation
OLD=b6d970054fa7012ebe23d7b2bb9a1a2232fb5277
NEW=795a8f571ffe66ce267432ee8cd6cab103c1815b
V=193178f394036911d61d45efb8ad2b256afa468c
PY="$BASE/trusted-web-venvs/$V/bin/python"
OVERRIDE=/etc/systemd/system/fresh-rotation-web.service.d/98-p8-web-r03-trusted-runtime.conf
UNIT=fresh-rotation-web.service
RECEIPT=/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_manual_rollback_receipt.txt
[[ "${1:-}" == "--rollback" ]] || { echo "BLOCKED_REQUIRE_EXPLICIT_ROLLBACK"; exit 1; }
[[ "$EUID" == 0 ]] || { echo "BLOCKED_ROOT_REQUIRED"; exit 2; }
[[ "$(readlink -f "$BASE/current")" == "$BASE/releases/$NEW" ]] || { echo "BLOCKED_UNEXPECTED_CURRENT_RELEASE"; exit 3; }
[[ -f "$BASE/releases/$OLD/spot_v4_web/app.py" && -x "$PY" && -f "$OVERRIDE" ]] || { echo "BLOCKED_ROLLBACK_PREREQUISITE_MISSING"; exit 4; }
grep -Fq "$PY -m uvicorn spot_v4_web.app:app" "$OVERRIDE" || { echo "BLOCKED_UNEXPECTED_OVERRIDE"; exit 5; }
SAVE="$(mktemp -d /root/p8-web-r03-manual-rollback.XXXXXXXX)"
printf '%s\n' "$(readlink -f "$BASE/current")" > "$SAVE/release_before.txt"
cp -p "$OVERRIDE" "$SAVE/override-before.conf"
ln -s "$BASE/releases/$OLD" "$BASE/.p8-r03-rollback.$$"
mv -Tf "$BASE/.p8-r03-rollback.$$" "$BASE/current"
systemctl daemon-reload
systemctl restart "$UNIT"
for i in $(seq 1 40); do
  if [[ "$(curl -sS -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:8877/health 2>/dev/null)" == 200 ]]; then break; fi
  sleep 0.5
done
[[ "$(systemctl show "$UNIT" -p ActiveState --value)" == active ]] || { echo "ROLLBACK_HEALTH_FAIL"; exit 6; }
[[ "$(readlink -f "$BASE/current")" == "$BASE/releases/$OLD" ]] || { echo "ROLLBACK_LINK_FAIL"; exit 7; }
[[ "$(curl -sS -m 7 -o /dev/null -w '%{http_code}' http://127.0.0.1:8877/candidate)" == 200 ]] || { echo "ROLLBACK_CANDIDATE_FAIL"; exit 8; }
[[ "$(curl -sS -m 7 -o /dev/null -w '%{http_code}' http://127.0.0.1:8877/api/v2/candidate-workspace/MAGICUSDT/history)" == 404 ]] || { echo "ROLLBACK_EXPECTED_OLD_HISTORY_FAIL"; exit 9; }
[[ "$(systemctl show "$UNIT" -p ExecStart --value)" == *"$PY"* ]] || { echo "ROLLBACK_TRUSTED_PYTHON_NOT_PRESERVED"; exit 10; }
printf 'FINAL_STATUS=PASS_R03_MANUAL_WEB_ROLLBACK\nPRODUCTION_RELEASE=%s\nTRUSTED_PYTHON=%s\n' "$OLD" "$PY" > "$RECEIPT"
chmod 0644 "$RECEIPT"
echo "FINAL_STATUS=PASS_R03_MANUAL_WEB_ROLLBACK"
echo "PRODUCTION_RELEASE=$BASE/releases/$OLD"
echo "TRUSTED_PYTHON=$PY"
echo "OTHER_SERVICES_MUTATED=NO"
