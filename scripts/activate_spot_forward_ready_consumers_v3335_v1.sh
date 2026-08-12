#!/usr/bin/env bash
set -euo pipefail

MODEL="SPOT_FORWARD_READY_CONSUMER_CUTOVER_V3335_V1"
MODE="${1:-check}"
TARGET="${SPOT_FORWARD_TARGET:-/home/coin_screener_v3_3_35_package}"
PRODUCER_ROOT="${SPOT_FORWARD_PRODUCER_ROOT:-$TARGET/forward_runtime_v3335}"
P4_STATE="${SPOT_V4_P4_STATE_DIR:-$TARGET/research/spot_v4_forward_shadow_p4_v2}"
P4_POINTER="$P4_STATE/SHADOW_ROOT"
MARKER="$PRODUCER_ROOT/PRODUCER_READY.json"
HM_DROPIN_DIR="/etc/systemd/system/coin-screener-hm-telegram.service.d"
HM_DROPIN="$HM_DROPIN_DIR/zz-forward-producer-v1.conf"
PAPER_DROPIN_DIR="/etc/systemd/system/coin-screener-spot-paper-signal.service.d"
PAPER_DROPIN="$PAPER_DROPIN_DIR/zz-forward-producer-v1.conf"
PY="$TARGET/.venv/bin/python"

require_ready() {
  if [[ ! -s "$MARKER" ]]; then
    echo "CUTOVER_FATAL=PRODUCER_MARKER_REQUIRED:$MARKER" >&2
    exit 2
  fi
  if [[ ! -d "$PRODUCER_ROOT" ]]; then
    echo "CUTOVER_FATAL=PRODUCER_ROOT_REQUIRED:$PRODUCER_ROOT" >&2
    exit 2
  fi
}

install_cutover() {
  require_ready
  mkdir -p "$P4_STATE" "$HM_DROPIN_DIR" "$PAPER_DROPIN_DIR"
  printf '%s\n' "$PRODUCER_ROOT" >"$P4_POINTER.tmp"
  mv -f "$P4_POINTER.tmp" "$P4_POINTER"

  cat >"$HM_DROPIN" <<EOF
[Service]
ExecStart=
ExecStart=$PY $TARGET/scripts/high_mover_telegram_sidecar_v3.py --shadow-root $PRODUCER_ROOT --loop-seconds 60
EOF

  cat >"$PAPER_DROPIN" <<EOF
[Service]
Environment=SCREENER_SHADOW_ROOT=$PRODUCER_ROOT
EOF

  systemctl daemon-reload
  systemctl restart coin-screener-hm-telegram.service
  systemctl restart coin-screener-spot-paper-signal.service
}

remove_cutover() {
  rm -f "$P4_POINTER" "$HM_DROPIN" "$PAPER_DROPIN"
  systemctl daemon-reload
  systemctl restart coin-screener-hm-telegram.service || true
  systemctl restart coin-screener-spot-paper-signal.service || true
}

case "$MODE" in
  install) install_cutover ;;
  remove) remove_cutover ;;
  check) ;;
  *)
    echo "usage: $0 install|check|remove" >&2
    exit 2
    ;;
esac

pointer_value=""
[[ -s "$P4_POINTER" ]] && IFS= read -r pointer_value <"$P4_POINTER" || true
hm_active="$(systemctl is-active coin-screener-hm-telegram.service 2>/dev/null || true)"
paper_active="$(systemctl is-active coin-screener-spot-paper-signal.service 2>/dev/null || true)"
hm_matches=0
paper_matches=0
[[ -f "$HM_DROPIN" ]] && grep -Fq -- "--shadow-root $PRODUCER_ROOT" "$HM_DROPIN" && hm_matches=1 || true
[[ -f "$PAPER_DROPIN" ]] && grep -Fq "SCREENER_SHADOW_ROOT=$PRODUCER_ROOT" "$PAPER_DROPIN" && paper_matches=1 || true

status="FAIL"
if [[ "$MODE" == "remove" ]]; then
  if [[ ! -e "$P4_POINTER" && ! -e "$HM_DROPIN" && ! -e "$PAPER_DROPIN" ]]; then
    status="PASS"
  fi
elif [[ "$pointer_value" == "$PRODUCER_ROOT" && "$hm_matches" == 1 && "$paper_matches" == 1 && "$hm_active" == "active" && "$paper_active" == "active" ]]; then
  status="PASS"
fi

echo "$MODEL"
echo "MODE=${MODE^^}"
echo "PRODUCER_ROOT=$PRODUCER_ROOT"
echo "P4_SHADOW_ROOT_POINTER=$pointer_value"
echo "HM_DROPIN_MATCH=$hm_matches"
echo "PAPER_DROPIN_MATCH=$paper_matches"
echo "HM_SERVICE=$hm_active"
echo "PAPER_SERVICE=$paper_active"
echo "CUTOVER_STATUS=$status"
echo "PRODUCTION_GATE_CHANGE=NO"

[[ "$status" == "PASS" ]]
