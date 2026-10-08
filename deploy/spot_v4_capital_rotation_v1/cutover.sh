#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || {
  echo "ROOT_REQUIRED"
  exit 77
}
[[ "$#" -eq 1 ]] || {
  echo "USAGE: $0 <exact_git_sha>"
  exit 78
}
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || {
  echo "EXACT_GIT_SHA_REQUIRED"
  exit 78
}

BASE=/home/coin_screener_v4_0_0_rc1_1
APP="$BASE/app"
GIT=/home/bottrade-spot-sync
DATA=/mnt/bottrade-data
PRES="$BASE/presentation"
CURRENT="$PRES/current"
RELEASE="$PRES/releases/$SHA"
RESEARCH="$BASE/research/spot_v4_capital_rotation_v1"
TESTPY=/mnt/spot/ext/tmp/pr560-mtf-parent-20261003/.venv-test/bin/python
COREPY="$BASE/.venv/bin/python"
WEBPY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="$(printf '%.8s' "$SHA")"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_CAPITAL_ROTATION_V1-$SHORT-$STAMP"
STAGE="/mnt/spot/ext/tmp/spot_v4_capital_rotation_v1_$SHORT-$STAMP"
BACKUP="$DEPLOY_DIR/app-backup"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"
PREV_PRESENTATION="$(readlink -f "$CURRENT" || true)"
SCRIPT_REL=deploy/spot_v4_capital_rotation_v1/cutover.sh
PAPER_TIMER_WAS_ACTIVE=0
APP_MUTATED=0
PRESENTATION_MUTATED=0

APP_RELS=(
  config/spot_v4_capital_rotation_sector_taxonomy_v1.json
  config/spot_v4_capital_rotation_fixture_cohort_v1.json
  screener_v33/spot_v4/capital_rotation_history_v1.py
  screener_v33/spot_v4/capital_rotation_v1.py
  screener_v33/spot_v4/capital_rotation_base_adapter_v1.py
  screener_v33/spot_v4/capital_rotation_daily_return_cache_v1.py
  screener_v33/spot_v4/capital_rotation_flow_adapter_v1.py
  screener_v33/spot_v4/capital_rotation_oi_adapter_v1.py
  screener_v33/spot_v4/capital_rotation_room_adapter_v1.py
  screener_v33/spot_v4/capital_rotation_structure_adapter_v1.py
  screener_v33/spot_v4/capital_rotation_sector_map_v1.py
  screener_v33/spot_v4/capital_rotation_scoring_v1.py
  screener_v33/spot_v4/capital_rotation_replay_v1.py
  screener_v33/spot_v4/capital_rotation_live_context_v1.py
  screener_v33/spot_v4/capital_rotation_shadow_v1.py
  screener_v33/spot_v4/capital_rotation_validation_v1.py
  scripts/spot_v4_capital_rotation_backfill_v1.py
  scripts/spot_v4_capital_rotation_memory_v1.py
  scripts/spot_v4_capital_rotation_replay_v1.py
  scripts/spot_v4_capital_rotation_shadow_v1.py
  scripts/spot_v4_capital_rotation_validate_v1.py
  scripts/spot_v4_canonical_signal_dev_paper_v1.py
)

