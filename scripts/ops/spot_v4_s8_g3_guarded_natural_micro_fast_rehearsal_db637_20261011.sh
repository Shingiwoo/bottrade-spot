#!/usr/bin/env bash
# Controlled G3 natural packet rehearsal; NO S8 activation, trading or BE.
set -Eeuo pipefail
umask 077
[ "$(id -u)" = 0 ] || { echo BLOCK_ROOT_REQUIRED; exit 40; }
[ "$(printenv S8_G3_REHEARSAL || true)" = YES ] || { echo BLOCK_EXPLICIT_FLAG; exit 41; }
SHA=db63782bb5658ef19440df016475489493fd12c3
BASE=/opt/bottrade-spot/releases/$SHA
APP=$BASE/app
PY=$BASE/venv/bin/python
STATE=/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1
TIMER=spot-v4-canonical-signal-dev-paper-v1.timer
SERVICE=spot-v4-canonical-signal-dev-paper-v1.service
RECEIPT=/root/spot_s8_g3_db637_single_owner_rehearsal_receipt.json
WORK=
PAUSED=0
BACKED_UP=0

# Exit 0 only when no Micro process has the producer script in argv.
no_micro_process() {
 /usr/bin/python3 - <<'PY_PIDS'
from pathlib import Path
for p in Path('/proc').iterdir():
 if not p.name.isdecimal(): continue
 try: args=(p/'cmdline').read_bytes().split(b'\0')
 except OSError: continue
 if any(a.endswith(b'/scripts/spot_v4_micro_sonar_observer_v1.py') for a in args if a):
  raise SystemExit(1)
PY_PIDS
}

on_exit() {
 local rc=$?
 trap - EXIT HUP INT TERM
 if [ "$PAUSED" = 1 ]; then
  if no_micro_process; then
   if [ "$rc" -ne 0 ] && [ "$BACKED_UP" = 1 ]; then
    cp -a "$WORK/backup/state.json" "$STATE/state.json" || rc=90
    cp -a "$WORK/backup/latest.json" "$STATE/latest.json" || rc=90
    echo G3_PROTECTED_FAILED_REHEARSAL_RESTORE=ATTEMPTED
   fi
   if systemctl start "$TIMER" && systemctl is-active --quiet "$TIMER"; then
    echo LEGACY_TIMER_RESTORED=YES
    if [ "$rc" -eq 0 ]; then
     [ -f "$WORK/qa/rehearsal_receipt.json" ] && [ ! -e "$RECEIPT" ] &&
       install -m 0600 "$WORK/qa/rehearsal_receipt.json" "$RECEIPT" ||
       { echo CRITICAL_RECEIPT_FINALIZATION_FAILED; rc=94; }
     [ "$rc" -ne 0 ] || echo "G3_ROOT_RECEIPT=$RECEIPT"
    fi
   else
    echo CRITICAL_TIMER_RESTORE_FAILED
    rc=91
   fi
  else
   echo CRITICAL_PRODUCER_STILL_RUNNING_TIMER_LEFT_PAUSED
   rc=92
  fi
 fi
 [ -z "$WORK" ] || rm -rf -- "$WORK"
 echo S8_OPTIN=NO SYSTEMD_UNIT_CHANGE=NO PAPER_READY_BE_LIVE_CHANGE=NO
 exit "$rc"
}
trap on_exit EXIT
trap 'exit 93' HUP INT TERM

[ -d "$APP" ] && [ -x "$PY" ] && [ ! -L "$PY" ] && [ ! -L "$STATE" ] &&
[ "$(stat -c %u "$BASE")" = 0 ] &&
[ "$(stat -c %u "$PY")" = 0 ] &&
[ "$(id -u spotv4micro)" = 980 ] &&
[ "$(id -g spotv4micro)" = 974 ] ||
 { echo BLOCK_SOURCE_OR_PRINCIPAL; exit 42; }
