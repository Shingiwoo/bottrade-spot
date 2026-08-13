#!/usr/bin/env bash
set -Eeuo pipefail

MODE="${1:-check}"
GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
OLD_ROOT="${SPOT_V3335_ROOT:-/home/coin_screener_v3_3_35_package}"
RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
APP_ROOT="$RUNTIME_ROOT/app"
BACKUP_DIR="/mnt/spot/backup/config"
STAGE_DIR="/mnt/spot/ext/tmp"
VERSION="4.0.0-rc1-paper"
PY="$RUNTIME_ROOT/.venv/bin/python"
ENV_FILE="$RUNTIME_ROOT/.env"
PREPARED="$RUNTIME_ROOT/PREPARED.json"
CUTOVER="$RUNTIME_ROOT/CUTOVER_AT"
ABORTED="$RUNTIME_ROOT/CUTOVER_ABORTED.json"
ACTIVE_OWNER="$RUNTIME_ROOT/ACTIVE_OWNER.json"
BACKUP_POINTER="$RUNTIME_ROOT/CUTOVER_CRONTAB_BACKUP"
SERVICE_STATE="$RUNTIME_ROOT/PRE_CUTOVER_SERVICE_STATE.json"
APP_MANIFEST="$RUNTIME_ROOT/APP_MANIFEST.sha256"

V4_DISC_BEGIN="# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY"
V4_DISC_END="# END SPOT_V4_RC1_NATIVE_DISCOVERY"
V4_REARM_BEGIN="# BEGIN SPOT_V4_RC1_PAPER_REARM"
V4_REARM_END="# END SPOT_V4_RC1_PAPER_REARM"
V4_DISC_CRON="*/15 * * * * /usr/bin/bash $APP_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
V4_REARM_CRON="*/5 * * * * /usr/bin/bash $APP_ROOT/scripts/run_spot_v4_paper_rearm_rc1.sh"
OLD_JOB_PATTERN='spot_forward_ready_producer_v3335_v1|spot_v4_forward_shadow_collector_p4_v1'

mkdir -p "$BACKUP_DIR" "$STAGE_DIR"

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
  [[ ! -s "$CUTOVER" ]] || { echo "V4_FATAL=ACTIVE_COHORT_IMMUTABLE_PREPARE_REFUSED" >&2; exit 2; }
  [[ ! -s "$ABORTED" ]] || { echo "V4_FATAL=ABORTED_COHORT_REQUIRES_REVIEW" >&2; exit 2; }

  mkdir -p "$RUNTIME_ROOT" "$RUNTIME_ROOT/state" "$RUNTIME_ROOT/discovery" "$RUNTIME_ROOT/paper" "$RUNTIME_ROOT/logs"

  local sha tree build_app
  sha="$(git -C "$GIT_ROOT" rev-parse HEAD)"
  tree="$(git -C "$GIT_ROOT" rev-parse HEAD^{tree})"
  build_app="$RUNTIME_ROOT/.app_build_$$"
  rm -rf "$build_app"
  mkdir -p "$build_app"
  git -C "$GIT_ROOT" archive --format=tar HEAD | tar -xf - -C "$build_app"
  [[ -f "$build_app/coin_screener_v3_3.py" ]] || { rm -rf "$build_app"; echo "V4_FATAL=APP_ARCHIVE_INVALID" >&2; exit 2; }
  rm -rf "$APP_ROOT"
  mv "$build_app" "$APP_ROOT"

  if [[ ! -x "$PY" ]]; then
    python3 -m venv "$RUNTIME_ROOT/.venv"
  fi
  "$PY" -m pip install --disable-pip-version-check -q --upgrade pip
  "$PY" -m pip install --disable-pip-version-check -q -r "$APP_ROOT/requirements.txt"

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
  set_env_key "SPOT_V4_APP_ROOT" "$APP_ROOT"
  set_env_key "SPOT_V4_RUNTIME_ROOT" "$RUNTIME_ROOT"
  # The underlying validated rearm transport still uses the historical SHADOW
  # env name.  In RC1 it carries active V4 paper lifecycle alerts only.
  set_env_key "SPOT_V4_RC1_TELEGRAM_ENABLED" "true"
  set_env_key "SPOT_V4_SHADOW_TELEGRAM_ENABLED" "true"

  printf '%s\n' "$VERSION" >"$RUNTIME_ROOT/VERSION"
  printf '%s\n' "$sha" >"$RUNTIME_ROOT/SOURCE_GIT_SHA"
  printf '%s\n' "$tree" >"$RUNTIME_ROOT/SOURCE_TREE_SHA"
  (cd "$APP_ROOT" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) >"$APP_MANIFEST"

  "$PY" - "$PREPARED" "$VERSION" "$sha" "$tree" "$RUNTIME_ROOT" "$APP_ROOT" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
