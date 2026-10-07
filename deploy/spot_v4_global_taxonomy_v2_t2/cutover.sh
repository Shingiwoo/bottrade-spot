#!/usr/bin/env bash
set -Eeuo pipefail

SHA="${1:-}"
[[ "$EUID" -eq 0 ]] || { echo "ROOT_REQUIRED"; exit 2; }
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_40_CHAR_SHA_REQUIRED"; exit 2; }

BASE=/home/coin_screener_v4_0_0_rc1_1
APP="$BASE/app"
T1="$BASE/research/spot_v4_global_taxonomy_v2/t1"
T2="$BASE/research/spot_v4_global_taxonomy_v2/t2"
GIT=/home/bottrade-spot-sync
TESTPY=/mnt/spot/ext/tmp/pr560-mtf-parent-20261003/.venv-test/bin/python
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_GLOBAL_TAXONOMY_V2_T2-$SHORT-$STAMP"
STAGE="$DEPLOY_DIR/stage"
BACKUP="$DEPLOY_DIR/backup"

FILES=(
  config/spot_v4_global_taxonomy_v2_sector_framework.json
  config/spot_v4_global_taxonomy_v2_evidence_schema.json
  screener_v33/spot_v4/global_taxonomy_v2_t2.py
  scripts/spot_v4_global_taxonomy_v2_t2.py
)
TESTS=(
  tests/test_spot_v4_global_taxonomy_v2_t1.py
  tests/test_spot_v4_global_taxonomy_v2_t2.py
  tests/test_spot_v4_global_taxonomy_v2_t2_deploy.py
)

mkdir -p "$STAGE" "$BACKUP"
gitc(){ git -c safe.directory="$GIT" -C "$GIT" "$@"; }

echo "SPOT_V4_GLOBAL_TAXONOMY_V2_T2_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "PROPOSAL_ONLY=YES"
echo "CANONICAL_REGISTRY_MUTATION=NO"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"

echo
echo "=== 1. EXACT SHA / SCRIPT PROVENANCE ==="
gitc fetch origin main >/dev/null
gitc cat-file -e "$SHA^{commit}"
gitc show "$SHA:deploy/spot_v4_global_taxonomy_v2_t2/cutover.sh" > "$DEPLOY_DIR/cutover.expected.sh"
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:deploy/spot_v4_global_taxonomy_v2_t2/cutover.sh")"
ACTUAL_SCRIPT_BLOB="$(git hash-object "${BASH_SOURCE[0]}")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"

echo
echo "=== 2. STAGE EXACT SHA ==="
gitc archive "$SHA" | tar -x -C "$STAGE"
for rel in "${FILES[@]}" "${TESTS[@]}"; do [[ -f "$STAGE/$rel" ]]; done
echo "STAGE_PARITY=PASS"

echo
echo "=== 3. PREDEPLOY REGRESSION ==="
PYTHONPATH="$STAGE" "$TESTPY" -m pytest -q "${TESTS[@]/#/$STAGE/}"
echo "PREDEPLOY_REGRESSION=PASS"

echo
echo "=== 4. PRE-CUTOVER INPUT BOUNDARY ==="
[[ -f "$T1/latest.json" ]]
mkdir -p "$T2"
EVIDENCE="$T2/evidence_input.jsonl"
if [[ ! -f "$EVIDENCE" ]]; then
  : > "$EVIDENCE"
  echo "EVIDENCE_INPUT_CREATED_EMPTY=YES"
else
  echo "EVIDENCE_INPUT_REUSED=YES"
fi
cp -a "$EVIDENCE" "$BACKUP/evidence_input.jsonl"
EVIDENCE_BEFORE="$(sha256sum "$EVIDENCE" | awk '{print $1}')"
echo "EVIDENCE_SHA256_BEFORE=$EVIDENCE_BEFORE"

echo
echo "=== 5. BACKUP APP / PRIOR T2 OUTPUT ==="
for rel in "${FILES[@]}"; do
  if [[ -e "$APP/$rel" ]]; then
    mkdir -p "$BACKUP/app/$(dirname "$rel")"
    cp -a "$APP/$rel" "$BACKUP/app/$rel"
  fi
