from __future__ import annotations
from pathlib import Path
from subprocess import run
ROOT=Path(__file__).resolve().parents[1]
WRAP=ROOT/"deploy/spot_macro_w42/recover_w42_offline.sh"
ROLL=ROOT/"deploy/spot_macro_w42/rollover_offline_recovery.sh"
M2=ROOT/"deploy/spot_macro_w42_official_actual/cutover_offline_recovery.sh"
STAGED=[
 Path("/mnt/spot/ext/tmp/spot-macro-w42-offline-recovery-20261012.sh"),
 Path("/mnt/spot/ext/tmp/spot-macro-w42-rollover-offline-recovery-20261012.sh"),
 Path("/mnt/spot/ext/tmp/spot-macro-w42-adapters-offline-recovery-20261012.sh"),
]
def test_offline_scripts_bash_syntax_and_stage_parity():
 for a,b in zip((WRAP,ROLL,M2),STAGED):
  assert run(["bash","-n",str(a)]).returncode==0
  assert a.read_bytes()==b.read_bytes()
def test_offline_scripts_contain_no_git_fetch():
 for a in (WRAP,ROLL,M2):
  s=a.read_text()
  for forbidden in ("gitc fetch ", "git fetch ", "credential.helper"):
   assert forbidden not in s
  assert 'gitc cat-file -e "$SHA^{commit}"' in s
  assert "safe.directory" in s
def test_offline_wrapper_guards():
 s=WRAP.read_text()
 assert s.index("RECOVERY_STEP_1=ROLLOVER_W42") < s.index("RECOVERY_STEP_2=OFFICIAL_M2_ADAPTERS")
 assert "PARTIAL_W42_ACTIVE_ADAPTERS_FAILED" in s
 assert "FAIL_W42_RECOVERY_ROLLOVER" in s
 assert "MW-2026-W42-CANARY-v1" in s
 assert "spot-v4-unified-bs-v1.timer" in s
 assert "spot-v4-canonical-signal-dev-paper-v1.timer" in s
def test_root_guard_rejects_non_root():
 import os
 if os.geteuid()==0:return
 for a,args in [(WRAP,["0"*40]),(ROLL,["0"*40,"activate"]),(M2,["0"*40,"deploy"])]:
  r=run(["bash",str(a),*args],capture_output=True,text=True)
  assert r.returncode==77,(str(a),r.returncode,r.stdout,r.stderr)