TEST_RELS=(
  tests/test_spot_v4_capital_rotation_history_v1.py
  tests/test_spot_v4_capital_rotation_base_adapter_v1.py
  tests/test_spot_v4_capital_rotation_daily_return_cache_v1.py
  tests/test_spot_v4_capital_rotation_flow_adapter_v1.py
  tests/test_spot_v4_capital_rotation_oi_adapter_v1.py
  tests/test_spot_v4_capital_rotation_room_adapter_v1.py
  tests/test_spot_v4_capital_rotation_structure_adapter_v1.py
  tests/test_spot_v4_capital_rotation_e5a_small_n_audit.py
  tests/test_spot_v4_capital_rotation_e5b_small_n_observability.py
  tests/test_spot_v4_capital_rotation_v1.py
  tests/test_spot_v4_capital_rotation_sector_map_v1.py
  tests/test_spot_v4_capital_rotation_scoring_v1.py
  tests/test_spot_v4_capital_rotation_replay_v1.py
  tests/test_spot_v4_capital_rotation_live_context_v1.py
  tests/test_spot_v4_capital_rotation_shadow_v1.py
  tests/test_spot_v4_capital_rotation_validation_v1.py
  tests/test_spot_v4_capital_rotation_paper_sidecar_v1.py
  tests/test_spot_v4_capital_rotation_deploy_v1.py
  tests/test_spot_v4_capital_rotation_ui_v1.py
  tests/test_spot_v4_capital_rotation_ui_correctness_v2.py
  tests/test_spot_v4_capital_rotation_candidate_detail_v2.py
  tests/test_spot_v4_capital_rotation_replay_ui_v2.py
  tests/test_spot_v4_capital_rotation_taxonomy_infrastructure_v1.py
  tests/test_spot_v4_major_mover_precursor_v1.py
  tests/test_spot_v4_sonar_fast_qualification_v1.py
  tests/test_spot_v4_sonar_entry_decision_forward_validation_v1.py
)

mkdir -p "$DEPLOY_DIR" "$BACKUP"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

gitc() { git -c safe.directory="$GIT" -C "$GIT" "$@"; }

wait_web() {
  for _ in $(seq 1 40); do
    if curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  return 1
}

restore_app() {
  set +e
  for rel in "${APP_RELS[@]}"; do
    dst="$APP/$rel"
    bak="$BACKUP/$rel"
    absent="$BACKUP/.absent/$rel"
    if [[ -f "$bak" ]]; then
      mkdir -p "$(dirname "$dst")"
      cp -a "$bak" "$dst.rollback"
      mv -Tf "$dst.rollback" "$dst"
    elif [[ -f "$absent" ]]; then
      rm -f "$dst"
    fi
  done
}

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  echo
  echo "=== AUTO ROLLBACK ==="
  if [[ "$APP_MUTATED" -eq 1 ]]; then
    restore_app
    echo "APP_ROLLBACK=ATTEMPTED"
  fi
  if [[ "$PRESENTATION_MUTATED" -eq 1 && -n "$PREV_PRESENTATION" && -d "$PREV_PRESENTATION" ]]; then
    ln -sfn "$PREV_PRESENTATION" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service || true
    wait_web || true
    echo "PRESENTATION_ROLLBACK=ATTEMPTED"
  fi
  if [[ "$PAPER_TIMER_WAS_ACTIVE" -eq 1 ]]; then
    systemctl start spot-v4-canonical-signal-dev-paper-v1.timer || true
  fi
  echo "FINAL_STATUS=FAIL_CAPITAL_ROTATION_V1_ROLLED_BACK"
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_CAPITAL_ROTATION_V1_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "PREVIOUS_PRESENTATION=$PREV_PRESENTATION"
echo "CHANGE_TYPE=SHADOW_RESEARCH_PLUS_PRESENTATION"
echo "DECISION_AUTHORITY=NONE"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "NEW_SCHEDULER=NO"

echo
echo "=== 1. EXACT SHA / DEPLOY SCRIPT PROVENANCE ==="
# Bring the latest canonical main into this otherwise stale deployment clone.
# Do not update its checkout; the supplied commit remains the ONLY deploy source.
# Fail closed if the SHA is not reachable from canonical main.
gitc fetch --no-tags origin main
gitc cat-file -e "$SHA^{commit}"
gitc merge-base --is-ancestor "$SHA" FETCH_HEAD
echo "EXACT_SHA_IS_MERGED_MAIN_ANCESTOR=PASS"
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:$SCRIPT_REL")"
ACTUAL_SCRIPT_BLOB="$(gitc hash-object "$0")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"
echo "SCRIPT_BLOB=$ACTUAL_SCRIPT_BLOB"

echo
echo "=== 2. PRE-CUTOVER SAFETY BOUNDARY ==="
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
PAPER_TIMER_WAS_ACTIVE=1

