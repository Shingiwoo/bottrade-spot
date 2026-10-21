"""P0.12B post-drain manifest is authoritative; never touch production timers."""
from __future__ import annotations
import importlib.util
from pathlib import Path
from unittest.mock import patch
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"

def mod():
    spec=importlib.util.spec_from_file_location("p012b_postdrain_manifest",SCRIPT)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

class TestQuiescentManifest(unittest.TestCase):
    def test_late_producer_file_included_if_present_after_drain(self):
        m=mod()
        old=[(Path("/tmp/frozen/a.json"),Path("research/a.json"))]
        new=old+[(Path("/tmp/frozen/new-event.jsonl"),Path("research/new-event.jsonl"))]
        # Pre-drain set is intentionally NOT used in the post-drain helper.
        with patch.object(m,"safe_tree_items",side_effect=[new,new]) as walk,patch.object(m,"reserve_bytes",return_value=123) as reserve:
            actual=m.quiescent_checkpoint_rows()
        self.assertEqual(actual,new)
        self.assertEqual(walk.call_count,2)
        reserve.assert_called_once_with(new)

    def test_changes_inside_quiet_window_abort(self):
        m=mod()
        a=[(Path("/tmp/s/a"),Path("research/a"))]
        b=a+[(Path("/tmp/s/b"),Path("research/b"))]
        with patch.object(m,"safe_tree_items",side_effect=[a,b]),patch.object(m,"reserve_bytes",return_value=2):
            with self.assertRaisesRegex(RuntimeError,"STATE_STRUCTURE_CHANGED_DURING_QUIESCENT_WINDOW"):
                m.quiescent_checkpoint_rows()

    def test_capacity_failure_still_aborts_before_copy(self):
        m=mod()
        a=[(Path("/tmp/s/a"),Path("research/a"))]
        with patch.object(m,"safe_tree_items",return_value=a) as rows,patch.object(m,"reserve_bytes",side_effect=RuntimeError("INSUFFICIENT_RESTORE_CAPACITY")):
            with self.assertRaisesRegex(RuntimeError,"INSUFFICIENT_RESTORE_CAPACITY"):
                m.quiescent_checkpoint_rows()
        rows.assert_called_once()

    def test_source_preserves_preflight_then_postdrain_checks(self):
        source=SCRIPT.read_text()
        self.assertIn("pre_drain_entries = safe_tree_items()",source)
        self.assertIn("reserve_bytes(pre_drain_entries)",source)
        self.assertIn("entries = quiescent_checkpoint_rows()",source)
        self.assertIn("matches, inaccessible = writable_scope_fds(targets)",source)
        self.assertLess(source.index("matches, inaccessible = writable_scope_fds(targets)"),source.index("entries = quiescent_checkpoint_rows()"))
        self.assertIn("assert_no_uncontrolled_spot_timers()",source)
        self.assertIn('"spot-v4-macro-daily-0700-v1.timer"',source)

if __name__=="__main__":
    unittest.main()
