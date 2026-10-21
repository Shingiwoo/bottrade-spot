"""Hermetic native WATCH preapproval rollback inventory tests (no system changes)."""
from __future__ import annotations
from contextlib import ExitStack
import hashlib,json,tempfile
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from unittest import TestCase,main
from unittest.mock import patch

SRC=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_l0_s8_watch_v11_preapproval_runtime_rollback_gate_v1.py"
SPEC=spec_from_file_location("watch_rollback_preapproval_test",SRC)
G=module_from_spec(SPEC);SPEC.loader.exec_module(G)
def digest(x):return hashlib.sha256(x).hexdigest()


class PreapprovalTests(TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.dir=Path(self.temp.name)
  self.data={
   str(G.BRIDGE):b"bridge_v1",
   str(G.WEB_READER):b"reader_v1",
   str(G.ORIGINAL_WATCH):b"watch_v10",
   str(G.VENV_CONFIG):b"include-system-site-packages = false\n",
   str(G.LEDGER):(json.dumps({"schema_version":"1.0.0",
          "single_canonical_owner_preserved":True,
          "receipt_id":"fixture-1","evaluated_at":"2026-10-21T00:00:00Z"})+"\n").encode(),
  }
  self.units={}
  for name,kind in G.UNITS.items():
   d=dict(ActiveState="active",UnitFileState="enabled",User="",NoNewPrivileges="",
    PrivateNetwork="",IPAddressDeny="",RestrictAddressFamilies="",
    FragmentPath="/etc/systemd/system/"+name,DropInPaths="")
   if kind=="disabled":d.update(ActiveState="inactive",UnitFileState="disabled")
   if kind=="writer":d.update(UnitFileState="static",User="root",NoNewPrivileges="yes",
                  PrivateNetwork="no",IPAddressDeny="",RestrictAddressFamilies="~")
   self.units[name]=d
  self.source=dict(files=2958,unchanged=2957,manifest_sha256="a"*64)

 def review(self, *, has_approval=False, source_error=False, candidate=False):
  def get_file(path, *, max_size=G.MAX_LEDGER_BYTES,private=False):
   b=self.data.get(str(path),b"unit")
   return digest(b),b
  with ExitStack() as stack:
   stack.enter_context(patch.object(G,"review_source",return_value=self.source,
             side_effect=ValueError("SOURCE_TAMPER") if source_error else None))
   stack.enter_context(patch.object(G,"approved",return_value=has_approval))
   stack.enter_context(patch.object(G,"_unit",side_effect=lambda n:self.units[n]))
   stack.enter_context(patch.object(G,"_root_file",side_effect=get_file))
   for name,path in (("BRIDGE_SHA",G.BRIDGE),("READER_SHA",G.WEB_READER),
                      ("WRITER_V10_SHA",G.ORIGINAL_WATCH)):
    stack.enter_context(patch.object(G,name,digest(self.data[str(path)])))
   target=self.dir/("exists" if candidate else "absent")
   if candidate:target.mkdir(exist_ok=True)
   stack.enter_context(patch.object(G,"DESTINATION",target))
   stack.enter_context(patch.object(Path,"is_file",return_value=True))
   return G.review()

 def test_actual_like_inventory_os_blocked_and_rollback_unrehearsed(self):
  r=self.review()
  self.assertEqual(r["result"],"HOLD_OS_TRUST_BOUNDARY_AND_UNREHEARSED_ROLLBACK")
  self.assertTrue(r["recovery_inventory_verified"])
  self.assertEqual(r["verified_source_files"],2958)
  self.assertEqual(len(r["os_boundary_blockers"]),3)
  self.assertEqual(len(r["unit_rollback_inventory"]),5)
  self.assertFalse(r["deployment_authorized"])
  self.assertFalse(r["source_stage_executed"])
  self.assertFalse(r["recovery_artifacts"]["original_service_restore_rehearsed"])

 def test_hypothetical_nonroot_isolation_still_rollback_hold(self):
  w=self.units["spot-v4-unified-bs-v1.service"]
  w.update(User="spotv4bs",PrivateNetwork="yes",
           IPAddressDeny="any",RestrictAddressFamilies="AF_UNIX")
  r=self.review()
  self.assertEqual(r["os_boundary_blockers"],[])
  self.assertEqual(r["result"],"HOLD_OS_TRUST_BOUNDARY_AND_UNREHEARSED_ROLLBACK")

 def test_unexpected_source_approval_blocks(self):
  self.assertEqual(self.review(has_approval=True)["blocker_code"],
                   "EXISTING_SOURCE_OPERATOR_APPROVAL_REQUIRES_REVIEW")

 def test_tampered_source_blocks_before_inventory(self):
  r=self.review(source_error=True)
  self.assertFalse(r["source_integrity_verified"])

 def test_active_timer_required(self):
  self.units["spot-v4-unified-bs-v1.timer"]["ActiveState"]="inactive"
  self.assertEqual(self.review()["blocker_code"],"LEGACY_TIMER_NOT_ACTIVE_ENABLED")

 def test_signal_dev_timer_required(self):
  self.units["spot-v4-canonical-signal-dev-paper-v1.timer"]["UnitFileState"]="disabled"
  self.assertEqual(self.review()["blocker_code"],"LEGACY_TIMER_NOT_ACTIVE_ENABLED")

 def test_webanalisa_must_remain_off(self):
  self.units["webanalisa.service"]["ActiveState"]="active"
  self.assertEqual(self.review()["blocker_code"],"WEBANALISA_MUST_REMAIN_OFF")

 def test_bottrade_web_health_in_service(self):
  self.units["fresh-rotation-web.service"]["ActiveState"]="failed"
  self.assertEqual(self.review()["blocker_code"],"BOTTRADE_WEB_RUNTIME_NOT_PRESERVED")

 def test_writer_service_static_unit_required(self):
  self.units["spot-v4-unified-bs-v1.service"]["UnitFileState"]="enabled"
  self.assertEqual(self.review()["blocker_code"],"WRITER_SERVICE_UNIT_FILE_STATE_DRIFT")

 def test_original_ledger_v11_drift_is_hold(self):
  row=dict(schema_version="1.1.0",single_canonical_owner_preserved=True,
           receipt_id="replaced",evaluated_at="today")
  self.data[str(G.LEDGER)]=(json.dumps(row)+"\n").encode()
  self.assertEqual(self.review()["blocker_code"],"LEGACY_NATIVE_WATCH_RECEIPT_CONTRACT_CHANGED")

 def test_original_ledger_owner_not_preserved_is_hold(self):
  row=dict(schema_version="1.0.0",single_canonical_owner_preserved=False,
           receipt_id="replaced",evaluated_at="today")
  self.data[str(G.LEDGER)]=(json.dumps(row)+"\n").encode()
  self.assertEqual(self.review()["blocker_code"],"LEGACY_NATIVE_WATCH_RECEIPT_CONTRACT_CHANGED")

 def test_original_recovery_venv_global_site_packages_blocked(self):
  self.data[str(G.VENV_CONFIG)]=b"include-system-site-packages = true\n"
  self.assertEqual(self.review()["blocker_code"],"ACTIVE_RECOVERY_VENV_LEAKS_GLOBAL_PACKAGES")

 def test_existing_new_release_blocks_no_replacement(self):
  self.assertEqual(self.review(candidate=True)["blocker_code"],
                   "NEW_CANDIDATE_EXISTS_REEVALUATE")

 def test_symlink_ledger_is_untrusted(self):
  target=self.dir/"ledger";target.write_text("data")
  link=self.dir/"link";link.symlink_to(target)
  with self.assertRaises(ValueError):G._root_file(link)

 def test_output_scope_requires_protected_audit_root(self):
  self.assertEqual(G.OUTPUT_ROOT.as_posix(),
                   "/mnt/spot/research/ops_audit_receipts/root")

 def test_disallow_unsupported_systemd_unit(self):
  with self.assertRaisesRegex(ValueError,"UNLISTED_SYSTEMD_UNIT"):
   G._unit("unreviewed.service")

 def test_gate_never_promotes_source_or_executes_rollback(self):
  source=SRC.read_text()
  for forbidden in ("systemctl restart","systemctl stop",
                    "subprocess.run(['pip'","requests.post("):
   self.assertNotIn(forbidden,source)
  self.assertIn('"rollback_executed":False',source)
  self.assertIn('"deployment_authorized":False',source)

if __name__=="__main__":main()
