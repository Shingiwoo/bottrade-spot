#!/usr/bin/env bash
# BOTTRADE Spot V4 A2 incremental: bounded memory and OOM retry remediation.
# Preview by default; root apply with explicit acknowledgement, NO service restart.
set -Eeuo pipefail

UNIT=spot-v4-a2-incremental-refresh-v1.service
TIMER=spot-v4-a2-incremental-refresh-v1.timer
FRAGMENT=/etc/systemd/system/spot-v4-a2-incremental-refresh-v1.service
DROPIN_DIR=/etc/systemd/system/spot-v4-a2-incremental-refresh-v1.service.d
DROPIN=$DROPIN_DIR/50-memory-headroom.conf
OLD_MAX=268435456
NEW_MAX=536870912
NEW_HIGH=469762048
MAX_RETRY_BURST=2
RESTART_DELAY_SECONDS=300
MIN_MEM_KIB=3145728
MIN_FREE_BYTES=128849018880
MODE=${1:---preview}

if [ "$MODE" != "--preview" ] && [ "$MODE" != "--apply" ]; then
    echo "USAGE: --preview | --apply --ack-a2-memory-512m" >&2; exit 64
fi
if [ "$MODE" = "--preview" ] && [ "$#" -gt 1 ]; then
    echo "INVALID_PREVIEW_ARGS" >&2; exit 64
fi
if [ "$MODE" = "--apply" ] && { [ "$#" -ne 2 ] || [ "${2:-}" != "--ack-a2-memory-512m" ]; }; then
    echo "EXPLICIT_A2_MEMORY_ACK_REQUIRED" >&2; exit 65
fi
if [ "$MODE" = "--apply" ] && [ "$(id -u)" -ne 0 ]; then
    echo "ROOT_OWNER_REQUIRED" >&2; exit 77
fi

load=$(systemctl show "$UNIT" -p LoadState --value) || { echo "UNIT_QUERY_FAILED"; exit 70; }
fragment=$(systemctl show "$UNIT" -p FragmentPath --value) || { echo "FRAGMENT_QUERY_FAILED"; exit 70; }
timer=$(systemctl show "$TIMER" -p ActiveState --value) || { echo "TIMER_QUERY_FAILED"; exit 70; }
cur_max=$(systemctl show "$UNIT" -p MemoryMax --value) || { echo "MEMORY_QUERY_FAILED"; exit 70; }
cur_cpu=$(systemctl show "$UNIT" -p CPUQuotaPerSecUSec --value) || { echo "CPU_QUOTA_QUERY_FAILED"; exit 70; }
cur_dropins=$(systemctl show "$UNIT" -p DropInPaths --value) || { echo "DROPIN_QUERY_FAILED"; exit 70; }

echo "A2_UNIT_LOAD=$load"
echo "A2_UNIT_FRAGMENT=$fragment"
echo "A2_TIMER=$timer"
echo "A2_MEMORY_MAX_BEFORE=$cur_max"
echo "A2_CPU_QUOTA_BEFORE=$cur_cpu"
echo "A2_DROPINS_BEFORE=$cur_dropins"

if [ "$load" != loaded ] || [ "$fragment" != "$FRAGMENT" ] ||
   [ "$timer" != active ] || [ "$cur_cpu" != 200ms ]; then
    echo "A2_UNIT_CONTRACT_CHANGED_FAIL_CLOSED"; exit 71
fi
if [ -n "$cur_dropins" ] && [ "$cur_dropins" != "$DROPIN" ]; then
    echo "A2_EXISTING_DIFFERENT_DROPIN_REVIEW_REQUIRED"; exit 71
fi
if [ -e "$DROPIN" ] || [ -L "$DROPIN" ]; then
    expected=$(printf '[Unit]\nStartLimitIntervalSec=3600\nStartLimitBurst=2\n\n[Service]\nMemoryHigh=448M\nMemoryMax=512M\nRestart=on-failure\nRestartSec=300s\nRestartPreventExitStatus=2\n')
    current=$(cat "$DROPIN" 2>/dev/null) || { echo "DROPIN_UNREADABLE"; exit 71; }
    if [ "$current" != "$expected" ]; then
        echo "A2_CONFLICTING_DROPIN_REVIEW_REQUIRED"; exit 71
    fi
    if [ "$cur_max" = "$NEW_MAX" ] &&
       [ "$(systemctl show "$UNIT" -p Restart --value)" = on-failure ] &&
       [ "$(systemctl show "$UNIT" -p StartLimitBurst --value)" = "$MAX_RETRY_BURST" ] &&
       [ "$(systemctl show "$UNIT" -p RestartPreventExitStatus --value)" = "2" ]; then
        echo "A2_ALREADY_APPLIED=YES; AUTO_RETRY_GUARD=PASS; NO_SERVICE_RESTART=YES"
        exit 0
    fi
    echo "DROPIN_EXISTS_BUT_NOT_EFFECTIVE"; exit 71
