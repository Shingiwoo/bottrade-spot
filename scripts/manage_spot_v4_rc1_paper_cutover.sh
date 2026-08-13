#!/usr/bin/env bash
set -Eeuo pipefail

MODE="${1:-check}"
GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
OLD_ROOT="${SPOT_V3335_ROOT:-/home/coin_screener_v3_3_35_package}"
RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
BACKUP_DIR="/mnt/spot/backup/config"
STAGE_DIR="/mnt/spot/ext/tmp"
VERSION="4.0.0-rc1-paper"
PY="$RUNTIME_ROOT/.venv/bin/python"
ENV_FILE="$RUNTIME_ROOT/.env"
PREPARED="$RUNTIME_ROOT/PREPARED.json"
CUTOVER="$RUNTIME_ROOT/CUTOVER_AT"
ABORTED="$RUNTIME_ROOT/CUTOVER_ABORTED.json"
BACKUP_POINTER="$RUNTIME_ROOT/CUTOVER_CRONTAB_BACKUP"
SERVICE_STATE="$RUNTIME_ROOT/PRE_CUTOVER_SERVICE_STATE.json"

V4_DISC_BEGIN="# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY"
V4_DISC_END="# END SPOT_V4_RC1_NATIVE_DISCOVERY"
V4_REARM_BEGIN="# BEGIN SPOT_V4_RC1_PAPER_REARM"
V4_REARM_END="# END SPOT_V4_RC1_PAPER_REARM"
V4_DISC_CRON="*/15 * * * * /usr/bin/bash $GIT_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
V4_REARM_CRON="*/5 * * * * /usr/bin/bash $GIT_ROOT/scripts/run_spot_v4_paper_rearm_rc1.sh"

mkdir -p "$BACKUP_DIR" "$STAGE_DIR"

json_escape() {
  "$GIT_ROOT/.git" >/dev/null 2>&1 || true
}

ensure_git() {
  [[ -d "$GIT_ROOT/.git" ]] || { echo "V4_FATAL=GIT_ROOT_INVALID:$GIT_ROOT" >&2; exit 2; }
  [[ -f "$GIT_ROOT/coin_screener_v3_3.py" ]] || { echo "V4_FATAL=SCANNER_MISSING" >&2; exit 2; }
  [[ -f "$GIT_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" ]] || { echo "V4_FATAL=DISCOVERY_SCRIPT_MISSING" >&2; exit 2; }
  [[ -f "$GIT_ROOT/scripts/spot_v4_paper_rearm_rc1.py" ]] || { echo "V4_FATAL=REARM_SCRIPT_MISSING" >&2; exit 2; }
}

set_env_key() {
  local key="$1" value="$2"
  "$PY" - "$ENV_FILE" "$key" "$value" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); key=sys.argv[2]; value=sys.argv[3]
lines=p.read_text(encoding='utf-8').splitlines() if p.exists() else []
out=[]; done=False
for line in lines:
    if line.startswith(key+'='):
        if not done:
            out.append(f'{key}={value}'); done=True
        continue
    out.append(line)
if not done:
    out.append(f'{key}={value}')
p.write_text('\n'.join(out).rstrip()+'\n', encoding='utf-8')
PY
}

