#!/usr/bin/env bash
set -Eeuo pipefail

SHA="${1:-}"
[[ "$EUID" -eq 0 ]] || { echo "ROOT_REQUIRED"; exit 2; }
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_40_CHAR_SHA_REQUIRED"; exit 2; }

BASE=/home/coin_screener_v4_0_0_rc1_1
APP="$BASE/app"
RESEARCH="$BASE/research/spot_v4_global_taxonomy_v2/t1"
GIT=/home/bottrade-spot-sync
TESTPY=/mnt/spot/ext/tmp/pr560-mtf-parent-20261003/.venv-test/bin/python
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_GLOBAL_TAXONOMY_V2_T1-$SHORT-$STAMP"
STAGE="$DEPLOY_DIR/stage"
BACKUP="$DEPLOY_DIR/backup"

FILES=(
  config/spot_v4_global_taxonomy_v2_schema.json
  screener_v33/spot_v4/global_taxonomy_v2_t1.py
  scripts/spot_v4_global_taxonomy_v2_t1.py
)
TESTS=(
  tests/test_spot_v4_global_taxonomy_v2_t1.py
  tests/test_spot_v4_capital_rotation_taxonomy_infrastructure_v1.py
  tests/test_spot_v4_capital_rotation_sector_map_v1.py
)

mkdir -p "$STAGE" "$BACKUP"

gitc(){ git -c safe.directory="$GIT" -C "$GIT" "$@"; }

echo "SPOT_V4_GLOBAL_TAXONOMY_V2_T1_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "NEW_SCHEDULER=NO"

echo
echo "=== 1. EXACT SHA / SCRIPT PROVENANCE ==="
gitc fetch origin main >/dev/null
gitc cat-file -e "$SHA^{commit}"
gitc show "$SHA:deploy/spot_v4_global_taxonomy_v2_t1/cutover.sh" > "$DEPLOY_DIR/cutover.expected.sh"
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:deploy/spot_v4_global_taxonomy_v2_t1/cutover.sh")"
ACTUAL_SCRIPT_BLOB="$(git hash-object "${BASH_SOURCE[0]}")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"
echo "SCRIPT_BLOB=$ACTUAL_SCRIPT_BLOB"

echo
echo "=== 2. STAGE EXACT SHA ==="
gitc archive "$SHA" | tar -x -C "$STAGE"
for rel in "${FILES[@]}" "${TESTS[@]}"; do
  [[ -f "$STAGE/$rel" ]]
done
echo "STAGE_PARITY=PASS"

echo
echo "=== 3. PREDEPLOY REGRESSION ==="
PYTHONPATH="$STAGE" "$TESTPY" -m pytest -q "${TESTS[@]/#/$STAGE/}"
echo "PREDEPLOY_REGRESSION=PASS"

echo
echo "=== 4. BACKUP APP TARGETS / PRIOR RESEARCH ==="
for rel in "${FILES[@]}"; do
  if [[ -e "$APP/$rel" ]]; then
    mkdir -p "$BACKUP/app/$(dirname "$rel")"
    cp -a "$APP/$rel" "$BACKUP/app/$rel"
  fi
done
if [[ -d "$RESEARCH" ]]; then
  cp -a "$RESEARCH" "$BACKUP/research.previous"
fi
echo "BACKUP=PASS"

rollback(){
  rc=$?
  echo
  echo "=== AUTO ROLLBACK ==="
  for rel in "${FILES[@]}"; do
    if [[ -e "$BACKUP/app/$rel" ]]; then
      mkdir -p "$APP/$(dirname "$rel")"
      cp -a "$BACKUP/app/$rel" "$APP/$rel"
    else
      rm -f "$APP/$rel"
    fi
  done
  rm -rf "$RESEARCH"
  if [[ -d "$BACKUP/research.previous" ]]; then
    mkdir -p "$(dirname "$RESEARCH")"
    cp -a "$BACKUP/research.previous" "$RESEARCH"
  fi
  echo "FINAL_STATUS=FAIL_GLOBAL_TAXONOMY_V2_T1_ROLLED_BACK"
  echo "FAILED_RC=$rc"
  exit "$rc"
}
trap rollback ERR

