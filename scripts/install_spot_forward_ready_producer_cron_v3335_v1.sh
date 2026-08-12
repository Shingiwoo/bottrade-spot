#!/usr/bin/env bash
set -euo pipefail

MODEL="SPOT_FORWARD_READY_PRODUCER_CRON_V3335_V1"
MODE="${1:-check}"
LAUNCHER="${SPOT_FORWARD_PRODUCER_LAUNCHER:-/home/bottrade-spot-sync/scripts/run_spot_forward_ready_producer_v3335_v1.sh}"
BEGIN_MARKER="# BEGIN SPOT_FORWARD_READY_PRODUCER_V3335_V1"
END_MARKER="# END SPOT_FORWARD_READY_PRODUCER_V3335_V1"
CRON_LINE="*/15 * * * * /usr/bin/bash $LAUNCHER"

render_without_block() {
  crontab -l 2>/dev/null | awk -v begin="$BEGIN_MARKER" -v end="$END_MARKER" '
    $0 == begin {skip=1; next}
    $0 == end {skip=0; next}
    !skip {print}
  '
}

case "$MODE" in
  install)
    tmp="$(mktemp)"
    trap 'rm -f "$tmp"' EXIT
    render_without_block >"$tmp" || true
    {
      cat "$tmp"
      [[ ! -s "$tmp" ]] || tail -c1 "$tmp" | read -r _ || echo
      echo "$BEGIN_MARKER"
      echo "$CRON_LINE"
      echo "$END_MARKER"
    } | crontab -
    ;;
  remove)
    render_without_block | crontab -
    ;;
  check)
    ;;
  *)
    echo "usage: $0 install|check|remove" >&2
    exit 2
    ;;
esac

cron_text="$(crontab -l 2>/dev/null || true)"
begin_count="$(grep -Fxc "$BEGIN_MARKER" <<<"$cron_text" || true)"
end_count="$(grep -Fxc "$END_MARKER" <<<"$cron_text" || true)"
line_count="$(grep -Fxc "$CRON_LINE" <<<"$cron_text" || true)"

status="FAIL"
if [[ "$MODE" == "remove" ]]; then
  if [[ "$begin_count" == 0 && "$end_count" == 0 && "$line_count" == 0 ]]; then
    status="PASS"
  fi
elif [[ "$begin_count" == 1 && "$end_count" == 1 && "$line_count" == 1 ]]; then
  status="PASS"
fi

echo "$MODEL"
echo "MODE=${MODE^^}"
echo "CRON_LINE=$CRON_LINE"
echo "BEGIN_MARKER_COUNT=$begin_count"
echo "END_MARKER_COUNT=$end_count"
echo "CRON_LINE_COUNT=$line_count"
echo "CRON_STATUS=$status"
echo "PRODUCTION_GATE_CHANGE=NO"

[[ "$status" == "PASS" ]]
