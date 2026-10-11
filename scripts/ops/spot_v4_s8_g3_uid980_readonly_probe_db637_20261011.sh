#!/usr/bin/env bash
# Root operator READ-ONLY G3 credential and protected Micro provenance test.
# No network calls, no state writes, no subprocess producer, no service changes.
set -Eeuo pipefail
umask 077
test "$(id -u)" = 0 || { echo G3_BLOCKED=ROOT_REQUIRED; exit 40; }
SHA=db63782bb5658ef19440df016475489493fd12c3
RELEASE=/opt/bottrade-spot/releases/$SHA
APP=$RELEASE/app
PY=$RELEASE/venv/bin/python
STATE=/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1
[ -d "$STATE" ] && [ ! -L "$STATE" ] || { echo G3_BLOCKED=STATE_ROOT_UNTRUSTED; exit 41; }
[ -x "$PY" ] && [ ! -L "$PY" ] || { echo G3_BLOCKED=INTERPRETER_UNTRUSTED; exit 42; }
[ "$(stat -c %u "$RELEASE")" = 0 ] && [ "$(stat -c %u "$APP")" = 0 ] &&
  [ "$(stat -c %u "$PY")" = 0 ] || { echo G3_BLOCKED=SOURCE_OWNER; exit 43; }
grep -qx "SHA=$SHA" "$RELEASE/source_provenance.txt" ||
  { echo G3_BLOCKED=SOURCE_PROVENANCE; exit 44; }
grep -qx "SOURCE_SHA=$SHA" "$RELEASE/venv/s8_venv_provenance.txt" ||
  { echo G3_BLOCKED=VENV_PROVENANCE; exit 45; }
[ "$(id -u spotv4micro)" = 980 ] && [ "$(id -g spotv4micro)" = 974 ] ||
  { echo G3_BLOCKED=CREDENTIAL_ID; exit 46; }
getfacl -cp "$STATE" | grep -qx 'user:spotv4micro:rwx' ||
  { echo G3_BLOCKED=UID980_STATE_ACL; exit 47; }
getfacl -cp "$STATE" | grep -qx 'other::---' ||
  { echo G3_BLOCKED=UID994_EXCLUSION; exit 48; }

export G3_ROOT_SHA="$SHA" G3_APP="$APP" G3_PY="$PY" G3_STATE="$STATE"
"$PY" -B - <<'PY_ROOT'
import json,os,stat,sys,subprocess
from pathlib import Path
from datetime import datetime,timezone

app=Path(os.environ['G3_APP'])
venv=Path(os.environ['G3_PY'])
stateroot=Path(os.environ['G3_STATE'])
sha=os.environ['G3_ROOT_SHA']
# Read-only service-owner inspection; do not rewire or spawn a producer.
units=('spot-v4-unified-bs-v1.service','spot-v4-canonical-signal-dev-paper-v1.service')
for unit in units:
    p=subprocess.run(['systemctl','show',unit,'-p','ExecStart','--no-pager'],
                     capture_output=True,text=True,check=True,timeout=6)
    if '/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python' not in p.stdout or sha in p.stdout:
        print('G3_BLOCKED=RUNTIME_CUTOVER_DRIFT',unit)
        sys.exit(49)

# Best-effort immediate duplication check (not longitudinal proof).
# A separate observer service must not run alongside the legacy minute owner.
u=subprocess.run(['systemctl','show','spot-v4-micro-sonar-observer-v1.timer',
                  '-p','ActiveState','--no-pager'],capture_output=True,text=True,timeout=6)
if 'ActiveState=active' in u.stdout:
 print('G3_BLOCKED=SECOND_MICRO_TIMER_ACTIVE')
 sys.exit(53)
active_scripts=[]
for candidate in Path('/proc').iterdir():
 if not candidate.name.isdecimal(): continue
 try:
  args=(candidate/'cmdline').read_bytes().split(b'\0')
 except OSError:
  continue
 if any(arg.endswith(b'/scripts/spot_v4_micro_sonar_observer_v1.py') for arg in args if arg):
  active_scripts.append(candidate.name)
if len(active_scripts)>1:
 print('G3_BLOCKED=CONCURRENT_MICRO_PRODUCER_PIDS')
 sys.exit(54)
print('G3_DUPLICATE_MICRO_PRODUCER_SNAPSHOT=NONE_OBSERVED')
print('G3_DUPLICATE_LONGITUDINAL=NOT_PROVEN')

