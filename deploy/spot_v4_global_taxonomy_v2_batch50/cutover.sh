#!/usr/bin/env bash
set -Eeuo pipefail

SHA="${1:-}"
[[ "$EUID" -eq 0 ]] || { echo "ROOT_REQUIRED"; exit 2; }
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_40_CHAR_SHA_REQUIRED"; exit 2; }

BASE=/home/coin_screener_v4_0_0_rc1_1
APP="$BASE/app"
T1="$BASE/research/spot_v4_global_taxonomy_v2/t1"
T2="$BASE/research/spot_v4_global_taxonomy_v2/t2"
T3="$BASE/research/spot_v4_global_taxonomy_v2/t3"
GIT=/home/bottrade-spot-sync
TESTPY=/mnt/spot/ext/tmp/pr560-mtf-parent-20261003/.venv-test/bin/python
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH50-$SHORT-$STAMP"
STAGE="$DEPLOY_DIR/stage"
BACKUP="$DEPLOY_DIR/backup"

EVIDENCE_BATCH_REL=research_inputs/spot_v4_global_taxonomy_v2/evidence_batch_50_20261007.jsonl
REVIEW_BATCH_REL=research_inputs/spot_v4_global_taxonomy_v2/review_batch_50_20261007.jsonl

FILES=(
  scripts/spot_v4_global_taxonomy_v2_merge_evidence_batch.py
  scripts/spot_v4_global_taxonomy_v2_merge_review_batch.py
)
TESTS=(
  tests/test_spot_v4_global_taxonomy_v2_t2.py
  tests/test_spot_v4_global_taxonomy_v2_t3.py
  tests/test_spot_v4_global_taxonomy_v2_batch50.py
  tests/test_spot_v4_global_taxonomy_v2_batch50_deploy.py
)

mkdir -p "$STAGE" "$BACKUP"
gitc(){ git -c safe.directory="$GIT" -C "$GIT" "$@"; }

echo "SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH50_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "BATCH=50"
echo "PREVIOUS_BATCH=49"
echo "PROPOSAL_ONLY=YES"
echo "REVIEW_ONLY=YES"
echo "CANONICAL_REGISTRY_MUTATION=NO"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"

echo
echo "=== 1. EXACT SHA / SCRIPT PROVENANCE ==="
gitc fetch origin main >/dev/null
gitc cat-file -e "$SHA^{commit}"
gitc show "$SHA:deploy/spot_v4_global_taxonomy_v2_batch50/cutover.sh" > "$DEPLOY_DIR/cutover.expected.sh"
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:deploy/spot_v4_global_taxonomy_v2_batch50/cutover.sh")"
ACTUAL_SCRIPT_BLOB="$(git hash-object "${BASH_SOURCE[0]}")"
[[ "$EXPECTED_SCRIPT_BLOB" == "$ACTUAL_SCRIPT_BLOB" ]]
echo "CUTOVER_SCRIPT_EXACT_SHA=PASS"

echo
echo "=== 2. STAGE EXACT SHA ==="
gitc archive "$SHA" | tar -x -C "$STAGE"
for rel in "${FILES[@]}" "${TESTS[@]}" "$EVIDENCE_BATCH_REL" "$REVIEW_BATCH_REL"; do
  [[ -f "$STAGE/$rel" ]]
done
echo "STAGE_PARITY=PASS"

echo
echo "=== 3. PREDEPLOY REGRESSION ==="
PYTHONPATH="$STAGE" "$TESTPY" -m pytest -q "${TESTS[@]/#/$STAGE/}"
echo "PREDEPLOY_REGRESSION=PASS"

echo
echo "=== 4. PRE-CUTOVER BOUNDARY ==="
[[ -f "$T1/latest.json" ]]
[[ -f "$T2/latest.json" ]]
[[ -f "$T2/evidence_input.jsonl" ]]
[[ -f "$T3/latest.json" ]]
[[ -f "$T3/review_input.jsonl" ]]
echo "T1_T2_T3_INPUTS=PASS"

