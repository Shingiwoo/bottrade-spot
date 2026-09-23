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
APP="$BASE/app"
STAGE="$BASE/research/sentinelx/phase10a_release_$SHA"
RELEASE="$BASE/presentation/releases/$SHA"
CURRENT="$BASE/presentation/current"
DROP="/etc/systemd/system/fresh-rotation-web.service.d/90-canonical-presentation.conf"
PY="/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_PHASE10A_BLOCKER_TAXONOMY-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"

mkdir -p "$DEPLOY_DIR"
exec > >(tee -a "$RECEIPT") 2>&1

ROLLBACK_ARMED=0
rollback() {
  local rc=$?
  trap - ERR INT TERM
  if [[ "$ROLLBACK_ARMED" -eq 1 ]]; then
    echo "=== ROLLBACK PRESENTATION ==="
    if [[ -f "$DEPLOY_DIR/previous-current" ]]; then
      ln -sfn "$(cat "$DEPLOY_DIR/previous-current")" "$CURRENT"
    fi
    if [[ -f "$DEPLOY_DIR/previous-dropin" ]]; then
      cp -a "$DEPLOY_DIR/previous-dropin" "$DROP"
    fi
    systemctl daemon-reload || true
    systemctl restart fresh-rotation-web.service || true
    echo "FINAL_STATUS=FAIL_PHASE10A_PRESENTATION_ROLLED_BACK"
    echo "RC=$rc"
  fi
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_PHASE10A_BLOCKER_TAXONOMY_RESEARCH_V1"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "CHANGE_TYPE=RESEARCH_OBSERVER_AND_PRESENTATION"
echo "CANONICAL_BEHAVIOR_CHANGE=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"

echo
echo "=== 1. APP RUNTIME EXACT BLOB PARITY ==="
check_app() {
  local rel="$1" expected="$2" actual
  actual="$(git hash-object "$APP/$rel")"
  [[ "$actual" == "$expected" ]]
  echo "PASS $rel $actual"
}
check_app screener_v33/spot_v4/blocker_taxonomy_research_v1.py fbac991ddf7f1566fc848710be4f4fa23acae57e
check_app scripts/spot_v4_blocker_taxonomy_research_v1.py 1d1c3175bb6adce52c54ab20b18f6e4e756630ae
check_app scripts/spot_v4_strategy_matrix_shadow_v1.py fdb86d909abe0784436a7a32ced8c2b75270f077
echo "APP_RUNTIME_BLOB_PARITY=3/3_PASS"

echo
echo "=== 2. TAXONOMY STATE ACCEPTANCE ==="
"$PY" - <<'PY'
import json
from datetime import datetime, timezone
p="/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_blocker_taxonomy_research_v1/latest.json"
d=json.load(open(p))
assert d.get("model")=="SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1"
assert d.get("canonical_gate_bypassed") is False
assert d.get("decision_authority")=="NONE"
assert d.get("execution_effect")=="NONE"
assert d.get("be_mutation") is False
assert d.get("live_order_change") is False
rows=d.get("contexts")
assert isinstance(rows,list) and rows
assert all(r.get("canonical_gate_bypassed") is False for r in rows)
assert all(r.get("blocker_class") in {"HARD","RESEARCH","INFO"} for r in rows)
assert all(r.get("root_gate_phase") in {"P5","P6","P7","P8"} for r in rows)
print("TAXONOMY_STATE=PASS")
print("OPPORTUNITIES="+str(d.get("opportunity_count")))
print("READY="+str(d.get("canonical_ready_count")))
print("BLOCKER_CLASSES="+json.dumps(d.get("blocker_class_counts"),sort_keys=True))
print("UNKNOWN_TAXONOMY="+str(d.get("unknown_taxonomy_count")))
PY

echo
echo "=== 3. PRESENTATION STAGING BLOB PARITY ==="
check_stage() {
  local rel="$1" expected="$2" actual
  actual="$(git hash-object "$STAGE/$rel")"
  [[ "$actual" == "$expected" ]]
  echo "PASS $rel $actual"
}
check_stage spot_v4_web/__init__.py 70e7c006c5dbffc1a60ab8835b440681668fed95
check_stage spot_v4_web/adapter.py e9b9f7d85b2875d22e3e2866155b63e2b39560db
check_stage spot_v4_web/app.py c75ed1e7a62b6e214d2951548f8b16726d4af551
check_stage spot_v4_web/static/app.css 3ee090a36a04b807deb5b4747312101ada93ee89
check_stage spot_v4_web/static/app.js 3b9c9bdf888bdcc00a51945e45d7418e2db1393d
check_stage spot_v4_web/static/index.html 4addcd260d1b15f2a2506848d67ff4ee8e034558
check_stage spot_v4_web/static/performance.html 7503ba6cc7bd63aeaa7692cc8436dc7096b1d6e7
check_stage spot_v4_web/static/performance.js 32509f697df4da0ba516bc1cf170603c710bd371
check_stage deploy/phase9d/presentation.conf caa6aac36de09072bc91464b28ad974c61798078
echo "PRESENTATION_STAGING_PARITY=9/9_PASS"

echo
echo "=== 4. SAFETY BOUNDARY ==="
systemctl is-active --quiet spot-v4-unified-bs-v1.timer
systemctl is-active --quiet spot-v4-canonical-signal-dev-paper-v1.timer
systemctl is-active --quiet fresh-rotation-web.service
! systemctl is-active --quiet fresh-rotation-top10.timer
! systemctl is-active --quiet fresh-rotation-signal-dev.timer
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
echo "BE_TIMERS_ENABLED=0"

echo
echo "=== 5. BACKUP PRESENTATION ==="
readlink -f "$CURRENT" > "$DEPLOY_DIR/previous-current"
cp -a "$DROP" "$DEPLOY_DIR/previous-dropin"

echo
echo "=== 6. BUILD IMMUTABLE RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
chmod -R a+rX,go-w "$RELEASE"

echo
echo "=== 7. READ-ONLY PRESENTATION PREFLIGHT ==="
cd "$RELEASE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$RELEASE" "$PY" - <<'PY'
from spot_v4_web.app import latest
d=latest()
assert d["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
assert d["ui"]["legacy_fallback"] is False
assert d["ui"]["be_connected"] is False
for row in d.get("rotation_candidates") or []:
    bs=row.get("bs_dev") or {}
    assert bs.get("canonical_gate_bypassed") is False
    root=bs.get("root_blocker")
    if root:
        assert root.get("phase") in {"P5","P6","P7","P8"}
        assert root.get("code")!="PHASE3_UPSTREAM_CONTEXT_INCOMPLETE"
        assert bs.get("blocker_class") in {"HARD","RESEARCH","INFO"}
print("READ_ONLY_PRESENTATION_PREFLIGHT=PASS")
print("CANDIDATES="+str(len(d.get("rotation_candidates") or [])))
print("CANONICAL_READY_COUNT="+str(d.get("canonical_ready_count")))
PY

grep -q '/static/app.css?v=10a1' "$RELEASE/spot_v4_web/static/index.html"
grep -q '/static/app.js?v=10a1' "$RELEASE/spot_v4_web/static/index.html"
grep -q 'blockerClass' "$RELEASE/spot_v4_web/static/app.js"
grep -q 'spot_v4_blocker_taxonomy_research_v1/latest.json' "$RELEASE/spot_v4_web/adapter.py"
echo "PHASE10A_UI_CONTRACT=PASS"

echo
echo "=== 8. ATOMIC PRESENTATION CUTOVER ==="
ROLLBACK_ARMED=1
ln -sfn "$RELEASE" "$BASE/presentation/current.next"
mv -Tf "$BASE/presentation/current.next" "$CURRENT"
install -o root -g root -m 0644 "$STAGE/deploy/phase9d/presentation.conf" "$DROP"
systemctl daemon-reload
systemctl restart fresh-rotation-web.service
systemctl is-active --quiet fresh-rotation-web.service

echo
echo "=== 9. HTTP ACCEPTANCE ==="
"$PY" - <<'PY'
import json, urllib.request, urllib.error, time
for attempt in range(10):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8877/api/latest",timeout=5) as r:
            d=json.load(r)
        assert d["ui"]["model"]=="SPOT_V4_CANONICAL_PRESENTATION_V1"
        assert d["ui"]["legacy_fallback"] is False
        assert d["ui"]["be_connected"] is False
        rows=d.get("rotation_candidates") or []
        for row in rows:
            bs=row.get("bs_dev") or {}
            assert bs.get("canonical_gate_bypassed") is False
            root=bs.get("root_blocker")
            if root:
                assert root.get("phase") in {"P5","P6","P7","P8"}
                assert root.get("code")!="PHASE3_UPSTREAM_CONTEXT_INCOMPLETE"
                assert bs.get("blocker_class") in {"HARD","RESEARCH","INFO"}

        with urllib.request.urlopen("http://127.0.0.1:8877/",timeout=5) as r:
            html=r.read().decode()
            assert "/static/app.js?v=10a1" in html

        with urllib.request.urlopen("http://127.0.0.1:8877/static/app.js?v=10a1",timeout=5) as r:
            js=r.read().decode()
            assert "RESEARCH" in js and "HARD" in js and "blockerPhase" in js

        try:
            urllib.request.urlopen("http://127.0.0.1:8877/static/runtime/active_signals.json",timeout=5)
        except urllib.error.HTTPError as e:
            assert e.code==404
        else:
            raise AssertionError("LEGACY_STATIC_ROUTE_ACTIVE")

        print("HTTP_PHASE10A_ACCEPTANCE=PASS")
        print("UI_STATUS="+str(d["ui"]["status"]))
        print("CANDIDATES="+str(len(rows)))
        break
    except Exception:
        if attempt==9:
            raise
        time.sleep(1)
PY

echo
echo "=== 10. FINAL BOUNDARY ==="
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

echo "CANONICAL_GATE_BYPASSED=FALSE"
echo "DECISION_AUTHORITY=NONE"
echo "BE_TIMERS_ENABLED=0"
echo "LIVE_ORDER_CHANGE=NO"
echo "CURRENT_RELEASE=$RELEASE"
echo "ROLLBACK_COMMAND=bash $DEPLOY_DIR/rollback.sh"
echo "FINAL_STATUS=PASS_PHASE10A_BLOCKER_TAXONOMY_CUTOVER"

ROLLBACK_ARMED=0
trap - ERR INT TERM
