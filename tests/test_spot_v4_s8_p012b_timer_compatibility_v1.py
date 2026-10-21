"""Offline fail-closed P0.12B timer-contract QA: no production service calls."""
import importlib.util
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"
spec = importlib.util.spec_from_file_location("p012b_under_test", SRC)
p012b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p012b)

PRIMARY = ("spot-v4-unified-bs-v1.timer", "spot-v4-canonical-signal-dev-paper-v1.timer", "spot-v4-macro-daily-0700-v1.timer")
HOUSEKEEPING = "spot-v4-storage-housekeeping.timer"
HOUSEKEEPING_SERVICE = "spot-v4-storage-housekeeping.service"

def simulated(states=None):
    states = states or {
        PRIMARY[0]: ("active", "enabled"),
        PRIMARY[1]: ("active", "enabled"),
        PRIMARY[2]: ("active", "enabled"),
        HOUSEKEEPING: ("inactive", "disabled"),
        HOUSEKEEPING_SERVICE: ("inactive", "static"),
    }
    calls = []
    def run(*args, check=True):
        calls.append(args)
        if args[:2] == ("systemctl", "is-active"):
            if args[2].startswith("spot-s8-p012b-resume-") and args[2].endswith(".timer"):
                return SimpleNamespace(stdout="active\n", returncode=0)
            return SimpleNamespace(stdout=states[args[2]][0] + "\n", returncode=0)
        if args[:2] == ("systemctl", "is-enabled"):
            return SimpleNamespace(stdout=states[args[2]][1] + "\n", returncode=0)
        if args[:2] == ("systemctl", "start"):
            if args[2] == HOUSEKEEPING:
                raise AssertionError("MUST_NOT_START_HOUSEKEEPING")
            return SimpleNamespace(stdout="", returncode=0)
        if args[:2] == ("systemd-run", "--quiet"):
            return SimpleNamespace(stdout="", returncode=0)
        raise AssertionError("UNEXPECTED_COMMAND:" + str(args))
    return run, calls

class TestP012BTimerCompatibility(unittest.TestCase):
    def test_exact_maintenance_scope(self):
        self.assertEqual(p012b.TIMERS, PRIMARY)
        self.assertEqual(p012b.HOUSEKEEPING_TIMER, HOUSEKEEPING)
        self.assertNotIn(HOUSEKEEPING_SERVICE, p012b.SERVICES)

    def test_current_baseline_preserved(self):
        command, calls = simulated()
        with patch.object(p012b, "command", command):
            state = p012b.timer_state()
        self.assertEqual(len(state), 4)
        self.assertEqual(state[HOUSEKEEPING]["maintenance_action"], "NONE")
        self.assertFalse(any(c[1] in ("start", "stop") for c in calls))

    def test_housekeeping_active_rejected(self):
        states={PRIMARY[0]:("active","enabled"),PRIMARY[1]:("active","enabled"),PRIMARY[2]:("active","enabled"),
                HOUSEKEEPING:("active","disabled"),HOUSEKEEPING_SERVICE:("inactive","static")}
        command, _ = simulated(states)
        with patch.object(p012b,"command",command):
            with self.assertRaisesRegex(RuntimeError,"HOUSEKEEPING_NOT_INACTIVE"):
                p012b.timer_state()

    def test_housekeeping_enabled_rejected(self):
        states={PRIMARY[0]:("active","enabled"),PRIMARY[1]:("active","enabled"),PRIMARY[2]:("active","enabled"),
                HOUSEKEEPING:("inactive","enabled"),HOUSEKEEPING_SERVICE:("inactive","static")}
        command, _ = simulated(states)
        with patch.object(p012b,"command",command):
            with self.assertRaisesRegex(RuntimeError,"HOUSEKEEPING_TIMER_NOT_DISABLED"):
                p012b.timer_state()

    def test_housekeeping_service_active_rejected(self):
        states={PRIMARY[0]:("active","enabled"),PRIMARY[1]:("active","enabled"),PRIMARY[2]:("active","enabled"),
                HOUSEKEEPING:("inactive","disabled"),HOUSEKEEPING_SERVICE:("active","static")}
        command, _ = simulated(states)
        with patch.object(p012b,"command",command):
            with self.assertRaisesRegex(RuntimeError,"HOUSEKEEPING_NOT_INACTIVE"):
                p012b.timer_state()

    def test_missing_primary_timer_blocks(self):
        states={PRIMARY[0]:("inactive","enabled"),PRIMARY[1]:("active","enabled"),PRIMARY[2]:("active","enabled"),
                HOUSEKEEPING:("inactive","disabled"),HOUSEKEEPING_SERVICE:("inactive","static")}
        command, _ = simulated(states)
        with patch.object(p012b,"command",command):
            with self.assertRaisesRegex(RuntimeError,"UNEXPECTED_TIMER_BASELINE"):
                p012b.timer_state()

    def test_restore_only_previously_active_timers(self):
        command, calls = simulated()
        with patch.object(p012b,"command",command),patch.object(p012b.time,"sleep",lambda _:None):
            self.assertTrue(p012b.restore_timers())
        starts=[a[2] for a in calls if a[:2]==("systemctl","start")]
        self.assertEqual(starts,list(PRIMARY))

    def test_restore_fails_on_changed_housekeeping(self):
        states={PRIMARY[0]:("active","enabled"),PRIMARY[1]:("active","enabled"),PRIMARY[2]:("active","enabled"),
                HOUSEKEEPING:("active","disabled"),HOUSEKEEPING_SERVICE:("inactive","static")}
        command, calls = simulated(states)
        with patch.object(p012b,"command",command),patch.object(p012b.time,"sleep",lambda _:None):
            self.assertFalse(p012b.restore_timers())
        self.assertNotIn(HOUSEKEEPING,[a[2] for a in calls if a[:2]==("systemctl","start")])

    def test_failsafe_only_affected_timers(self):
        command,calls=simulated()
        with patch.object(p012b,"command",command):
            result=p012b.arm_failsafe()
        self.assertTrue(result.endswith(".timer"))
        launch=next(c for c in calls if c[0]=="systemd-run")
        self.assertEqual(launch[-len(PRIMARY):],PRIMARY)
        self.assertNotIn(HOUSEKEEPING,launch)

    def test_source_pin_exact_current_production_sha(self):
        self.assertEqual(p012b.SOURCES["spot_v4_strategy_matrix_shadow_v1.py"],
                         "82ad4b4d9d0327289e5f9f73b213a77c39de32c11f5975a146c95fffffb41b18")

    def test_source_pin_runtime_rechecked_and_drift_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            scripts=root/"app"/"scripts";scripts.mkdir(parents=True)
            data={"spot_v4_strategy_matrix_shadow_v1.py":b"source-1",
                  "spot_v4_canonical_signal_dev_paper_v1.py":b"source-2"}
            for name,raw in data.items():(scripts/name).write_bytes(raw)
            pins={name:hashlib.sha256(raw).hexdigest() for name,raw in data.items()}
            with patch.object(p012b,"APP",root),patch.object(p012b,"SOURCES",pins):
                p012b.src_hashes()
                (scripts/"spot_v4_strategy_matrix_shadow_v1.py").write_bytes(b"drift")
                with self.assertRaisesRegex(RuntimeError,"LIVE_SOURCE_DRIFT"):
                    p012b.src_hashes()

if __name__=="__main__":
    unittest.main()
