#!/usr/bin/env bash
# UI-only Git-SHA cutover. Must be run by an authorized root operator.
set -Eeuo pipefail
[[ "$(id -u)" = "0" ]] || { echo "ROOT_REQUIRED"; exit 77; }
[[ "$#" -eq 1 && "$1" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_SHA_REQUIRED"; exit 78; }
SHA="$1"
SOURCE=/home/bottrade-spot-sync
BASE=/home/coin_screener_v4_0_0_rc1_1
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
STAGE=/mnt/spot/ext/tmp/spot-macro-health-ui-v1-stage-20261010
EXPECTED_OLD="$PRES/releases/795a8f571ffe66ce267432ee8cd6cab103c1815b"
RECEIPT="/mnt/spot/ext/tmp/macro-health-ui-deploy-$(printf '%.12s' "$SHA")-$(date -u +%Y%m%dT%H%M%SZ).log"
exec > >(tee -a "$RECEIPT") 2>&1
exec 9>/run/lock/spot-v4-macro-health-ui-v1.lock
flock -n 9 || { echo "DEPLOY_LOCK_BUSY"; exit 73; }
OLD="$(readlink -f "$CURRENT")"
[[ "$OLD" == "$EXPECTED_OLD" ]] || { echo "PRESENTATION_CHANGED_ABORT old=$OLD"; exit 75; }
[[ -d "$STAGE/spot_v4_web/static" ]] || { echo "STAGE_MISSING"; exit 66; }
[[ ! -e "$RELEASE" ]] || { echo "RELEASE_ALREADY_EXISTS_ABORT"; exit 74; }
gitc() { git -c safe.directory="$SOURCE" -C "$SOURCE" "$@"; }
gitc fetch origin main
gitc cat-file -e "$SHA^{commit}"
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:deploy/spot_v4_macro_health_ui_v1/cutover.sh")"
ACTUAL_SCRIPT_BLOB="$(gitc hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]] || { echo "SCRIPT_GIT_PROVENANCE_FAIL"; exit 71; }
node --check "$STAGE/spot_v4_web/static/app.js"
echo 'ef1fec78b0a1ae39623b675e16741d051a00b9a82b3fefcc9ca62408b8d61d69  '"$STAGE"'/spot_v4_web/static/app.js' | sha256sum -c -
echo '293160d38fe95ca9236757f4106c7e34489f6cf2231f2a25471168d6b2fabef9  '"$STAGE"'/spot_v4_web/static/app.css' | sha256sum -c -
echo '4680cd929d2b172bc69314e1e231c08ca516c4528156a8234709592e337895d8  '"$STAGE"'/spot_v4_web/static/index.html' | sha256sum -c -
grep -q 'hasIncompleteEvidence' "$STAGE/spot_v4_web/static/app.js"
grep -q 'macrohealth1' "$STAGE/spot_v4_web/static/index.html"
[[ "$(systemctl is-active fresh-rotation-web.service)" == "active" ]] || exit 70
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == "active" ]] || exit 70
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == "active" ]] || exit 70
curl -fsS --max-time 5 http://127.0.0.1:8877/health >/dev/null
TMP="$PRES/releases/.macro-health-$SHA.tmp"
trap 'rm -rf "$TMP"' EXIT
cp -a "$STAGE" "$TMP"
mv "$TMP" "$RELEASE"
CUTOVER=0
rollback() {
  rc=$?
  trap - ERR INT TERM
  if [[ "$CUTOVER" == "1" ]]; then
    ln -s "$OLD" "$CURRENT.macro-rollback"
    mv -Tf "$CURRENT.macro-rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service || true
    echo "ROLLED_BACK_TO=$OLD rc=$rc"
  fi
  exit "$rc"
}
trap rollback ERR INT TERM
ln -s "$RELEASE" "$CURRENT.macro-next"
mv -Tf "$CURRENT.macro-next" "$CURRENT"
CUTOVER=1
systemctl restart fresh-rotation-web.service
for i in $(seq 1 30); do
  if curl -fsS --max-time 4 http://127.0.0.1:8877/health >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS --max-time 4 http://127.0.0.1:8877/health >/dev/null
curl -fsS --max-time 10 http://127.0.0.1:8877/ | grep -F 'macrohealth1' >/dev/null
curl -fsS --max-time 10 http://127.0.0.1:8877/static/app.js | grep -F 'hasIncompleteEvidence' >/dev/null
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == "active" ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == "active" ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
CUTOVER=0
trap - ERR INT TERM
echo "FINAL_STATUS=PASS_MACRO_HEALTH_UI_V1"
echo "GIT_SHA=$SHA"
echo "OLD=$OLD"
echo "NEW=$RELEASE"
echo "RECEIPT=$RECEIPT"
echo "BS/PAPER/TRADE_MODIFICATION=NONE"