fi
if [ "$cur_max" != "$OLD_MAX" ]; then
    echo "A2_MEMORY_LIMIT_NOT_EXPECTED_256M"; exit 71
fi

mem_available=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
data_free=$(df -B1 --output=avail /mnt/bottrade-data | tail -n 1 | tr -d ' ')
if ! [[ "$mem_available" =~ ^[0-9]+$ ]] ||
   ! [[ "$data_free" =~ ^[0-9]+$ ]] ||
   [ "$mem_available" -lt "$MIN_MEM_KIB" ] ||
   [ "$data_free" -lt "$MIN_FREE_BYTES" ]; then
    echo "A2_HOST_RESOURCE_PREFLIGHT_FAILED"; exit 71
fi
echo "A2_MEM_AVAILABLE_KIB=$mem_available"
echo "A2_DATA_FREE_BYTES=$data_free"
echo "PROPOSED_MEMORY_HIGH_BYTES=$NEW_HIGH"
echo "PROPOSED_MEMORY_MAX_BYTES=$NEW_MAX"
echo "PROPOSED_RESTART=on-failure"
echo "PROPOSED_RESTART_DELAY_SECONDS=$RESTART_DELAY_SECONDS"
echo "PROPOSED_RESTART_LIMIT_BURST=$MAX_RETRY_BURST"
echo "PROPOSED_START_LIMIT_INTERVAL_SECONDS=3600"
echo "PROPOSED_RESTART_PREVENT_EXIT_STATUS=2"
if [ "$MODE" = "--preview" ]; then
    echo "A2_PREVIEW_PASS=YES; NO_WRITES=YES"
    exit 0
fi
# No changes to ExecStart, CPUQuota, User, timer, or trading runtime.
if [ -e "$DROPIN_DIR" ] && [ -L "$DROPIN_DIR" ]; then
    echo "DROPIN_DIR_SYMLINK_REFUSED"; exit 71
fi
install -d -o root -g root -m 0755 "$DROPIN_DIR"
temp=$(mktemp "$DROPIN_DIR/.50-memory-headroom.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
printf '[Unit]\nStartLimitIntervalSec=3600\nStartLimitBurst=2\n\n[Service]\nMemoryHigh=448M\nMemoryMax=512M\nRestart=on-failure\nRestartSec=300s\nRestartPreventExitStatus=2\n' > "$temp"
chmod 0644 "$temp"
chown root:root "$temp"
mv -n "$temp" "$DROPIN"
systemctl daemon-reload
new_max=$(systemctl show "$UNIT" -p MemoryMax --value)
new_high=$(systemctl show "$UNIT" -p MemoryHigh --value)
new_cpu=$(systemctl show "$UNIT" -p CPUQuotaPerSecUSec --value)
new_timer=$(systemctl show "$TIMER" -p ActiveState --value)
new_restart=$(systemctl show "$UNIT" -p Restart --value)
new_burst=$(systemctl show "$UNIT" -p StartLimitBurst --value)
new_prevent=$(systemctl show "$UNIT" -p RestartPreventExitStatus --value)
new_restart_sec=$(systemctl show "$UNIT" -p RestartUSec --value)
new_start_limit=$(systemctl show "$UNIT" -p StartLimitIntervalUSec --value)
if [ "$new_max" != "$NEW_MAX" ] || [ "$new_high" != "$NEW_HIGH" ] ||
   [ "$new_cpu" != "$cur_cpu" ] || [ "$new_timer" != active ] ||
   [ "$new_restart" != "on-failure" ] || [ "$new_burst" != "$MAX_RETRY_BURST" ] ||
   [ "$new_prevent" != "2" ] ||
   { [ "$new_restart_sec" != "5min" ] && [ "$new_restart_sec" != "5min 0s" ]; } ||
   { [ "$new_start_limit" != "1h" ] && [ "$new_start_limit" != "1h 0min" ]; }; then
    echo "RETRY_GUARD_ACTUAL=Restart:$new_restart,Delay:$new_restart_sec,Burst:$new_burst,Window:$new_start_limit,Prevent:$new_prevent"
    echo "A2_APPLY_VERIFY_FAILED_DROPIN_PRESENT_REVIEW_REQUIRED"
    exit 72
fi
systemctl reset-failed "$UNIT" || echo "A2_RESET_FAILED_STATUS_NOT_CLEARED"
echo "FINAL_STATUS=PASS_A2_MEMORY_HEADROOM_AND_BOUNDED_OOM_RETRY_APPLIED"
echo "A2_OOM_RESTART=ON_FAILURE_DELAY_300S_MAX_TWO_STARTS_PER_3600S"
echo "A2_DATA_FAILURE_EXIT_2=NO_RESTART"
echo "NO_SERVICE_RESTART=YES; NO_SCHEDULER_CHANGE=YES; NO_TRADING_MUTATION=YES"