grep -qx "SHA=$SHA" "$BASE/source_provenance.txt" &&
grep -qx "SOURCE_SHA=$SHA" "$BASE/venv/s8_venv_provenance.txt" ||
 { echo BLOCK_RELEASE_PROVENANCE; exit 43; }
getfacl -cp "$STATE" | grep -qx 'user:spotv4micro:rwx' ||
 { echo BLOCK_PROTECTED_ACL; exit 44; }
for f in state.json latest.json; do
 [ -f "$STATE/$f" ] && [ ! -L "$STATE/$f" ] || { echo BLOCK_PROTECTED_FILE; exit 45; }
done
[ "$(systemctl show "$SERVICE" -p User --value)" = root ] &&
systemctl show "$SERVICE" -p ExecStart --no-pager |
 grep -Fq /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python ||
 { echo BLOCK_SERVICE_NOT_LEGACY; exit 46; }
systemctl is-active --quiet "$TIMER" ||
 { echo BLOCK_LEGACY_TIMER_NOT_ACTIVE; exit 47; }
[ "$(systemctl show spot-v4-micro-sonar-observer-v1.timer -p ActiveState --value)" != active ] ||
 { echo BLOCK_SECOND_MICRO_TIMER; exit 48; }
[ ! -e "$RECEIPT" ] || { echo PREVIOUS_REHEARSAL_EXISTS_NOOP; exit 0; }

exec 9>/run/lock/spot_s8_g3_natural_rehearsal.lock
flock -n 9 || { echo BLOCK_CONCURRENT_REHEARSAL; exit 49; }
WORK=$(mktemp -d /root/.spot-s8-g3-natural-XXXXXXXX)
mkdir -m 0700 "$WORK/backup" "$WORK/qa"
cp -a "$STATE/state.json" "$WORK/backup/state.json"
cp -a "$STATE/latest.json" "$WORK/backup/latest.json"
BACKED_UP=1
PAUSED=1
systemctl stop "$TIMER"
echo LEGACY_TIMER_PAUSED_FOR_REHEARSAL=YES

# Allow old root producer to finish normally; never kill active PAPER cycle.
for i in $(seq 1 110); do
 if [ "$(systemctl show "$SERVICE" -p ActiveState --value)" = inactive ] && no_micro_process; then break; fi
 sleep 1
done
[ "$(systemctl show "$SERVICE" -p ActiveState --value)" = inactive ] &&
 no_micro_process || { echo BLOCK_OLD_PRODUCER_NOT_DRAINED; exit 50; }
echo LEGACY_PRODUCER_DRAINED=YES

G3_APP="$APP" G3_PY="$PY" G3_STATE="$STATE" G3_QA="$WORK/qa" G3_RECEIPT="$WORK/qa/rehearsal_receipt.json" \
"$PY" -B - <<'PY_G3'
import os,sys,json,time,hashlib,subprocess
from datetime import datetime,timezone
from pathlib import Path
app=Path(os.environ['G3_APP']);py=Path(os.environ['G3_PY'])
state=Path(os.environ['G3_STATE']);qa=Path(os.environ['G3_QA'])
sonar=Path('/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1/latest.json')
fresh=Path('/home/market-intelligence-research/fresh_rotation_top10_latest.json')
assert sonar.is_file() and fresh.is_file(), 'READ_ONLY_UPSTREAM_MISSING'
prev=hashlib.sha256((state/'latest.json').read_bytes()).hexdigest()
micro_env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','LANG':'C.UTF-8',
           'USER':'spotv4micro','LOGNAME':'spotv4micro','PYTHONPATH':str(app),
           'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'}
fast_env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','LANG':'C.UTF-8',
          'PYTHONPATH':str(app),'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'}
