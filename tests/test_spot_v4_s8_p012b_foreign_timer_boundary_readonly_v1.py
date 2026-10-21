"""Fixture QA: P0.12B external Spot timer boundary is evidence, never clearance."""
import ast
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

FILE = (Path(__file__).resolve().parents[1] / "scripts/ops"
        / "spot_v4_s8_p012b_foreign_timer_boundary_readonly_v1.py")
sp = importlib.util.spec_from_file_location("s8_external_timers", FILE)
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)


def fixture():
    return {name: {
        "User": policy["user"],
        "ReadWritePaths": policy["writable"],
        "ProtectSystem": "strict", "NoNewPrivileges": "yes",
        "DropInPaths": "", "BindPaths": "", "BindReadOnlyPaths": "",
        "PrivateMounts": "no",
        "timer_active": "active", "timer_enabled": "enabled",
        "fragment_matches": True, "script_matches": True,
        "CapabilityBoundingSet": "cap_sys_admin" if policy["user"] == "root" else "",
        "unit_sha256": policy["unit_sha256"],
        "script_sha256": policy["script_sha256"],
    } for name, policy in m.SERVICES.items()}


class ForeignTimerAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.include = self.base / "included"; self.include.mkdir()
        self.foreign = self.base / "foreign"; self.foreign.mkdir()
        self.roots = (str(self.include),)

    def test_four_boundaries_hypothetically_disjoint_are_still_hold(self):
        with patch.object(m, "classify_write_scope", return_value={
            "path_trusted": True, "overlap": False
        }):
            r = m.evaluate(fixture(), self.roots)
        self.assertEqual(len(r["external_timers"]), 4)
        self.assertTrue(r["all_declared_writable_paths_disjoint"])
        self.assertTrue(r["root_cap_sys_admin_seen"])
        self.assertFalse(r["all_transitive_writers_proven_isolated"])
        self.assertFalse(r["full_checkpoint_authorized"])
        self.assertFalse(r["s8_cutover_authorized"])

    def test_component_aware_nonoverlap(self):
        p = self.base / "included2";p.mkdir()
        self.assertFalse(m._is_overlap(str(self.include), str(p)))
        self.assertTrue(m._is_overlap(str(self.include), str(self.include / "nested")))
        self.assertTrue(m._is_overlap(str(self.include / "nested"), str(self.include)))

    def test_actual_fixture_path_inside_root_blocks(self):
        self.assertEqual(m.classify_write_scope(str(self.include), self.roots)["overlap"], True)
        self.assertEqual(m.classify_write_scope(str(self.foreign), self.roots)["overlap"], False)

    def test_symlink_writable_path_is_untrusted(self):
        link = self.base / "link"; link.symlink_to(self.include)
        self.assertEqual(m.classify_write_scope(str(link), self.roots)["path_trusted"], False)

    def test_missing_writable_path_fails(self):
        self.assertFalse(m.classify_write_scope(str(self.base / "missing"), self.roots)["path_trusted"])

    def test_systemd_writable_scope_drift_blocks(self):
        o=fixture(); first=next(iter(o));o[first]["ReadWritePaths"]=str(self.include)
        with patch.object(m,"classify_write_scope",return_value={"path_trusted":True,"overlap":True}):
            r=m.evaluate(o,self.roots)
        self.assertFalse(r["all_declared_writable_paths_disjoint"])
        self.assertIn("WRITE_PATH_OVERLAP_OR_UNKNOWN",r["external_timers"][first]["issues"])

    def test_unit_source_hash_drift_blocks(self):
        o=fixture();first=next(iter(o));o[first]["fragment_matches"]=False
        with patch.object(m,"classify_write_scope",return_value={"path_trusted":True,"overlap":False}):
            r=m.evaluate(o,self.roots)
        self.assertIn("UNIT_FRAGMENT_NOT_PINNED",r["external_timers"][first]["issues"])

    def test_script_hash_drift_blocks(self):
        o=fixture();first=next(iter(o));o[first]["script_matches"]=False
        with patch.object(m,"classify_write_scope",return_value={"path_trusted":True,"overlap":False}):
            r=m.evaluate(o,self.roots)
        self.assertIn("ENTRYPOINT_UNVERIFIED",r["external_timers"][first]["issues"])

    def test_service_user_drift_blocks(self):
        o=fixture();first=next(iter(o));o[first]["User"]="other"
        with patch.object(m,"classify_write_scope",return_value={"path_trusted":True,"overlap":False}):
            r=m.evaluate(o,self.roots)
        self.assertIn("UNIT_PROPERTY_UNEXPECTED:User",r["external_timers"][first]["issues"])

    def test_unreviewed_bind_or_dropin_blocks(self):
        for field in ("DropInPaths", "BindPaths", "BindReadOnlyPaths"):
            with self.subTest(field=field):
                o=fixture();first=next(iter(o));o[first][field]="/other"
                with patch.object(m,"classify_write_scope",return_value={"path_trusted":True,"overlap":False}):
                    r=m.evaluate(o,self.roots)
                self.assertFalse(r["all_declared_writable_paths_disjoint"])

    def test_timer_inactive_not_mistaken_for_complete_scope(self):
        o=fixture();first=next(iter(o));o[first]["timer_active"]="inactive"
        with patch.object(m,"classify_write_scope",return_value={"path_trusted":True,"overlap":False}):
            r=m.evaluate(o,self.roots)
        self.assertIn("TIMER_STATE_CHANGED",r["external_timers"][first]["issues"])

    def test_sources_exact_31_root_contract(self):
        src=FILE.read_text()
        tree=ast.parse(src)
        self.assertIn("return 4",src)
        self.assertIn("full_checkpoint_authorized",src)
        self.assertIn("s8_cutover_authorized",src)
        for forbidden in ("systemctl stop","systemctl start","systemd-run","requests.post(",
                          "os.replace(", "shutil.rmtree(", "BinancePublicClient("):
            self.assertNotIn(forbidden,src)

    def test_domains_parser_does_not_import_operator(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"operator.py"
            val=tuple("spot_v4_fixture_"+str(i) for i in range(31))
            path.write_text("DOMAINS = "+repr(val)+"\nraise RuntimeError('MUST_NOT_IMPORT')\n")
            self.assertEqual(m._source_domains(path),val)

    def test_non31_scope_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"operator.py"
            path.write_text("DOMAINS = ('spot_v4_one',)\n")
            with self.assertRaises(m.AuditHold):
                m._source_domains(path)


if __name__ == "__main__":
    unittest.main()
