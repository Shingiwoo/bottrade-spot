#!/usr/bin/env bash
set -Eeuo pipefail

SHA="${1:-}"
[[ "$EUID" -eq 0 ]] || { echo "ROOT_REQUIRED"; exit 2; }
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_40_CHAR_SHA_REQUIRED"; exit 2; }

BASE=/home/coin_screener_v4_0_0_rc1_1
APP="$BASE/app"
T2="$BASE/research/spot_v4_global_taxonomy_v2/t2"
T3="$BASE/research/spot_v4_global_taxonomy_v2/t3"
GIT=/home/bottrade-spot-sync
TESTPY=/mnt/spot/ext/tmp/pr560-mtf-parent-20261003/.venv-test/bin/python
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/sentinelx/deployments/SPOT_V4_GLOBAL_TAXONOMY_V2_T3-$SHORT-$STAMP"
STAGE="$DEPLOY_DIR/stage"
BACKUP="$DEPLOY_DIR/backup"

FILES=(
  config/spot_v4_global_taxonomy_v2_review_schema.json
  screener_v33/spot_v4/global_taxonomy_v2_t3.py
  scripts/spot_v4_global_taxonomy_v2_t3.py
)
TESTS=(
  tests/test_spot_v4_global_taxonomy_v2_t2.py
  tests/test_spot_v4_global_taxonomy_v2_t3.py
  tests/test_spot_v4_global_taxonomy_v2_t3_deploy.py
)

mkdir -p "$STAGE" "$BACKUP"
gitc(){ git -c safe.directory="$GIT" -C "$GIT" "$@"; }

echo "SPOT_V4_GLOBAL_TAXONOMY_V2_T3_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "REVIEW_ONLY=YES"
echo "CANONICAL_REGISTRY_MUTATION=NO"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"

echo
echo "=== 1. EXACT SHA / SCRIPT PROVENANCE ==="
gitc fetch origin main >/dev/null
gitc cat-file -e "$SHA^{commit}"
gitc show "$SHA:deploy/spot_v4_global_taxonomy_v2_t3/cutover.sh" > "$DEPLOY_DIR/cutover.expected.sh"
EXPECTED_SCRIPT_BLOB="$(gitc rev-parse "$SHA:deploy/spot_v4_global_taxonomy_v2_t3/cutover.sh")"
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
[[ -f "$T2/latest.json" ]]
mkdir -p "$T3"
REVIEWS="$T3/review_input.jsonl"
if [[ ! -f "$REVIEWS" ]]; then
  : > "$REVIEWS"
  echo "REVIEW_INPUT_CREATED_EMPTY=YES"
else
  echo "REVIEW_INPUT_REUSED=YES"
fi
cp -a "$REVIEWS" "$BACKUP/review_input.jsonl"
REVIEWS_BEFORE="$(sha256sum "$REVIEWS" | awk '{print $1}')"
echo "REVIEW_INPUT_SHA256_BEFORE=$REVIEWS_BEFORE"

echo
echo "=== 5. BACKUP APP / PRIOR T3 OUTPUT ==="
for rel in "${FILES[@]}"; do
  if [[ -e "$APP/$rel" ]]; then
    mkdir -p "$BACKUP/app/$(dirname "$rel")"
    cp -a "$APP/$rel" "$BACKUP/app/$rel"
  fi