rows=[]
for n in (1,2):
 p=subprocess.run([str(py),str(app/'scripts/spot_v4_micro_sonar_observer_v1.py'),
                   '--state-root',str(state)],cwd=app,env=micro_env,
     user=980,group=974,extra_groups=[],capture_output=True,text=True,timeout=15)
 assert p.returncode==0,('UID980_MICRO_ERROR',n,p.stderr[-150:])
 raw=(state/'latest.json').read_bytes();micro=json.loads(raw)
 h=hashlib.sha256(raw).hexdigest()
 stamp=datetime.fromisoformat(micro['evaluated_at'].replace('Z','+00:00'))
 age=(datetime.now(timezone.utc)-stamp).total_seconds()
 assert h!=prev and -5<=age<=90,'PROTECTED_PACKET_NOT_FRESH_OR_UNCHANGED'
 assert micro['model']=='SPOT_V4_MICRO_SONAR_OBSERVER_V1'
 assert micro['decision_authority']=='NONE' and micro['execution_effect']=='NONE'
 assert micro.get('fetch_telemetry',{}).get('rolling_1m_count',0)>0,'NOT_REAL_PUBLIC_DATA'
 target=qa/('fast_'+str(n))
 z=subprocess.run([str(py),str(app/'scripts/spot_v4_fast_strength_ingress_v1.py'),
   '--micro-latest',str(state/'latest.json'),
   '--sonar-latest',str(sonar),'--fresh-rotation',str(fresh),
   '--state-root',str(target)],cwd=app,env=fast_env,
   capture_output=True,text=True,timeout=10)
 assert z.returncode==0,('QA_FAST_ERROR',n,z.stderr[-150:])
 fast=json.loads((target/'latest.json').read_text())
 evidence=fast['source_freshness']['micro']
 faststamp=datetime.fromisoformat(fast['evaluated_at'].replace('Z','+00:00'))
 assert evidence['status']=='FRESH' and evidence['fresh'] is True
 assert datetime.fromisoformat(evidence['observed_at'].replace('Z','+00:00'))==stamp
 assert faststamp>=stamp and 0<=evidence['age_seconds']<=180,'FAST_PROVENANCE_INVALID'
 rows.append({'round':n,'micro_utc':stamp.isoformat(),
     'fast_utc':faststamp.isoformat(),'source_age_sec':evidence['age_seconds'],
     'micro_sha256':h,'micro_rows':len(micro.get('rows',[])),
     'fast_active':fast.get('counts',{}).get('active',0)})
 prev=h
 if n==1:time.sleep(45)
assert rows[1]['micro_utc']>rows[0]['micro_utc']
out=Path(os.environ['G3_RECEIPT'])
payload={'result':'PASS_TWO_UID980_NATURAL_PUBLIC_MICRO_TO_ISOLATED_FAST_SAMPLES',
 'release':'db63782bb5658ef19440df016475489493fd12c3',
 'protected_writer_mode':'CONTROLLED_REHEARSAL_NOT_SCHEDULED',
 'paper_ready_be_live_change':False,
 'candidate_natural_scheduler':'NOT_PROVEN',
 'samples':rows}
fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(payload,f,indent=2,sort_keys=True);f.write('\n')
print('G3_TWO_NATURAL_MICRO_FAST_SAMPLE=PASS')
for x in rows:
 print('G3_ROUND='+str(x['round'])+' MICRO_UTC='+x['micro_utc']+
  ' FAST_UTC='+x['fast_utc']+' MICRO_AGE_SEC='+str(x['source_age_sec'])+
  ' MICRO_ROWS='+str(x['micro_rows'])+' FAST_ACTIVE='+str(x['fast_active']))
print('G3_PENDING_RECEIPT_FINALIZATION=WAIT_TIMER_RESTORE')
print('G3_ROOT_RECEIPT_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())
print('G3_SCHEDULED_NATURAL_CONTINUITY=NOT_YET_PROVEN')
PY_G3
echo PROTECTED_MICRO_UID980_TWO_WRITES_VERIFIED=YES
echo FAST_QA_OUTPUT_NOT_PRODUCTION=YES
