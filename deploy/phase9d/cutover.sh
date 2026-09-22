#!/usr/bin/env bash
# Root-only exact-SHA presentation cutover. Never starts/stops BS/BE timers.
set -euo pipefail
[[ "$EUID" == 0 ]] || { echo ROOT_REQUIRED; exit 77; }
SHA="${1:?Usage: cutover.sh EXACT_COMMIT_SHA}"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo INVALID_SHA; exit 64; }
REPO=/home/sentinelx-bot-worktrees/spot-v4-phase9d-ui-v1
BASE=/home/coin_screener_v4_0_0_rc1_1
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
DROP=/etc/systemd/system/fresh-rotation-web.service.d/90-canonical-presentation.conf
git_cmd() { git -c safe.directory="$REPO" -C "$REPO" "$@"; }
git_cmd cat-file -e "$SHA^{commit}"
[[ "$(git_cmd hash-object "$0")" == "$(git_cmd rev-parse "$SHA:deploy/phase9d/cutover.sh")" ]] || {
  echo CUTOVER_SCRIPT_NOT_EXACT_SHA; exit 65;
}
systemctl is-active --quiet fresh-rotation-web.service
systemctl is-active --quiet spot-v4-unified-bs-v1.timer
systemctl is-active --quiet spot-v4-canonical-signal-dev-paper-v1.timer
for unit in fresh-rotation-top10.timer fresh-rotation-signal-dev.timer; do
  if systemctl is-active --quiet "$unit"; then echo "LEGACY_TIMER_ACTIVE=$unit"; exit 66; fi
done
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
RECEIPT="$BASE/research/sentinelx/deployments/SPOT_V4_PHASE9D_UI-$STAMP"
RELEASE="$BASE/presentation/releases/$SHA"
mkdir -p "$RECEIPT" "$BASE/presentation/releases"
exec > >(tee "$RECEIPT/deploy.receipt.txt") 2>&1
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "LIVE_ORDER_CHANGE=NO"
echo "BE_MUTATION=NO"
boundary() {
  systemctl show spot-v4-unified-bs-v1.timer spot-v4-canonical-signal-dev-paper-v1.timer \
    fresh-rotation-top10.timer fresh-rotation-signal-dev.timer -p Id -p ActiveState -p UnitFileState
  systemctl list-unit-files 'bottrade-execute*' --no-legend --no-pager
}
boundary > "$RECEIPT/boundary.before"
git_cmd archive "$SHA" spot_v4_web deploy/phase9d > "$RECEIPT/source.tar"
mkdir "$RECEIPT/source"
tar -xf "$RECEIPT/source.tar" -C "$RECEIPT/source"
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$RECEIPT/source/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir "$RELEASE"
  cp -a "$RECEIPT/source/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
chmod -R a+rX,go-w "$RELEASE"
cd "$RELEASE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$RELEASE" "$PY" - <<'PY'
from spot_v4_web.app import latest
value = latest()
assert isinstance(value, dict), "PRESENTATION_PREFLIGHT_FAILED"
assert value["ui"]["status"] == "FRESH", "PRESENTATION_NOT_FRESH"
print("READ_ONLY_PREFLIGHT=PASS")
print("CANDIDATES=" + str(len(value["rotation_candidates"])))
print("CANONICAL_READY_COUNT=" + str(value["canonical_ready_count"]))
print("PAPER_ACTIVE_COUNT=" + str(len(value["active_signals"])))
PY
if [[ -L "$BASE/presentation/current" ]]; then
  readlink "$BASE/presentation/current" > "$RECEIPT/previous-current"
elif [[ -e "$BASE/presentation/current" ]]; then
  echo CURRENT_MUST_BE_SYMLINK; exit 67
fi
if [[ -e "$DROP" ]]; then cp -a "$DROP" "$RECEIPT/previous-dropin"; fi
cat > "$RECEIPT/rollback.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
[[ "\$EUID" == 0 ]] || exit 77
if [[ -f "$RECEIPT/previous-dropin" ]]; then
  cp -a "$RECEIPT/previous-dropin" "$DROP"
else
  rm -f "$DROP"
fi
if [[ -f "$RECEIPT/previous-current" ]]; then
  ln -sfn "\$(cat "$RECEIPT/previous-current")" "$BASE/presentation/current"
else
  rm -f "$BASE/presentation/current"
fi
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
systemctl is-active --quiet fresh-rotation-web.service
echo ROLLBACK_PRESENTATION=PASS
EOF
chmod 700 "$RECEIPT/rollback.sh"
rollback() {
  local rc=$?
  trap - ERR INT TERM
  echo "CUTOVER_FAILED_RC=$rc"
  if bash "$RECEIPT/rollback.sh"; then
    echo FINAL_STATUS=FAIL_PHASE9D_ROLLED_BACK
  else
    echo FINAL_STATUS=FAIL_PHASE9D_ROLLBACK_REQUIRES_OPERATOR
  fi
  exit 1
}
trap rollback ERR INT TERM
ln -sfn "$RELEASE" "$BASE/presentation/current.next"
mv -Tf "$BASE/presentation/current.next" "$BASE/presentation/current"
mkdir -p "$(dirname "$DROP")"
install -m 644 "$RECEIPT/source/deploy/phase9d/presentation.conf" "$DROP"
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
"$PY" - <<'PY'
import json, time, urllib.request, urllib.error
for attempt in range(10):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8877/api/latest", timeout=5) as r:
            data = json.load(r)
        assert data["ui"]["model"] == "SPOT_V4_CANONICAL_PRESENTATION_V1"
        assert data["ui"]["status"] == "FRESH"
        assert data["ui"]["legacy_fallback"] is False
        assert data["ui"]["be_connected"] is False
        for route in ("/", "/performance"):
            with urllib.request.urlopen("http://127.0.0.1:8877" + route, timeout=5) as r:
                assert r.status == 200
        try:
            urllib.request.urlopen("http://127.0.0.1:8877/static/runtime/active_signals.json", timeout=5)
        except urllib.error.HTTPError as e:
            assert e.code == 404
        else:
            raise AssertionError("LEGACY_STATIC_ROUTE_STILL_ACTIVE")
        print("HTTP_CANONICAL_ACCEPTANCE=PASS")
        break
    except Exception:
        if attempt == 9: raise
        time.sleep(1)
PY
diff -qr --exclude=__pycache__ "$RECEIPT/source/spot_v4_web" "$RELEASE/spot_v4_web"
cmp "$RECEIPT/source/deploy/phase9d/presentation.conf" "$DROP"
boundary > "$RECEIPT/boundary.after"
cmp "$RECEIPT/boundary.before" "$RECEIPT/boundary.after"
systemctl is-active --quiet fresh-rotation-web.service
echo RUNTIME_SOURCE_PARITY=PASS
echo SYSTEMD_DROPIN_PARITY=PASS
echo BS_BE_SCHEDULER_BOUNDARY=UNCHANGED
echo "ROLLBACK_COMMAND=bash $RECEIPT/rollback.sh"
echo FINAL_STATUS=PASS_PHASE9D_PRESENTATION_UI_CUTOVER
trap - ERR INT TERM
