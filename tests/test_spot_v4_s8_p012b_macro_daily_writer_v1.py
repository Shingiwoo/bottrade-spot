"""P0.12B Macro Daily state writer owner contract; no production service actions."""
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"

def module():
    spec=importlib.util.spec_from_file_location("p012b_macro_owner_under_test",SRC)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

class TestMacroDailyWriterOwner(unittest.TestCase):
    def test_macro_source_writes_in_checkpoint_scope(self):
        code=(ROOT/"spot_v4_web/macro_daily.py").read_text(encoding="utf8")
        m=module()
        self.assertIn("spot_v4_weekly_macro_context_v1",code)
        self.assertIn("spot_v4_weekly_macro_context_v1",m.DOMAINS)
        self.assertIn("spot-v4-macro-daily-0700-v1.timer",m.TIMERS)
        self.assertEqual(len(m.TIMERS),3)
        self.assertNotIn(m.HOUSEKEEPING_TIMER,m.TIMERS)

    def test_macro_timer_not_active_aborts(self):
        self._verify_bad("inactive","enabled")

    def test_macro_timer_disabled_aborts(self):
        self._verify_bad("active","disabled")

    def _verify_bad(self,state,enabled):
        m=module()
        current={u:("active","enabled") for u in m.TIMERS}
        current["spot-v4-macro-daily-0700-v1.timer"]=(state,enabled)
        current[m.HOUSEKEEPING_TIMER]=("inactive","disabled")
        current[m.HOUSEKEEPING_SERVICE]=("inactive","static")
        def fake(*args,check=True):
            index=0 if args[1]=="is-active" else 1
            return SimpleNamespace(stdout=current[args[2]][index]+"\\n",returncode=0)
        with patch.object(m,"command",fake):
            with self.assertRaisesRegex(RuntimeError,"UNEXPECTED_TIMER_BASELINE"):
                m.timer_state()
