import importlib.util,json,pathlib,tempfile,unittest
p=pathlib.Path("scripts/ops/spot_v4_l3_integrity_preflight_readonly_20261020.py")
spec=importlib.util.spec_from_file_location("stageaudit",p)
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

class TestL3Integrity(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.stage=self.root/audit.STAGE;self.native=self.root/audit.NATIVE
        self.diag=self.root/audit.DIAG
        self.diagnostic()
    def diagnostic(self, status="PASS_RESEARCH_STAGE_RECEIPT_CYCLE",reason=None):
        self.diag.write_text(json.dumps({"model":"SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1",
            "status":status,"reason":reason,"checked":1,"receipts_appended":1}))
    def add(self,path,row):
        x=dict(row);x["receipt_id"]=audit.digest(row)
        with path.open("a") as f:f.write(json.dumps(x)+"\n")
        path.chmod(0o600)
        return x
    def init(self):
        a=self.add(self.stage,{"model":"SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1",
           "status":"PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY","stage":"PRE_GAINER",
           "previous_stage":"UNAVAILABLE","previous_receipt_id":None,
           "symbol":"TESTUSDT","opportunity_id":"UO-x","episode_index":1,
           "source_close_time":"2026-10-20T00:59:59Z"})
        self.add(self.native,{"pattern_label":"DOUBLE_BOTTOM","timeframe":"1h"})
        return a
    def test_good_integrity_not_readiness(self):
        self.init();v=audit.inspect(self.root)
        self.assertEqual(v["status"],"READ_ONLY_INTEGRITY_PASS")
        self.assertFalse(v["per_lane_lifecycle_verified"])
        self.assertFalse(v["ready_mutation"])
    def test_two_stage_history(self):
        a=self.init();b=dict(a);b.pop("receipt_id")
        b.update({"stage":"EARLY_IGNITION","previous_stage":"PRE_GAINER",
            "previous_receipt_id":a["receipt_id"],"source_close_time":"2026-10-20T01:59:59Z",
            "context_snapshot_rollover_verified":True})
        self.add(self.stage,b);x=audit.inspect(self.root)
        self.assertEqual(x["stage_ledger"]["transitions"],1)
        self.assertEqual(x["stage_ledger"]["rollovers"],1)
    def test_duplicate_hash(self):
        a=self.init()
        with self.stage.open("a") as f:f.write(json.dumps(a)+"\n")
        self.assertEqual(audit.inspect(self.root)["stage_ledger"]["status"],"INVALID")
    def test_stage_tamper(self):
        self.init();r=json.loads(self.stage.read_text().splitlines()[0])
        r["stage"]="ACTIVE_MOVER";self.stage.write_text(json.dumps(r)+"\n")
        self.assertEqual(audit.inspect(self.root)["status"],"HOLD")
    def test_native_tamper(self):
        self.init();r=json.loads(self.native.read_text().splitlines()[0])
        r["pattern_label"]="DOUBLE_TOP";self.native.write_text(json.dumps(r)+"\n")
        self.assertIn("NATIVE_LEDGER_CORRUPT_OR_INCONSISTENT",audit.inspect(self.root)["reasons"])
    def test_missing_native(self):
        self.init();self.native.unlink()
        self.assertIn("NATIVE_LEDGER_NOT_FOUND",audit.inspect(self.root)["reasons"])
    def test_native_above_owner_size(self):
        self.init()
        with self.native.open("ab") as f:f.truncate(audit.MAX_BYTES+1)
        self.assertEqual(audit.inspect(self.root)["pattern_lane_ledger"]["reason"],"OWNER_SIZE_LIMIT_EXCEEDED")
    def test_native_capacity_warning_without_corruption(self):
        self.init()
        self.native.unlink()
        self.add(self.native,{"pattern_label":"DOUBLE_BOTTOM","timeframe":"1h","padding":"X"*4000})
        previous=audit.MAX_BYTES
        previous_rotation=audit.native_archive.MAX_BYTES
        try:
            audit.MAX_BYTES=self.native.stat().st_size+100
            audit.native_archive.MAX_BYTES=audit.MAX_BYTES
            result=audit.inspect(self.root)
            self.assertEqual(result["stage_ledger"]["status"],"VERIFIED")
            self.assertEqual(result["pattern_lane_ledger"]["status"],"VERIFIED")
            self.assertIn("NATIVE_REMAINING_SPACE_BELOW_ALL_PREVIOUS_RECEIPTS",result["reasons"])
        finally:
            audit.MAX_BYTES=previous
            audit.native_archive.MAX_BYTES=previous_rotation
    def test_normal_writer_status_is_accepted(self):
        self.init()
        result=audit.inspect(self.root)
        self.assertEqual(result["status"],"READ_ONLY_INTEGRITY_PASS")
    def test_status_fail_despite_good_ledgers(self):
        self.init();self.diagnostic("WAIT_SOURCE_PROVENANCE","EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED")
        v=audit.inspect(self.root)
        self.assertEqual(v["stage_ledger"]["status"],"VERIFIED")
        self.assertIn("CYCLE_EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED",v["reasons"])
    def test_episode_mismatch(self):
        a=self.init();b=dict(a);b.pop("receipt_id")
        b.update({"stage":"EARLY_IGNITION","previous_stage":"PRE_GAINER","episode_index":2,
                  "previous_receipt_id":a["receipt_id"],"source_close_time":"2026-10-20T01:59:59Z"})
        self.add(self.stage,b)
        self.assertEqual(audit.inspect(self.root)["stage_ledger"]["status"],"INVALID")
    def test_broken_stage_link(self):
        a=self.init();b=dict(a);b.pop("receipt_id")
        b.update({"stage":"EARLY_IGNITION","previous_stage":"HEALTHY_PULLBACK",
                  "previous_receipt_id":a["receipt_id"],"source_close_time":"2026-10-20T01:59:59Z"})
        self.add(self.stage,b)
        self.assertEqual(audit.inspect(self.root)["stage_ledger"]["status"],"INVALID")
    def test_taxonomy_counts(self):
        self.assertEqual(len(audit.STAGES),8);self.assertEqual(len(audit.PATTERNS),14)
    def test_root_symlink_refusal(self):
        link=self.root/"link";link.symlink_to(self.root,target_is_directory=True)
        self.assertEqual(audit.inspect(link)["reasons"],["UNTRUSTED_OWNER_ROOT"])

if __name__=="__main__":unittest.main()
