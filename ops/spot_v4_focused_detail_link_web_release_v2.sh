#!/usr/bin/env bash
# Spot V4 presentation-only Focused detail Custom link UI V2 deploy.
# Root operator only. Git exact-SHA, main-ancestor gate, verified release, automatic rollback.
set -Eeuo pipefail
MODE="${1:-}"
SHA="${2:-}"
REPO="/home/bottrade-spot-sync"
BASE="/home/coin_screener_v4_0_0_rc1_1/presentation"
LINK="$BASE/current"
REL="$BASE/releases"
SERVICE="fresh-rotation-web.service"
SCRIPT_GIT_PATH="ops/spot_v4_focused_detail_link_web_release_v2.sh"
BASE_APP="a96dac43e761fc37280546438d86103345a99db4"
BASE_JS="e620ae24bd30c704770f27177bfe5d8d3ce454a5"
BASE_STORE="bfd13b443e2fc3c7bfd2460666d5e58d32f91ab0"
BASE_INDEX="987ec7725b25d86294dc315dd75048c113ddaa1c"
LIVE="http://127.0.0.1:8877"
CHECK_FILES=(
  "spot_v4_web/app.py"
  "spot_v4_web/static/app.js"
  "spot_v4_web/custom_focused_handoff_v1.py"
  "spot_v4_web/static/index.html"
)
PREVIOUS_POINTER="$BASE/focused_detail_link_previous_release_v2.txt"
if [[ "$MODE" != "preflight" && "$MODE" != "deploy" && "$MODE" != "rollback" ]]; then
  echo "USAGE: $0 {preflight|deploy|rollback} EXACT_GIT_SHA" >&2
  exit 2
