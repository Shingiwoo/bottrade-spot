"""S8 BS-only UTC marker bootstrap: scoped and fail-closed, no unit start."""
import importlib.util
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

SOURCE=Path(__file__).resolve().parents[2]/"scripts/ops/spot_v4_s8_bs_native_marker_inert_bootstrap_v1.py"
spec=importlib.util.spec_from_file_location("s8_bs_bootstrap",SOURCE)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class BootstrapTests(unittest.TestCase):
    def test_only_bs_marker_not_paper_cutover(self):
        self.assertEqual(str(m.BS),"/var/lib/bottrade-spot-s8/bs")
        self.assertEqual(m.MARKER.name,"CUTOVER_AT")
        self.assertNotEqual(m.MARKER,m.GUARD)
        self.assertIn("APPROVED_FOR_PAPER_CUTOVER",str(m.GUARD))
    def test_new_immutable_sha_pinned(self):
        self.assertEqual(m.NEW,"1dfe2c311d9a24af351d9370028224529be1340f")
        self.assertEqual(m.FIX_SHA,"7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219")
    def test_legacy_timers_guarded(self):
        self.assertEqual(len(m.LEGACY),3)
        self.assertEqual(len(m.CANDIDATES),5)
    def test_no_mutation_without_root(self):
        with patch.object(m.os,"geteuid",return_value=994),patch.object(m,"show") as show:
            self.assertEqual(m.main(),4)
            show.assert_not_called()
    def test_cutover_permission_fails_closed(self):
        with patch.object(m.os,"geteuid",return_value=0),patch.object(m.Path,"exists",return_value=True):
            with self.assertRaisesRegex(RuntimeError,"paper_cutover_guard_forbidden"):
                m.preflight()
    def test_no_state_copy_or_unit_activation(self):
        content=SOURCE.read_text()
        self.assertNotIn('systemctl", "start"',content)
        self.assertNotIn('systemctl", "enable"',content)
        self.assertNotIn("telegram.sendMessage",content)
        self.assertNotIn("messages.json",content)
        self.assertNotIn("public_signal_ids_v1.json",content)
        self.assertNotIn("activation.json",content)
        self.assertIn('mode": "0600"',content)
        self.assertIn("datetime.now(timezone.utc)",content)
    def test_marker_name_must_be_exclusive(self):
        content=SOURCE.read_text()
        self.assertIn("os.O_EXCL",content)
        self.assertIn("not BS.is_symlink()",content)
        self.assertIn("MARKER.unlink(missing_ok=True)",content)

if __name__=="__main__":
    unittest.main()
