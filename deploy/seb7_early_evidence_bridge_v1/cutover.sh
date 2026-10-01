#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || { echo "ROOT_REQUIRED: sudo bash $0 <exact_git_sha>"; exit 77; }
[[ "$#" -eq 1 ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }

BASE=/home/coin_screener_v4_0_0_rc1_1
APP="$BASE/app"
GIT=/home/bottrade-spot-sync
COREPY="$BASE/.venv/bin/python"
UIPY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_SEB7_EARLY_EVIDENCE-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_seb7_${SHORT}_${STAMP}"
BACKUP="$DEPLOY_DIR/core-backup"
OLD_PRESENTATION="$(readlink -f "$CURRENT" || true)"
CUTOVER_STARTED=0
BRIDGE_ROOT="$BASE/research/spot_v4_early_evidence_bridge_v1"
FORWARD_ROOT="$BASE/research/spot_v4_early_evidence_forward_validation_v1"
BRIDGE_EXISTED=0
FORWARD_EXISTED=0

CORE_RELS=(
  "screener_v33/spot_v4/early_evidence_bridge_v1.py"
  "screener_v33/spot_v4/early_evidence_forward_validation_v1.py"
  "screener_v33/spot_v4/external_intelligence_shadow_v1.py"
  "scripts/spot_v4_early_evidence_bridge_v1.py"
  "scripts/spot_v4_early_evidence_forward_validation_v1.py"
  "scripts/spot_v4_external_intelligence_shadow_v1.py"
)

mkdir -p "$DEPLOY_DIR" "$BACKUP"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

gitc() { git -c safe.directory="$GIT" -C "$GIT" "$@"; }

wait_health() {
  for _ in $(seq 1 30); do
    curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

restore_core() {
  for rel in "${CORE_RELS[@]}"; do
    target="$APP/$rel"
    backup="$BACKUP/$rel"
    marker="$BACKUP/$rel.__ABSENT__"
    if [[ -f "$backup" ]]; then
      install -D -m "$(stat -c '%a' "$backup")" "$backup" "$target"
    elif [[ -f "$marker" ]]; then
      rm -f "$target"
    fi
  done
}

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$CUTOVER_STARTED" -eq 1 ]]; then
    echo
    echo "=== AUTO ROLLBACK ==="
    restore_core
    if [[ -n "$OLD_PRESENTATION" && -d "$OLD_PRESENTATION" ]]; then
      ln -sfn "$OLD_PRESENTATION" "$CURRENT.rollback"
      mv -Tf "$CURRENT.rollback" "$CURRENT"
      systemctl restart fresh-rotation-web.service
      wait_health || true
    fi
    [[ "$BRIDGE_EXISTED" -eq 1 ]] || rm -rf "$BRIDGE_ROOT"
    [[ "$FORWARD_EXISTED" -eq 1 ]] || rm -rf "$FORWARD_ROOT"
    echo "FINAL_STATUS=FAIL_SEB7_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD_PRESENTATION"
  else
    echo "FINAL_STATUS=FAIL_SEB7_PRECUTOVER_NO_RUNTIME_CHANGE"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_SEB7_EARLY_EVIDENCE_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "OLD_PRESENTATION=$OLD_PRESENTATION"
echo "NEW_PRESENTATION=$RELEASE"
echo "CHANGE_TYPE=RESEARCH_PLUS_PRESENTATION_ONLY"
echo "BS_AUTHORITY_CHANGE=NO"
echo "READY_CHANGE=NO"
echo "PAPER_CHANGE=NO"
echo "TELEGRAM_CHANGE=NO"
echo "BE_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "NEW_SCHEDULER=NO"
echo "THRESHOLD_CHANGE=NO"
echo "ANTI_CHASE_CHANGE=NO"

echo
echo "=== 1. EXACT SHA / SCRIPT PROVENANCE ==="
gitc fetch origin main
gitc cat-file -e "$SHA^{commit}"
SCRIPT_REL=deploy/seb7_early_evidence_bridge_v1/cutover.sh
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL_SCRIPT_BLOB="$(gitc hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"
echo "SCRIPT_BLOB=$ACTUAL_SCRIPT_BLOB"

echo
echo "=== 2. SAFETY BOUNDARY BEFORE ==="
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
BE_ENABLED="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED" ]]
echo "BE_TIMERS_ENABLED=0"

