"""No-network hermetic PEP508 metadata graph tests for offline WATCH wheel."""
from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import tempfile
import json
import unittest
from unittest.mock import patch

SOURCE = (Path(__file__).resolve().parents[1] /
          "scripts/ops/spot_v4_l0_s8_watch_v11_wheel_dependency_graph_v1.py")
SPEC = spec_from_file_location("watch_pep508_dependency_gate_tests", SOURCE)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def package(name, requires=(), py=">=3.10", extras=(), version="1.0.0"):
    metadata = (
        f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\n"
        f"Requires-Python: {py}\n" +
        "".join(f"Provides-Extra: {e}\n" for e in extras) +
        "".join(f"Requires-Dist: {req}\n" for req in requires) + "\n"
    )
    return GATE._metadata(metadata.encode(), filename=f"{name}-1.0.0-py3-none-any.whl")


def cohort():
    return {f"pkg{i:02d}": package(f"pkg{i:02d}") for i in range(18)}


class WheelDependencyGraphTests(unittest.TestCase):
    def test_18_default_wheel_packages_have_no_missing_dependencies(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", [
            'pkg01>=1; python_version >= "3.14"',
            'pkg02>=1; python_version < "3.13"',
            'pkg03>=1; sys_platform == "linux"',
            'pkg04>=1; sys_platform == "win32"',
        ])
        graph = GATE.resolve_graph(libs)
        self.assertEqual(graph["wheel_count"], 18)
        self.assertEqual(graph["metadata_requires_dist_declarations"], 4)
        self.assertEqual(graph["active_resolved_edge_count"], 2)
        self.assertEqual(graph["inactive_marker_evaluations"], 2)
        self.assertEqual(graph["target"]["python_full_version"], "3.14.4")
        self.assertEqual(graph["missing_required_packages"], [])
        self.assertEqual(graph["version_conflicts"], [])

    def test_missing_active_dependency_fails(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", ['absent-module>=1; sys_platform == "linux"'])
        with self.assertRaisesRegex(ValueError, "REQUIRED_PACKAGE_ABSENT"):
            GATE.resolve_graph(libs)

    def test_inactive_dependency_can_be_absent(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", ['absent-module>=1; sys_platform == "win32"'])
        self.assertEqual(GATE.resolve_graph(libs)["active_resolved_edge_count"], 0)

    def test_version_conflict_fails_even_if_wheel_exists(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", ["pkg01>=5"])
        with self.assertRaisesRegex(ValueError, "REQUIRED_VERSION_UNSATISFIED"):
            GATE.resolve_graph(libs)

    def test_python_requires_python_incompatible_fails(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", py=">=3.15")
        with self.assertRaisesRegex(ValueError, "REQUIRES_PYTHON_INCOMPATIBLE"):
            GATE.resolve_graph(libs)

    def test_optional_extra_not_activated_implicitly(self):
        libs = cohort()
        libs["pkg00"] = package(
            "pkg00", ['absent-module; extra == "feature"'],
            extras=["feature"]
        )
        graph=GATE.resolve_graph(libs)
        self.assertEqual(graph["active_resolved_edge_count"], 0)

    def test_optional_extra_explicitly_requested_requires_package(self):
        libs = cohort()
        libs["pkg00"] = package(
            "pkg00", ['absent-module; extra == "feature"'],
            extras=["feature"]
        )
        with self.assertRaisesRegex(ValueError, "REQUIRED_PACKAGE_ABSENT"):
            GATE.resolve_graph(libs, initial_extras={"pkg00": {"feature"}})

    def test_transitive_required_extra_propagates_to_provider(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", ["pkg01[feature]>=1"])
        libs["pkg01"] = package(
            "pkg01", ['pkg02>=1; extra == "feature"'], extras=["feature"]
        )
        res = GATE.resolve_graph(libs)
        self.assertEqual(res["active_resolved_edge_count"], 2)
        self.assertEqual(res["requested_optional_extras"], ["pkg01[feature]"])

    def test_undeclared_transitive_extra_rejected(self):
        libs = cohort()
        libs["pkg00"] = package("pkg00", ["pkg01[unknown]>=1"])
        with self.assertRaisesRegex(ValueError, "UNSATISFIED_TRANSITIVE_EXTRA"):
            GATE.resolve_graph(libs)

    def test_undeclared_top_level_extra_rejected(self):
        with self.assertRaisesRegex(ValueError, "UNDECLARED_TOP_LEVEL_EXTRA"):
            GATE.resolve_graph(cohort(),initial_extras={"pkg00":{"bogus"}})

    def test_direct_url_dependency_rejected_before_resolution(self):
        with self.assertRaisesRegex(ValueError, "UNSAFE_OR_INVALID_WHEEL_METADATA"):
            package("pkg00", ["evilpkg @ https://example.com/evil.whl"])

    def test_unpinned_host_kernel_marker_rejected(self):
        with self.assertRaisesRegex(ValueError, "UNSAFE_OR_INVALID_WHEEL_METADATA"):
            package("pkg00", ["pkg01; platform_release == 'custom'"])

    def test_invalid_metadata_requires_dist_rejected(self):
        with self.assertRaises(ValueError):
            package("pkg00", ["??not_a_valid_requirement"])

    def test_duplicate_extras_rejected(self):
        with self.assertRaisesRegex(ValueError, "UNSAFE_OR_INVALID_WHEEL_METADATA"):
            package("pkg00", extras=["FEATURE","feature"])

    def test_fewer_than_18_packages_rejected(self):
        libs=cohort()
        libs.pop("pkg17")
        with self.assertRaisesRegex(ValueError, "WHEEL_METADATA_SET_NOT_18"):
            GATE.resolve_graph(libs)

    def test_plan_sha_mismatch_fails_closed_without_wheel_execution(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)
            plan=p/"plan.json"
            plan.write_text("{}")
            req=p/"req.txt";req.write_text("fake==1 --hash=sha256:"+"a"*64)
            res=GATE.audit(
                installer=p/"installer",installer_sha="a"*64,
                original_lock=p/"original",original_lock_sha="b"*64,
                overlay_manifest=p/"overlay",wheels=p/"wheels",
                install_plan=plan,expected_plan_sha="0"*64,
                hash_requirements=req,expected_hash_requirements_sha="0"*64,
            )
        self.assertEqual(res["result"],"HOLD_WHEEL_PEP508_GRAPH_INTEGRITY_OR_CONSTRAINTS")
        self.assertFalse(res["release_approved"])
        self.assertFalse(res["pip_executed"])

    def test_no_install_network_or_runtime_switch_in_gate(self):
        src=SOURCE.read_text()
        self.assertNotIn("pip install",src)
        self.assertNotIn("subprocess.run(",src)
        self.assertNotIn("systemctl",src)
        self.assertNotIn("requests.get(",src)
        self.assertIn('"deployment_authorized": False',src)


if __name__ == "__main__":
    unittest.main()