# Match exact production credential-drop pattern, empty supplementary groups.
code=r"""
import os,json,hashlib,sys,stat
from pathlib import Path
from datetime import datetime,timezone
app=Path(sys.argv[1]); root=Path(sys.argv[2])
assert os.geteuid()==980 and os.getegid()==974 and len(os.getgroups())==0, 'CREDENTIAL_MISMATCH'
assert app.is_dir() and not os.access(app,os.W_OK),'SOURCE_WRITABLE_BY_MICRO'
assert not os.access(Path(sys.executable),os.W_OK),'VENV_WRITABLE_BY_MICRO'
from screener_v33.spot_v4.micro_sonar_observer_v1 import MODEL
assert MODEL=='SPOT_V4_MICRO_SONAR_OBSERVER_V1','IMPORT_MODEL_MISMATCH'
out={'uid':os.geteuid(),'gid':os.getegid(),'supp_groups':list(os.getgroups()),
     'module_import':'PASS','app_write_denied':True,'venv_write_denied':True}
for name in ('state.json','latest.json'):
 p=root/name
 assert p.is_file() and not p.is_symlink(), 'FILE_NOT_REGULAR_'+name
 meta=p.stat()
 assert meta.st_uid in (0,980) and meta.st_size>0, 'FILE_OWNER_OR_SIZE_'+name
 raw=p.read_bytes()
 data=json.loads(raw)
 assert isinstance(data,dict),'JSON_NOT_OBJECT_'+name
 out[name]={'read':'PASS','sha256':hashlib.sha256(raw).hexdigest(),
            'mtime_utc':datetime.fromtimestamp(meta.st_mtime,timezone.utc).isoformat(timespec='seconds'),
            'bytes':len(raw)}
 if name=='latest.json':
  assert data.get('model')=='SPOT_V4_MICRO_SONAR_OBSERVER_V1','MODEL_INVALID'
  assert data.get('decision_authority')=='NONE' and data.get('execution_effect')=='NONE','AUTHORITY_ESCALATION'
  stamp=datetime.fromisoformat(str(data['evaluated_at']).replace('Z','+00:00'))
  if stamp.tzinfo is None:raise RuntimeError('MISSING_TIMEZONE')
  age=(datetime.now(timezone.utc)-stamp).total_seconds()
  out['latest.json']['age_seconds']=round(age,2)
  out['latest.json']['fresh_180s']=-5<=age<=180
  out['latest.json']['rows']=len(data.get('rows',[]))
print(json.dumps(out,sort_keys=True))
"""
env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','LANG':'C.UTF-8',
     'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1',
     'PYTHONPATH':str(app)}
p=subprocess.run([str(venv),'-B','-c',code,str(app),str(stateroot)],
    cwd=str(app),env=env,user=980,group=974,extra_groups=[],
    capture_output=True,text=True,check=False,timeout=25)
if p.returncode:
 print('G3_UID980_READ_ONLY_PROBE=FAIL')
 print('ERROR_CLASS_OR_REASON='+str((p.stderr or '').strip().splitlines()[-1:])[:240])
 sys.exit(50)
try:
  report=json.loads(p.stdout)
except (ValueError,TypeError):
  print('G3_UID980_PROBE_OUTPUT_INVALID')
  sys.exit(51)
print('G3_UID980_READ_ONLY_PROBE=PASS')
print('G3_SOURCE_IMPORT='+report['module_import'])
print('G3_UID980_SOURCE_AND_VENV_WRITE=DENIED')
print('G3_PROTECTED_MICRO_STATE_SHA256='+report['state.json']['sha256'])
print('G3_PROTECTED_MICRO_LATEST_SHA256='+report['latest.json']['sha256'])
print('G3_PROTECTED_MICRO_LATEST_MTIME_UTC='+report['latest.json']['mtime_utc'])
print('G3_PROTECTED_MICRO_LATEST_AGE_SECONDS='+str(report['latest.json']['age_seconds']))
print('G3_PROTECTED_MICRO_ROWS='+str(report['latest.json']['rows']))
if not report['latest.json']['fresh_180s']:
  print('G3_NATURAL_CONTINUITY=WAIT_PROTECTED_MICRO_STALE')
  print('S8_OPTIN=NO SYSTEMD_CHANGE=NO')
  sys.exit(52)
print('G3_PROTECTED_PACKET_FRESH=YES')
print('G3_NATURAL_MICRO_TO_FAST=NOT_YET_PROVEN')
print('S8_OPTIN=NO SYSTEMD_CHANGE=NO')
PY_ROOT
