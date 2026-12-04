"""Static integration guards for native archive writer in EXISTING Opportunity owner."""
import ast
from pathlib import Path
import unittest

SOURCE = Path("scripts/spot_v4_unified_opportunity_v1.py")
HELPER = Path("screener_v33/spot_v4/native_watch_ledger_rotation_v1.py")


class OwnerWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.helper = HELPER.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_native_writer_used_by_original_owner(self):
        imports = [node for node in ast.walk(self.tree)
                   if isinstance(node, ast.ImportFrom)
                   and node.module == "screener_v33.spot_v4.native_watch_ledger_rotation_v1"]
        self.assertEqual(len(imports), 1)
        names = {a.name for a in imports[0].names}
        # R1: the per-cycle owner keeps only the writer entry point and the
        # segment prefix constant; reloading the whole archive is forbidden.
        self.assertEqual(names, {"append_native_receipt", "PREFIX"})
        self.assertNotIn("load_receipt_ids", self.source)

    def test_append_called_only_inside_existing_locked_owner(self):
        writer = next(node for node in ast.walk(self.tree)
                      if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                      and node.name == "_record_stage_receipts")
        calls = [n for n in ast.walk(writer)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
        append_calls = [n for n in calls if n.func.id == "append_native_receipt"]
        self.assertEqual(len(append_calls), 1)
        self.assertEqual(len(append_calls[0].args), 2)
        self.assertEqual([x.id for x in append_calls[0].args], ["root", "watch"])
        self.assertIn("fcntl.flock(lock_fd.fileno(),fcntl.LOCK_EX)", self.source)
        self.assertIn("fcntl.flock(lock_fd.fileno(),fcntl.LOCK_UN)", self.source)

    def test_no_legacy_unbounded_writer_or_override(self):
        self.assertNotIn("raise ValueError(\"NATIVE_LEDGER_MAX_BYTES\")", self.source)
        self.assertNotIn("native_ledger.read_text", self.source)
        self.assertNotIn("os.remove(", self.helper)
        self.assertNotIn("os.unlink(active)", self.helper)
        # Bounded truncation is permitted ONLY to roll back a failed append or
        # to drop an unterminated trailing record. Truncation anywhere else,
        # and any unbounded/whole-file truncation, stays forbidden.
        tree = ast.parse(self.helper)
        bounded = {"_repair_torn_tail", "_restore_size"}
        offenders = [
            node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name not in bounded
            and any(isinstance(call, ast.Attribute)
                    and call.attr in {"ftruncate", "truncate"}
                    for call in ast.walk(node))
        ]
        self.assertEqual(offenders, [])
        self.assertEqual(self.helper.count("os.ftruncate("), 2)

    def test_research_owner_has_no_trade_executor(self):
        forbidden = ("create_order", "order_market_buy", "place_limit_order",
                     "submit_order", "publish_ready", "telegram_send", "execute_trade")
        for name in forbidden:
            self.assertNotIn(name, self.helper)


if __name__ == "__main__":
    unittest.main()