echo
echo "=== 4B. PREVIOUS BATCH LOCK ==="
"$TESTPY" - "$T2/latest.json" "$T3/latest.json" <<'PY'
import json,sys
from pathlib import Path
t2=json.loads(Path(sys.argv[1]).read_text())
t3=json.loads(Path(sys.argv[2]).read_text())
assert t2["counts"]["evidence_rows_accepted"]==393
assert t2["counts"]["evidence_rows_rejected"]==0
assert t2["counts"]["proposals"]==393
assert t2["counts"]["ambiguous_proposals"]==0
assert t3["counts"]["reviewed_symbols"]==393
assert t3["counts"]["review_rows_rejected"]==0
assert t3["counts"]["unreviewed_proposals"]==0
print("PREVIOUS_T2_PROPOSALS=393")
print("PREVIOUS_T3_REVIEWED=393")
print("PREVIOUS_BATCH_LOCK=PASS")
PY

echo
echo "=== 4C. LIVE T1 MINUS T2 GUARD ==="
"$TESTPY" - "$T1/latest.json" "$T2/latest.json" <<'PY'
import json,sys
from pathlib import Path
t1=json.loads(Path(sys.argv[1]).read_text())
t2=json.loads(Path(sys.argv[2]).read_text())
expected={"BIOUSDT","FTTUSDT","KATUSDT","YBUSDT"}
registry={row["symbol"]:row for row in t1["registry"]}
existing={row["symbol"] for row in t2["proposals"]}
assert expected <= set(registry), "BATCH50_SYMBOL_NOT_IN_FROZEN_T1"
assert expected.isdisjoint(existing), "BATCH50_SYMBOL_ALREADY_IN_T2"
assert all(registry[s]["resolution_status"]=="PENDING_CLASSIFICATION" for s in expected), "BATCH50_SYMBOL_NOT_PENDING"
print("LIVE_T1_MINUS_T2_GUARD=PASS")
PY

echo
echo "=== 5. BACKUP APP / T2 / T3 ==="
for rel in "${FILES[@]}"; do
  if [[ -e "$APP/$rel" ]]; then
    mkdir -p "$BACKUP/app/$(dirname "$rel")"
    cp -a "$APP/$rel" "$BACKUP/app/$rel"
  fi
done
mkdir -p "$BACKUP/t2" "$BACKUP/t3"
cp -a "$T2/evidence_input.jsonl" "$BACKUP/t2/evidence_input.jsonl"
cp -a "$T3/review_input.jsonl" "$BACKUP/t3/review_input.jsonl"
for f in latest.json proposals.jsonl accepted_evidence.jsonl rejected_evidence.jsonl; do
  [[ -f "$T2/$f" ]] && cp -a "$T2/$f" "$BACKUP/t2/$f"
done
for f in latest.json accepted_reviews.jsonl rejected_reviews.jsonl; do
  [[ -f "$T3/$f" ]] && cp -a "$T3/$f" "$BACKUP/t3/$f"
done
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
  cp -a "$BACKUP/t2/evidence_input.jsonl" "$T2/evidence_input.jsonl"
  cp -a "$BACKUP/t3/review_input.jsonl" "$T3/review_input.jsonl"
  rm -f "$T2/latest.json" "$T2/proposals.jsonl" "$T2/accepted_evidence.jsonl" "$T2/rejected_evidence.jsonl"
  rm -f "$T3/latest.json" "$T3/accepted_reviews.jsonl" "$T3/rejected_reviews.jsonl"
  cp -a "$BACKUP/t2/." "$T2/"
  cp -a "$BACKUP/t3/." "$T3/"
  echo "FINAL_STATUS=FAIL_GLOBAL_TAXONOMY_V2_BATCH50_ROLLED_BACK"
  echo "FAILED_RC=$rc"
  exit "$rc"
}
trap rollback ERR

echo
echo "=== 6. DEPLOY MERGE HELPERS ==="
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
echo "=== 7. MERGE EVIDENCE BATCH 50 ==="
TMP="$DEPLOY_DIR/build"
mkdir -p "$TMP/t2" "$TMP/t3"
PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_merge_evidence_batch.py"   --existing "$T2/evidence_input.jsonl"   --batch "$STAGE/$EVIDENCE_BATCH_REL"   --output "$TMP/evidence_input.jsonl"

PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_t2.py"   --t1 "$T1/latest.json"   --sector-framework "$APP/config/spot_v4_global_taxonomy_v2_sector_framework.json"   --evidence "$TMP/evidence_input.jsonl"   --output-dir "$TMP/t2"

echo
echo "=== 8. MERGE REVIEW BATCH 50 ==="
PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_merge_review_batch.py"   --existing "$T3/review_input.jsonl"   --batch "$STAGE/$REVIEW_BATCH_REL"   --output "$TMP/review_input.jsonl"

PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_t3.py"   --t2 "$TMP/t2/latest.json"   --reviews "$TMP/review_input.jsonl"   --output-dir "$TMP/t3"

echo
echo "=== 9. BATCH ACCEPTANCE ==="
"$TESTPY" - "$TMP/t2/latest.json" "$TMP/t3/latest.json" <<'PY'
import json,sys
from pathlib import Path

t2=json.loads(Path(sys.argv[1]).read_text())
t3=json.loads(Path(sys.argv[2]).read_text())
expected={"BIOUSDT","FTTUSDT","KATUSDT","YBUSDT"}

p={row["symbol"]:row for row in t2["proposals"]}
r={row["symbol"]:row for row in t3["accepted_reviews"]}

assert expected <= set(p)
assert expected <= set(r)
assert t2["counts"]["evidence_rows_accepted"]==397
assert t2["counts"]["evidence_rows_rejected"]==0
assert t2["counts"]["proposals"]==397
assert t2["counts"]["ambiguous_proposals"]==0
assert t3["counts"]["reviewed_symbols"]==397
assert t3["counts"]["review_rows_rejected"]==0
assert t3["counts"]["unreviewed_proposals"]==0
assert all(p[s]["canonical_write"] is False for s in expected)
assert all(r[s]["canonical_write"] is False for s in expected)
assert all(r[s]["taxonomy_confidence"] is None for s in expected)
assert p["FTTUSDT"]["proposal_type"]=="EXCLUSION"
assert r["FTTUSDT"]["disposition"]=="REVIEWED_EXCLUSION"
assert r["FTTUSDT"]["selected_exclusion_reason"]=="DEFUNCT_EXCHANGE_TOKEN_NO_ACTIVE_PROTOCOL"
for symbol in ("BIOUSDT","KATUSDT","YBUSDT"):
    assert p[symbol]["proposal_type"]=="CLASSIFICATION"
    assert r[symbol]["disposition"]=="REVIEWED_CLASSIFICATION"
