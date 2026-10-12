#!/usr/bin/env python3
"""One-shot root operator PAPER cutover. No validator, daemon or new scheduler.
Frozen legacy Signal Dev ledger -> empty PAPER cohort with preserved Telegram identities.
"""
from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,stat,datetime,time,fcntl
SRC=Path("/mnt/spot/ext/worktrees/bottrade-chatc-l3-integration-main-20261011")
APP=Path("/home/coin_screener_v4_0_0_rc1_1")
ACTIVE=APP/"research/spot_v4_signal_dev_paper_v1"
FROZEN=APP/"research/_frozen_legacy_signal_dev"
VAULT=Path("/root/.spot-chatc-l3-cutover")
FILES={
"screener_v33/smc.py":("f08f161b5d50ab45341268d90632b2f7ae9228597dc89cbb4e8e4148206b3e65","7751ab575ec05981426c5b42c37bd2df95d5d8905625733474479046df85fa34"),
"screener_v33/spot_v4/native_htf_structure_v1.py":("dde6400c544124091f7bd365fc09ea7082fcfdaa6dc4f47b0b969653b4a94419","b593edd967a5b62650460f0bbe5119d4405b4011ae40a68cc18e514f6fac808e"),
"screener_v33/spot_v4/unified_generation_requalification_v1.py":("a0a2996fc6cb9533346db24e11f04105670b9eae0f47827db7109d18d9a13e43","08f4e2c5d1d11972e1b555bdf5dcc100b5432a9a17883f15aa91f0338d322334"),
"screener_v33/spot_v4/unified_invalidation_research_v1.py":("c9eddc36ebfd706535e81de653de01043b07be542749c211c56611dbe696b630","354b635abac641e50fe8513b0d27076f662470820cb3e57faf4da124179a49c3"),
"screener_v33/spot_v4/unified_opportunity_v1.py":("4da5e5c7488f5923515a3826a20a7ec88aaf52b0838450dffdb9848f0b0af0ac","72ad225b61289d832e89a309471d8fe064d437229e013e95806ddeed66157b59"),
"scripts/spot_v4_strategy_matrix_shadow_v1.py":("997ee6f073bd5e3069e554ce17348bcb37d7f71836826478684085f3ede1dde5","5ad518c9f6f713e1c44953d12947f39f5a10fa64402524c7e348fc10a84f57ea"),
"scripts/spot_v4_unified_opportunity_v1.py":("a81c38a295b94064f283a9b147fb30f6072d8aaa7867b1f6f1c6ffe1c4677020","759def8d6ebf7744fc6870e62389ba2a94873d4de7ae2be12f970c71e9d4e607")}
TIMERS=("spot-v4-unified-bs-v1.timer","spot-v4-canonical-signal-dev-paper-v1.timer","spot-v4-storage-housekeeping.timer")
SERVICES=("spot-v4-unified-bs-v1.service","spot-v4-canonical-signal-dev-paper-v1.service","spot-v4-storage-housekeeping.service")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,timeout=25,ok=True):
 r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 if ok and r.returncode:raise RuntimeError("COMMAND_FAILED:"+str(args[:2])+":RC"+str(r.returncode))
 return r
def safejson(p):
 if p.is_symlink() or not p.is_file():raise RuntimeError("UNTRUSTED_JSON")
 x=json.loads(p.read_text(encoding="utf-8"))
 if not isinstance(x,dict):raise RuntimeError("JSON_TYPE_INVALID")
 return x
