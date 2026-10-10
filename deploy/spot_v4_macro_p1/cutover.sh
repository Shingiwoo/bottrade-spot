#!/usr/bin/env bash
# Git-exact macro P1 cutover. Run only with authorized sudo on control-plane.
set -Eeuo pipefail
[[ "$(id -u)" -eq 0 ]] || { echo "ROOT_REQUIRED"; exit 77; }
[[ "$#" -eq 1 && "$1" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_COMMIT_SHA_REQUIRED"; exit 78; }
SHA="$1"
REPO=/home/bottrade-spot-sync
BASE=/home/coin_screener_v4_0_0_rc1_1
PRES="$BASE/presentation"
CURRENT="$PRES/current"
NEW="$PRES/releases/$SHA"
OLD_EXPECTED="$PRES/releases/432eacbc822874536bd362760de2504bab81b926"
BACKEND="$BASE/app/screener_v33/spot_v4/current_macro_context_v1.py"
STAGE=/mnt/spot/ext/tmp/spot-macro-p1-event-reaction-stage-20261010
TS="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP="/mnt/spot/ext/tmp/spot-macro-p1-backup-$TS"
RECEIPT="/mnt/spot/ext/tmp/spot-macro-p1-deploy-$TS.log"
exec > >(tee -a "$RECEIPT") 2>&1
exec 9>/run/lock/spot-v4-macro-p1-deploy.lock
flock -n 9 || { echo "LOCK_BUSY"; exit 73; }
OLD="$(readlink -f "$CURRENT")"
[[ "$OLD" == "$OLD_EXPECTED" ]] || { echo "ACTIVE_RELEASE_CHANGED_ABORT=$OLD"; exit 74; }
[[ ! -e "$NEW" ]] || { echo "RELEASE_ALREADY_EXISTS_ABORT"; exit 75; }
[[ -f "$STAGE/manifest.json" ]] || { echo "STAGE_MISSING"; exit 76; }
gitc() { git -c safe.directory="$REPO" -C "$REPO" "$@"; }
gitc fetch origin main
gitc cat-file -e "$SHA^{commit}"
SCRIPT_EXPECTED="$(gitc rev-parse "$SHA:deploy/spot_v4_macro_p1/cutover.sh")"
SCRIPT_ACTUAL="$(gitc hash-object "$0")"
[[ "$SCRIPT_EXPECTED" == "$SCRIPT_ACTUAL" ]] || { echo "SCRIPT_GIT_BLOB_MISMATCH"; exit 70; }
[[ "$(sha256sum "$BACKEND" | cut -d' ' -f1)" == "5e8a87fb42b4950ec09e360b4502093d3ff71415ef409700689df60feef58576" ]] || { echo "BACKEND_CHANGED_ABORT"; exit 71; }
[[ "$(gitc show "$SHA:screener_v33/spot_v4/current_macro_context_v1.py" | sha256sum | cut -d' ' -f1)" == "69378d1592dec0b94fd1067f0ef045c0eaf78287898f5bd10afe0f3d9723b0e7" ]] || { echo "BACKEND_SOURCE_MISMATCH"; exit 72; }
for unit in fresh-rotation-web.service spot-v4-unified-bs-v1.timer spot-v4-canonical-signal-dev-paper-v1.timer; do
 [[ "$(systemctl is-active "$unit")" == active ]] || { echo "PRECHECK_SERVICE_DOWN=$unit"; exit 69; }
done
curl -fsS --max-time 5 http://127.0.0.1:8877/health >/dev/null
/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python -m py_compile "$STAGE/current_macro_context_v1.py" "$STAGE/spot_v4_presentation/spot_v4_web/app.py"
node --check "$STAGE/spot_v4_presentation/spot_v4_web/static/app.js"
cd "$STAGE"
printf '%s  %s\n' \
  '69378d1592dec0b94fd1067f0ef045c0eaf78287898f5bd10afe0f3d9723b0e7' 'current_macro_context_v1.py' \
  '2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e' 'spot_v4_presentation/spot_v4_web/app.py' \
  '3d823d83838b55f181b38a2ab41e52edb39bcd043f7d3fbb1167c36a314a20a9' 'spot_v4_presentation/spot_v4_web/static/app.js' \
  '4f43c43100d9309827d7535579a380c3eac07ebf597f61a1fde585c4e4909d6e' 'spot_v4_presentation/spot_v4_web/static/index.html' \
| sha256sum -c -
mkdir -p "$BACKUP"
cp -a "$BACKEND" "$BACKUP/backend.previous.py"
printf '%s\n' "$OLD" > "$BACKUP/previous_release"
cp -a "$STAGE/spot_v4_presentation" "$PRES/releases/.macro-p1-$SHA.stage"
mv "$PRES/releases/.macro-p1-$SHA.stage" "$NEW"
BACKEND_CHANGED=0
LINK_CHANGED=0
rollback() {
 rc="$?"
 trap - ERR INT TERM
 set +e
 if [[ "$LINK_CHANGED" == 1 ]]; then
   ln -s "$OLD" "$CURRENT.macro-p1-rollback"
   mv -Tf "$CURRENT.macro-p1-rollback" "$CURRENT"
 fi
 if [[ "$BACKEND_CHANGED" == 1 ]]; then
   cp -a "$BACKUP/backend.previous.py" "$BACKEND.rollback"
   mv -Tf "$BACKEND.rollback" "$BACKEND"
 fi
 if [[ "$LINK_CHANGED" == 1 ]]; then systemctl restart fresh-rotation-web.service || true; fi
 echo "FINAL_STATUS=ROLLBACK_MACRO_P1 rc=$rc"
 echo "BACKUP=$BACKUP"
 exit "$rc"
}
trap rollback ERR INT TERM
cp -a "$STAGE/current_macro_context_v1.py" "$BACKEND.macro-next"
chown --reference="$BACKEND" "$BACKEND.macro-next"
chmod --reference="$BACKEND" "$BACKEND.macro-next"
mv -Tf "$BACKEND.macro-next" "$BACKEND"
BACKEND_CHANGED=1
ln -s "$NEW" "$CURRENT.macro-p1-next"
mv -Tf "$CURRENT.macro-p1-next" "$CURRENT"
LINK_CHANGED=1
systemctl restart fresh-rotation-web.service
for i in $(seq 1 30); do
  if curl -fsS --max-time 4 http://127.0.0.1:8877/health >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS --max-time 5 http://127.0.0.1:8877/health >/dev/null
curl -fsS --max-time 12 http://127.0.0.1:8877/ | grep -F 'macrop1' >/dev/null
curl -fsS --max-time 12 http://127.0.0.1:8877/static/app.js | grep -F 'pathNeedsReview' >/dev/null
curl -fsS --max-time 15 http://127.0.0.1:8877/api/v3/live-root >/dev/null
for unit in fresh-rotation-web.service spot-v4-unified-bs-v1.timer spot-v4-canonical-signal-dev-paper-v1.timer; do
 [[ "$(systemctl is-active "$unit")" == active ]]
done
[[ "$(readlink -f "$CURRENT")" == "$NEW" ]]
[[ "$(sha256sum "$BACKEND" | cut -d' ' -f1)" == "69378d1592dec0b94fd1067f0ef045c0eaf78287898f5bd10afe0f3d9723b0e7" ]]
trap - ERR INT TERM
echo "FINAL_STATUS=PASS_MACRO_P1_EVENT_REACTION_RECONCILIATION"
echo "GIT_SHA=$SHA"
echo "BACKUP=$BACKUP"
echo "OLD=$OLD"
echo "NEW=$NEW"
echo "RECEIPT=$RECEIPT"
echo "NOTE=Unified_BS_will_pick_up_macro_parser_on_next_natural_cycle"
echo "TRADING_AND_TIMERS_UNCHANGED=YES"