assert t2["canonical_registry_mutation"] is False
assert t3["canonical_registry_mutation"] is False
assert t2["decision_authority"]=="NONE"
assert t3["decision_authority"]=="NONE"
assert t2["execution_effect"]=="NONE"
assert t3["execution_effect"]=="NONE"
assert t2["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None
assert t3["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None
assert abs(t2["coverage"]["canonical_universe_resolution_coverage_pct"]-8.148148148148149)<1e-12
print("BATCH50_ACCEPTANCE=PASS")
print("T2_PROPOSALS="+str(t2["counts"]["proposals"]))
print("T2_EVIDENCE_ACCEPTED="+str(t2["counts"]["evidence_rows_accepted"]))
print("T2_EVIDENCE_REJECTED="+str(t2["counts"]["evidence_rows_rejected"]))
print("T2_PROPOSAL_EVIDENCE_COVERAGE_PCT="+str(t2["coverage"]["proposal_evidence_coverage_pct"]))
print("T3_REVIEWED_SYMBOLS="+str(t3["counts"]["reviewed_symbols"]))
print("T3_REVIEW_REJECTED="+str(t3["counts"]["review_rows_rejected"]))
print("T3_PROPOSAL_REVIEW_COVERAGE_PCT="+str(t3["coverage"]["proposal_review_coverage_pct"]))
print("CANONICAL_RESOLUTION_COVERAGE_PCT="+str(t3["coverage"]["canonical_universe_resolution_coverage_pct"]))
print("CANONICAL_CLASSIFICATION_COVERAGE="+str(t3["coverage"]["canonical_taxonomy_classification_coverage_pct"]))
PY

echo
echo "=== 9B. FINAL T2/T3 PENDING-CLOSURE GUARD ==="
"$TESTPY" - "$T1/latest.json" "$TMP/t2/latest.json" "$TMP/t3/latest.json" <<'PY'
import json,sys
from pathlib import Path
t1=json.loads(Path(sys.argv[1]).read_text())
t2=json.loads(Path(sys.argv[2]).read_text())
t3=json.loads(Path(sys.argv[3]).read_text())
proposal_symbols={row["symbol"] for row in t2["proposals"]}
review_symbols={row["symbol"] for row in t3["accepted_reviews"]}
pending={row["symbol"] for row in t1["registry"] if row["resolution_status"]=="PENDING_CLASSIFICATION"}
missing_t2=sorted(pending-proposal_symbols)
missing_t3=sorted(pending-review_symbols)
assert not missing_t2, "FINAL_PENDING_T2_NOT_ZERO:"+",".join(missing_t2)
assert not missing_t3, "FINAL_PENDING_T3_NOT_ZERO:"+",".join(missing_t3)
print("FINAL_PENDING_T2=0")
print("FINAL_PENDING_T3=0")
print("FINAL_T2_T3_PENDING_CLOSURE=PASS")
PY

echo
echo "=== 10. ATOMIC RESEARCH CUTOVER ==="
cp -a "$TMP/evidence_input.jsonl" "$T2/evidence_input.jsonl.new"
mv "$T2/evidence_input.jsonl.new" "$T2/evidence_input.jsonl"
for f in latest.json proposals.jsonl accepted_evidence.jsonl rejected_evidence.jsonl; do
  cp -a "$TMP/t2/$f" "$T2/$f.new"
  mv "$T2/$f.new" "$T2/$f"
done
cp -a "$TMP/review_input.jsonl" "$T3/review_input.jsonl.new"
mv "$T3/review_input.jsonl.new" "$T3/review_input.jsonl"
for f in latest.json accepted_reviews.jsonl rejected_reviews.jsonl; do
  cp -a "$TMP/t3/$f" "$T3/$f.new"
  mv "$T3/$f.new" "$T3/$f"
done
mkdir -p "$T2/evidence_batches" "$T3/review_batches"
cp -a "$STAGE/$EVIDENCE_BATCH_REL" "$T2/evidence_batches/evidence_batch_50_20261007.jsonl"
cp -a "$STAGE/$REVIEW_BATCH_REL" "$T3/review_batches/review_batch_50_20261007.jsonl"
echo "RESEARCH_CUTOVER=PASS"

echo
echo "=== 11. BUILD ROLLBACK SCRIPT ==="
cat > "$DEPLOY_DIR/rollback.sh" <<ROLLBACK
#!/usr/bin/env bash
set -Eeuo pipefail
APP="$APP"
T2="$T2"
T3="$T3"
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
rm -f "$T2/latest.json" "$T2/proposals.jsonl" "$T2/accepted_evidence.jsonl" "$T2/rejected_evidence.jsonl"
rm -f "$T3/latest.json" "$T3/accepted_reviews.jsonl" "$T3/rejected_reviews.jsonl"
cp -a "$BACKUP/t2/." "$T2/"
cp -a "$BACKUP/t3/." "$T3/"
rm -f "$T2/evidence_batches/evidence_batch_50_20261007.jsonl"
rm -f "$T3/review_batches/review_batch_50_20261007.jsonl"
echo "ROLLBACK_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH50"
ROLLBACK
chmod 0700 "$DEPLOY_DIR/rollback.sh"

trap - ERR

echo
echo "=== 12. FINAL SAFETY ==="
echo "BATCH=50"
echo "PROPOSAL_ONLY=YES"
echo "REVIEW_ONLY=YES"
echo "CANONICAL_REGISTRY_MUTATION=NO"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"
echo "ROLLBACK_COMMAND=sudo bash $DEPLOY_DIR/rollback.sh"
echo "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_BATCH50_CUTOVER"
