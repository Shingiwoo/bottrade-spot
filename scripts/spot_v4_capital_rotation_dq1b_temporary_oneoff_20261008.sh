#!/usr/bin/env bash
# Owner-only DQ1B temporary load1 exception. Preview by default.
# UTC date pinned, no automatic retry, scheduler/start/stop or LIVE changes.
set -Eeuo pipefail

EXPECTED_UTC_DATE=2026-10-08
EXPECTED_CUTOFF=2026-10-05
PY=/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python
CONTROL=/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/control
TARGETS=(BTCUSDT ETHUSDT ONEUSDT LSKUSDT)
MAX_RUN_SECONDS=60
MAX_WAIT_SECONDS=600
WAIT_INTERVAL_SECONDS=15
WAIT_FOR_SAFE=NO

# Exact Git source SHA must be supplied by operator, no mutable source.
MODE=${1:---preview}
if [ "$MODE" = "--preview" ]; then
    if [ "$#" -ne 3 ] && [ "$#" -ne 4 ]; then
        echo "USAGE: --preview SYMBOL MERGE_SHA [--wait-until-safe]" >&2; exit 64
    fi
    SYMBOL=$2
    PINNED_SOURCE_SHA=$3
    if [ "$#" -eq 4 ]; then
        [ "$4" = "--wait-until-safe" ] || { echo "WAIT_OPTION_INVALID" >&2; exit 64; }
        WAIT_FOR_SAFE=YES
    fi
elif [ "$MODE" = "--execute" ]; then
    if { [ "$#" -ne 5 ] && [ "$#" -ne 6 ]; } || \
       [ "${2:-}" != "--ack-research-writes" ] || \
       [ "${3:-}" != "--ack-temporary-load-exception" ]; then
        echo "EXECUTION_REFUSED_EXPLICIT_DUAL_ACK_REQUIRED" >&2; exit 65
    fi
    SYMBOL=$4
    PINNED_SOURCE_SHA=$5
    if [ "$#" -eq 6 ]; then
        [ "$6" = "--wait-until-safe" ] || { echo "WAIT_OPTION_INVALID" >&2; exit 64; }
        WAIT_FOR_SAFE=YES
    fi
else
    echo "USAGE: --preview SYMBOL SHA [--wait-until-safe] | --execute --ack-research-writes --ack-temporary-load-exception SYMBOL SHA [--wait-until-safe]" >&2
    exit 64
fi
[[ "$PINNED_SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]] || {
    echo "SOURCE_SHA_FORMAT_INVALID" >&2; exit 66;
}
case "$SYMBOL" in
 BTCUSDT|ETHUSDT|ONEUSDT|LSKUSDT) ;;
 *) echo "EXECUTION_REFUSED_SYMBOL_NOT_IN_COHORT" >&2; exit 66 ;;
esac
[ "$(id -u)" -eq 0 ] || { echo "OWNER_ROOT_TERMINAL_REQUIRED" >&2; exit 77; }
[ "$(date -u +%F)" = "$EXPECTED_UTC_DATE" ] || {
    echo "STOP_DATE_GUARD_NEW_REVIEW_REQUIRED" >&2; exit 76;
}
for tool in git mktemp timeout nice ionice sha256sum python3; do
    command -v "$tool" >/dev/null || {
        echo "MISSING_DEPENDENCY:$tool" >&2; exit 69;
    }
done
[ -x "$PY" ] || { echo "PROJECT_VENV_NOT_AVAILABLE" >&2; exit 69; }

# Owner-root isolated exact-source checkout; never use active application tree.
work=$(mktemp -d /tmp/spot-dq1b-microbatch-XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
umask 077
# Use the existing owner-fetched local Git mirror: root has no HTTPS/SSH
# GitHub credentials. No root network auth or alternate unaudited remote.
SOURCE_MIRROR=/home/bottrade-spot-sync
mirror_remote=$(git -C "$SOURCE_MIRROR" remote get-url origin) || {
    echo "LOCAL_GIT_MIRROR_UNAVAILABLE" >&2; exit 70;
}
case "$mirror_remote" in
    https://github.com/Shingiwoo/bottrade-spot.git|git@github.com:Shingiwoo/bottrade-spot.git)
        ;;
    *) echo "LOCAL_GIT_MIRROR_ORIGIN_MISMATCH" >&2; exit 70 ;;