p=Path(sys.argv[1])
p.write_text(json.dumps({
 'version':sys.argv[2], 'git_sha':sys.argv[3], 'tree_sha':sys.argv[4],
 'runtime_root':sys.argv[5], 'app_root':sys.argv[6],
 'prepared_at':datetime.now(UTC).isoformat(), 'live_trading':False,
 'block_live_order':True, 'paper_owner':True, 'app_snapshot_frozen':True,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
  echo "SPOT_V4_RC1_PREPARE=PASS"
  echo "VERSION=$VERSION"
  echo "SOURCE_GIT_SHA=$sha"
  echo "SOURCE_TREE_SHA=$tree"
  echo "RUNTIME_ROOT=$RUNTIME_ROOT"
  echo "APP_ROOT=$APP_ROOT"
  echo "APP_SNAPSHOT_FROZEN=TRUE"
  echo "LIVE_TRADING=FALSE"
  echo "BLOCK_LIVE_ORDER=TRUE"
}

verify_app_snapshot() {
  [[ -d "$APP_ROOT" && -s "$APP_MANIFEST" ]] || { echo "V4_FATAL=APP_SNAPSHOT_OR_MANIFEST_MISSING" >&2; return 2; }
  (cd "$APP_ROOT" && sha256sum -c "$APP_MANIFEST" >/dev/null)
}

preflight() {
  [[ -s "$PREPARED" && -x "$PY" ]] || { echo "V4_FATAL=RUN_PREPARE_FIRST" >&2; exit 2; }
  verify_app_snapshot

  local stage disc_rc rearm_rc
  stage="$STAGE_DIR/spot_v4_rc1_preflight_$$"
  rm -rf "$stage"
  mkdir -p "$stage/state" "$stage/discovery" "$stage/paper" "$stage/logs"
  cp -a "$ENV_FILE" "$stage/.env"
  date -u +%Y-%m-%dT%H:%M:%SZ >"$stage/CUTOVER_AT"

  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
  set +e
  SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
    "$PY" "$APP_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" \
      --git-root "$APP_ROOT" --runtime-root "$stage" --python "$PY"
  disc_rc=$?
  rearm_rc=99
  if [[ "$disc_rc" == 0 ]]; then
    SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
      "$PY" "$APP_ROOT/scripts/spot_v4_paper_rearm_rc1.py" \
        --git-root "$APP_ROOT" --runtime-root "$stage"
    rearm_rc=$?
  fi
  set -e
  rm -rf "$stage"

  if [[ "$disc_rc" != 0 || "$rearm_rc" != 0 ]]; then
    echo "SPOT_V4_RC1_PREFLIGHT=FAIL"
    echo "DISCOVERY_RC=$disc_rc"
    echo "REARM_RC=$rearm_rc"
    return 2
  fi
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

write_cutover_crons() {
  local backup="$1" paused="$2" active="$3"
  "$PY" - "$backup" "$paused" "$active" "$V4_DISC_BEGIN" "$V4_DISC_END" "$V4_REARM_BEGIN" "$V4_REARM_END" "$V4_DISC_CRON" "$V4_REARM_CRON" <<'PY'
from pathlib import Path
import sys
src=Path(sys.argv[1]); paused=Path(sys.argv[2]); active=Path(sys.argv[3])
v4db,v4de,v4rb,v4re,disc,rearm=sys.argv[4:10]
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
    for begin,end in remove_pairs:
        if line.strip()==begin:
            skip_end=end
            break
    else:
        out.append(line)
while out and not out[-1].strip():
    out.pop()
base='\n'.join(out).rstrip()
paused.write_text((base+'\n') if base else '',encoding='utf-8')
active_lines=list(out)
if active_lines:
    active_lines.append('')
active_lines += [v4db,disc,v4de,v4rb,rearm,v4re]
active.write_text('\n'.join(active_lines).rstrip()+'\n',encoding='utf-8')
PY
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

wait_old_jobs_clear() {
  local deadline=$((SECONDS + 900))
  while pgrep -af "$OLD_JOB_PATTERN" >/dev/null 2>&1; do
    if (( SECONDS >= deadline )); then
      echo "V4_CUTOVER_BLOCKED_OLD_JOB_TIMEOUT=TRUE"
      pgrep -af "$OLD_JOB_PATTERN" || true
      return 2
    fi
    sleep 5
  done
  echo "V3335_OLD_JOBS_DRAINED=PASS"
}

cutover_runtime() {
  [[ -s "$PREPARED" && -x "$PY" ]] || { echo "V4_FATAL=RUN_PREPARE_FIRST" >&2; exit 2; }
  [[ ! -e "$ABORTED" ]] || { echo "V4_FATAL=PREVIOUS_CUTOVER_ABORTED_REQUIRES_NEW_RUNTIME_OR_MANUAL_REVIEW" >&2; exit 2; }
  [[ ! -s "$CUTOVER" ]] || { echo "V4_FATAL=CUTOVER_ALREADY_EXISTS" >&2; exit 2; }
  verify_app_snapshot
  preflight

  local stamp backup paused active
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  backup="$BACKUP_DIR/crontab_before_spot_v4_rc1_${stamp}.txt"
  paused="$STAGE_DIR/crontab_spot_v4_rc1_paused_$$.txt"
  active="$STAGE_DIR/crontab_spot_v4_rc1_active_$$.txt"
  trap "rm -f '$paused' '$active'" EXIT
  crontab -l >"$backup" 2>/dev/null || :
  chmod 600 "$backup"
  printf '%s\n' "$backup" >"$BACKUP_POINTER"
  record_service_state
  write_cutover_crons "$backup" "$paused" "$active"

  # Phase 1: remove old schedulers/services and drain any in-flight v3.3.35
  # producer/collector before starting the immutable V4 cohort clock.
  crontab "$paused"
  systemctl disable --now coin-screener-hm-telegram.service >/dev/null 2>&1 || systemctl stop coin-screener-hm-telegram.service >/dev/null 2>&1 || true
  systemctl disable --now coin-screener-spot-paper-signal.service >/dev/null 2>&1 || systemctl stop coin-screener-spot-paper-signal.service >/dev/null 2>&1 || true
  if ! wait_old_jobs_clear; then
    crontab "$backup"
    restore_services
    echo "SPOT_V4_RC1_CUTOVER=BLOCKED_BEFORE_CUTOVER"
    echo "CUTOVER_NOT_STARTED=TRUE"
    echo "OLD_OWNER_RESTORED=TRUE"
    exit 2
  fi

  # Phase 2: only after single-owner drain do we start the new cohort and its
  # schedules.  No v3.3.35 decision can be admitted after this timestamp.
  date -u +%Y-%m-%dT%H:%M:%SZ >"$CUTOVER"
  chmod 600 "$CUTOVER"
  crontab "$active"

  set +e
  /usr/bin/bash "$APP_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
  disc_rc=$?
  /usr/bin/bash "$APP_ROOT/scripts/run_spot_v4_paper_rearm_rc1.sh"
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
Path(sys.argv[1]).write_text(json.dumps({
 'aborted_at':datetime.now(UTC).isoformat(),'cutover_at':cut,
 'discovery_rc':int(sys.argv[2]),'rearm_rc':int(sys.argv[3]),
 'old_owner_restored':True,'v4_evidence_preserved':True,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
    echo "SPOT_V4_RC1_CUTOVER=ABORTED"
    echo "DISCOVERY_RC=$disc_rc"
    echo "REARM_RC=$rearm_rc"
    echo "OLD_OWNER_RESTORED=TRUE"
    echo "V4_EVIDENCE_PRESERVED=TRUE"
    exit 2
  fi

  "$PY" - "$ACTIVE_OWNER" "$VERSION" "$CUTOVER" "$RUNTIME_ROOT/SOURCE_GIT_SHA" "$APP_ROOT" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
Path(sys.argv[1]).write_text(json.dumps({
 'version':sys.argv[2],
 'cutover_at':Path(sys.argv[3]).read_text(encoding='utf-8').strip(),
 'source_git_sha':Path(sys.argv[4]).read_text(encoding='utf-8').strip(),
 'app_root':sys.argv[5],
 'activated_at':datetime.now(UTC).isoformat(),
 'discovery_owner':'V4', 'paper_ready_owner':'V4', 'telegram_owner':'V4',
 'live_order_enabled':False,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY

  echo "SPOT_V4_RC1_CUTOVER=PASS"
  echo "VERSION=$VERSION"
  echo "CUTOVER_AT=$(cat "$CUTOVER")"
  echo "SOURCE_GIT_SHA=$(cat "$RUNTIME_ROOT/SOURCE_GIT_SHA")"
  echo "APP_SNAPSHOT_FROZEN=TRUE"
  echo "OLD_V3335_SIGNAL_OWNER=DISABLED"
  echo "V4_DISCOVERY_OWNER=TRUE"
  echo "V4_PAPER_READY_OWNER=TRUE"
  echo "V4_TELEGRAM_OWNER=TRUE"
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
Path(sys.argv[1]).write_text(json.dumps({
 'rolled_back_at':datetime.now(UTC).isoformat(),
 'crontab_restored_from':sys.argv[2],
 'v4_evidence_preserved':True,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
  echo "SPOT_V4_RC1_ROLLBACK=PASS"
  echo "V4_EVIDENCE_PRESERVED=TRUE"
  echo "OLD_OWNER_RESTORED=TRUE"
}

check_runtime() {
  echo "SPOT_V4_RC1_CUTOVER_MANAGER"
  echo "VERSION=$VERSION"
  echo "RUNTIME_ROOT=$RUNTIME_ROOT"
  echo "APP_ROOT=$APP_ROOT"
  echo "PREPARED=$([[ -s "$PREPARED" ]] && echo TRUE || echo FALSE)"
  echo "CUTOVER=$([[ -s "$CUTOVER" ]] && echo TRUE || echo FALSE)"
  echo "ACTIVE_OWNER=$([[ -s "$ACTIVE_OWNER" ]] && echo TRUE || echo FALSE)"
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
