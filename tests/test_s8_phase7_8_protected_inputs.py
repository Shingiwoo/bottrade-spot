"""S8 Phase 7/8 protected-source binding contract: no subprocess, market, or PAPER activity.

Use AST extraction so these contract tests do not import the live runner.
Full strategy/causal/regression gates are required separately before deployment.
"""
from __future__ import annotations

import ast
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py"
S8_ROOT = Path("/var/lib/bottrade-spot-s8/bs")

STAGES = {
    "_run_lane_parent_thesis_lifecycle_sidecar": "parent_thesis",
    "_run_lane_entry_timing_sidecar": "lane_timing",
    "_run_lane_regime_remaining_move_sidecar": "lane_regime",
    "_run_final_target_exit_plan_sidecar": "target_exit",
    "_run_lane_native_target_exit_sidecar": "lane_native_target_exit",
    "_run_canonical_bs_plan_ready_sidecar": "canonical_plan",
}
REQUIRED = {
    "parent_thesis": {"--generation-state", "--qualification-state", "--evidence-state"},
    "lane_timing": {"--qualification-state", "--evidence-state", "--parent-state"},
    "lane_regime": {"--timing-state", "--market-context-state", "--evidence-state", "--qualification-state"},
    "target_exit": {"--qualification-state", "--evidence-state", "--parent-state", "--timing-state"},
    "lane_native_target_exit": {"--s7-state", "--phase7-state", "--evidence-state"},
    "canonical_plan": {"--target-exit-state", "--qualification-state", "--market-context-state", "--opportunity-state", "--parent-state", "--timing-state", "--authority-state", "--consumer-state"},
}


def _node(name: str, file: Path = RUNNER):
    tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
    matches = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AnnAssign)) and (
        getattr(node, "name", None) == name or isinstance(getattr(node, "target", None), ast.Name) and node.target.id == name
    )]
    assert len(matches) == 1, (name, len(matches))
    return matches[0]


def _binding(selected: bool = True, runtime_root: Path = S8_ROOT):
    nodes = [_node("_S8_PHASE_INPUTS"), _node("_s8_phase_input_args")]
    namespace = {
        "Path": Path,
        "_S8_UNIFIED_CODE_ROOT": Path("/immutable/code") if selected else None,
        "_s8_unified_selection": {"runtime_root": runtime_root},
    }
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), str(RUNNER), "exec"), namespace)
    return namespace["_s8_phase_input_args"], namespace["_S8_PHASE_INPUTS"]


class S8Phase78BindingTest(unittest.TestCase):
    def test_source_is_valid_python(self):
        compile(RUNNER.read_text(encoding="utf-8"), str(RUNNER), "exec")

    def test_stage_bindings_exact_and_inside_bs_root(self):
        bind, mapping = _binding()
        for stage, expected in REQUIRED.items():
            with self.subTest(stage=stage):
                argv = bind(S8_ROOT, stage)
                self.assertEqual(set(argv[::2]), expected)
                self.assertEqual(len(argv), len(expected) * 2)
                self.assertEqual(len(set(argv[::2])), len(expected))
                for filename in argv[1::2]:
                    self.assertTrue(Path(filename).is_relative_to(S8_ROOT))
                    self.assertNotIn("/home/", filename)
                    self.assertNotIn("/paper/", filename)
        self.assertEqual(set(REQUIRED), set(mapping) - {
            "market", "invalidation", "generation", "entry",
            "qualification_evidence", "qualification",
        })

    def test_legacy_mode_returns_no_cli_overrides(self):
        bind, _ = _binding(selected=False)
        for stage in REQUIRED:
            with self.subTest(stage=stage):
                self.assertEqual(bind(Path("/home/coin_screener_v4_0_0_rc1_1"), stage), [])

    def test_wrong_root_rejected(self):
        bind, _ = _binding()
        for root in [Path("/home/coin_screener_v4_0_0_rc1_1"), S8_ROOT / "research", Path("/var/lib/bottrade-spot-s8/paper")]:
            with self.subTest(root=root), self.assertRaisesRegex(RuntimeError, "ROOT_MISMATCH"):
                bind(root, "parent_thesis")

    def test_wrong_trusted_root_rejected(self):
        bind, _ = _binding(runtime_root=Path("/tmp/fake"))
        with self.assertRaisesRegex(RuntimeError, "ROOT_MISMATCH"):
            bind(S8_ROOT, "canonical_plan")

    def test_unknown_stage_rejected(self):
        bind, _ = _binding()
        with self.assertRaisesRegex(RuntimeError, "UNKNOWN_STAGE"):
            bind(S8_ROOT, "made_up_stage")

    def test_each_sidecar_uses_only_its_named_input_binding(self):
        for name, expected in STAGES.items():
            with self.subTest(sidecar=name):
                node = _node(name)
                used = [
                    call.args[1].value for call in ast.walk(node)
                    if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id == "_s8_phase_input_args"
                    and len(call.args) == 2 and isinstance(call.args[1], ast.Constant)
                ]
                self.assertEqual(used, [expected])

    def test_canonical_authority_and_consumer_fail_closed_when_absent(self):
        bind, _ = _binding()
        args = bind(S8_ROOT, "canonical_plan")
        paths = dict(zip(args[::2], args[1::2]))
        self.assertEqual(paths["--authority-state"], str(S8_ROOT / "research/spot_v4_ready_authority_v1/authority.json"))
        self.assertEqual(paths["--consumer-state"], str(S8_ROOT / "research/spot_v4_phase9_consumer_cutover_v1/state.json"))
        self.assertNotIn("/home/coin_screener", " ".join(paths.values()))

    def test_target_optional_evidence_is_not_qualification_evidence(self):
        bind, _ = _binding()
        paths = dict(zip(bind(S8_ROOT, "target_exit")[::2], bind(S8_ROOT, "target_exit")[1::2]))
        self.assertTrue(paths["--evidence-state"].endswith("spot_v4_final_target_exit_inputs_v1/latest.json"))
        self.assertTrue(paths["--qualification-state"].endswith("spot_v4_unified_final_qualification_v1/latest.json"))

    def test_missing_required_json_raises_in_children(self):
        for child in ["spot_v4_lane_parent_thesis_lifecycle_v1.py", "spot_v4_final_target_exit_plan_v1.py"]:
            with self.subTest(child=child):
                file = ROOT / "scripts" / child
                code = _node("_read_json", file=file)
                ns = {"Path": Path, "json": __import__("json"), "Any": object}
                # Postponed child annotations are compiled independently here.
                exec(compile("from __future__ import annotations", "<future>", "exec"), ns)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[code], type_ignores=[])), str(file), "exec"), ns)
                with tempfile.TemporaryDirectory() as tmp:
                    with self.assertRaises(FileNotFoundError):
                        ns["_read_json"](Path(tmp) / "missing.json")


if __name__ == "__main__":
    unittest.main()