esac
mirror_head=$(git -C "$SOURCE_MIRROR" rev-parse --verify refs/remotes/origin/main) || {
    echo "LOCAL_GIT_ORIGIN_MAIN_MISSING" >&2; exit 70;
}
git -C "$SOURCE_MIRROR" cat-file -e "$PINNED_SOURCE_SHA^{commit}" || {
    echo "PINNED_SHA_NOT_FETCHED_IN_LOCAL_GIT" >&2; exit 70;
}
git -C "$SOURCE_MIRROR" merge-base --is-ancestor "$PINNED_SOURCE_SHA" "$mirror_head" || {
    echo "PINNED_SHA_NOT_ANCESTOR_OF_LOCAL_ORIGIN_MAIN" >&2; exit 70;
}
git clone -q --no-local --no-checkout "$SOURCE_MIRROR" "$work/source" || {
    echo "LOCAL_GIT_CLONE_FAILED" >&2; exit 70;
}
# A normal local clone transfers branches, not the source's remote-tracking
# origin/main ref. Explicitly fetch that commit FROM THE LOCAL MIRROR only.
git -C "$work/source" fetch -q --no-tags "$SOURCE_MIRROR" refs/remotes/origin/main || {
    echo "LOCAL_ORIGIN_MAIN_COPY_FAILED" >&2; exit 70;
}
cloned_mirror_head=$(git -C "$work/source" rev-parse --verify FETCH_HEAD) || {
    echo "LOCAL_ORIGIN_MAIN_COPY_UNAVAILABLE" >&2; exit 70;
}
[ "$cloned_mirror_head" = "$mirror_head" ] || {
    echo "LOCAL_MIRROR_HEAD_COPY_MISMATCH" >&2; exit 70;
}
git -C "$work/source" cat-file -e "$PINNED_SOURCE_SHA^{commit}" || {
    echo "PINNED_SHA_MISSING_FROM_ISOLATED_CLONE" >&2; exit 70;
}
git -C "$work/source" merge-base --is-ancestor "$PINNED_SOURCE_SHA" "$cloned_mirror_head" || {
    echo "PINNED_SHA_NOT_IN_CLONED_ORIGIN_MAIN" >&2; exit 70;
}
git -C "$work/source" -c advice.detachedHead=false checkout -q --detach "$PINNED_SOURCE_SHA"
[ "$(git -C "$work/source" rev-parse HEAD)" = "$PINNED_SOURCE_SHA" ] || {
    echo "SOURCE_PIN_MISMATCH" >&2; exit 70;
}
[ -z "$(git -C "$work/source" status --porcelain --untracked-files=no)" ] || {
    echo "DIRTY_SOURCE_TREE" >&2; exit 70;
}
cd "$work/source"
"$PY" -c 'from screener_v33.spot_v4.capital_rotation_history_v1 import backfill_symbol_interval;print("PRODUCER_IMPORT_PASS")'
wrapper="scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py"
grep -Fq -- '--temporary-load-exception' "$wrapper" || {
    echo "TEMP_EXCEPTION_SOURCE_NOT_PRESENT" >&2; exit 70;
}
echo "MICROBATCH_SYMBOL=$SYMBOL; MODE=$MODE; SOURCE_SHA=$PINNED_SOURCE_SHA"

wait_started=$(date +%s)
attempt_count=0
if [ "$WAIT_FOR_SAFE" = YES ]; then
    echo "BOUNDED_WAIT_MODE=YES; WAIT_LIMIT_SECONDS=$MAX_WAIT_SECONDS; INTERVAL_SECONDS=$WAIT_INTERVAL_SECONDS"
fi
while :; do
attempt_count=$((attempt_count + 1))
if [ "$(date -u +%F)" != "$EXPECTED_UTC_DATE" ]; then
    echo "FINAL_STATUS=TEMP_EXCEPTION_EXPIRED; ARCHIVE_WRITES=NO"
    exit 76
fi
preview_status=0
preview=$("$PY" "$wrapper" --symbols "$SYMBOL" \
    --expected-last-date "$EXPECTED_CUTOFF" --temporary-load-exception) || preview_status=$?
if [ "$WAIT_FOR_SAFE" = NO ]; then printf '%s\n' "$preview"; fi
validation_status=0
printf '%s\n' "$preview" | python3 -c '
import json,sys
raw=sys.stdin.read()
try:
    j=json.loads(raw.split("\nDRY_RUN=",1)[0])