[[ -d "$BRIDGE_ROOT" ]] && BRIDGE_EXISTED=1
[[ -d "$FORWARD_ROOT" ]] && FORWARD_EXISTED=1

echo
echo "=== 3. STAGE EXACT GIT BLOBS ==="
rm -rf "$STAGE"
mkdir -p "$STAGE"
gitc archive "$SHA" "${CORE_RELS[@]}" spot_v4_web | tar -x -C "$STAGE"

CORE_STAGE_PASS=0
for rel in "${CORE_RELS[@]}"; do
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  CORE_STAGE_PASS=$((CORE_STAGE_PASS+1))
done
echo "CORE_STAGE_PARITY=$CORE_STAGE_PASS/${#CORE_RELS[@]} PASS"

WEB_STAGE_PASS=0
WEB_STAGE_TOTAL=0
while IFS= read -r rel; do
  WEB_STAGE_TOTAL=$((WEB_STAGE_TOTAL+1))
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  WEB_STAGE_PASS=$((WEB_STAGE_PASS+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$WEB_STAGE_TOTAL" -gt 0 && "$WEB_STAGE_PASS" -eq "$WEB_STAGE_TOTAL" ]]
echo "WEB_STAGE_PARITY=$WEB_STAGE_PASS/$WEB_STAGE_TOTAL PASS"

echo
echo "=== 4. PREDEPLOY COMPILE / PRESENTATION READ-ONLY ==="
python3 -m py_compile   "$STAGE/screener_v33/spot_v4/early_evidence_bridge_v1.py"   "$STAGE/screener_v33/spot_v4/early_evidence_forward_validation_v1.py"   "$STAGE/screener_v33/spot_v4/external_intelligence_shadow_v1.py"   "$STAGE/scripts/spot_v4_early_evidence_bridge_v1.py"   "$STAGE/scripts/spot_v4_early_evidence_forward_validation_v1.py"   "$STAGE/scripts/spot_v4_external_intelligence_shadow_v1.py"

cd "$STAGE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$UIPY" - <<'PY'
import spot_v4_web.app as appmod
root=appmod.live_root()
assert root["ui"]["decision_authority"]=="NONE"
assert root["ui"]["execution_effect"]=="NONE"
assert "early_evidence_candidates" in root
print("PRESENTATION_READ_ONLY_PREFLIGHT=PASS")
print("EARLY_EVIDENCE_CANDIDATES="+str(len(root.get("early_evidence_candidates") or [])))
PY

echo
echo "=== 5. BACKUP CORE ==="
for rel in "${CORE_RELS[@]}"; do
  target="$APP/$rel"
  backup="$BACKUP/$rel"
  mkdir -p "$(dirname "$backup")"
  if [[ -f "$target" ]]; then
    cp -a "$target" "$backup"
  else
    : > "$backup.__ABSENT__"
  fi
done

cat > "$ROLLBACK_SCRIPT" <<EOF
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
APP="$APP"
BACKUP="$BACKUP"
CURRENT="$CURRENT"
OLD_PRESENTATION="$OLD_PRESENTATION"
BRIDGE_ROOT="$BRIDGE_ROOT"
FORWARD_ROOT="$FORWARD_ROOT"
BRIDGE_EXISTED="$BRIDGE_EXISTED"
FORWARD_EXISTED="$FORWARD_EXISTED"
EOF
for rel in "${CORE_RELS[@]}"; do printf "CORE_RELS+=(%q)\n" "$rel" >> "$ROLLBACK_SCRIPT"; done
cat >> "$ROLLBACK_SCRIPT" <<'EOF'
for rel in "${CORE_RELS[@]}"; do
  target="$APP/$rel"; backup="$BACKUP/$rel"; marker="$BACKUP/$rel.__ABSENT__"
  if [[ -f "$backup" ]]; then install -D -m "$(stat -c '%a' "$backup")" "$backup" "$target"
  elif [[ -f "$marker" ]]; then rm -f "$target"; fi
done
if [[ -n "$OLD_PRESENTATION" && -d "$OLD_PRESENTATION" ]]; then
  ln -sfn "$OLD_PRESENTATION" "$CURRENT.rollback"
  mv -Tf "$CURRENT.rollback" "$CURRENT"
  systemctl restart fresh-rotation-web.service
fi
[[ "$BRIDGE_EXISTED" -eq 1 ]] || rm -rf "$BRIDGE_ROOT"
[[ "$FORWARD_EXISTED" -eq 1 ]] || rm -rf "$FORWARD_ROOT"
echo "ROLLBACK_SEB7=PASS"
EOF
chmod 0700 "$ROLLBACK_SCRIPT"

echo
echo "=== 6. CORE EXACT-SHA CUTOVER ==="
CUTOVER_STARTED=1
for rel in "${CORE_RELS[@]}"; do
  mode=0644
  [[ "$rel" == scripts/* ]] && mode=0755
  install -D -m "$mode" "$STAGE/$rel" "$APP/$rel"
done

CORE_RUNTIME_PASS=0
for rel in "${CORE_RELS[@]}"; do
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$APP/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  CORE_RUNTIME_PASS=$((CORE_RUNTIME_PASS+1))
done
echo "CORE_RUNTIME_PARITY=$CORE_RUNTIME_PASS/${#CORE_RELS[@]} PASS"

PYTHONPATH="$APP" "$COREPY" -m py_compile   "$APP/screener_v33/spot_v4/early_evidence_bridge_v1.py"   "$APP/screener_v33/spot_v4/early_evidence_forward_validation_v1.py"   "$APP/screener_v33/spot_v4/external_intelligence_shadow_v1.py"   "$APP/scripts/spot_v4_early_evidence_bridge_v1.py"   "$APP/scripts/spot_v4_early_evidence_forward_validation_v1.py"   "$APP/scripts/spot_v4_external_intelligence_shadow_v1.py"
echo "CORE_RUNTIME_COMPILE=PASS"

echo
echo "=== 7. FIRST PRODUCTION RESEARCH CYCLE ==="
PYTHONPATH="$APP" "$COREPY" "$APP/scripts/spot_v4_external_intelligence_shadow_v1.py"   | tee "$DEPLOY_DIR/first-research-cycle.txt"

BRIDGE_ROOT="$BRIDGE_ROOT" FORWARD_ROOT="$FORWARD_ROOT" "$COREPY" - <<'PY'
import json, os
from datetime import datetime, timezone
from pathlib import Path

def dt(v):
    x=datetime.fromisoformat(str(v).replace("Z","+00:00"))
    if x.tzinfo is None: x=x.replace(tzinfo=timezone.utc)
    return x.astimezone(timezone.utc)

b=json.loads((Path(os.environ["BRIDGE_ROOT"])/"latest.json").read_text())
f=json.loads((Path(os.environ["FORWARD_ROOT"])/"latest.json").read_text())
s=json.loads((Path(os.environ["FORWARD_ROOT"])/"summary_latest.json").read_text())
assert b["model"]=="SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"
assert b["schema_version"]=="1.1.0"
assert b["authority"]["decision_authority"]=="NONE"
assert b["authority"]["execution_effect"]=="NONE"
assert f["model"]=="SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1"
assert f["schema_version"]=="1.0.0"
assert f["authority"]["decision_authority"]=="NONE"
assert f["authority"]["execution_effect"]=="NONE"
assert f["policy"]["historical_backfill_as_forward"] is False
assert f["policy"]["no_threshold_tuning_same_cohort"] is True
assert f["policy"]["automatic_promotion"] is False
water=dt(f["activation_watermark"])
for row in f.get("rows") or []:
    assert dt(row["external_first_seen_at"]) >= water
assert s["decision_authority"]=="NONE"
assert s["execution_effect"]=="NONE"
print("EARLY_BRIDGE_RUNTIME_ACCEPTANCE=PASS")
print("FORWARD_ACTIVATION_WATERMARK="+f["activation_watermark"])
print("FORWARD_REGISTERED="+str(f["summary"]["external_detection_count"]))
print("FORWARD_RESOLVED_6H="+str(f["summary"]["resolved_6h_count"]))
print("FORWARD_VERDICT="+str(f["summary"]["verdict"]))
print("FORWARD_VERDICT_REASON="+str(f["summary"]["verdict_reason"]))
print("BRIDGE_EPISODES="+str(b["counts"]["episodes_retained"]))
print("BRIDGE_FRESH="+str(b["counts"]["fresh_episodes"]))
PY

echo
echo "=== 8. IMMUTABLE PRESENTATION RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +

WEB_RELEASE_PASS=0
while IFS= read -r rel; do
  exp="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  WEB_RELEASE_PASS=$((WEB_RELEASE_PASS+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$WEB_RELEASE_PASS" -eq "$WEB_STAGE_TOTAL" ]]
echo "WEB_RELEASE_PARITY=$WEB_RELEASE_PASS/$WEB_STAGE_TOTAL PASS"

echo
echo "=== 9. ATOMIC PRESENTATION CUTOVER ==="
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service
wait_health
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
echo "PRESENTATION_CURRENT=$RELEASE"

echo
echo "=== 10. HTTP / AUTHORITY ACCEPTANCE ==="
"$UIPY" - <<'PY'
import json, urllib.request
base="http://127.0.0.1:8877"
def get(path):
    with urllib.request.urlopen(base+path, timeout=20) as r:
        assert r.status==200
        return r.read()

health=json.loads(get("/health"))
root=json.loads(get("/api/v3/live-root"))
full=json.loads(get("/api/latest"))
html=get("/").decode()
assert root["ui"]["decision_authority"]=="NONE"
assert root["ui"]["execution_effect"]=="NONE"
assert "early_evidence_candidates" in root
assert full["ui"]["decision_authority"]=="NONE"
assert full["ui"]["be_connected"] is False
assert "Trade Decision Board" in html
assert "Candidate Detail" in html
for row in root.get("early_evidence_candidates") or []:
    assert row.get("attention_only") is True
    assert row.get("entry_now") is not True
    assert row.get("decision_authority") == "NONE"
    assert row.get("execution_effect") == "NONE"
    assert row.get("automatic_promotion") is False
    assert row.get("ready_mutation") is False
    assert row.get("paper_mutation") is False
    assert row.get("telegram_mutation") is False
    assert row.get("be_mutation") is False
    assert row.get("live_order_change") is False
print("HTTP_ACCEPTANCE=PASS")
print("EARLY_BOARD_ROWS="+str(len(root.get("early_evidence_candidates") or [])))
print("READY_PENDING="+str(len(root.get("ready_pending_positions") or [])))
print("OPEN_POSITIONS="+str(len(root.get("open_positions") or [])))
PY

echo
echo "=== 11. FINAL SAFETY / PARITY ==="
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
BE_ENABLED_AFTER="$(systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null | awk '$2=="enabled"{print $1}' || true)"
[[ -z "$BE_ENABLED_AFTER" ]]
echo "UNIFIED_BS_TIMER=active"
echo "PAPER_TIMER=active"
echo "FRESH_ROTATION_WEB=active"
echo "BE_TIMERS_ENABLED=0"
echo "UNIFIED_BS_RESTART=NO"
echo "SIGNAL_DEV_RESTART=NO"
echo "FRESH_ROTATION_WEB_RESTART=YES"
echo "NEW_SCHEDULER=NO"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "ROLLBACK=$ROLLBACK_SCRIPT"
echo "RECEIPT=$RECEIPT"
echo "FINAL_STATUS=PASS_SEB7_EARLY_EVIDENCE_EXACT_SHA_CUTOVER"

CUTOVER_STARTED=0
trap - ERR INT TERM
rm -rf "$STAGE"
