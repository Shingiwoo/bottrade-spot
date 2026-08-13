#!/usr/bin/env bash
set -Eeuo pipefail

MODE="${1:-check}"
GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
OLD_RUNTIME="${SPOT_V4_RC1_RUNTIME:-/home/coin_screener_v4_0_0_rc1}"
NEW_RUNTIME="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
APP_ROOT="$NEW_RUNTIME/app"
PY="$NEW_RUNTIME/.venv/bin/python"
ENV_FILE="$NEW_RUNTIME/.env"
STAGE_DIR="/mnt/spot/ext/tmp"
BACKUP_DIR="/mnt/spot/backup/config"
RUNTIME_VERSION="4.0.0-rc1.1-paper"
STRATEGY_VERSION="4.0.0-rc1-paper"
PRESENTATION_CONTRACT="INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1"
PRESENTATION_VERSION="HM_TELEGRAM_INDONESIAN_SIMPLE_V4"
FIREWALL_VERSION="HM_TELEGRAM_STRICT_SIMPLE_V5_R1"
PREPARED="$NEW_RUNTIME/PREPARED.json"
ACTIVE_OWNER="$NEW_RUNTIME/ACTIVE_OWNER.json"
ABORTED="$NEW_RUNTIME/CUTOVER_ABORTED.json"
APP_MANIFEST="$NEW_RUNTIME/APP_MANIFEST.sha256"
BACKUP_POINTER="$NEW_RUNTIME/CUTOVER_CRONTAB_BACKUP"
PRESENTATION_CUTOVER="$NEW_RUNTIME/PRESENTATION_CUTOVER_AT"

OLD_DISC_BEGIN="# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY"
OLD_DISC_END="# END SPOT_V4_RC1_NATIVE_DISCOVERY"
OLD_REARM_BEGIN="# BEGIN SPOT_V4_RC1_PAPER_REARM"
OLD_REARM_END="# END SPOT_V4_RC1_PAPER_REARM"
NEW_DISC_BEGIN="# BEGIN SPOT_V4_RC1_1_NATIVE_DISCOVERY"
NEW_DISC_END="# END SPOT_V4_RC1_1_NATIVE_DISCOVERY"
NEW_REARM_BEGIN="# BEGIN SPOT_V4_RC1_1_PAPER_REARM"
NEW_REARM_END="# END SPOT_V4_RC1_1_PAPER_REARM"
NEW_DISC_CRON="*/15 * * * * SPOT_V4_RUNTIME_ROOT=$NEW_RUNTIME SPOT_V4_APP_ROOT=$APP_ROOT /usr/bin/bash $APP_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
NEW_REARM_CRON="*/5 * * * * SPOT_V4_RUNTIME_ROOT=$NEW_RUNTIME SPOT_V4_APP_ROOT=$APP_ROOT /usr/bin/bash $APP_ROOT/scripts/run_spot_v4_paper_rearm_rc1_1.sh"
OLD_JOB_PATTERN='spot_v4_discovery_cycle_rc1.py|spot_v4_paper_rearm_rc1.py|run_spot_v4_discovery_rc1.sh|run_spot_v4_paper_rearm_rc1.sh'

mkdir -p "$STAGE_DIR" "$BACKUP_DIR"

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

verify_old_owner() {
  [[ -s "$OLD_RUNTIME/ACTIVE_OWNER.json" ]] || { echo "HOTFIX_FATAL=OLD_ACTIVE_OWNER_MISSING" >&2; return 2; }
  [[ -s "$OLD_RUNTIME/CUTOVER_AT" ]] || { echo "HOTFIX_FATAL=OLD_COHORT_CUTOVER_MISSING" >&2; return 2; }
  [[ -s "$OLD_RUNTIME/SOURCE_GIT_SHA" ]] || { echo "HOTFIX_FATAL=OLD_SOURCE_SHA_MISSING" >&2; return 2; }
  "$OLD_RUNTIME/.venv/bin/python" - "$OLD_RUNTIME/ACTIVE_OWNER.json" "$STRATEGY_VERSION" <<'PY'
import json,sys
from pathlib import Path
owner=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
expected=sys.argv[2]
checks={
 'version': owner.get('version')==expected,
 'discovery_owner': owner.get('discovery_owner')=='V4',
 'paper_ready_owner': owner.get('paper_ready_owner')=='V4',
 'telegram_owner': owner.get('telegram_owner')=='V4',
 'live_order_disabled': owner.get('live_order_enabled') is False,
}
if not all(checks.values()):
    print('OLD_OWNER_CHECKS='+json.dumps(checks,sort_keys=True))
    raise SystemExit(3)
PY
}