except (ValueError,TypeError):
    print("FINAL_STATUS=BLOCKED_PREVIEW_INVALID");sys.exit(30)
if "\nDRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES" not in raw:
    print("FINAL_STATUS=BLOCKED_PREVIEW_TRAILER");sys.exit(30)
if j.get("target_last_closed_date") != "2026-10-07" or j.get("required_existing_cutoff_date") != "2026-10-05":
    print("FINAL_STATUS=BLOCKED_D1_SCOPE");sys.exit(31)
if len(j.get("symbols",[])) != 1 or j["symbols"][0].get("symbol") not in ("BTCUSDT","ETHUSDT","ONEUSDT","LSKUSDT"):
    print("FINAL_STATUS=BLOCKED_SYMBOL_SCOPE");sys.exit(31)
if j.get("eligible_to_execute") is not True:
    print("FINAL_STATUS=WAIT_DATA");sys.exit(32)
g=j.get("temporary_capacity")
if not isinstance(g,dict) or g.get("passed") is not True:
    print("FINAL_STATUS=WAIT_TEMP_CAPACITY")
    print("REASONS="+",".join(g.get("reasons",["CAPACITY_UNKNOWN"])) if isinstance(g,dict) else "REASONS=CAPACITY_UNKNOWN")
    print("ARCHIVE_WRITES=NO")
    # Retry only transient load/PSI/timer conditions. Missing storage,
    # expired scope and unknown non-load guard failures are terminal.
    transient = {"NORMALIZED_LOAD_HIGH", "CPU_BUSY_HIGH_OR_UNKNOWN",
                 "CPU_PSI_HIGH_OR_UNKNOWN", "IO_PSI_HIGH_OR_UNKNOWN",
                 "UNIFIED_BS_TIMER_NOT_PROTECTED"}
    reasons = g.get("reasons", []) if isinstance(g, dict) else []
    if not isinstance(reasons, list) or not reasons or any(
        reason not in transient for reason in reasons
    ):
        sys.exit(34)
    sys.exit(33)
print("MICROBATCH_CAPACITY_EXCEPTION_PREFLIGHT_PASS=YES")
print("CANONICAL_LOAD1_1_5_LIMIT_UNCHANGED=YES")
' || validation_status=$?
if [ "$preview_status" -eq 0 ] && [ "$validation_status" -eq 0 ]; then
    if [ "$WAIT_FOR_SAFE" = YES ]; then printf '%s\n' "$preview"; fi
    break
fi
if [ "$WAIT_FOR_SAFE" != YES ] || [ "$preview_status" -ne 0 ] ||
   [ "$validation_status" -ne 33 ]; then
    echo "ARCHIVE_WRITES=NO"; exit 71
fi
elapsed=$(( $(date +%s) - wait_started ))
if [ "$elapsed" -ge "$MAX_WAIT_SECONDS" ]; then
    echo "FINAL_STATUS=WAIT_WINDOW_TIMEOUT"
    echo "WAIT_SECONDS=$elapsed; ARCHIVE_WRITES=NO; PRODUCER_RUNS=0"
    exit 75
fi
if [ "$(date -u +%F)" != "$EXPECTED_UTC_DATE" ]; then
    echo "FINAL_STATUS=TEMP_EXCEPTION_EXPIRED; ARCHIVE_WRITES=NO"
    exit 76
fi
echo "WAIT_FOR_SAFE_ELAPSED_SECONDS=$elapsed; NEXT_READ_ONLY_CHECK_SECONDS=$WAIT_INTERVAL_SECONDS; ARCHIVE_WRITES=NO" >&2
sleep "$WAIT_INTERVAL_SECONDS"

done

if [ "$MODE" = "--preview" ]; then
    echo "PREVIEW_ONLY_NO_NETWORK_AND_ARCHIVE_WRITES=YES"
    exit 0
fi

# Fixed OnCalendar spec observed on VPS; reject changed timer configuration.
# A 60-second job requires >90 seconds until next nominal 5-min boundary,
# and >70 seconds since previous boundary (AccuracySec=1min + random 10s).
# This is a pre-run collision filter, not a guarantee of systemd timing.
timer_result=0
timer_check=$(python3 - <<'PY'
import datetime,subprocess,sys,time

def show(unit,props):
    try:
        p=subprocess.run(["systemctl","show",unit,"--no-pager",
                          *["-p"+v for v in props]],
                         capture_output=True,text=True,timeout=4)
    except (OSError,subprocess.TimeoutExpired):
        return {}
    if p.returncode:
        return {}
    return dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)

