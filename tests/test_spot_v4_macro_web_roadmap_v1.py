"""Focused read-model tests: weekly forecast immutable and M2/M7 causal guards."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from spot_v4_web.macro_roadmap import build_macro_roadmap, _canonical_digest


class MacroRoadmapPresentationTests(unittest.TestCase):
    def setUp(self):
        self.ctx = TemporaryDirectory()
        self.addCleanup(self.ctx.cleanup)
        self.research = Path(self.ctx.name)
        self.root = self.research / "spot_v4_weekly_macro_context_v1"
        (self.root / "baselines").mkdir(parents=True)
        self.base = {
            "schema": "SPOT_V4_MACRO_BASELINE_V1",
            "baseline_id": "MW-2026-W43-PRE_RELEASE-TEST",
            "week_id": "2026-10-19/2026-10-25",
            "valid_from": "2026-10-19T00:00:00+07:00",
            "valid_until": "2026-10-26T00:00:00+07:00",
            "generated_at": "2026-10-18T16:00:00+00:00",
            "macro_confidence": "LOW",
            "authority": {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"},
            "scheduled_events": [{
                "event_id": "NAHB-HMI-2026-10-19",
                "event_name": "NAHB Index", "release_time_wib": "2026-10-19T21:00:00+07:00",
                "scheduled_at_utc": "2026-10-19T14:00:00Z"}],
            "forecast_actual_ranges": [{"event_id":"NAHB-HMI-2026-10-19",
                                        "low":30,"high":33,"point_forecast":31}],
            "surprise_scenarios": [],
            "daily_paths": {"MON_TO_TUE":[{"base":"Wait macro","bull":"Breakout","bear":"Breakdown"}]},
            "btc_path": {"base":["range"],"bull":["breakout"],"bear":["breakdown"]},
        }
        self.base["content_hash"] = _canonical_digest(self.base)
        self._write("baselines/"+self.base["baseline_id"]+".json", self.base)
        self._write("macro_baseline_active.json", {
            "baseline_id": self.base["baseline_id"], "week_id": self.base["week_id"],
            "content_hash": self.base["content_hash"],
        })
        self.when = datetime(2026,10,19,15,tzinfo=timezone.utc)

    def _write(self, name, payload):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, sort_keys=True))

    def test_initial_forecast_before_actual(self):
        result = build_macro_roadmap(self.research, now=self.when)
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["events"][0]["forecast"]["low"], 30)
        self.assertEqual(result["events"][0]["correction"]["status"], "WAIT_OFFICIAL")
        self.assertEqual(result["revision_status"], "NONE_FOR_CURRENT_WEEK")
        self.assertEqual(result["execution_effect"], "NONE")

    def test_only_same_baseline_verified_official_actual(self):
        event = {
            "schema":"SPOT_V4_MACRO_EVENT_STATE_V1",
            "event_id":"NAHB-HMI-2026-10-19",
            "baseline_id": self.base["baseline_id"],
            "baseline_content_hash": self.base["content_hash"],
            "actual":32,"actual_verified":True,
            "observed_at":"2026-10-19T14:30:00Z",
            "actual_source":{"source_type":"OFFICIAL_PUBLISHER",
                             "publisher":"NAHB", "reference":"https://www.nahb.org/"},
            "decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE",
        }
        event["content_hash"]=_canonical_digest(event)
        path="events/NAHB-HMI-2026-10-19/latest.json"
        self._write(path,event)
        got=build_macro_roadmap(self.research,now=self.when)
        self.assertEqual(got["events"][0]["correction"]["actual"],32)
        self.assertEqual(got["events"][0]["forecast"]["point_forecast"],31)
        event["baseline_id"]="MW-2026-W42-OTHER"
        event["content_hash"]=_canonical_digest(event)
        self._write(path,event)
        self.assertIsNone(build_macro_roadmap(self.research,now=self.when)["events"][0]["correction"]["actual"])

    def test_wrong_week_revision_is_not_current(self):
        self._write("macro_revision_active.json",{
            "revision_id":"MW-2026-W41-R1",
            "week_id":"2026-10-05/2026-10-11",
            "baseline_id":"MW-2026-W41-CANARY-v1",
        })
        result=build_macro_roadmap(self.research,now=self.when)
        self.assertIsNone(result["revision"])
        self.assertEqual(result["revision_status"],"NONE_FOR_CURRENT_WEEK")

    def test_tampered_baseline_returns_unavailable(self):
        original=self.base["content_hash"]
        self.base["macro_confidence"]="HIGH"
        self._write("baselines/"+self.base["baseline_id"]+".json",self.base)
        result=build_macro_roadmap(self.research,now=self.when)
        self.assertEqual(result["status"],"UNAVAILABLE")
        self.assertEqual(result["reason"],"MACRO_BASELINE_POINTER_HASH_MISMATCH")
        self.assertEqual(original,self.base["content_hash"])


    def test_high_confidence_never_overrides_partial_source_gate(self):
        self.base["macro_confidence"]="HIGH"
        self.base["completeness"]={
            "calendar":"CALENDAR_PARTIAL",
            "source_gate":"PARTIAL_READY_FOR_REASONING",
            "source_complete":False,
            "consensus":"UNVERIFIED",
        }
        self.base["content_hash"]=_canonical_digest(self.base)
        self._write("baselines/"+self.base["baseline_id"]+".json",self.base)
        self._write("macro_baseline_active.json",{
            "baseline_id":self.base["baseline_id"],"week_id":self.base["week_id"],
            "content_hash":self.base["content_hash"],
        })
        data=build_macro_roadmap(self.research,now=self.when)
        self.assertEqual(data["status"],"PARTIAL")
        self.assertIs(data["baseline"]["source_complete"],False)
        self.assertEqual(data["reason"],"BASELINE_SOURCE_INCOMPLETE_OR_UNATTESTED")
        self.assertEqual(data["baseline"]["completeness"]["calendar"],"CALENDAR_PARTIAL")

    def test_high_confidence_and_missing_source_attestation_fail_closed(self):
        self.base["macro_confidence"]="HIGH"
        self.base["completeness"]={"calendar":"CALENDAR_VERIFIED"}
        self.base["content_hash"]=_canonical_digest(self.base)
        self._write("baselines/"+self.base["baseline_id"]+".json",self.base)
        self._write("macro_baseline_active.json",{
            "baseline_id":self.base["baseline_id"],"week_id":self.base["week_id"],
            "content_hash":self.base["content_hash"],
        })
        result=build_macro_roadmap(self.research,now=self.when)
        self.assertEqual(result["status"],"PARTIAL")
        self.assertIs(result["baseline"]["source_complete"],False)

    def test_explicit_complete_evidence_does_not_upgrade_low_confidence(self):
        self.base["macro_confidence"]="LOW"
        self.base["completeness"]={
            "source_complete":True,"source_gate":"READY_FOR_REASONING",
            "calendar":"CALENDAR_VERIFIED",
            "consensus":"VERIFIED","historical_macro_series":"AVAILABLE",
            "rates_dxy":"AVAILABLE","liquidity":"AVAILABLE",
            "institutional_flow":"AVAILABLE","weekend":"VERIFIED",
            "missing_evidence_hidden":False,
        }
        self.base["content_hash"]=_canonical_digest(self.base)
        self._write("baselines/"+self.base["baseline_id"]+".json",self.base)
        self._write("macro_baseline_active.json",{
            "baseline_id":self.base["baseline_id"],"week_id":self.base["week_id"],
            "content_hash":self.base["content_hash"],
        })
        data=build_macro_roadmap(self.research,now=self.when)
        self.assertEqual(data["status"],"PARTIAL")
        self.assertIs(data["baseline"]["source_complete"],True)
        self.assertIsNone(data["reason"])

    def test_complete_attested_source_high_confidence_available(self):
        self.base["macro_confidence"]="HIGH"
        self.base["completeness"]={
            "source_gate":"READY_FOR_REASONING",
            "calendar":"CALENDAR_VERIFIED",
            "consensus":"VERIFIED","historical_macro_series":"AVAILABLE",
            "rates_dxy":"AVAILABLE","liquidity":"AVAILABLE",
            "institutional_flow":"AVAILABLE","weekend":"VERIFIED",
            "missing_evidence_hidden":False,
        }
        self.base["content_hash"]=_canonical_digest(self.base)
        self._write("baselines/"+self.base["baseline_id"]+".json",self.base)
        self._write("macro_baseline_active.json",{
            "baseline_id":self.base["baseline_id"],"week_id":self.base["week_id"],
            "content_hash":self.base["content_hash"],
        })
        data=build_macro_roadmap(self.research,now=self.when)
        self.assertEqual(data["status"],"AVAILABLE")
        self.assertIs(data["baseline"]["source_complete"],True)
        self.assertEqual(data["execution_effect"],"NONE")



    def test_prerelease_event_scheduled_then_waits_official_after_t0(self):
        before=datetime(2026,10,19,13,55,tzinfo=timezone.utc)
        row=build_macro_roadmap(self.research,now=before)["events"][0]
        self.assertEqual(row["correction"]["status"],"SCHEDULED")
        self.assertIsNone(row["correction"]["actual"])
        self.assertIs(row["correction"]["actual_verified"],False)
        self.assertEqual(row["correction"]["forecast_assessment"]["status"],"WAIT_OFFICIAL")
        after=build_macro_roadmap(self.research,now=self.when)["events"][0]
        self.assertEqual(after["correction"]["status"],"WAIT_OFFICIAL")
        self.assertIsNone(after["correction"]["actual"])

    def test_web_m2_renders_scheduled_distinct_from_wait_official(self):
        import subprocess
        root=Path(__file__).resolve().parents[1]
        code=(root/"spot_v4_web/static/macro.js").read_text()
        beg=code.index("function renderEvents(rows) {")
        end=code.index("function renderDaily(rows) {",beg)
        script=r"""
