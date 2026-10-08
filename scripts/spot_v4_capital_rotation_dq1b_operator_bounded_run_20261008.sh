#!/usr/bin/env bash
# DQ1B research-only, one four-symbol D1 batch. Preview by default.
# Run only in owner-authorized VPS sudo shell. Does not alter trading.
set -Eeuo pipefail

PINNED_SHA=26a55c057b73dc4a0659682c92db451b434c29e9
UTC_DAY=2026-10-08
GIT_URL=https://github.com/Shingiwoo/bottrade-spot.git
PY=/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python
DATA_ROOT=/mnt/bottrade-data
CONTROL="$DATA_ROOT/market/binance/spot/capital_rotation_v1/control"
SYMBOLS=(BTCUSDT ETHUSDT ONEUSDT LSKUSDT)

case "${1:---preview}" in
  --preview)
    if [ "$#" -ne 0 ] && [ "$#" -ne 1 ]; then
      echo "INVALID_PREVIEW_ARGS" >&2; exit 64
    fi
    MODE=PREVIEW ;;
  --execute)
    if [ "$#" -ne 2 ] || [ "${2:-}" != "--ack-research-writes" ]; then
      echo "EXECUTION_REFUSED_EXPLICIT_ACK_REQUIRED" >&2; exit 65
    fi
    MODE=EXECUTE ;;
  *)
    echo "USAGE: --preview | --execute --ack-research-writes" >&2; exit 64 ;;
esac

if [ "$(id -u)" != 0 ]; then
  echo "OWNER_ROOT_TERMINAL_REQUIRED" >&2; exit 77
fi
if [ "$(date -u +%F)" != "$UTC_DAY" ]; then
  echo "STOP_DATE_GUARD: rerun a newly reviewed plan on another UTC date" >&2; exit 76
fi
for cmd in git mktemp sha256sum timeout nice; do
  command -v "$cmd" >/dev/null || { echo "MISSING_DEPENDENCY:$cmd" >&2; exit 69; }
done
[ -x "$PY" ] || { echo "VENV_PYTHON_MISSING" >&2; exit 69; }

work=$(mktemp -d /tmp/spot-dq1b-operator-XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
umask 077

git clone --quiet --depth 64 --single-branch --branch main "$GIT_URL" "$work/repo"
git -C "$work/repo" cat-file -e "$PINNED_SHA^{commit}"
git -C "$work/repo" -c advice.detachedHead=false checkout --quiet --detach "$PINNED_SHA"
actual=$(git -C "$work/repo" rev-parse HEAD)
[ "$actual" = "$PINNED_SHA" ] || { echo "SOURCE_PIN_MISMATCH" >&2; exit 70; }
[ -z "$(git -C "$work/repo" status --porcelain --untracked-files=no)" ] || {
  echo "SOURCE_NOT_CLEAN" >&2; exit 70;
}
cd "$work/repo"
"$PY" -c 'from screener_v33.spot_v4.capital_rotation_history_v1 import backfill_symbol_interval; print("PRODUCER_IMPORT_PASS")'

wrapper="scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py"
echo "SOURCE_SHA=$actual"
echo "OPERATION_MODE=$MODE"
echo "UTC_NOW=$(date -u +%FT%TZ)"
echo "COHORT=BTCUSDT,ETHUSDT,ONEUSDT,LSKUSDT"

preview=$("$PY" "$wrapper" --symbols "${SYMBOLS[@]}" --expected-last-date 2026-10-05) || {
  echo "$preview"; echo "STOP_PREVIEW_REJECTED" >&2; exit 71;
}
printf '%s\n' "$preview"
printf '%s\n' "$preview" | "$PY" -c '
import json,re,sys
raw=sys.stdin.read()
assert "\nDRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES" in raw, "PREVIEW_TRAILER_MISSING"
payload=json.loads(raw.split("\nDRY_RUN=",1)[0])
assert payload["eligible_to_execute"] is True, "D1_CUTOFF_GUARD_BLOCKED"
resource_guard = payload.get("resource_guard")
if not isinstance(resource_guard, dict) or resource_guard.get("passed") is not True:
    reasons = resource_guard.get("reasons", []) if isinstance(resource_guard, dict) else []
    if not isinstance(reasons, list):
        reasons = []
    reason = next(
        (r for r in reasons if isinstance(r, str) and re.fullmatch(r"[A-Z0-9_]+", r)),
        "RESOURCE_GUARD_BLOCKED",
    )
    print("FINAL_STATUS=WAIT_RESOURCE")
    print("REASON=" + reason)
    print("ARCHIVE_WRITES=NO")
    print("ACTION=RETRY_PREFLIGHT")
    sys.exit(21)
assert payload["target_last_closed_date"] == "2026-10-07", "TARGET_DATE_CHANGED"
assert len(payload["symbols"]) == 4, "COHORT_CHANGED"
print("OPERATOR_PREFLIGHT_PASS=YES")
'

if [ "$MODE" = PREVIEW ]; then
  echo "PREVIEW_ONLY_NO_ARCHIVE_WRITES=YES"
  exit 0
fi

# Revalidate before any write. Global receipts must not be rewritten.
if pgrep -af '[s]pot_v4_capital_rotation_backfill_v1.py' >/dev/null; then
  echo "STOP_OTHER_PRODUCER_RUNNING" >&2; exit 72
fi

[ -f "$CONTROL/universe.json" ] || {
  echo "STOP_GLOBAL_UNIVERSE_MANIFEST_MISSING" >&2; exit 73;
}
global_universe_before=$(sha256sum "$CONTROL/universe.json" | cut -d' ' -f1)
if [ -f "$CONTROL/latest_summary.json" ]; then
  global_summary_before=$(sha256sum "$CONTROL/latest_summary.json" | cut -d' ' -f1)
else
  global_summary_before=ABSENT
fi

echo "BEGIN_BOUNDED_D1_RECOVERY=YES"
status=0
timeout --signal=INT --kill-after=15s 10m nice -n 15 "$PY" "$wrapper" \
  --symbols "${SYMBOLS[@]}" \
  --expected-last-date 2026-10-05 \
  --execute --ack-research-writes --approved-source-sha "$PINNED_SHA" || status=$?

global_universe_after=$(sha256sum "$CONTROL/universe.json" | cut -d' ' -f1)
if [ -f "$CONTROL/latest_summary.json" ]; then
  global_summary_after=$(sha256sum "$CONTROL/latest_summary.json" | cut -d' ' -f1)
else
  global_summary_after=ABSENT
fi
if [ "$global_universe_before" != "$global_universe_after" ] || \
   [ "$global_summary_before" != "$global_summary_after" ]; then
  echo "CRITICAL_GLOBAL_CONTROL_RECEIPT_CHANGED" >&2
  exit 74
fi
echo "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES"
echo "PRODUCER_WRAPPER_EXIT_CODE=$status"
if [ "$status" -ne 0 ]; then
  echo "RECOVERY_NOT_ACCEPTED: inspect producer output, do not rerun automatically" >&2
  exit "$status"
fi
echo "DQ1B_SAMPLE_RECOVERY_ACCEPTED=YES"
echo "T10_7D_COVERAGE_VALIDATED=NO"
