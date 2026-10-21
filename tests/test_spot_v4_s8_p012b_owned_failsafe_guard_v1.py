"""P0.12B owned-versus-prior independent resume timer, synthetic-only QA.

Never executes systemd-run or stops real timers.
"""
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"
OWN="spot-s8-p012b-resume-20261021152437.timer"
PRIOR="spot-s8-p012b-resume-20261021145004.timer"

def module():
    spec=importlib.util.spec_from_file_location("p012b_owned_resume_under_test",SCRIPT)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def stub(m, resume_timers, states=None):
    """List all 3 in-scope timers; synthesize only resume-timer metadata."""
    states=states or {}
    listed=list(m.TIMERS)+list(resume_timers)
    called=[]
    def command(*args,check=True):
        called.append(args)
        if args[:2]==("systemctl","list-timers"):
            return SimpleNamespace(stdout="\\n".join(listed)+"\\n",returncode=0)
        if args[:2]==("systemctl","is-active"):
            return SimpleNamespace(stdout=states.get(args[2],"active")+"\\n",returncode=0)
        raise AssertionError("UNEXPECTED_COMMAND: "+str(args))
    return command,called

class TestOwnedFailSafe(unittest.TestCase):
    def test_first_admission_rejects_any_previous_active_failsafe(self):
        m=module()
        mock,calls=stub(m,[PRIOR])
        with patch.object(m,"command",mock):
            with self.assertRaisesRegex(RuntimeError,"P012B_PENDING_PRIOR_AUTO_RESUME"):
                m.assert_no_uncontrolled_spot_timers()

    def test_exact_new_own_failsafe_passes_after_arming(self):
        m=module()
        mock,calls=stub(m,[OWN])
        with patch.object(m,"command",mock):
            result=m.assert_no_uncontrolled_spot_timers(OWN)
        self.assertEqual(set(m.TIMERS),set(result))
        self.assertTrue(any(call[:2]==("systemctl","is-active") for call in calls))

    def test_owned_failsafe_does_not_suppress_a_prior_active_one(self):
        m=module()
        mock,_=stub(m,[OWN,PRIOR])
        with patch.object(m,"command",mock):
            with self.assertRaisesRegex(RuntimeError,"P012B_PENDING_PRIOR_AUTO_RESUME"):
                m.assert_no_uncontrolled_spot_timers(OWN)

    def test_owned_failsafe_must_be_actively_armed(self):
        m=module()
        mock,_=stub(m,[OWN],{OWN:"inactive"})
        with patch.object(m,"command",mock):
            with self.assertRaisesRegex(RuntimeError,"P012B_OWNED_FAILSAFE_NOT_ACTIVE"):
                m.assert_no_uncontrolled_spot_timers(OWN)

    def test_owned_failsafe_cannot_be_guessed_or_missing(self):
        m=module()
        mock,_=stub(m,[PRIOR],{PRIOR:"inactive"})
        with patch.object(m,"command",mock):
            with self.assertRaisesRegex(RuntimeError,"P012B_OWNED_FAILSAFE_NOT_LISTED"):
                m.assert_no_uncontrolled_spot_timers(OWN)
            with self.assertRaisesRegex(RuntimeError,"P012B_OWNED_FAILSAFE_INVALID_NAME"):
                m.assert_no_uncontrolled_spot_timers("spot-v4-unified-bs-v1.timer")

    def test_recheck_calls_use_watchdog_not_unrestricted_allowlist(self):
        src=SCRIPT.read_text()
        self.assertIn("watchdog = arm_failsafe()",src)
        self.assertIn("assert_no_uncontrolled_spot_timers()\\n        # Inventory",src)
        self.assertEqual(src.count("assert_no_uncontrolled_spot_timers(watchdog)"),2)
        self.assertIn("original_timers_restored",src)

if __name__=="__main__":
    unittest.main()
