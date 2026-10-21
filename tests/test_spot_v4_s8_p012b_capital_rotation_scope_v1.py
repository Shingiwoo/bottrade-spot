"""P0.12B Capital Rotation writer checkpoint coverage, isolated fixtures only."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"

def module():
    spec = importlib.util.spec_from_file_location("p012b_capital_scope_under_test", SOURCE)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

class CapitalRotationRecoveryScopeTests(unittest.TestCase):
    def test_capital_rotation_is_in_scope_exactly_once(self):
        m = module()
        self.assertEqual(m.DOMAINS.count("spot_v4_capital_rotation_v1"), 1)
        self.assertEqual(len(set(m.DOMAINS)), len(m.DOMAINS))
        self.assertEqual(len(m.TIMERS), 2)
        self.assertNotIn(m.HOUSEKEEPING_TIMER, m.TIMERS)

    def test_confirm_current_git_writer_contract(self):
        paper = (ROOT / "scripts/spot_v4_canonical_signal_dev_paper_v1.py").read_text()
        child = (ROOT / "scripts/spot_v4_capital_rotation_shadow_v1.py").read_text()
        self.assertIn("def _run_capital_rotation_shadow_sidecar()", paper)
        self.assertIn('"spot_v4_capital_rotation_v1"', paper)
        self.assertIn("append_transition_events(state_root, snapshot)", child)
        self.assertIn('state_root / "events.jsonl"', child)
        self.assertIn('state_root / "state.json"', child)

    @staticmethod
    def fixture(tmp: Path, m):
        research = tmp / "research"
        for name in m.DOMAINS:
            (research / name).mkdir(parents=True, exist_ok=True)
        capital = research / "spot_v4_capital_rotation_v1"
        (capital / "events.jsonl").write_bytes(b"historic-transition\n")
        (capital / "state.json").write_text('{"marker":"old"}')
        protected = tmp / "protected"
        protected.mkdir()
        (protected / "latest.json").write_text("{}")
        (protected / "state.json").write_text("{}")
        legacy = tmp / "telegram"
        legacy.mkdir()
        (legacy / "public_signal_ids.json").write_text("{}")
        return research, capital, protected, legacy

    def test_checkpoint_enumerates_shadow_state_and_event_history(self):
        m = module()
        with TemporaryDirectory(prefix="p012b-capital-fixture-") as d:
            research, capital, protected, legacy = self.fixture(Path(d), m)
            with patch.object(m, "R", research), patch.object(m, "PROTECTED", protected), patch.object(m, "LEGACY", legacy):
                rows = m.safe_tree_items()
                names = {str(rel) for _, rel in rows}
                self.assertIn("research/spot_v4_capital_rotation_v1/events.jsonl", names)
                self.assertIn("research/spot_v4_capital_rotation_v1/state.json", names)
                needed = sum(p.stat().st_size for p, _ in rows)
                with patch.object(m, "VAULT", Path(d) / "vault" / "checkpoint"), patch.object(
                    m.os, "statvfs", return_value=SimpleNamespace(f_bavail=needed * 2 + (1 << 30) + 100, f_frsize=1)
                ):
                    self.assertEqual(m.reserve_bytes(rows), needed)

    def test_low_disk_capacity_blocks_with_capital_rotation_included(self):
        m = module()
        with TemporaryDirectory(prefix="p012b-capital-lowdisk-") as d:
            research, capital, protected, legacy = self.fixture(Path(d), m)
            with patch.object(m, "R", research), patch.object(m, "PROTECTED", protected), patch.object(m, "LEGACY", legacy):
                rows = m.safe_tree_items()
                needed = sum(p.stat().st_size for p, _ in rows)
                with patch.object(m, "VAULT", Path(d) / "vault" / "checkpoint"), patch.object(
                    m.os, "statvfs", return_value=SimpleNamespace(f_bavail=needed * 2 + (1 << 30) - 1, f_frsize=1)
                ):
                    with self.assertRaisesRegex(RuntimeError, "INSUFFICIENT_RESTORE_CAPACITY"):
                        m.reserve_bytes(rows)

    def test_unsafe_symlink_in_shadow_state_rejected(self):
        m = module()
        with TemporaryDirectory(prefix="p012b-capital-symlink-") as d:
            research, capital, protected, legacy = self.fixture(Path(d), m)
            (capital / "untrusted.json").symlink_to(capital / "state.json")
            with patch.object(m, "R", research), patch.object(m, "PROTECTED", protected), patch.object(m, "LEGACY", legacy):
                with self.assertRaisesRegex(RuntimeError, "UNSAFE_FILE_TYPE_OR_HARDLINK"):
                    m.safe_tree_items()

if __name__ == "__main__":
    unittest.main()