done
if [[ -f "$T3/latest.json" ]]; then
  mkdir -p "$BACKUP/t3"
  cp -a "$T3/latest.json" "$BACKUP/t3/latest.json"
  for f in accepted_reviews.jsonl rejected_reviews.jsonl; do
    [[ -f "$T3/$f" ]] && cp -a "$T3/$f" "$BACKUP/t3/$f"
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
  cp -a "$BACKUP/review_input.jsonl" "$REVIEWS"
  rm -f "$T3/latest.json" "$T3/accepted_reviews.jsonl" "$T3/rejected_reviews.jsonl"
  if [[ -d "$BACKUP/t3" ]]; then cp -a "$BACKUP/t3/." "$T3/"; fi
  echo "FINAL_STATUS=FAIL_GLOBAL_TAXONOMY_V2_T3_ROLLED_BACK"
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
echo "=== 7. BUILD REVIEW LAYER ==="
TMP="$T3/.build-$STAMP"
rm -rf "$TMP"
mkdir -p "$TMP"
PYTHONPATH="$APP" "$TESTPY" "$APP/scripts/spot_v4_global_taxonomy_v2_t3.py"   --t2 "$T2/latest.json"   --reviews "$REVIEWS"   --output-dir "$TMP"

"$TESTPY" - "$TMP/latest.json" "$REVIEWS_BEFORE" "$REVIEWS" <<'PY'
import hashlib,json,sys
from pathlib import Path
latest=Path(sys.argv[1]); before=sys.argv[2]; reviews=Path(sys.argv[3])
x=json.loads(latest.read_text())
after=hashlib.sha256(reviews.read_bytes()).hexdigest()
assert after==before
assert x["model"]=="SPOT_V4_GLOBAL_TAXONOMY_V2_T3_REVIEW"
assert x["review_only"] is True
assert x["canonical_registry_mutation"] is False
assert x["decision_authority"]=="NONE"
assert x["execution_effect"]=="NONE"
assert x["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None
assert all(r.get("canonical_write") is False for r in x["accepted_reviews"])
print("T3_REVIEW_ACCEPTANCE=PASS")
print("T2_PROPOSALS="+str(x["counts"]["t2_proposals"]))
print("REVIEW_ACCEPTED="+str(x["counts"]["review_rows_accepted"]))
print("REVIEW_REJECTED="+str(x["counts"]["review_rows_rejected"]))
print("UNREVIEWED_PROPOSALS="+str(x["counts"]["unreviewed_proposals"]))
print("PROPOSAL_REVIEW_COVERAGE_PCT="+str(x["coverage"]["proposal_review_coverage_pct"]))
print("SOURCE_GAP="+str(x.get("source_gap")))
PY

for f in latest.json accepted_reviews.jsonl rejected_reviews.jsonl; do
  mv "$TMP/$f" "$T3/$f"
done
rmdir "$TMP"
REVIEWS_AFTER="$(sha256sum "$REVIEWS" | awk '{print $1}')"
[[ "$REVIEWS_BEFORE" == "$REVIEWS_AFTER" ]]
echo "REVIEW_INPUT_PRESERVED=PASS"
echo "RESEARCH_CUTOVER=PASS"

echo
echo "=== 8. BUILD ROLLBACK SCRIPT ==="
cat > "$DEPLOY_DIR/rollback.sh" <<ROLLBACK
#!/usr/bin/env bash
set -Eeuo pipefail
APP="$APP"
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
cp -a "$BACKUP/review_input.jsonl" "$T3/review_input.jsonl"
rm -f "$T3/latest.json" "$T3/accepted_reviews.jsonl" "$T3/rejected_reviews.jsonl"
if [[ -d "$BACKUP/t3" ]]; then cp -a "$BACKUP/t3/." "$T3/"; fi
echo "ROLLBACK_STATUS=PASS_GLOBAL_TAXONOMY_V2_T3"
ROLLBACK
chmod 0700 "$DEPLOY_DIR/rollback.sh"

trap - ERR

echo
echo "=== 9. FINAL SAFETY ==="
echo "REVIEW_ONLY=YES"
echo "CANONICAL_REGISTRY_MUTATION=NO"
echo "DECISION_AUTHORITY=NONE"
echo "EXECUTION_EFFECT=NONE"
echo "NEW_SCHEDULER=NO"
echo "ROLLBACK_COMMAND=sudo bash $DEPLOY_DIR/rollback.sh"
echo "FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T3_CUTOVER"