fi
if [[ ! "$SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "BLOCKED: 40-digit exact Git SHA required" >&2
  exit 2
fi
if [[ "$EUID" -ne 0 ]]; then
  echo "BLOCKED: root required (operator must run with sudo)" >&2
  exit 2
fi
if ! git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA^{commit}"; then
  echo "BLOCKED: commit unavailable in local Git clone" >&2
  exit 2
fi
if ! git -c safe.directory="$REPO" -C "$REPO" merge-base --is-ancestor "$SHA" refs/remotes/origin/main; then
  echo "BLOCKED: exact SHA is not part of fetched origin/main; do not deploy an unmerged PR" >&2
  exit 3
fi
EXPECTED_SCRIPT_BLOB="$(git -c safe.directory="$REPO" -C "$REPO" rev-parse "$SHA:$SCRIPT_GIT_PATH" 2>/dev/null || true)"
if [[ -z "$EXPECTED_SCRIPT_BLOB" || "$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$0")" != "$EXPECTED_SCRIPT_BLOB" ]]; then
  echo "BLOCKED: script bytes do not match exact Git SHA (or target commit lacks deploy helper)" >&2
  exit 3
fi
old="$(readlink -f "$LINK")"
if [[ ! -d "$old" || "$old" != "$REL/"* ]]; then
  echo "BLOCKED: presentation/current does not point inside releases" >&2
  exit 3
fi
if ! systemctl is-active --quiet "$SERVICE"; then
  echo "BLOCKED: web service is not active; investigate before changing symlink" >&2
  exit 3
fi

live_check() {
  local code
  for endpoint in /health /api/v2/focused-positions /api/v2/custom-signal/feed /static/app.js; do
    code="$(curl --silent --show-error --max-time 5 -o /dev/null -w '%{http_code}' "$LIVE$endpoint")" || return 1
    [[ "$code" == "200" ]] || { echo "Health fail $endpoint HTTP=$code" >&2; return 1; }
  done
  code="$(curl --silent --show-error --max-time 5 -o /dev/null -w '%{http_code}' "$LIVE/api/v2/custom-signal/revalidation/nonexistent-id")" || return 1
  [[ "$code" == "400" ]] || { echo "New revalidation endpoint unavailable HTTP=$code" >&2; return 1; }
}
baseline_check() {
  local got
  got="$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$old/spot_v4_web/app.py")"
  [[ "$got" == "$BASE_APP" ]] || { echo "BLOCKED: deployed app.py differs from audited base" >&2; return 1; }
  got="$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$old/spot_v4_web/static/app.js")"
  [[ "$got" == "$BASE_JS" ]] || { echo "BLOCKED: deployed app.js differs from audited base" >&2; return 1; }
  got="$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$old/spot_v4_web/static/index.html")"
  [[ "$got" == "$BASE_INDEX" ]] || { echo "BLOCKED: live index.html changed; review before deploy" >&2; return 1; }
  got="$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$old/spot_v4_web/focused_position_store.py")"
  [[ "$got" == "$BASE_STORE" ]] || { echo "BLOCKED: Focused Position store drift" >&2; return 1; }
  # Every unchanged source file must remain byte-identical; never replace incidental drift.
  local f blob
  while IFS= read -r f; do
    if [[ "$f" == "spot_v4_web/app.py" ||
          "$f" == "spot_v4_web/static/app.js" ||
          "$f" == "spot_v4_web/static/index.html" ||
          "$f" == "spot_v4_web/custom_focused_handoff_v1.py" ]]; then
      continue
    fi
    [[ -f "$old/$f" ]] || { echo "BLOCKED: live source missing $f" >&2; return 1; }
    blob="$(git -c safe.directory="$REPO" -C "$REPO" rev-parse "$SHA:$f")"
    [[ "$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$old/$f")" == "$blob" ]] ||
      { echo "BLOCKED: unrelated live/source drift $f" >&2; return 1; }
  done < <(git -c safe.directory="$REPO" -C "$REPO" ls-tree -r --name-only "$SHA" spot_v4_web)
}
build_release() {
  local stage="$1"
  [[ ! -e "$stage" ]] || { echo "BLOCKED: stage exists" >&2; return 1; }
  mkdir -p "$stage"
  # Build the whole web release from immutable Git content; never patch in-place.
  git -c safe.directory="$REPO" -C "$REPO" archive --format=tar "$SHA" spot_v4_web | tar -xf - -C "$stage"
  local f blob
  for f in "${CHECK_FILES[@]}"; do
    blob="$(git -c safe.directory="$REPO" -C "$REPO" rev-parse "$SHA:$f")"
    [[ -f "$stage/$f" ]] || { echo "BLOCKED: Git archive lacks $f" >&2; return 1; }
    [[ "$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$stage/$f")" == "$blob" ]] ||
      { echo "BLOCKED: source hash mismatch $f" >&2; return 1; }
  done
  (cd "$stage" && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$stage" \
    /home/market-intelligence-research/fresh-rotation-ui-venv/bin/python \
    -c 'import spot_v4_web.app; import spot_v4_web.custom_focused_handoff_v1')
  node --check "$stage/spot_v4_web/static/app.js"
  printf '%s\n' "$SHA" > "$stage/DEPLOY_SOURCE_GIT_SHA"
  printf 'DEPLOY_SOURCE=%s\n' "$SHA"
}
swap() {
  local target="$1" tmp="$BASE/.focused-detail-link.$$"
  ln -s "$target" "$tmp"
  mv -Tf "$tmp" "$LINK"
}
wait_service() {
  local n
  for n in {1..20}; do
    if systemctl is-active --quiet "$SERVICE" && live_check; then return 0; fi
    sleep 1
  done
  return 1
}
if [[ "$MODE" == "rollback" ]]; then
  [[ -f "$PREVIOUS_POINTER" ]] || { echo "BLOCKED: no recorded prior release" >&2; exit 3; }
  previous="$(cat "$PREVIOUS_POINTER")"
  [[ -d "$previous" && "$previous" == "$REL/"* ]] || { echo "BLOCKED: previous release invalid" >&2; exit 3; }
  [[ "$old" == "$REL/$SHA" ]] || { echo "BLOCKED: current release does not match target SHA" >&2; exit 3; }
  swap "$previous"
  systemctl restart "$SERVICE"
  for n in {1..20}; do
    if systemctl is-active --quiet "$SERVICE" &&
       curl --fail --silent --max-time 4 "$LIVE/health" >/dev/null; then
      echo "ROLLBACK_PASS: $previous"; exit 0
    fi
    sleep 1
  done
  echo "ROLLBACK_REQUIRES_MANUAL_SERVICE_INSPECTION" >&2
  exit 4
fi

baseline_check
if [[ "$MODE" == "preflight" ]]; then
  local_stage="$(mktemp -d /tmp/focused-detail-link-web-preflight.XXXXXXXX)"
  trap 'rm -rf "$local_stage"' EXIT
  build_release "$local_stage/candidate"
  for endpoint in /health /api/v2/focused-positions /api/v2/custom-signal/feed; do
    [[ "$(curl --silent --max-time 4 -o /dev/null -w '%{http_code}' "$LIVE$endpoint")" == "200" ]] ||
      { echo "PREFLIGHT_FAIL: $endpoint" >&2; exit 4; }
  done
  echo "PREFLIGHT_PASS: exact SHA validated, old source hashes match, web healthy; NO SERVICE CHANGE"
  exit 0
fi

target="$REL/$SHA"
[[ ! -e "$target" ]] || { echo "BLOCKED: release already exists; do not overwrite" >&2; exit 3; }
stage="$REL/.focused-detail-link-$SHA.$$"
trap 'rm -rf "$stage"' EXIT
build_release "$stage"
mv "$stage" "$target"
printf '%s\n' "$old" > "$PREVIOUS_POINTER"
swapped=0
rollback_failure() {
  local code=$?
  trap - ERR
  if (( swapped )); then
    echo "DEPLOY_FAIL: restoring previous presentation release" >&2
    swap "$old"
    systemctl restart "$SERVICE" || true
    for n in {1..15}; do
      if systemctl is-active --quiet "$SERVICE" &&
         curl --fail --silent --max-time 3 "$LIVE/health" >/dev/null; then
        echo "AUTO_ROLLBACK_HEALTH=PASS"
        exit "$code"
      fi
      sleep 1
    done
    echo "AUTO_ROLLBACK_HEALTH=FAIL: operator must inspect web service" >&2
  fi
  exit "$code"
}
trap rollback_failure ERR
swap "$target"
swapped=1
systemctl restart "$SERVICE"
wait_service
trap - ERR
echo "DEPLOY_PASS_FOCUSED_DETAIL_LINK_V2: $SHA"
echo "PREVIOUS_RELEASE=$old"
echo "ONLY_WEB_SERVICE_RESTARTED=true"
echo "BINANCE_ORDER_MUTATION=false"
echo "BE_OR_TRADING_SCHEDULER_MUTATION=false"
