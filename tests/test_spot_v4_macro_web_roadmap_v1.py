"""Focused read-model tests: weekly forecast immutable and M2/M7 causal guards."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from spot_v4_web.macro_roadmap import build_macro_roadmap, _canonical_digest, _forecast_assessment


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
        # Preserve the real M2 immutable identity/source/time contract.
        import hashlib
        event["lifecycle"] = "OFFICIAL_ACTUAL"
        event["actual_status"] = "OFFICIAL_VERIFIED"
        event["actual_source"]["source_id"] = "NAHB-OFFICIAL-TEST"
        event["actual_source"]["retrieved_at"] = "2026-10-19T14:20:00Z"
        scheduled = self.base["scheduled_events"][0]
        details = {"event_name": "NAHB INDEX", "event_category": "",
                   "scheduled_at_utc": scheduled["scheduled_at_utc"],
                   "source_schedule": ""}
        def short_hash(data):
            return hashlib.sha256(json.dumps(
                data, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, default=str).encode()).hexdigest()[:24]
        event["event_identity"] = "MEVT-" + short_hash(details)
        identity = {
            "baseline_id": event["baseline_id"],
            "event_identity": event["event_identity"],
            "observed_at": event["observed_at"],
            "actual_status": event["actual_status"],
            "actual": event["actual"],
            "actual_source_id": event["actual_source"]["source_id"],
        }
        event["event_state_id"] = "MES-" + short_hash(identity)
        event["content_hash"] = _canonical_digest(event)
        path="events/NAHB-HMI-2026-10-19/latest.json"
        self._write("events/NAHB-HMI-2026-10-19/" +
                    event["event_state_id"] + ".json", event)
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


    def test_verified_actual_without_frozen_forecast_cannot_be_scored(self):
        official = {"actual_verified": True, "actual": 42,
                    "source": {"unit": "INDEX"}}
        result = _forecast_assessment(
            {}, official, event_t0="2026-10-28T12:00:00Z")
        self.assertEqual(result["status"], "BELUM_BISA_DINILAI")
        self.assertEqual(result["direction_status"], "BELUM_BISA_DINILAI")
        self.assertEqual(result["range_status"], "BELUM_BISA_DINILAI")

    def test_direction_and_range_independent_causal_scores(self):
        base = {"expected_direction": "UP", "previous": 40,
                "low": 41, "high": 45, "point_forecast": 43,
                "unit": "INDEX",
                "forecast_created_at_utc": "2026-10-27T10:00:00Z"}
        actual = {"actual_verified": True, "actual": 42,
                  "source": {"unit": "INDEX"}}
        t0 = "2026-10-28T12:00:00Z"
        good = _forecast_assessment(base, actual, event_t0=t0)
        self.assertEqual(good["direction_status"], "DIRECTION_MATCH")
        self.assertEqual(good["range_status"], "FORECAST_WITHIN_RANGE")
        self.assertEqual(good["actual_direction"], "UP")
        # Direction correct, range wrong: do not conflate the scores.
        actual["actual"] = 47
        outside = _forecast_assessment(base, actual, event_t0=t0)
        self.assertEqual(outside["direction_status"], "DIRECTION_MATCH")
        self.assertEqual(outside["range_status"], "FORECAST_ABOVE_RANGE")
        # Range correct, direction wrong: independently evaluated.
        base.update({"expected_direction": "DOWN", "previous": 44})
        actual["actual"] = 42
        different = _forecast_assessment(base, actual, event_t0=t0)
        self.assertEqual(different["direction_status"], "DIRECTION_MATCH")
        base["expected_direction"] = "UP"
        wrong = _forecast_assessment(base, actual, event_t0=t0)
        self.assertEqual(wrong["direction_status"], "DIRECTION_MISMATCH")
        self.assertEqual(wrong["range_status"], "FORECAST_WITHIN_RANGE")

    def test_forecast_post_t0_and_missing_source_evidence_fail_closed(self):
        valid = {"expected_direction": "UP", "previous": 40,
                 "low": 41, "high": 45, "unit": "INDEX",
                 "forecast_created_at_utc": "2026-10-28T14:00:00Z"}
        actual = {"actual_verified": True, "actual": 43,
                  "source": {"unit": "INDEX"}}
        after = _forecast_assessment(
            valid, actual, event_t0="2026-10-28T12:00:00Z")
        self.assertEqual(after["direction_status"], "BELUM_BISA_DINILAI")
        self.assertEqual(after["range_status"], "BELUM_BISA_DINILAI")
        valid["forecast_created_at_utc"] = "2026-10-27T14:00:00Z"
        actual["source"]["unit"] = "PERCENT"
        mismatch = _forecast_assessment(
            valid, actual, event_t0="2026-10-28T12:00:00Z")
        self.assertEqual(mismatch["direction_status"], "BELUM_BISA_DINILAI")
        self.assertEqual(mismatch["range_status"], "BELUM_BISA_DINILAI")

    def test_stable_direction_needs_frozen_tolerance(self):
        baseline = {"expected_direction": "FLAT", "previous": 40,
                    "low": 39, "high": 41, "unit": "INDEX",
                    "forecast_created_at_utc": "2026-10-27T10:00:00Z"}
        actual = {"actual_verified": True, "actual": 40.1,
                  "source": {"unit": "INDEX"}}
        without = _forecast_assessment(
            baseline, actual, event_t0="2026-10-28T12:00:00Z")
        self.assertEqual(without["direction_status"], "BELUM_BISA_DINILAI")
        baseline["stability_tolerance"] = 0.2
        with_band = _forecast_assessment(
            baseline, actual, event_t0="2026-10-28T12:00:00Z")
        self.assertEqual(with_band["direction_status"], "DIRECTION_MATCH")

    def test_web_direction_and_separate_accuracy_render(self):
        import subprocess
        source = (Path(__file__).resolve().parents[1] /
                  "spot_v4_web/static/macro.js").read_text()
        beg = source.index("function renderEvents(rows) {")
        end = source.index("function renderDaily(rows) {", beg)
        script = r"""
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
renderEvents([{event_id:"TEST",event_name:"Example",release_time_wib:"T0",
 forecast:{expected_direction:"UP",previous:40,low:41,high:45,
   confidence:"MEDIUM",unit:"INDEX",exact_consensus_as_of_unverified:true},
 correction:{actual_verified:true,actual:42,status:"OFFICIAL_ACTUAL",
   forecast_assessment:{direction_status:"DIRECTION_MATCH",
     range_status:"FORECAST_WITHIN_RANGE",status:"FORECAST_WITHIN_RANGE",
     actual_direction:"UP"}}}]);