def check_identity(root):
 t=root/"telegram";ids=safejson(t/"public_signal_ids_v1.json")
 msgs=safejson(t/"messages.json")
 route=safejson(t/"route.json")
 a=ids.get("assignments");m=msgs.get("messages")
 if not isinstance(a,dict) or not isinstance(m,dict):raise RuntimeError("INVALID_IDENTITY_MAPPING")
 if len(a)!=703 or len(m)!=703:raise RuntimeError("HISTORIC_TELEGRAM_COUNT_CHANGED")
 if set(a)!=set(m):raise RuntimeError("HISTORIC_TELEGRAM_DEDUP_KEYS_CHANGED")
 if int(ids.get("next_sequence",0))<900000823:raise RuntimeError("PUBLIC_ID_SEQUENCE_REWIND")
 if not route.get("chat_id") or route.get("message_thread_id") is None:raise RuntimeError("ROUTE_MISSING")
 return {k:sha(t/k) for k in ("public_signal_ids_v1.json","messages.json","route.json")}
def current_zero(root):
 d=safejson(root/"latest_summary.json")
 return (d.get("active_signal_count")==0 and d.get("active_position_count")==0
         and d.get("terminal_signal_count")==703 and d.get("signal_count")==703)
def resume():
 for t in TIMERS:run(["systemctl","start",t],ok=False)
 return all(run(["systemctl","is-active",t],ok=False).stdout.strip()=="active" for t in TIMERS)
def rollback(tx):
 d=VAULT/tx
 meta=safejson(d/"metadata.json")
 # Called by independent root systemd failsafe or operator. No ledger deletion.
 for t in TIMERS:run(["systemctl","stop",t],ok=False)
 for i in range(60):
  if all(run(["systemctl","is-active",s],ok=False).stdout.strip() not in ("active","activating") for s in SERVICES[:2]):break
  time.sleep(1)
 else:raise RuntimeError("ROLLBACK_ACTIVE_SERVICE_NOT_DRAINED")
 # Never rewind a new active PAPER signal/position or a Telegram delivery.
 summary=ACTIVE/"latest_summary.json"
 if summary.is_file():
  current=safejson(summary)
  if int(current.get("active_signal_count") or 0)!=0 or int(current.get("active_position_count") or 0)!=0 or int(current.get("signal_count") or 0)!=0:
   raise RuntimeError("ROLLBACK_BLOCKED_NONEMPTY_NEW_PAPER_COHORT")
 new=ACTIVE/"telegram/messages.json"
 if new.is_file() and sha(new)!=meta["telegram_hashes"]["messages.json"]:
  raise RuntimeError("ROLLBACK_BLOCKED_NEW_TELEGRAM_SIDE_EFFECTS")
 for rel,(expected,old) in FILES.items():
  target=APP/"app"/rel
  if not target.is_file() or sha(target) not in (expected,old):
   raise RuntimeError("ROLLBACK_SOURCE_CHANGED_EXTERNALLY")
 for rel,(expected,old) in FILES.items():
  target=APP/"app"/rel;backup=d/"source_backup"/rel
  if sha(backup)!=old:raise RuntimeError("ROLLBACK_BACKUP_HASH_INVALID")
  temp=target.with_name(target.name+".l3-rollback-tmp")
  shutil.copy2(backup,temp);os.chmod(temp,0o644);os.replace(temp,target)
 historic=Path(meta["frozen_path"])
 if historic.exists():
  if ACTIVE.exists():
   quarantine=d/"failed_new_paper_cohort"
   if quarantine.exists():raise RuntimeError("ROLLBACK_QUARANTINE_ALREADY_EXISTS")
   os.rename(ACTIVE,quarantine)
  os.rename(historic,ACTIVE)
 if not resume():raise RuntimeError("ROLLBACK_TIMER_RESTORE_FAILED")
 (d/"rolled_back.txt").write_text("ROLLED_BACK\n")
 print(json.dumps({"ROLLBACK":"PASS_LEGACY_LEDGER_AND_CODE_RESTORED","trade_live":False,"telegram_new_messages":0}))