# BE boundary is authority-aware, not name-prefix-only.
# The durable custom-signal intake timer is allowed to remain enabled only
# while systemd proves it is demo-only, network-isolated, and hard-blocked
# from both Spot and Futures live orders. Any other enabled bottrade-execute
# timer remains a cutover blocker.
SAFE_DEMO_BE_TIMER="bottrade-execute-custom-signal-intake.timer"
SAFE_DEMO_BE_SERVICE="bottrade-execute-custom-signal-intake.service"
mapfile -t BE_ENABLED < <(
  systemctl list-unit-files 'bottrade-execute*.timer' --no-legend --no-pager 2>/dev/null |
    awk '$2=="enabled"{print $1}'
)
UNSAFE_BE_ENABLED=()
SAFE_DEMO_BE_PRESENT=0
for unit in "${BE_ENABLED[@]}"; do
  if [[ "$unit" == "$SAFE_DEMO_BE_TIMER" ]]; then
    SAFE_DEMO_BE_PRESENT=1
    env_line="$(systemctl show "$SAFE_DEMO_BE_SERVICE" -p Environment --value)"
    [[ " $env_line " == *" EXECUTION_ENV=demo "* ]]
    [[ " $env_line " == *" SPOT_LIVE_ENABLED=false "* ]]
    [[ " $env_line " == *" FUTURES_LIVE_ENABLED=false "* ]]
    [[ " $env_line " == *" BLOCK_SPOT_LIVE_ORDER=true "* ]]
    [[ " $env_line " == *" BLOCK_FUTURES_LIVE_ORDER=true "* ]]
    [[ "$(systemctl show "$SAFE_DEMO_BE_SERVICE" -p PrivateNetwork --value)" == yes ]]
    [[ "$(systemctl show "$SAFE_DEMO_BE_SERVICE" -p RestrictAddressFamilies --value)" == AF_UNIX ]]
    [[ "$(systemctl show "$SAFE_DEMO_BE_SERVICE" -p User --value)" == bottrade-execute ]]
  else
    UNSAFE_BE_ENABLED+=("$unit")
  fi
done
[[ "${#UNSAFE_BE_ENABLED[@]}" -eq 0 ]]

echo "UNIFIED_BS_TIMER=ACTIVE"
echo "PAPER_TIMER=ACTIVE"
echo "WEB_SERVICE=ACTIVE"
echo "LIVE_CAPABLE_BE_TIMERS_ENABLED=0"
if [[ "$SAFE_DEMO_BE_PRESENT" -eq 1 ]]; then
  echo "SAFE_DEMO_BE_TIMER=$SAFE_DEMO_BE_TIMER"
  echo "SAFE_DEMO_BE_ENV=demo"
  echo "SAFE_DEMO_BE_LIVE_ORDER_BLOCK=PASS"
  echo "SAFE_DEMO_BE_NETWORK_ISOLATION=PASS"
fi

echo
echo "=== 3. STAGE EXACT GIT BLOBS ==="
rm -rf "$STAGE"
mkdir -p "$STAGE"
# Predeploy regression imports shared Spot V4 modules outside APP_RELS/TEST_RELS.
# Stage the complete exact-SHA repository so pytest cannot accidentally depend on
# whichever modules happen to exist in the current runtime checkout.
gitc archive "$SHA" | tar -x -C "$STAGE"

for rel in "${APP_RELS[@]}" "${TEST_RELS[@]}"; do
  expected="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  actual="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$expected" == "$actual" ]]
done
echo "STAGE_APP_TEST_PARITY=PASS"

echo
echo "=== 4. PREDEPLOY REGRESSION ==="
cd "$STAGE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$TESTPY" -m pytest -q "${TEST_RELS[@]}"
if command -v node >/dev/null 2>&1; then
  node --check "$STAGE/spot_v4_web/static/capital-rotation.js"
fi
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$WEBPY" - <<'PY'
from pathlib import Path
import spot_v4_web.app as web
assert (Path(web.STATIC) / "capital-rotation.html").is_file()
assert web.CAPITAL_ROTATION_ROOT.name == "spot_v4_capital_rotation_v1"
page = web.capital_rotation()
assert str(page.path).endswith("capital-rotation.html")
print("WEB_IMPORT_PREFLIGHT=PASS")
PY
echo "PREDEPLOY_REGRESSION=PASS"