const cells=holder.children[0].children;
assert.equal(cells[4].children[0].textContent,"NAIK");
assert.match(cells[6].children.map(x=>x.textContent).join(" " ),/Akurasi arah: SESUAI/);
assert.match(cells[6].children.map(x=>x.textContent).join(" " ),/Akurasi rentang: SESUAI/);
renderEvents([{event_id:"W44",event_name:"Empty freeze",release_time_wib:"T0",
 forecast:{low:null,high:null},correction:{status:"OFFICIAL_ACTUAL",
 actual_verified:true,actual:42,
 forecast_assessment:{direction_status:"BELUM_BISA_DINILAI",
 range_status:"BELUM_BISA_DINILAI",status:"BELUM_BISA_DINILAI"}}}]);
const empty=holder.children[0].children;
assert.equal(empty[4].children[0].textContent,"ARAH BELUM TERSEDIA");
assert.match(empty[6].children.map(x=>x.textContent).join(" " ),/BELUM BISA DINILAI/);
console.log("MACRO_DIRECTION_RANGE_UI_PASS");
"""
        subprocess.run(["node", "-e", source[beg:end] + "\n" + script],
                       check=True)



    def test_btc_base_direction_is_rendered_without_guessing(self):
        js = (Path(__file__).resolve().parents[1] /
              "spot_v4_web/static/macro.js").read_text()
        self.assertIn('base.base_direction', js)
        self.assertIn('"Arah BASE: " + baseDirection', js)
        self.assertIn('|| "UNAVAILABLE"', js)



if __name__ == "__main__":
    unittest.main()
