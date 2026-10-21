"""Source-backed Unified BS direct --state-root recovery scope, offline only."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"
SCRIPT = ROOT / "scripts/spot_v4_strategy_matrix_shadow_v1.py"
DIRECT_ROOTS = ["spot_v4_unified_invalidation_research_v1","spot_v4_final_qualification_inputs_v1","spot_v4_lane_parent_thesis_lifecycle_v1","spot_v4_lane_entry_timing_v1","spot_v4_lane_regime_remaining_move_v1","spot_v4_research_continuation_lane_v1","spot_v4_research_conversion_evidence_v1","spot_v4_blocker_taxonomy_research_v1","spot_v4_market_mover_forward_evidence_v1","spot_v4_market_pressure_resilience_evidence_v2_1","spot_v4_strategy_forward_validation_v1","spot_v4_lane_native_target_exit_v1"]

def module():
    spec = importlib.util.spec_from_file_location("p012b_direct_state_scope", TARGET)
    assert spec and spec.loader
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

def fake_paths(tmp, m):
    research=tmp/"research"
    for name in m.DOMAINS:
        (research/name).mkdir(parents=True,exist_ok=True)
    for name in DIRECT_ROOTS:
        (research/name/"latest.json").write_text('{"status":"observed"}')
    protected=tmp/"protected"
    protected.mkdir()
    (protected/"latest.json").write_text("{}")
    (protected/"state.json").write_text("{}")
    legacy=tmp/"legacy"
    legacy.mkdir()
    (legacy/"public_signal_ids_dev_v1.json").write_text("{}")
    return research, protected, legacy

class UnifiedDirectRootCoverage(unittest.TestCase):
    def test_every_verified_direct_subprocess_state_root_is_in_scope(self):
        m=module()
        self.assertEqual(len(DIRECT_ROOTS), 12)
        self.assertTrue(set(DIRECT_ROOTS).issubset(set(m.DOMAINS)))
        self.assertEqual(len(m.DOMAINS),31)
        self.assertEqual(len(set(m.DOMAINS)),len(m.DOMAINS))
        self.assertEqual(len(m.TIMERS),3)
        self.assertNotIn(m.HOUSEKEEPING_TIMER,m.TIMERS)

    def test_source_backing_does_not_depend_on_generated_signal_state(self):
        # The existing Unified BS parent passes --state-root to child scripts.
        parent=SCRIPT.read_text()
        self.assertIn('"--state-root"',parent)
        for name in DIRECT_ROOTS:
            self.assertIn(f'"{name}"',parent)

    def test_private_checkpoint_manifest_includes_all_direct_child_roots(self):
        m=module()
        with TemporaryDirectory(prefix="p012b-bs-domains-") as t:
            root=Path(t)
            research,protected,legacy=fake_paths(root,m)
            with patch.object(m,"R",research),patch.object(m,"PROTECTED",protected),patch.object(m,"LEGACY",legacy):
                rows=m.safe_tree_items()
                names={str(rel) for _,rel in rows}
                for name in DIRECT_ROOTS:
                    self.assertIn(f"research/{name}/latest.json",names)

    def test_missing_root_aborts_instead_of_partial_snapshot(self):
        m=module()
        with TemporaryDirectory(prefix="p012b-bs-missing-") as t:
            root=Path(t)
            research,protected,legacy=fake_paths(root,m)
            (research/DIRECT_ROOTS[0]/"latest.json").unlink()
            (research/DIRECT_ROOTS[0]).rmdir()
            with patch.object(m,"R",research),patch.object(m,"PROTECTED",protected),patch.object(m,"LEGACY",legacy):
                with self.assertRaisesRegex(RuntimeError,"MISSING_OR_LINKED_DOMAIN"):
                    m.safe_tree_items()

    def test_unsafe_persisted_event_symlink_blocks(self):
        m=module()
        with TemporaryDirectory(prefix="p012b-bs-unsafe-") as t:
            root=Path(t)
            research,protected,legacy=fake_paths(root,m)
            (research/DIRECT_ROOTS[1]/"event-log.jsonl").symlink_to(root/"missing")
            with patch.object(m,"R",research),patch.object(m,"PROTECTED",protected),patch.object(m,"LEGACY",legacy):
                with self.assertRaisesRegex(RuntimeError,"UNSAFE_FILE_TYPE_OR_HARDLINK"):
                    m.safe_tree_items()

    def test_capacity_is_accounted_for_all_31_roots(self):
        m=module()
        with TemporaryDirectory(prefix="p012b-bs-capacity-") as t:
            root=Path(t)
            research,protected,legacy=fake_paths(root,m)
            with patch.object(m,"R",research),patch.object(m,"PROTECTED",protected),patch.object(m,"LEGACY",legacy):
                rows=m.safe_tree_items()
                n=sum(p.stat().st_size for p,_ in rows)
                expected=2*n+(1<<30)
                with patch.object(m,"VAULT",root/"vault"/"checkpoint"),patch.object(m.os,"statvfs",return_value=SimpleNamespace(f_bavail=expected-1,f_frsize=1)):
                    with self.assertRaisesRegex(RuntimeError,"INSUFFICIENT_RESTORE_CAPACITY"):
                        m.reserve_bytes(rows)
                with patch.object(m,"VAULT",root/"vault"/"checkpoint"),patch.object(m.os,"statvfs",return_value=SimpleNamespace(f_bavail=expected,f_frsize=1)):
                    self.assertEqual(m.reserve_bytes(rows),n)

if __name__=="__main__":
    unittest.main()