echo
echo "=== 5. BACKUP APP TARGETS ==="
for rel in "${APP_RELS[@]}"; do
  src="$APP/$rel"
  if [[ -e "$src" ]]; then
    mkdir -p "$BACKUP/$(dirname "$rel")"
    cp -a "$src" "$BACKUP/$rel"
  else
    mkdir -p "$BACKUP/.absent/$(dirname "$rel")"
    : > "$BACKUP/.absent/$rel"
  fi
done
echo "APP_BACKUP=PASS"

echo
echo "=== 6. QUIESCE PAPER TIMER ==="
systemctl stop spot-v4-canonical-signal-dev-paper-v1.timer
for _ in $(seq 1 90); do
  state="$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.service || true)"
  [[ "$state" != active && "$state" != activating ]] && break
  sleep 1
done
state="$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.service || true)"
[[ "$state" != active && "$state" != activating ]]
echo "PAPER_QUIESCED=PASS"

echo
echo "=== 7. APP CUTOVER ==="
APP_MUTATED=1
for rel in "${APP_RELS[@]}"; do
  src="$STAGE/$rel"
  dst="$APP/$rel"
  mkdir -p "$(dirname "$dst")"
  mode=0644
  [[ "$rel" == scripts/* ]] && mode=0755
  install -m "$mode" "$src" "$dst.next"
  chown root:root "$dst.next"
  mv -Tf "$dst.next" "$dst"
  expected="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  actual="$(sha256sum "$dst" | awk '{print $1}')"
  [[ "$expected" == "$actual" ]]
  echo "APP_PARITY_PASS $rel $actual"
done
echo "APP_RUNTIME_PARITY=PASS"

echo
echo "=== 8. BUILD IMMUTABLE PRESENTATION RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"
  cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +

WEB_TOTAL=0
WEB_PASS=0
while IFS= read -r rel; do
  WEB_TOTAL=$((WEB_TOTAL+1))
  expected="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  actual="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$expected" == "$actual" ]]
  WEB_PASS=$((WEB_PASS+1))
done < <(gitc ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$WEB_TOTAL" -gt 0 && "$WEB_PASS" -eq "$WEB_TOTAL" ]]
echo "PRESENTATION_RELEASE_PARITY=$WEB_PASS/$WEB_TOTAL PASS"

echo
echo "=== 9. SHADOW FIRST CYCLE + VALIDATION ==="
mkdir -p "$RESEARCH"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" "$COREPY"   "$APP/scripts/spot_v4_capital_rotation_shadow_v1.py"   --runtime-root "$BASE"   --data-root "$DATA"   --taxonomy "$BASE/research/spot_v4_global_taxonomy_v2/t10/primary_breadth_taxonomy.json"   --state-root "$RESEARCH"

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" "$COREPY"   "$APP/scripts/spot_v4_capital_rotation_validate_v1.py"   --data-root "$DATA"   --output-root "$RESEARCH/validation"

"$COREPY" - <<'PY'
import json
from pathlib import Path
root=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1")
latest=json.loads((root/"latest.json").read_text())
summary=json.loads((root/"validation/summary.json").read_text())
state=json.loads((root/"state.json").read_text())
assert latest["model"]=="SPOT_V4_CAPITAL_ROTATION_SHADOW_V1"
assert latest["schema_version"]=="1.8.0", "SHADOW_SCHEMA_NOT_E5B"
assert len(latest["sectors"])==20, "SECTOR_COUNT_DRIFT"
assert latest["counts"]["candidates"]==390, "ELIGIBLE_CANDIDATE_DRIFT"
assert latest["taxonomy_coverage_pct"]==100.0, "TAXONOMY_COVERAGE_DRIFT"
assert all("small_n_confidence" in row for row in latest["sectors"]), "E5B_MISSING"
assert all("sector_excess_vs_alt_universe" in row for row in latest["sectors"]), "E4_MISSING"
assert all("breadth_velocity" in row for row in latest["sectors"]), "E4_BREADTH_VELOCITY_MISSING"
assert latest["authority"]["decision_authority"]=="NONE"
assert latest["authority"]["execution_effect"]=="NONE"
assert latest["authority"]["ready_mutation"] is False
assert latest["authority"]["paper_mutation"] is False
assert latest["authority"]["telegram_mutation"] is False
assert latest["authority"]["be_mutation"] is False
assert latest["authority"]["live_order_change"] is False
assert summary["promotion_status"]=="BLOCKED_SHADOW_ONLY"
assert summary["plan_11_holdout_validation"]["status"]=="PASS_MEASUREMENT_NOT_PROMOTABLE"
assert state["decision_authority"]=="NONE"
print("SHADOW_FIRST_CYCLE=PASS")
print("CANDIDATES="+str(latest["counts"]["candidates"]))
print("TAXONOMY_COVERAGE_PCT="+str(latest["taxonomy_coverage_pct"]))
print("PROMOTION_STATUS="+summary["promotion_status"])
PY

echo
echo "=== 10. ATOMIC PRESENTATION CUTOVER ==="
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
PRESENTATION_MUTATED=1
systemctl restart fresh-rotation-web.service
wait_web
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
echo "PRESENTATION_CUTOVER=PASS"

echo
echo "=== 11. HTTP ACCEPTANCE ==="
"$WEBPY" - <<'PY'
import json,time,urllib.request
base="http://127.0.0.1:8877"
def read(path):
    with urllib.request.urlopen(base+path,timeout=15) as r:
        raw=r.read()
        assert r.status==200,(path,r.status)
        return raw

health=json.loads(read("/health"))
assert health["decision_authority"]=="NONE"

html=read("/capital-rotation").decode()
assert "Capital Rotation" in html
assert "ROTATION_POTENTIAL / IGNITION_NOW / FINAL_PRIORITY ≠ BUY" in html
assert "Global Taxonomy" in html
assert 'id="coinSearch"' in html
assert 'id="copyCandidateBtn"' in html
assert 'id="copyReplayBtn"' in html
assert 'id="termsBtn"' in html
assert 'id="termsModal"' in html
assert html.count(">Copy All<")==2
assert "Rotation Potential" in html
assert "No-lookahead" in html
assert "Canonical READY" in html

# Do not hard-code a cache-buster version here. The immutable presentation
# release already has exact-SHA file parity; HTTP acceptance should verify
# that the HTML points to the Capital Rotation assets and that those exact
# served assets preserve the UI correctness contract.
import re
asset_refs=re.findall(r'(?:src|href)="(/static/capital-rotation\.(?:js|css)\?v=[^"]+)"',html)
js_ref=next((x for x in asset_refs if "capital-rotation.js?v=" in x),None)
css_ref=next((x for x in asset_refs if "capital-rotation.css?v=" in x),None)
assert js_ref,asset_refs
assert css_ref,asset_refs
js=read(js_ref).decode()
read(css_ref)
assert 'if(v===null||v===undefined||v==="")return null' in js
assert "component_coverage" in js
assert "Member coverage" in js
assert '$("coinSearch").addEventListener("input",renderCandidates)' in js
assert "function candidateCopyText(row)" in js
assert "function replayCopyText(p)" in js
assert "CAPITAL ROTATION — CANDIDATE DETAIL" in js
assert "CAPITAL ROTATION — HISTORICAL REPLAY" in js
assert "setTermsOpen(true)" in js
assert "JSON.stringify(row)" not in js
assert "JSON.stringify(p)" not in js

api=json.loads(read("/api/v2/capital-rotation"))
assert api["model"]=="SPOT_V4_CAPITAL_ROTATION_SHADOW_V1"
assert api["authority"]["decision_authority"]=="NONE"
assert api["ui"]["market_fetch"] is False
assert api["ui"]["rotation_score_is_entry_authority"] is False
assert isinstance(api.get("candidates"),list)

sectors=json.loads(read("/api/v2/capital-rotation/sectors"))
assert sectors["ui"]["decision_authority"]=="NONE"

candidates=json.loads(read("/api/v2/capital-rotation/candidates"))
assert candidates["ui"]["decision_authority"]=="NONE"

if api["candidates"]:
    symbol=api["candidates"][0]["symbol"]
    detail=json.loads(read("/api/v2/capital-rotation/candidate/"+symbol))
    assert detail["row"]["symbol"]==symbol
    assert detail["ui"]["decision_authority"]=="NONE"

replay=json.loads(read("/api/v2/capital-rotation/replay?day=2026-09-25"))
assert replay["model"]=="SPOT_V4_WEB_CAPITAL_ROTATION_REPLAY_V2"
assert replay["ui"]["no_lookahead"] is True
assert replay["ui"]["future_outcome_read"] is False
assert replay["ui"]["evaluation_outcome_is_post_t0_only"] is True
assert replay["ui"]["evaluation_outcome_feedback_into_score"] is False
assert replay["evaluation"]["future_outcome_feedback_into_score"] is False
assert all(bool((row.get("outcome") or {}).get("mature")) for row in replay["evaluation"]["rows"])
print("HTTP_ACCEPTANCE=PASS")
print("CANDIDATES="+str(len(api["candidates"])))
print("UI_STATUS="+str(api["ui"]["status"]))
PY

echo
echo "=== 12. RESUME EXISTING PAPER TIMER ==="
systemctl start spot-v4-canonical-signal-dev-paper-v1.timer
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
echo "PAPER_TIMER=ACTIVE"

echo
echo "=== 13. STATIC SIDE-CAR INTEGRATION ACCEPTANCE ==="
grep -q 'def _run_capital_rotation_shadow_sidecar' "$APP/scripts/spot_v4_canonical_signal_dev_paper_v1.py"
grep -q 'CAPITAL_ROTATION_SHADOW_SIDECAR=' "$APP/scripts/spot_v4_canonical_signal_dev_paper_v1.py"
! find "$APP/ops/systemd" -maxdepth 1 -type f -iname '*capital*rotation*' 2>/dev/null | grep -q .
echo "EXISTING_PAPER_SCHEDULER_REUSED=YES"
echo "NEW_CAPITAL_ROTATION_TIMER=NO"

echo
echo "=== 14. BUILD ROLLBACK SCRIPT ==="
cat > "$ROLLBACK_SCRIPT" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
APP="$APP"
BACKUP="$BACKUP"
CURRENT="$CURRENT"
PREV_PRESENTATION="$PREV_PRESENTATION"
APP_RELS=(
$(printf '  %q
' "${APP_RELS[@]}")
)
systemctl stop spot-v4-canonical-signal-dev-paper-v1.timer || true
for rel in "\${APP_RELS[@]}"; do
  dst="\$APP/\$rel"
  bak="\$BACKUP/\$rel"
  absent="\$BACKUP/.absent/\$rel"
  if [[ -f "\$bak" ]]; then
    mkdir -p "\$(dirname "\$dst")"
    cp -a "\$bak" "\$dst.rollback"
    mv -Tf "\$dst.rollback" "\$dst"
  elif [[ -f "\$absent" ]]; then
    rm -f "\$dst"
  fi
done
if [[ -n "\$PREV_PRESENTATION" && -d "\$PREV_PRESENTATION" ]]; then
  ln -sfn "\$PREV_PRESENTATION" "\$CURRENT.rollback"
  mv -Tf "\$CURRENT.rollback" "\$CURRENT"
  systemctl restart fresh-rotation-web.service
fi
systemctl start spot-v4-canonical-signal-dev-paper-v1.timer
echo "ROLLBACK_CAPITAL_ROTATION_V1=PASS"
EOF
chmod 0700 "$ROLLBACK_SCRIPT"

echo
echo "=== 15. FINAL PARITY / SAFETY ==="
for rel in "${APP_RELS[@]}"; do
  expected="$(gitc show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  actual="$(sha256sum "$APP/$rel" | awk '{print $1}')"
  [[ "$expected" == "$actual" ]]
done
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-active spot-v4-canonical-signal-dev-paper-v1.timer)" == active ]]
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
echo "APP_PARITY=PASS"
echo "PRESENTATION_PARITY=PASS"
echo "UNIFIED_BS_TIMER=ACTIVE"
echo "PAPER_TIMER=ACTIVE"
echo "WEB_SERVICE=ACTIVE"
echo "ROLLBACK_COMMAND=sudo bash $ROLLBACK_SCRIPT"
echo "FINAL_STATUS=PASS_CAPITAL_ROTATION_V1_SHADOW_CUTOVER"

rm -rf "$STAGE"
trap - ERR INT TERM