echo
echo "=== 5. DEPLOY EXACT APP FILES ==="
for rel in "${FILES[@]}"; do
  mkdir -p "$APP/$(dirname "$rel")"
  install -m 0644 "$STAGE/$rel" "$APP/$rel"
  EXPECTED="$(gitc rev-parse "$SHA:$rel")"
  ACTUAL="$(git hash-object "$APP/$rel")"
  [[ "$EXPECTED" == "$ACTUAL" ]]
  echo "APP_PARITY_PASS $rel $ACTUAL"
done
echo "APP_PARITY=PASS"

echo
echo "=== 6. BUILD FROZEN T1 REGISTRY ==="
rm -rf "$RESEARCH.new"
mkdir -p "$RESEARCH.new"
PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_t1.py"   --memory /mnt/bottrade-data/market/binance/spot/capital_rotation_v1/memory/latest.json   --legacy-taxonomy "$APP/config/spot_v4_capital_rotation_sector_taxonomy_v1.json"   --output-dir "$RESEARCH.new"

"$TESTPY" - "$RESEARCH.new/latest.json" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
x=json.loads(p.read_text())
c=x["counts"]; cov=x["coverage"]
assert x["model"]=="SPOT_V4_GLOBAL_TAXONOMY_V2_T1"
assert x["decision_authority"]=="NONE"
assert x["execution_effect"]=="NONE"
assert x["exhaustive"] is False
assert x["anti_other_bucket_rule"] is True
assert c["active_universe"] == c["classified"] + c["explicitly_excluded"] + c["pending_classification"]
assert c["pending_classification"] > 0
assert cov["taxonomy_classification_coverage_pct"] is None
assert cov["taxonomy_classification_coverage_status"]=="PENDING_ELIGIBILITY_RESOLUTION"
assert all(r.get("primary_sector")!="OTHER" for r in x["registry"])
print("T1_REGISTRY_ACCEPTANCE=PASS")
print("ACTIVE_UNIVERSE="+str(c["active_universe"]))
print("CLASSIFIED="+str(c["classified"]))
print("EXPLICITLY_EXCLUDED="+str(c["explicitly_excluded"]))
print("PENDING_CLASSIFICATION="+str(c["pending_classification"]))
print("UNIVERSE_RESOLUTION_COVERAGE_PCT="+str(cov["universe_resolution_coverage_pct"]))
print("REGISTRY_SHA256="+x["registry_sha256"])
PY

rm -rf "$RESEARCH"
mv "$RESEARCH.new" "$RESEARCH"
echo "RESEARCH_CUTOVER=PASS"

echo
echo "=== 7. BUILD ROLLBACK SCRIPT ==="
cat > "$DEPLOY_DIR/rollback.sh" <<ROLLBACK
#!/usr/bin/env bash
set -Eeuo pipefail
APP="$APP"
RESEARCH="$RESEARCH"
BACKUP="$BACKUP"
FILES=(
$(printf '  %q
' "${FILES[@]}")
)
for rel in "${FILES[@]}"; do
  if [[ -e "$BACKUP/app/$rel" ]]; then
    mkdir -p "$APP/$(dirname "$rel")"
    cp -a "$BACKUP/app/$rel" "$APP/$rel"
  else
    rm -f "$APP/$rel"
  fi
done
rm -rf "$RESEARCH"
if [[ -d "$BACKUP/research.previous" ]]; then
  mkdir -p "$(dirname "$RESEARCH")"
  cp -a "$BACKUP/research.previous" "$RESEARCH"
fi
echo "ROLLBACK_STATUS=PASS_GLOBAL_TAXONOMY_V2_T1"
ROLLBACK
chmod 0700 "$DEPLOY_DIR/rollback.sh"

trap - ERR

echo
echo "=== 8. FINAL SAFETY ==="
[[ -f "$RESEARCH/latest.json" ]]
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"
echo "ROLLBACK_COMMAND=sudo bash $DEPLOY_DIR/rollback.sh"
echo "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T1_CUTOVER"