prepare_runtime() {
  ensure_git
  mkdir -p "$RUNTIME_ROOT" "$RUNTIME_ROOT/state" "$RUNTIME_ROOT/discovery" "$RUNTIME_ROOT/paper" "$RUNTIME_ROOT/logs"
  if [[ ! -x "$PY" ]]; then
    python3 -m venv "$RUNTIME_ROOT/.venv"
    "$RUNTIME_ROOT/.venv/bin/python" -m pip install --disable-pip-version-check -q --upgrade pip
    "$RUNTIME_ROOT/.venv/bin/python" -m pip install --disable-pip-version-check -q -r "$GIT_ROOT/requirements.txt"
  fi
  if [[ ! -f "$ENV_FILE" ]]; then
    [[ -f "$OLD_ROOT/.env" ]] || { echo "V4_FATAL=SOURCE_ENV_MISSING:$OLD_ROOT/.env" >&2; exit 2; }
    cp -a "$OLD_ROOT/.env" "$ENV_FILE"
    chmod 600 "$ENV_FILE"
  fi
  set_env_key "SPOT_ACTIVE_VERSION" "$VERSION"
  set_env_key "SPOT_V4_PAPER_OWNER" "true"
  set_env_key "PAPER_TRADING" "true"
  set_env_key "LIVE_TRADING" "false"
  set_env_key "BLOCK_LIVE_ORDER" "true"
  set_env_key "SPOT_V4_GIT_ROOT" "$GIT_ROOT"
  set_env_key "SPOT_V4_RUNTIME_ROOT" "$RUNTIME_ROOT"
  local sha
  sha="$(git -C "$GIT_ROOT" rev-parse HEAD)"
  printf '%s\n' "$VERSION" >"$RUNTIME_ROOT/VERSION"
  printf '%s\n' "$sha" >"$RUNTIME_ROOT/SOURCE_GIT_SHA"
  "$PY" - "$PREPARED" "$VERSION" "$sha" "$RUNTIME_ROOT" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
p=Path(sys.argv[1])
p.write_text(json.dumps({
 'version':sys.argv[2], 'git_sha':sys.argv[3], 'runtime_root':sys.argv[4],
 'prepared_at':datetime.now(UTC).isoformat(), 'live_trading':False,
 'block_live_order':True, 'paper_owner':True,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
  echo "SPOT_V4_RC1_PREPARE=PASS"
  echo "VERSION=$VERSION"
  echo "SOURCE_GIT_SHA=$sha"
  echo "RUNTIME_ROOT=$RUNTIME_ROOT"
  echo "LIVE_TRADING=FALSE"
  echo "BLOCK_LIVE_ORDER=TRUE"
}

preflight() {
  [[ -s "$PREPARED" && -x "$PY" ]] || { echo "V4_FATAL=RUN_PREPARE_FIRST" >&2; exit 2; }
  local stage="$STAGE_DIR/spot_v4_rc1_preflight_$$"
  rm -rf "$stage"
  mkdir -p "$stage/state" "$stage/discovery" "$stage/paper" "$stage/logs"
  cp -a "$ENV_FILE" "$stage/.env"
  ln -s "$RUNTIME_ROOT/.venv" "$stage/.venv"
  date -u +%Y-%m-%dT%H:%M:%SZ >"$stage/CUTOVER_AT"
  SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
    "$PY" "$GIT_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" \
      --git-root "$GIT_ROOT" --runtime-root "$stage" --python "$PY"
  SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
    "$PY" "$GIT_ROOT/scripts/spot_v4_paper_rearm_rc1.py" \
      --git-root "$GIT_ROOT" --runtime-root "$stage"
  rm -rf "$stage"
  echo "SPOT_V4_RC1_PREFLIGHT=PASS"
}

record_service_state() {
  "$PY" - "$SERVICE_STATE" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,subprocess,sys
services=['coin-screener-hm-telegram.service','coin-screener-spot-paper-signal.service']
def q(args):
    p=subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=False)
    return p.stdout.strip()
payload={'captured_at':datetime.now(UTC).isoformat(),'services':{}}
for svc in services:
    payload['services'][svc]={'active':q(['systemctl','is-active',svc]),'enabled':q(['systemctl','is-enabled',svc])}
Path(sys.argv[1]).write_text(json.dumps(payload,sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
}

rewrite_cron_for_v4() {
  local backup="$1" current="$2" next="$3"
  "$PY" - "$backup" "$next" "$V4_DISC_BEGIN" "$V4_DISC_END" "$V4_REARM_BEGIN" "$V4_REARM_END" "$V4_DISC_CRON" "$V4_REARM_CRON" <<'PY'
from pathlib import Path
import sys
src=Path(sys.argv[1]); dst=Path(sys.argv[2])
v4db,v4de,v4rb,v4re,disc,rearm=sys.argv[3:9]
remove_pairs=[
 ('# BEGIN SPOT_FORWARD_READY_PRODUCER_V3335_V1','# END SPOT_FORWARD_READY_PRODUCER_V3335_V1'),
 ('# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR','# END SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR'),
 ('# BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1','# END SPOT_V4_LIVE_REARM_SHADOW_V1'),
 (v4db,v4de),(v4rb,v4re),
]
lines=src.read_text(encoding='utf-8').splitlines() if src.exists() else []
out=[]; skip_end=None
for line in lines:
    if skip_end is not None:
        if line.strip()==skip_end:
            skip_end=None
        continue
    started=False
    for begin,end in remove_pairs:
        if line.strip()==begin:
            skip_end=end; started=True; break
    if not started:
        out.append(line)
while out and not out[-1].strip(): out.pop()
if out: out.append('')
out += [v4db,disc,v4de,v4rb,rearm,v4re]
dst.write_text('\n'.join(out).rstrip()+'\n',encoding='utf-8')
PY
  cp -f "$backup" "$current"
}

restore_services() {
  [[ -s "$SERVICE_STATE" ]] || return 0
  "$PY" - "$SERVICE_STATE" <<'PY'
import json,subprocess,sys
from pathlib import Path
p=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
for svc,state in p.get('services',{}).items():
    if state.get('enabled')=='enabled':
        subprocess.run(['systemctl','enable',svc],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if state.get('active')=='active':
        subprocess.run(['systemctl','start',svc],check=False)
PY
}

cutover_runtime() {
  [[ -s "$PREPARED" && -x "$PY" ]] || { echo "V4_FATAL=RUN_PREPARE_FIRST" >&2; exit 2; }
  [[ ! -e "$ABORTED" ]] || { echo "V4_FATAL=PREVIOUS_CUTOVER_ABORTED_REQUIRES_NEW_RUNTIME_OR_MANUAL_REVIEW" >&2; exit 2; }
  preflight

  local stamp backup current next
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  backup="$BACKUP_DIR/crontab_before_spot_v4_rc1_${stamp}.txt"
  current="$STAGE_DIR/crontab_spot_v4_rc1_current_$$.txt"
  next="$STAGE_DIR/crontab_spot_v4_rc1_next_$$.txt"
  trap 'rm -f "$current" "$next"' EXIT
  crontab -l >"$backup" 2>/dev/null || :
  chmod 600 "$backup"
  printf '%s\n' "$backup" >"$BACKUP_POINTER"
  record_service_state
  rewrite_cron_for_v4 "$backup" "$current" "$next"

  # Switch ownership only after preflight.  Old services are stopped before the
  # immutable V4 cohort clock starts, so there is a single paper/Telegram owner.
  systemctl disable --now coin-screener-hm-telegram.service >/dev/null 2>&1 || systemctl stop coin-screener-hm-telegram.service >/dev/null 2>&1 || true
  systemctl disable --now coin-screener-spot-paper-signal.service >/dev/null 2>&1 || systemctl stop coin-screener-spot-paper-signal.service >/dev/null 2>&1 || true
  crontab "$next"

  if [[ ! -s "$CUTOVER" ]]; then
    date -u +%Y-%m-%dT%H:%M:%SZ >"$CUTOVER"
    chmod 600 "$CUTOVER"
  fi

  set +e
  /usr/bin/bash "$GIT_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
  disc_rc=$?
  /usr/bin/bash "$GIT_ROOT/scripts/run_spot_v4_paper_rearm_rc1.sh"
  rearm_rc=$?
  set -e
  if [[ "$disc_rc" != 0 || "$rearm_rc" != 0 ]]; then
    crontab "$backup"
    restore_services
    "$PY" - "$ABORTED" "$disc_rc" "$rearm_rc" "$CUTOVER" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
cut=Path(sys.argv[4]).read_text(encoding='utf-8').strip() if Path(sys.argv[4]).exists() else None
Path(sys.argv[1]).write_text(json.dumps({'aborted_at':datetime.now(UTC).isoformat(),'cutover_at':cut,'discovery_rc':int(sys.argv[2]),'rearm_rc':int(sys.argv[3]),'old_owner_restored':True},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
    echo "SPOT_V4_RC1_CUTOVER=ABORTED"
    echo "DISCOVERY_RC=$disc_rc"
    echo "REARM_RC=$rearm_rc"
    echo "OLD_OWNER_RESTORED=TRUE"
    exit 2
  fi

  echo "SPOT_V4_RC1_CUTOVER=PASS"
  echo "VERSION=$VERSION"
  echo "CUTOVER_AT=$(cat "$CUTOVER")"
  echo "OLD_V3335_SIGNAL_OWNER=DISABLED"
  echo "V4_DISCOVERY_OWNER=TRUE"
  echo "V4_PAPER_READY_OWNER=TRUE"
  echo "LIVE_ORDER_CHANGE=NO"
  echo "CRONTAB_BACKUP=$backup"
}

rollback_runtime() {
  [[ -s "$BACKUP_POINTER" ]] || { echo "V4_FATAL=CRONTAB_BACKUP_POINTER_MISSING" >&2; exit 2; }
  local backup
  backup="$(cat "$BACKUP_POINTER")"
  [[ -f "$backup" ]] || { echo "V4_FATAL=CRONTAB_BACKUP_MISSING:$backup" >&2; exit 2; }
  crontab "$backup"
  restore_services
  "$PY" - "$RUNTIME_ROOT/ROLLBACK.json" "$backup" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
Path(sys.argv[1]).write_text(json.dumps({'rolled_back_at':datetime.now(UTC).isoformat(),'crontab_restored_from':sys.argv[2],'v4_evidence_preserved':True},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
  echo "SPOT_V4_RC1_ROLLBACK=PASS"
  echo "V4_EVIDENCE_PRESERVED=TRUE"
  echo "OLD_OWNER_RESTORED=TRUE"
}

check_runtime() {
  echo "SPOT_V4_RC1_CUTOVER_MANAGER"
  echo "VERSION=$VERSION"
  echo "RUNTIME_ROOT=$RUNTIME_ROOT"
  echo "PREPARED=$([[ -s "$PREPARED" ]] && echo TRUE || echo FALSE)"
  echo "CUTOVER=$([[ -s "$CUTOVER" ]] && echo TRUE || echo FALSE)"
  echo "ABORTED=$([[ -s "$ABORTED" ]] && echo TRUE || echo FALSE)"
  echo "V3335_HM_SERVICE=$(systemctl is-active coin-screener-hm-telegram.service 2>/dev/null || true)"
  echo "V3335_PAPER_SERVICE=$(systemctl is-active coin-screener-spot-paper-signal.service 2>/dev/null || true)"
  crontab -l 2>/dev/null | sed -n '/BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY/,/END SPOT_V4_RC1_PAPER_REARM/p' || true
  echo "LIVE_ORDER_CHANGE=NO"
}

case "$MODE" in
  prepare) prepare_runtime ;;
  preflight) preflight ;;
  cutover) cutover_runtime ;;
  rollback) rollback_runtime ;;
  check) check_runtime ;;
  *) echo "usage: $0 prepare|preflight|cutover|rollback|check" >&2; exit 2 ;;
esac
