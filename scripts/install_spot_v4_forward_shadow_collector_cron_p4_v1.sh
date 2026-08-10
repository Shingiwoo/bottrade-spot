#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-install}"
GIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAUNCHER="$GIT_ROOT/scripts/run_spot_v4_forward_shadow_collector_p4_v1.sh"
BEGIN_MARKER="# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR"
END_MARKER="# END SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR"
CRON_LINE="*/2 * * * * /usr/bin/bash $LAUNCHER"

if [[ ! -f "$LAUNCHER" ]]; then
  echo "P4_CRON_FATAL=LAUNCHER_NOT_FOUND:$LAUNCHER" >&2
  exit 2
fi
if ! command -v crontab >/dev/null 2>&1; then
  echo "P4_CRON_FATAL=CRONTAB_COMMAND_NOT_FOUND" >&2
  exit 2
fi

current="$(crontab -l 2>/dev/null || true)"
strip_managed_block() {
  printf '%s\n' "$current" | awk -v begin="$BEGIN_MARKER" -v end="$END_MARKER" '
    $0 == begin {skip=1; next}
    $0 == end {skip=0; next}
    !skip {print}
  '
}

check_current() {
  local listing begin_count end_count cron_count
  listing="$(crontab -l 2>/dev/null || true)"
  begin_count="$(printf '%s\n' "$listing" | grep -Fxc "$BEGIN_MARKER" || true)"
  end_count="$(printf '%s\n' "$listing" | grep -Fxc "$END_MARKER" || true)"
  cron_count="$(printf '%s\n' "$listing" | grep -Fxc "$CRON_LINE" || true)"
  echo "SPOT_V4_P4_CRON_INSTALLER_V1"
  echo "MODE=CHECK"
  echo "BEGIN_MARKER_COUNT=$begin_count"
  echo "END_MARKER_COUNT=$end_count"
  echo "CRON_LINE_COUNT=$cron_count"
  echo "CRON_LINE=$CRON_LINE"
  if [[ "$begin_count" == "1" && "$end_count" == "1" && "$cron_count" == "1" ]]; then
    echo "CRON_STATUS=PASS"
    return 0
  fi
  echo "CRON_STATUS=FAIL"
  return 2
}

case "$MODE" in
  install)
    tmp="$(mktemp)"
    trap 'rm -f "$tmp"' EXIT
    strip_managed_block >"$tmp"
    # Normalize trailing whitespace/newlines, then append one managed block.
    sed -i -e ':a' -e '/^[[:space:]]*$/{$d;N;ba' -e '}' "$tmp" 2>/dev/null || true
    if [[ -s "$tmp" ]]; then
      printf '\n' >>"$tmp"
    fi
    {
      echo "$BEGIN_MARKER"
      echo "$CRON_LINE"
      echo "$END_MARKER"
    } >>"$tmp"
    crontab "$tmp"
    echo "SPOT_V4_P4_CRON_INSTALLER_V1"
    echo "MODE=INSTALL"
    echo "CRON_LINE=$CRON_LINE"
    check_current
    ;;
  check)
    check_current
    ;;
  remove)
    tmp="$(mktemp)"
    trap 'rm -f "$tmp"' EXIT
    strip_managed_block >"$tmp"
    crontab "$tmp"
    echo "SPOT_V4_P4_CRON_INSTALLER_V1"
    echo "MODE=REMOVE"
    echo "CRON_STATUS=REMOVED"
    ;;
  *)
    echo "usage: $0 [install|check|remove]" >&2
    exit 2
    ;;
esac