def main():
 if os.geteuid()!=0:raise RuntimeError("ROOT_REQUIRED")
 os.umask(0o077)
 if VAULT.is_symlink() or (VAULT.exists() and not VAULT.is_dir()):
  raise RuntimeError("UNTRUSTED_PRIVATE_ROLLBACK_ROOT")
 if len(sys.argv)>=3 and sys.argv[1]=="--rollback":
  rollback(sys.argv[2]);return
 if len(sys.argv)!=2:raise RuntimeError("EXACT_SHA_REQUIRED")
 commit=sys.argv[1]
 if len(commit)!=40 or any(c not in "0123456789abcdef" for c in commit):raise RuntimeError("INVALID_SHA")
 # Existing Git checkout is never executed as root. Only fixed-hash source bytes are installed.
 h=run(["git","-c",f"safe.directory={SRC}","-C",str(SRC),"rev-parse","HEAD"]).stdout.strip()
 if h!=commit:raise RuntimeError("PINNED_GIT_SHA_NOT_CHECKED_OUT")
 if run(["git","-c",f"safe.directory={SRC}","-C",str(SRC),"status","--porcelain=v1"]).stdout.strip():
  raise RuntimeError("GIT_WORKTREE_DIRTY")
 for rel,(new,old) in FILES.items():
  source=SRC/rel;target=APP/"app"/rel
  if source.is_symlink() or target.is_symlink() or not source.is_file() or not target.is_file():
   raise RuntimeError("SOURCE_NOT_REGULAR_FILE")
  if sha(source)!=new or sha(target)!=old:raise RuntimeError("SOURCE_SHA_DRIFT:"+rel)
 if not ACTIVE.is_dir() or ACTIVE.is_symlink() or not current_zero(ACTIVE):
  raise RuntimeError("LEGACY_HAS_OPEN_SIGNALS_OR_CHANGED_TERMINAL_COUNTS")
 hashes=check_identity(ACTIVE)
 if any(run(["systemctl","is-active",t],ok=False).stdout.strip()!="active" for t in TIMERS):
  raise RuntimeError("TIMER_BASELINE_CHANGED")
 if any(run(["systemctl","is-enabled",t],ok=False).stdout.strip()!="enabled" for t in TIMERS):
  raise RuntimeError("TIMER_BOOT_BASELINE_CHANGED")
 tx="l3-"+commit[:12]+"-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
 VAULT.mkdir(parents=True,exist_ok=True,mode=0o700)
 d=VAULT/tx;d.mkdir(mode=0o700)
 b=d/"source_backup"
 for rel,(new,old) in FILES.items():
  dest=b/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(APP/"app"/rel,dest)
  if sha(dest)!=old:raise RuntimeError("BACKUP_BYTE_HASH_FAILED")
 frozen=FROZEN/tx
 if frozen.exists():raise RuntimeError("ARCHIVE_COLLISION")
 metadata={"commit":commit,"frozen_path":str(frozen),"telegram_hashes":hashes,"live_order":False}
 (d/"metadata.json").write_text(json.dumps(metadata,sort_keys=True))
 # The root-private operator file is installed SHA-pinned by the user's wrapper.
 recovery=Path(__file__).resolve()
 if recovery.stat().st_uid!=0:raise RuntimeError("ROOT_RECOVERY_SCRIPT_NOT_TRUSTED")
 # A transient independent rollback timer is armed BEFORE the first mutable change.
 unit="spot-l3-papercutover-rollback-"+tx.replace("_","-").lower()
 armed=run(["systemd-run","--quiet","--unit",unit,"--on-active=16min",
     "/usr/bin/python3","-I",str(recovery),"--rollback",tx])
 try:
  deadline=time.monotonic()+810
  for t in TIMERS:run(["systemctl","stop",t])
  for i in range(450):
   if all(run(["systemctl","is-active",s],ok=False).stdout.strip() not in ("active","activating") for s in SERVICES[:2]):break
   time.sleep(1)
  else:raise RuntimeError("SERVICE_DRAIN_TIMEOUT")
  if not current_zero(ACTIVE) or check_identity(ACTIVE)!=hashes:
   raise RuntimeError("LEDGER_CHANGED_DURING_DRAIN")
  if FROZEN.is_symlink() or (FROZEN.exists() and not FROZEN.is_dir()):
   raise RuntimeError("UNTRUSTED_FROZEN_PARENT")
  FROZEN.mkdir(parents=True,exist_ok=True,mode=0o700)
  os.rename(ACTIVE,frozen)
  ACTIVE.mkdir(mode=0o700)
  (ACTIVE/"telegram").mkdir(mode=0o700)
  for name in hashes:
   shutil.copy2(frozen/"telegram"/name,ACTIVE/"telegram"/name)
  # Lock is not carried to fresh cohort; public IDs and 703 dedup identities are.
  if check_identity(ACTIVE)!=hashes:raise RuntimeError("NEW_COHORT_IDENTITY_PARITY_FAIL")
  for rel,(new,old) in FILES.items():
   target=APP/"app"/rel
   temp=target.with_name(target.name+".l3-install-tmp")
   shutil.copy2(SRC/rel,temp);os.chmod(temp,0o644);os.replace(temp,target)
   if sha(target)!=new:raise RuntimeError("RUNTIME_HASH_PARITY_FAIL:"+rel)
  # Exactly one existing Unified BS owner cycle; no new engine/scheduler.
  remaining=int(deadline-time.monotonic()-80)
  if remaining<120:raise RuntimeError("RELEASE_SESSION_BUDGET_TOO_SHORT")
  proc=run(["systemctl","start",SERVICES[0]],timeout=min(500,remaining))
  st=run(["systemctl","show",SERVICES[0],"-p","Result","--value"]).stdout.strip()
  if st!="success":raise RuntimeError("BS_CYCLE_RESULT_"+st)
  # First new Signal Dev cycle is baseline-only, PAPER + Telegram disabled.
  # No retroactive signals or LIVE Telegram sends.
  venv=APP/".venv/bin/python"
  cycle=run([str(venv),str(APP/"app/scripts/spot_v4_canonical_signal_dev_paper_v1.py"),
       "--state-root",str(ACTIVE),"--telegram-mode","disabled","--activate-only"],timeout=170)
  lines=[x for x in cycle.stdout.splitlines() if x.strip().startswith("{")]
  payload=json.loads(lines[0]) if lines else {}
  if payload.get("status")!="ACTIVATED_BASELINE_ONLY" or payload.get("active_signal_count")!=0:
   raise RuntimeError("PAPER_NEW_COHORT_BASELINE_NOT_PASS")
  if check_identity(ACTIVE)!=hashes:raise RuntimeError("DEDUP_OR_PUBLIC_IDS_CHANGED")
  if not (ACTIVE/"activation.json").is_file():raise RuntimeError("COHORT_ACTIVATION_ABSENT")
  if not resume():raise RuntimeError("TIMER_RESTORE_FAILED")
  # Disarm recovery only after timer health and identity parity proven.
  run(["systemctl","stop",unit+".timer"],ok=False)
  (d/"completed.txt").write_text("COMPLETE\\n")
  print(json.dumps({"DEPLOYED":True,"SHA":commit,"BS_CYCLE":"PASS_SUCCESS","PAPER_CYCLE":"ACTIVATED_BASELINE_ONLY",
   "active_signals":0,"active_positions":0,"legacy_terminal_frozen":703,"telegram_dedup_copied":703,
   "public_ids_copied":703,"runtime_hashes":"7_OF_7_PASS","timers_restored":True,
   "rollback_source_backup":str(b),"frozen_legacy_path":str(frozen),"live_order":False},sort_keys=True))
 except BaseException:
  try:
   rollback(tx)
   run(["systemctl","stop",unit+".timer"],ok=False)
  except BaseException as exc:
   print(json.dumps({"ROLLBACK":"FAILED_REQUIRES_OPERATOR","reason":type(exc).__name__}))
  raise
if __name__=="__main__":
 try:main()
 except BaseException as exc:
  print(json.dumps({"DEPLOYED":False,"BLOCKER":type(exc).__name__+":"+str(exc)[:120],"LIVE_ORDER":False},sort_keys=True))
  sys.exit(3)