def blocked(why):
    print("FINAL_STATUS=WAIT_PROTECTED_TIMER")
    print("REASON="+why)
    print("ARCHIVE_WRITES=NO")
    sys.exit(34)

timer=show("spot-v4-unified-bs-v1.timer",["ActiveState"])
service=show("spot-v4-unified-bs-v1.service",
             ["ActiveState","Result","ExecMainStatus"])
if timer.get("ActiveState")!="active":
    blocked("TIMER_NOT_ACTIVE")
if (service.get("ActiveState")!="inactive" or
    service.get("Result")!="success" or
    service.get("ExecMainStatus")!="0"):
    blocked("PROTECTED_SERVICE_NOT_IDLE_HEALTHY")
try:
    p=subprocess.run(["systemctl","cat","spot-v4-unified-bs-v1.timer"],
                     capture_output=True,text=True,timeout=4)
except (OSError,subprocess.TimeoutExpired):
    blocked("TIMER_CONTRACT_UNREADABLE")
if p.returncode!=0 or "OnCalendar=*-*-* *:00/5:00" not in p.stdout or "RandomizedDelaySec=10" not in p.stdout:
    blocked("TIMER_CONTRACT_CHANGED")
now=time.time()
since=now%300
until=300-since
if since<=70 or until<=90:
    blocked("NO_SIXTY_SECOND_SLICE")
print("PROTECTED_TIMER_GATE=PASS")
print("SECONDS_TO_NEXT_NOMINAL="+str(round(until,1)))
PY
) || timer_result=$?
printf '%s\n' "$timer_check"
if [ "$timer_result" -ne 0 ]; then exit 72; fi
if pgrep -af '[s]pot_v4_capital_rotation_backfill_v1.py' >/dev/null; then
    echo "STOP_CONCURRENT_PRODUCER" >&2; exit 72
fi
[ -f "$CONTROL/universe.json" ] || { echo "GLOBAL_RECEIPT_MISSING"; exit 73; }
global_before=$(sha256sum "$CONTROL/universe.json" | cut -d' ' -f1)
global_summary_before=ABSENT
[ ! -f "$CONTROL/latest_summary.json" ] || \
    global_summary_before=$(sha256sum "$CONTROL/latest_summary.json" | cut -d' ' -f1)

echo "EXECUTION_SCOPE=ONE_SYMBOL_ONE_WORKER_D1_ARCHIVE_ONLY; TIMEOUT_SECONDS=$MAX_RUN_SECONDS"
echo "TEMPORARY_EXCEPTION_DATE_UTC=$EXPECTED_UTC_DATE"
echo "CANONICAL_LOAD1_THRESHOLD_UNCHANGED=1.5"
code=0
timeout --signal=INT --kill-after=10s "${MAX_RUN_SECONDS}s" \
    nice -n 19 ionice -c 3 "$PY" "$wrapper" \
      --symbols "$SYMBOL" --expected-last-date "$EXPECTED_CUTOFF" \
      --execute --ack-research-writes --temporary-load-exception \
      --ack-temporary-load-exception --approved-source-sha "$PINNED_SOURCE_SHA" || code=$?
global_after=$(sha256sum "$CONTROL/universe.json" | cut -d' ' -f1)
global_summary_after=ABSENT
[ ! -f "$CONTROL/latest_summary.json" ] || \
    global_summary_after=$(sha256sum "$CONTROL/latest_summary.json" | cut -d' ' -f1)
[ "$global_before" = "$global_after" ] && \
[ "$global_summary_before" = "$global_summary_after" ] || {
    echo "CRITICAL_GLOBAL_CONTROL_RECEIPT_CHANGED" >&2; exit 74;
}
echo "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES"
echo "MICROBATCH_WRAPPER_EXIT_CODE=$code"
if [ "$code" -ne 0 ]; then
    echo "FINAL_STATUS=RECOVERY_NOT_VERIFIED_DO_NOT_AUTORETRY"
    exit "$code"
fi
echo "FINAL_STATUS=ONE_SYMBOL_D1_VERIFIED"
echo "OTHER_THREE_SYMBOLS_NOT_VERIFIED=YES"
echo "T10_7D_COHORT_NOT_VERIFIED=YES"