const assert=require("node:assert/strict");
const holder={children:[],replaceChildren(){this.children=[]},
 appendChild(n){this.children.push(n)}};
const $=key=>key==="macroEventRows"?holder:null;
const document={createElement:tag=>({tag,children:[],textContent:"",
 appendChild(n){this.children.push(n)}})};
const appendText=(parent,tag,txt)=>{
 const node=document.createElement(tag);node.textContent=String(txt??"—");
 parent.appendChild(node);return node;
};
const dateWib=x=>x;
const numberOrDash=x=>String(x??"—");
const fmt=x=>String(x??"—");
const make=status=>[{
 event_id:"FED-FOMC-2026-10-28",
 event_name:"Federal Reserve FOMC Policy Decision",
 release_time_wib:"2026-10-29T01:00:00+07:00",
 forecast:{low:null,high:null,exact_consensus_as_of_unverified:true},
 correction:{status,actual_verified:false,actual:null}
}];
renderEvents(make("SCHEDULED"));
assert.equal(holder.children.length,1);
assert.equal(holder.children[0].children[5].textContent,"BELUM RILIS");
assert.equal(holder.children[0].children[6].children[0].textContent,"BELUM JADWAL RILIS");
renderEvents(make("WAIT_OFFICIAL"));
assert.equal(holder.children[0].children[5].textContent,"WAIT_OFFICIAL");
assert.equal(holder.children[0].children[6].children[0].textContent,"Menunggu hasil terverifikasi");
console.log("M2_SCHEDULED_WAIT_OFFICIAL_UI_PASS");
"""
        subprocess.run(["node","-e",code[beg:end]+"\n"+script],check=True)



if __name__ == "__main__":
    unittest.main()
