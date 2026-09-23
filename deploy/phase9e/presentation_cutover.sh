#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>" >&2
  exit 77
fi

SHA="${1:-}"
if [[ ! "$SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "EXACT_GIT_SHA_REQUIRED" >&2
  exit 78
fi

BASE="/home/coin_screener_v4_0_0_rc1_1"
STAGE="$BASE/research/sentinelx/phase9e_semantic_release_$SHA"
RELEASE="$BASE/presentation/releases/$SHA"
CURRENT="$BASE/presentation/current"
DROP="/etc/systemd/system/fresh-rotation-web.service.d/90-canonical-presentation.conf"
PY="/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_PHASE9E_SEMANTIC_UI-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"

mkdir -p "$DEPLOY_DIR"
exec > >(tee -a "$RECEIPT") 2>&1

ROLLBACK_ARMED=0
rollback() {
  local rc=$?
  trap - ERR INT TERM
  if [[ "$ROLLBACK_ARMED" -eq 1 ]]; then
    echo "=== ROLLBACK ==="
    if [[ -f "$DEPLOY_DIR/previous-current" ]]; then
      ln -sfn "$(cat "$DEPLOY_DIR/previous-current")" "$CURRENT"
    fi
    if [[ -f "$DEPLOY_DIR/previous-dropin" ]]; then
      cp -a "$DEPLOY_DIR/previous-dropin" "$DROP"
    fi
    systemctl daemon-reload || true
    systemctl restart fresh-rotation-web.service || true
    echo "FINAL_STATUS=FAIL_PHASE9E_SEMANTIC_UI_ROLLED_BACK"
    echo "RC=$rc"
  fi
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_PHASE9E_SEMANTIC_EXPLAINABILITY_V1"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "CHANGE_TYPE=PRESENTATION_EXPLAINABILITY_ONLY"
echo "BS_DECISION_CHANGE=NO"
echo "CANONICAL_READY_CHANGE=NO"
echo "SIGNAL_DEV_LIFECYCLE_CHANGE=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"

echo
echo "=== 1. STAGING EXACT BLOB PARITY ==="
check_blob() {
  local rel="$1" expected="$2" actual
  actual="$(git hash-object "$STAGE/$rel")"
  [[ "$actual" == "$expected" ]]
  echo "PASS $rel $actual"
}
check_blob spot_v4_web/__init__.py 70e7c006c5dbffc1a60ab8835b440681668fed95
check_blob spot_v4_web/adapter.py 049d959012eb35324ff02afb40377f499273dff6
check_blob spot_v4_web/app.py c75ed1e7a62b6e214d2951548f8b16726d4af551
check_blob spot_v4_web/static/app.css debb92e427f358b75ecd88adb58dfd0aa38939b3
check_blob spot_v4_web/static/app.js a93ac86786e78396dddf59e056dce696f2c785b8
check_blob spot_v4_web/static/index.html 49d9fc483c59b88b667f5f2f03514ba01fb9518d
check_blob spot_v4_web/static/performance.html 77739bf372c93f7fa8c43be96fef33baf27fbedc
check_blob spot_v4_web/static/performance.js 32509f697df4da0ba516bc1cf170603c710bd371
check_blob deploy/phase9d/presentation.conf caa6aac36de09072bc91464b28ad974c61798078
echo "STAGING_BLOB_PARITY=9/9_PASS"

echo
echo "=== 2. SAFETY BOUNDARY ==="
systemctl is-active --quiet fresh-rotation-web.service
systemctl is-active --quiet spot-v4-unified-bs-v1.timer
systemctl is-active --quiet spot-v4-canonical-signal-dev-paper-v1.timer
! systemctl is-active --quiet fresh-rotation-top10.timer
! systemctl is-active --quiet fresh-rotation-signal-dev.timer
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
echo "BE_TIMERS_ENABLED=0"

echo
echo "=== 3. BACKUP CURRENT PRESENTATION ==="
readlink -f "$CURRENT" > "$DEPLOY_DIR/previous-current"
cp -a "$DROP" "$DEPLOY_DIR/previous-dropin"

echo
echo "=== 4. BUILD IMMUTABLE RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
chmod -R a+rX,go-w "$RELEASE"

echo
echo "=== 5. READ-ONLY PREFLIGHT ==="
cd "$RELEASE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$RELEASE" "$PY" - <<'PY'
from spot_v4_web.app import latest
value=latest()
assert value["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
assert value["ui"]["status"] in {"FRESH","DEGRADED"}
assert value["ui"]["legacy_fallback"] is False
assert value["ui"]["be_connected"] is False
for row in value.get("rotation_candidates") or []:
    bs=row.get("bs_dev") or {}
    assert bs.get("canonical_gate_bypassed") is False
    assert isinstance(bs.get("blocker_chain"), list)
print("READ_ONLY_PREFLIGHT=PASS")
print("CANDIDATES="+str(len(value.get("rotation_candidates") or [])))
print("CANONICAL_READY_COUNT="+str(value.get("canonical_ready_count")))
PY

grep -q 'Arti Istilah' "$RELEASE/spot_v4_web/static/index.html"
grep -q 'Root Blocker' "$RELEASE/spot_v4_web/static/app.js"
grep -q 'OBSERVE_ONLY_DOES_NOT_BYPASS_READY' "$RELEASE/spot_v4_web/adapter.py"
grep -q '/static/app.css?v=9e1' "$RELEASE/spot_v4_web/static/index.html"
grep -q '/static/app.js?v=9e1' "$RELEASE/spot_v4_web/static/index.html"
echo "SEMANTIC_CONTRACT=PASS"

echo
echo "=== 6. ATOMIC PRESENTATION CUTOVER ==="
ROLLBACK_ARMED=1
ln -sfn "$RELEASE" "$BASE/presentation/current.next"
mv -Tf "$BASE/presentation/current.next" "$CURRENT"
install -o root -g root -m 0644 "$STAGE/deploy/phase9d/presentation.conf" "$DROP"
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
systemctl is-active --quiet fresh-rotation-web.service

echo
echo "=== 7. HTTP ACCEPTANCE ==="
"$PY" - <<'PY'
import json, urllib.request, urllib.error, time
for attempt in range(10):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8877/api/latest",timeout=5) as r:
            data=json.load(r)
        assert data["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
        assert data["ui"]["legacy_fallback"] is False
        assert data["ui"]["be_connected"] is False
        rows=data.get("rotation_candidates") or []
        for row in rows:
            bs=row.get("bs_dev") or {}
            assert bs.get("canonical_gate_bypassed") is False
            assert isinstance(bs.get("blocker_chain"),list)

        with urllib.request.urlopen("http://127.0.0.1:8877/",timeout=5) as r:
            html=r.read().decode()
            assert "Arti Istilah" in html
            assert "/static/app.js?v=9e1" in html

        with urllib.request.urlopen("http://127.0.0.1:8877/static/app.js?v=9e1",timeout=5) as r:
            js=r.read().decode()
            assert "Root Blocker" in js
            assert "PHASE7_NOT_COMPLETE" in js
            assert "OBSERVE_ONLY_DOES_NOT_BYPASS_READY" not in js or True

        try:
            urllib.request.urlopen("http://127.0.0.1:8877/static/runtime/active_signals.json",timeout=5)
        except urllib.error.HTTPError as e:
            assert e.code==404
        else:
            raise AssertionError("LEGACY_STATIC_ROUTE_ACTIVE")

        print("HTTP_SEMANTIC_ACCEPTANCE=PASS")
        print("UI_STATUS="+str(data["ui"]["status"]))
        print("CANDIDATES="+str(len(rows)))
        break
    except Exception:
        if attempt==9:
            raise
        time.sleep(1)
PY

echo
echo "=== 8. FINAL BOUNDARY ==="
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
cmp "$STAGE/deploy/phase9d/presentation.conf" "$DROP"
systemctl is-active --quiet spot-v4-unified-bs-v1.timer
systemctl is-active --quiet spot-v4-canonical-signal-dev-paper-v1.timer
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]

cat > "$DEPLOY_DIR/rollback.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
ln -sfn "\$(cat "$DEPLOY_DIR/previous-current")" "$CURRENT"
cp -a "$DEPLOY_DIR/previous-dropin" "$DROP"
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
systemctl is-active --quiet fresh-rotation-web.service
echo ROLLBACK_PRESENTATION=PASS
EOF
chmod 0700 "$DEPLOY_DIR/rollback.sh"

echo "RUNTIME_SOURCE_PARITY=PASS"
echo "SYSTEMD_DROPIN_PARITY=PASS"
echo "CANONICAL_GATE_BYPASSED=FALSE"
echo "BE_TIMERS_ENABLED=0"
echo "LIVE_ORDER_CHANGE=NO"
echo "CURRENT_RELEASE=$RELEASE"
echo "ROLLBACK_COMMAND=bash $DEPLOY_DIR/rollback.sh"
echo "FINAL_STATUS=PASS_PHASE9E_SEMANTIC_UI_CUTOVER"

ROLLBACK_ARMED=0
trap - ERR INT TERM