ensure_git() {
  [[ -d "$GIT_ROOT/.git" ]] || { echo "HOTFIX_FATAL=GIT_ROOT_INVALID:$GIT_ROOT" >&2; exit 2; }
  [[ -f "$GIT_ROOT/scripts/spot_v4_paper_rearm_rc1_1.py" ]] || { echo "HOTFIX_FATAL=RC1_1_WRAPPER_MISSING" >&2; exit 2; }
  [[ -f "$GIT_ROOT/screener_v33/spot_v4/telegram_presentation.py" ]] || { echo "HOTFIX_FATAL=PRESENTATION_ADAPTER_MISSING" >&2; exit 2; }
  [[ -f "$GIT_ROOT/docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md" ]] || { echo "HOTFIX_FATAL=PRESENTATION_DOC_MISSING" >&2; exit 2; }
}

prepare_runtime() {
  verify_old_owner
  ensure_git
  [[ ! -s "$ACTIVE_OWNER" ]] || { echo "HOTFIX_FATAL=NEW_RUNTIME_ALREADY_ACTIVE" >&2; exit 2; }
  [[ ! -s "$ABORTED" ]] || { echo "HOTFIX_FATAL=ABORTED_RUNTIME_REQUIRES_REVIEW" >&2; exit 2; }

  mkdir -p "$NEW_RUNTIME"
  local sha tree build_app
  sha="$(git -C "$GIT_ROOT" rev-parse HEAD)"
  tree="$(git -C "$GIT_ROOT" rev-parse HEAD^{tree})"
  build_app="$NEW_RUNTIME/.app_build_$$"
  rm -rf "$build_app"
  mkdir -p "$build_app"
  git -C "$GIT_ROOT" archive --format=tar HEAD | tar -xf - -C "$build_app"
  [[ -f "$build_app/scripts/spot_v4_paper_rearm_rc1_1.py" ]] || { rm -rf "$build_app"; echo "HOTFIX_FATAL=APP_ARCHIVE_INVALID" >&2; exit 2; }
  rm -rf "$APP_ROOT"
  mv "$build_app" "$APP_ROOT"

  rm -rf "$NEW_RUNTIME/.venv"
  /usr/bin/python3 -m venv "$NEW_RUNTIME/.venv"
  env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
    "$PY" -m pip --isolated install --disable-pip-version-check -q --upgrade pip
  env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
    "$PY" -m pip --isolated install --disable-pip-version-check -q -r "$APP_ROOT/requirements.txt"
  env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV -u PIP_PREFIX -u PIP_TARGET \
    "$PY" -m pip --isolated check

  cp -a "$OLD_RUNTIME/.env" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  set_env_key "SPOT_ACTIVE_VERSION" "$RUNTIME_VERSION"
  set_env_key "SPOT_STRATEGY_VERSION" "$STRATEGY_VERSION"
  set_env_key "SPOT_RUNTIME_VERSION" "$RUNTIME_VERSION"
  set_env_key "SPOT_V4_RUNTIME_ROOT" "$NEW_RUNTIME"
  set_env_key "SPOT_V4_APP_ROOT" "$APP_ROOT"
  set_env_key "PAPER_TRADING" "true"
  set_env_key "LIVE_TRADING" "false"
  set_env_key "BLOCK_LIVE_ORDER" "true"
  set_env_key "SPOT_V4_PAPER_OWNER" "true"
  set_env_key "SPOT_V4_RC1_TELEGRAM_ENABLED" "true"
  set_env_key "SPOT_V4_SHADOW_TELEGRAM_ENABLED" "true"

  printf '%s\n' "$RUNTIME_VERSION" >"$NEW_RUNTIME/VERSION"
  printf '%s\n' "$STRATEGY_VERSION" >"$NEW_RUNTIME/STRATEGY_VERSION"
  printf '%s\n' "$sha" >"$NEW_RUNTIME/SOURCE_GIT_SHA"
  printf '%s\n' "$tree" >"$NEW_RUNTIME/SOURCE_TREE_SHA"
  printf '%s\n' "$OLD_RUNTIME" >"$NEW_RUNTIME/PREVIOUS_RUNTIME"
  cat "$OLD_RUNTIME/SOURCE_GIT_SHA" >"$NEW_RUNTIME/COHORT_ORIGIN_SOURCE_GIT_SHA"
  (cd "$APP_ROOT" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) >"$APP_MANIFEST"

  (cd "$APP_ROOT" && "$PY" - <<'PY'
import pandas,numpy,requests,tabulate
from screener_v33.spot_v4 import telegram_presentation as p
p.assert_canonical_contract()
print('FROZEN_RUNTIME_IMPORTS=PASS')
print('TELEGRAM_PRESENTATION_CONTRACT='+p.PRESENTATION_CONTRACT)
PY
  )

  "$PY" - "$PREPARED" "$RUNTIME_VERSION" "$STRATEGY_VERSION" "$sha" "$tree" "$OLD_RUNTIME" "$NEW_RUNTIME" "$APP_ROOT" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
Path(sys.argv[1]).write_text(json.dumps({
 'runtime_version':sys.argv[2], 'strategy_version':sys.argv[3],
 'git_sha':sys.argv[4], 'tree_sha':sys.argv[5],
 'previous_runtime':sys.argv[6], 'runtime_root':sys.argv[7], 'app_root':sys.argv[8],
 'prepared_at':datetime.now(UTC).isoformat(), 'presentation_only':True,
 'cohort_reset':False, 'live_order_enabled':False,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY

  echo "SPOT_V4_RC1_1_PREPARE=PASS"
  echo "RUNTIME_VERSION=$RUNTIME_VERSION"
  echo "STRATEGY_VERSION=$STRATEGY_VERSION"
  echo "SOURCE_GIT_SHA=$sha"
  echo "PRESENTATION_CONTRACT=$PRESENTATION_CONTRACT"
  echo "COHORT_RESET=FALSE"
  echo "LIVE_ORDER_CHANGE=NO"
}

verify_snapshot() {
  [[ -d "$APP_ROOT" && -s "$APP_MANIFEST" ]] || return 2
  (cd "$APP_ROOT" && sha256sum -c "$APP_MANIFEST" >/dev/null)
}

preflight() {
  verify_old_owner
  [[ -s "$PREPARED" && -x "$PY" ]] || { echo "HOTFIX_FATAL=RUN_PREPARE_FIRST" >&2; return 2; }
  verify_snapshot
  local stage disc_rc rearm_rc
  stage="$STAGE_DIR/spot_v4_rc1_1_preflight_$$"
  rm -rf "$stage"
  mkdir -p "$stage/state" "$stage/discovery" "$stage/paper" "$stage/logs"
  cp -a "$ENV_FILE" "$stage/.env"
  date -u +%Y-%m-%dT%H:%M:%SZ >"$stage/CUTOVER_AT"

  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
  set +e
  SPOT_V4_RUNTIME_ROOT="$stage" SPOT_V4_APP_ROOT="$APP_ROOT" SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
    "$PY" "$APP_ROOT/scripts/spot_v4_discovery_cycle_rc1.py" \
      --git-root "$APP_ROOT" --runtime-root "$stage" --python "$PY"
  disc_rc=$?
  rearm_rc=99
  if [[ "$disc_rc" == 0 ]]; then
    SPOT_V4_RUNTIME_ROOT="$stage" SPOT_V4_APP_ROOT="$APP_ROOT" SPOT_V4_SHADOW_TELEGRAM_ENABLED=false \
      "$PY" "$APP_ROOT/scripts/spot_v4_paper_rearm_rc1_1.py" \
        --git-root "$APP_ROOT" --runtime-root "$stage"
    rearm_rc=$?
  fi
  set -e

  if [[ "$disc_rc" == 0 && "$rearm_rc" == 0 ]]; then
    (cd "$APP_ROOT" && "$PY" - <<'PY'
from screener_v33.spot_v4 import telegram_presentation as p
p.assert_canonical_contract()
obs={'TUTUSDT':{
 'symbol':'TUTUSDT','checkpoint_price':0.02879,'last_price':0.02931,
 'last_forward_return_pct':1.8,'checkpoint_change_24h_pct':4.2,
 'checkpoint_quote_volume_usdt':2000000,'first_discovered_at':'2026-08-13T08:10:00+00:00'}}
watch=p.build_presentation_event({'state':'V4_ARMED','symbol':'TUTUSDT','generation_id':'G'},observations=obs)
assert watch.text.startswith('🚀 PEMANTAUAN AWAL')
assert 'Status: 🟠 MENUNGGU KONFIRMASI' in watch.text
assert 'Generation:' not in watch.text
assert 'V4 RC1 ARMED' not in watch.text
print('TELEGRAM_PRESENTATION_PROBE=PASS')
PY
    )
  fi
  rm -rf "$stage"

  if [[ "$disc_rc" != 0 || "$rearm_rc" != 0 ]]; then
    echo "SPOT_V4_RC1_1_PREFLIGHT=FAIL"
    echo "DISCOVERY_RC=$disc_rc"
    echo "REARM_RC=$rearm_rc"
    return 2
  fi
  echo "SPOT_V4_RC1_1_PREFLIGHT=PASS"
  echo "PRESENTATION_CONTRACT=$PRESENTATION_CONTRACT"
  echo "STRATEGY_CHANGE=NO"
  echo "COHORT_RESET=NO"
  echo "LIVE_ORDER_CHANGE=NO"
}

write_crontabs() {
  local source="$1" paused="$2" active="$3"
  "$PY" - "$source" "$paused" "$active" \
    "$OLD_DISC_BEGIN" "$OLD_DISC_END" "$OLD_REARM_BEGIN" "$OLD_REARM_END" \
    "$NEW_DISC_BEGIN" "$NEW_DISC_END" "$NEW_REARM_BEGIN" "$NEW_REARM_END" \
    "$NEW_DISC_CRON" "$NEW_REARM_CRON" <<'PY'
from pathlib import Path
import sys
src,paused,active=map(Path,sys.argv[1:4])
odb,ode,orb,ore,ndb,nde,nrb,nre,disc,rearm=sys.argv[4:14]
pairs=[(odb,ode),(orb,ore),(ndb,nde),(nrb,nre),
 ('# BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1','# END SPOT_V4_LIVE_REARM_SHADOW_V1')]
lines=src.read_text(encoding='utf-8').splitlines() if src.exists() else []
out=[]; end=None
for line in lines:
    if end is not None:
        if line.strip()==end:
            end=None
        continue
    matched=False
    for begin,finish in pairs:
        if line.strip()==begin:
            end=finish; matched=True; break
    if not matched:
        out.append(line)
while out and not out[-1].strip(): out.pop()
paused.write_text(('\n'.join(out).rstrip()+'\n') if out else '',encoding='utf-8')
rows=list(out)
if rows: rows.append('')
rows += [ndb,disc,nde,'',nrb,rearm,nre]
active.write_text('\n'.join(rows).rstrip()+'\n',encoding='utf-8')
PY
}

wait_old_jobs_clear() {
  local deadline=$((SECONDS + 900))
  while pgrep -af "$OLD_JOB_PATTERN" >/dev/null 2>&1; do
    if (( SECONDS >= deadline )); then
      echo "RC1_1_CUTOVER_BLOCKED_OLD_JOB_TIMEOUT=TRUE"
      pgrep -af "$OLD_JOB_PATTERN" || true
      return 2
    fi
    sleep 5
  done
  echo "OLD_RC1_JOBS_DRAINED=PASS"
}

copy_cohort_state() {
  rm -rf "$NEW_RUNTIME/state" "$NEW_RUNTIME/paper" "$NEW_RUNTIME/logs"
  cp -a "$OLD_RUNTIME/state" "$NEW_RUNTIME/state"
  cp -a "$OLD_RUNTIME/paper" "$NEW_RUNTIME/paper"
  mkdir -p "$NEW_RUNTIME/logs"
  cp -a "$OLD_RUNTIME/CUTOVER_AT" "$NEW_RUNTIME/CUTOVER_AT"
  chmod 600 "$NEW_RUNTIME/CUTOVER_AT"

  # Only delivery/stage-dedup state is reset in the new copy.  Frozen paper
  # candidates, settlements, tracker state and the original cohort clock stay
  # unchanged.  This forces the first patched cycle to emit the corrected UX.
  if [[ -s "$NEW_RUNTIME/paper/latest_states.json" ]]; then
    mv "$NEW_RUNTIME/paper/latest_states.json" "$NEW_RUNTIME/paper/latest_states.before_rc1_1_presentation.json"
  fi
  if [[ -s "$NEW_RUNTIME/paper/telegram_delivery_v4.json" ]]; then
    mv "$NEW_RUNTIME/paper/telegram_delivery_v4.json" "$NEW_RUNTIME/paper/telegram_delivery_v4.before_rc1_1.json"
  fi
}

cutover() {
  preflight
  [[ ! -s "$ACTIVE_OWNER" ]] || { echo "HOTFIX_FATAL=ALREADY_ACTIVE" >&2; exit 2; }
  local stamp backup paused active disc_rc rearm_rc
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  backup="$BACKUP_DIR/crontab_before_spot_v4_rc1_1_${stamp}.txt"
  paused="$STAGE_DIR/crontab_spot_v4_rc1_1_paused_$$.txt"
  active="$STAGE_DIR/crontab_spot_v4_rc1_1_active_$$.txt"
  trap "rm -f '$paused' '$active'" EXIT
  crontab -l >"$backup" 2>/dev/null || :
  chmod 600 "$backup"
  printf '%s\n' "$backup" >"$BACKUP_POINTER"
  write_crontabs "$backup" "$paused" "$active"

  crontab "$paused"
  if ! wait_old_jobs_clear; then
    crontab "$backup"
    echo "SPOT_V4_RC1_1_CUTOVER=BLOCKED"
    echo "OLD_RC1_OWNER_RESTORED=TRUE"
    exit 2
  fi

  copy_cohort_state
  date -u +%Y-%m-%dT%H:%M:%SZ >"$PRESENTATION_CUTOVER"
  chmod 600 "$PRESENTATION_CUTOVER"
  crontab "$active"

  set +e
  SPOT_V4_RUNTIME_ROOT="$NEW_RUNTIME" SPOT_V4_APP_ROOT="$APP_ROOT" \
    /usr/bin/bash "$APP_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
  disc_rc=$?
  SPOT_V4_RUNTIME_ROOT="$NEW_RUNTIME" SPOT_V4_APP_ROOT="$APP_ROOT" \
    /usr/bin/bash "$APP_ROOT/scripts/run_spot_v4_paper_rearm_rc1_1.sh"
  rearm_rc=$?
  set -e

  if [[ "$disc_rc" != 0 || "$rearm_rc" != 0 ]]; then
    crontab "$backup"
    "$PY" - "$ABORTED" "$disc_rc" "$rearm_rc" "$PRESENTATION_CUTOVER" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
Path(sys.argv[1]).write_text(json.dumps({
 'aborted_at':datetime.now(UTC).isoformat(),
 'discovery_rc':int(sys.argv[2]),'rearm_rc':int(sys.argv[3]),
 'presentation_cutover_at':Path(sys.argv[4]).read_text(encoding='utf-8').strip(),
 'old_rc1_cron_restored':True,'old_runtime_unchanged':True,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
    echo "SPOT_V4_RC1_1_CUTOVER=ABORTED"
    echo "DISCOVERY_RC=$disc_rc"
    echo "REARM_RC=$rearm_rc"
    echo "OLD_RC1_OWNER_RESTORED=TRUE"
    exit 2
  fi

  "$PY" - "$ACTIVE_OWNER" "$RUNTIME_VERSION" "$STRATEGY_VERSION" "$NEW_RUNTIME/CUTOVER_AT" "$PRESENTATION_CUTOVER" "$NEW_RUNTIME/SOURCE_GIT_SHA" "$APP_ROOT" "$OLD_RUNTIME" "$PRESENTATION_CONTRACT" "$PRESENTATION_VERSION" "$FIREWALL_VERSION" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
Path(sys.argv[1]).write_text(json.dumps({
 'runtime_version':sys.argv[2], 'strategy_version':sys.argv[3],
 'cohort_cutover_at':Path(sys.argv[4]).read_text(encoding='utf-8').strip(),
 'presentation_cutover_at':Path(sys.argv[5]).read_text(encoding='utf-8').strip(),
 'source_git_sha':Path(sys.argv[6]).read_text(encoding='utf-8').strip(),
 'app_root':sys.argv[7], 'previous_runtime':sys.argv[8],
 'presentation_contract':sys.argv[9], 'presentation_version':sys.argv[10],
 'strict_firewall_version':sys.argv[11],
 'activated_at':datetime.now(UTC).isoformat(),
 'discovery_owner':'V4', 'paper_ready_owner':'V4', 'telegram_owner':'V4',
 'cohort_reset':False, 'strategy_semantics_changed':False,
 'live_order_enabled':False,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY

  echo "SPOT_V4_RC1_1_CUTOVER=PASS"
  echo "RUNTIME_VERSION=$RUNTIME_VERSION"
  echo "STRATEGY_VERSION=$STRATEGY_VERSION"
  echo "COHORT_CUTOVER_AT=$(cat "$NEW_RUNTIME/CUTOVER_AT")"
  echo "PRESENTATION_CUTOVER_AT=$(cat "$PRESENTATION_CUTOVER")"
  echo "SOURCE_GIT_SHA=$(cat "$NEW_RUNTIME/SOURCE_GIT_SHA")"
  echo "PRESENTATION_CONTRACT=$PRESENTATION_CONTRACT"
  echo "COHORT_RESET=FALSE"
  echo "OLD_RC1_RUNTIME_MODIFIED=FALSE"
  echo "LIVE_ORDER_CHANGE=NO"
  echo "CRONTAB_BACKUP=$backup"
}

rollback() {
  [[ -s "$BACKUP_POINTER" ]] || { echo "HOTFIX_FATAL=BACKUP_POINTER_MISSING" >&2; exit 2; }
  local backup
  backup="$(cat "$BACKUP_POINTER")"
  [[ -f "$backup" ]] || { echo "HOTFIX_FATAL=BACKUP_MISSING:$backup" >&2; exit 2; }
  crontab "$backup"
  "$PY" - "$NEW_RUNTIME/ROLLBACK.json" "$backup" <<'PY'
from datetime import UTC,datetime
from pathlib import Path
import json,sys
Path(sys.argv[1]).write_text(json.dumps({
 'rolled_back_at':datetime.now(UTC).isoformat(),
 'crontab_restored_from':sys.argv[2],
 'old_rc1_runtime_unchanged':True,
},sort_keys=True,indent=2)+'\n',encoding='utf-8')
PY
  echo "SPOT_V4_RC1_1_ROLLBACK=PASS"
  echo "OLD_RC1_OWNER_RESTORED=TRUE"
}

check() {
  echo "SPOT_V4_RC1_1_PRESENTATION_HOTFIX_MANAGER"
  echo "RUNTIME_VERSION=$RUNTIME_VERSION"
  echo "STRATEGY_VERSION=$STRATEGY_VERSION"
  echo "OLD_RUNTIME=$OLD_RUNTIME"
  echo "NEW_RUNTIME=$NEW_RUNTIME"
  echo "PREPARED=$([[ -s "$PREPARED" ]] && echo TRUE || echo FALSE)"
  echo "ACTIVE_OWNER=$([[ -s "$ACTIVE_OWNER" ]] && echo TRUE || echo FALSE)"
  echo "ABORTED=$([[ -s "$ABORTED" ]] && echo TRUE || echo FALSE)"
  echo "PRESENTATION_CUTOVER=$([[ -s "$PRESENTATION_CUTOVER" ]] && echo TRUE || echo FALSE)"
  echo "PRESENTATION_CONTRACT=$PRESENTATION_CONTRACT"
  echo "LIVE_ORDER_CHANGE=NO"
}

case "$MODE" in
  prepare) prepare_runtime ;;
  preflight) preflight ;;
  cutover) cutover ;;
  rollback) rollback ;;
  check) check ;;
  *) echo "usage: $0 prepare|preflight|cutover|rollback|check" >&2; exit 2 ;;
esac