done
if [[ -f "$T2/latest.json" ]]; then
  mkdir -p "$BACKUP/t2"
  cp -a "$T2/latest.json" "$BACKUP/t2/latest.json"
  for f in proposals.jsonl accepted_evidence.jsonl rejected_evidence.jsonl; do
    [[ -f "$T2/$f" ]] && cp -a "$T2/$f" "$BACKUP/t2/$f"
  done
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
  cp -a "$BACKUP/evidence_input.jsonl" "$EVIDENCE"
  rm -f "$T2/latest.json" "$T2/proposals.jsonl" "$T2/accepted_evidence.jsonl" "$T2/rejected_evidence.jsonl"
  if [[ -d "$BACKUP/t2" ]]; then cp -a "$BACKUP/t2/." "$T2/"; fi
  echo "FINAL_STATUS=FAIL_GLOBAL_TAXONOMY_V2_T2_ROLLED_BACK"
  echo "FAILED_RC=$rc"
  exit "$rc"
}
trap rollback ERR

echo
echo "=== 6. DEPLOY EXACT APP FILES ==="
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
echo "=== 7. BUILD PROPOSAL LAYER ==="
TMP="$T2/.build-$STAMP"
rm -rf "$TMP"
mkdir -p "$TMP"
PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_t2.py"   --t1 "$T1/latest.json"   --sector-framework "$APP/config/spot_v4_global_taxonomy_v2_sector_framework.json"   --evidence "$EVIDENCE"   --output-dir "$TMP"

"$TESTPY" - "$TMP/latest.json" "$EVIDENCE_BEFORE" "$EVIDENCE" <<'PY'
import hashlib,json,sys
from pathlib import Path
latest=Path(sys.argv[1]); before=sys.argv[2]; evidence=Path(sys.argv[3])
x=json.loads(latest.read_text())
after=hashlib.sha256(evidence.read_bytes()).hexdigest()
assert after==before
assert x["model"]=="SPOT_V4_GLOBAL_TAXONOMY_V2_T2_PROPOSALS"
assert x["proposal_only"] is True
assert x["canonical_registry_mutation"] is False
assert x["anti_other_bucket_rule"] is True
assert x["decision_authority"]=="NONE"
assert x["execution_effect"]=="NONE"
assert x["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None
assert all(p.get("proposed_primary_sector")!="OTHER" for p in x["proposals"])
print("T2_PROPOSAL_ACCEPTANCE=PASS")
print("ACTIVE_UNIVERSE="+str(x["counts"]["active_universe"]))
print("EVIDENCE_ACCEPTED="+str(x["counts"]["evidence_rows_accepted"]))
print("EVIDENCE_REJECTED="+str(x["counts"]["evidence_rows_rejected"]))
print("PROPOSALS="+str(x["counts"]["proposals"]))
print("AMBIGUOUS="+str(x["counts"]["ambiguous_proposals"]))
print("PROPOSAL_EVIDENCE_COVERAGE_PCT="+str(x["coverage"]["proposal_evidence_coverage_pct"]))
print("CANONICAL_RESOLUTION_COVERAGE_PCT="+str(x["coverage"]["canonical_universe_resolution_coverage_pct"]))
print("SOURCE_GAP="+str(x.get("source_gap")))
PY

for f in latest.json proposals.jsonl accepted_evidence.jsonl rejected_evidence.jsonl; do
  mv "$TMP/$f" "$T2/$f"
done
rmdir "$TMP"
EVIDENCE_AFTER="$(sha256sum "$EVIDENCE" | awk '{print $1}')"
[[ "$EVIDENCE_BEFORE" == "$EVIDENCE_AFTER" ]]
echo "EVIDENCE_INPUT_PRESERVED=PASS"
echo "RESEARCH_CUTOVER=PASS"

echo
echo "=== 8. BUILD ROLLBACK SCRIPT ==="
cat > "$DEPLOY_DIR/rollback.sh" <<ROLLBACK
#!/usr/bin/env bash
set -Eeuo pipefail
APP="$APP"
T2="$T2"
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
cp -a "$BACKUP/evidence_input.jsonl" "$T2/evidence_input.jsonl"
rm -f "$T2/latest.json" "$T2/proposals.jsonl" "$T2/accepted_evidence.jsonl" "$T2/rejected_evidence.jsonl"
if [[ -d "$BACKUP/t2" ]]; then cp -a "$BACKUP/t2/." "$T2/"; fi
echo "ROLLBACK_STATUS=PASS_GLOBAL_TAXONOMY_V2_T2"
ROLLBACK
chmod 0700 "$DEPLOY_DIR/rollback.sh"

trap - ERR

echo
echo "=== 9. FINAL SAFETY ==="
echo "PROPOSAL_ONLY=YES"
echo "CANONICAL_REGISTRY_MUTATION=NO"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"
echo "ROLLBACK_COMMAND=sudo bash $DEPLOY_DIR/rollback.sh"
echo "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T2_CUTOVER"
