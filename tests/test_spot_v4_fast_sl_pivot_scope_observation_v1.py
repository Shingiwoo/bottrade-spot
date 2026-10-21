"""Causal FAST SL-pivot diagnostics: no API, order, pandas or server mutation."""
from __future__ import annotations
import ast
import hashlib
import math
import os
import unittest
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SOURCE = os.environ.get("SL_PROBE_SOURCE") or (
    Path(__file__).resolve().parents[1] /
    "screener_v33/spot_v4/final_qualification_research_v1.py"
).read_text()
USED = {"_parse_dt", "_float", "_normalized_invalidation_candidate",
        "_invalidation_candidates", "_sl_pivot_scope_observation",
        "_support_safe_invalidation"}
NODES = [n for n in ast.parse(SOURCE).body if isinstance(n, ast.FunctionDef) and n.name in USED]
NS = {"math": math, "datetime": datetime, "UTC": UTC, "Mapping": Mapping,
      "Any": Any, "LANE_INVALIDATION_TIMEFRAMES": {"FAST": ("5m", "15m")}}
exec(compile(ast.Module(body=NODES, type_ignores=[]), "phase6_under_test", "exec"), NS)

def pivot(tf, price, at="2026-10-15T00:00:00Z"):
    return {"timeframe":tf,"anchor":{"price":price,"timeframe":tf,"confirmed_at":at},
            "causal_boundary_verified":True}

def case(entry, stop, p5, p15, p5_time="2026-10-15T00:00:00Z"):
    row = {"side":"LONG","candidate_entry_reference":entry,
           "evaluated_at":"2026-10-16T00:00:00Z",
           "candidate_invalidation":pivot("5m",p5,p5_time),
           "thesis_invalidation_reference":pivot("15m",p15),
           "invalidation_candidates":[pivot("5m",p5,p5_time),pivot("15m",p15)],
           "support_resistance_geometry":{
               "available":True,"causal_boundary_verified":True,
               "nearest_support":{"timeframe":"5m"},
               "structural_invalid_long":entry*.999}}
    return row,pivot("5m",stop)

class TestSlScope(unittest.TestCase):
    def assert_case(self, entry, stop, p5, p15, five, fifteen):
        row,selected=case(entry,stop,p5,p15)
        new,selection=NS["_support_safe_invalidation"](row,lane="FAST",selected=selected,selection={})
        self.assertEqual(new["anchor"]["price"],stop)
        self.assertEqual(selection["support_safe_status"],"SAFE_OUTSIDE_BUFFERED_ZONE")
        self.assertNotIn("sl_pivot_scope_observation",selection)
        got=NS["_sl_pivot_scope_observation"](row,new)
        self.assertEqual(got["execution_pivot_relation"],five)
        self.assertEqual(got["thesis_pivot_relation"],fifteen)
        self.assertFalse(got["used_for_decision"])
        self.assertEqual(got["stop_widening"],"FORBIDDEN")
    def test_amp(self):
        self.assert_case(.000673,.000655,.000655,.000655,"UNBUFFERED_SWING_TOUCH","ON_THESIS_PIVOT")
    def test_edu(self):
        self.assert_case(.0754,.0743,.0743,.0736,"UNBUFFERED_SWING_TOUCH","MICRO_ONLY_ABOVE_THESIS")
    def test_gmx_positive(self):
        self.assert_case(8.22,8.15004,8.17,8.13,"BELOW_EXECUTION_PIVOT","MICRO_ONLY_ABOVE_THESIS")
    def test_gtc_buffered_negative(self):
        self.assert_case(.19712,.19483469,.19553,.19553,"BELOW_EXECUTION_PIVOT","BELOW_THESIS_PIVOT")
    def test_future_pivot_rejected(self):
        row,stop=case(1.,.9,.9,.8,"2026-10-17T00:00:00Z")
        self.assertEqual(NS["_sl_pivot_scope_observation"](row,stop)["execution_pivot_relation"],"UNKNOWN")
    def test_missing_pivots_unknown(self):
        row,stop=case(1.,.9,.9,.8)
        row["invalidation_candidates"]=[]
        row["candidate_invalidation"]=None
        row["thesis_invalidation_reference"]=None
        self.assertEqual(NS["_sl_pivot_scope_observation"](row,stop)["status"],"UNKNOWN_CAUSAL_PIVOT")
    def test_reselection_reobserved(self):
        row,stop=case(1.,.98,.98,.95)
        row["support_resistance_geometry"]["structural_invalid_long"]=.97
        new,sel=NS["_support_safe_invalidation"](row,lane="FAST",selected=stop,selection={})
        self.assertEqual(new["anchor"]["price"],.97)
        self.assertTrue(sel["support_safe_reselection"])
        self.assertNotIn("sl_pivot_scope_observation",sel)
        self.assertEqual(NS["_sl_pivot_scope_observation"](row,new)["execution_pivot_relation"],"BELOW_EXECUTION_PIVOT")
    def test_stop_selector_matches_frozen_original_ast(self):
        # Protect original canonical stop choice, risk and plan-hash inputs.
        fn=next(n for n in ast.parse(SOURCE).body
                if isinstance(n,ast.FunctionDef) and n.name=="_support_safe_invalidation")
        self.assertEqual(
            hashlib.sha256(ast.dump(fn).encode()).hexdigest(),
            "4b46465e8151c5db92d86e96725fb3dae3141fdb92d2233f411b1ccdb2cbd6c2"
        )

    def test_phase6_diagnostic_outside_selection(self):
        fn=next(n for n in ast.parse(SOURCE).body
                if isinstance(n,ast.FunctionDef) and n.name=="_classify")
        fields=[n.slice.value for n in ast.walk(fn)
                if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name)
                and n.value.id=="base" and isinstance(n.slice,ast.Constant)]
        self.assertIn("sl_pivot_scope_observation",fields)
        row,stop=case(1.,.9,.9,.8)
        _,selection=NS["_support_safe_invalidation"](
            row,lane="FAST",selected=stop,selection={}
        )
        self.assertNotIn("sl_pivot_scope_observation",selection)

    def test_phase7_and_ready_consumer_do_not_forward_observation(self):
        root=Path(__file__).resolve().parents[1]
        for filename in ("final_target_exit_plan_research_v1.py",
                         "canonical_bs_plan_ready_v1.py"):
            key=("SL_PHASE7_SOURCE" if filename.startswith("final_target")
                 else "SL_PHASE8_SOURCE")
            text=os.environ.get(key) or (root/"screener_v33/spot_v4"/filename).read_text()
            self.assertNotIn("sl_pivot_scope_observation",text)

    def test_no_long(self):
        row,stop=case(1.,.9,.9,.8)
        row["side"]="SHORT"
        self.assertEqual(NS["_sl_pivot_scope_observation"](row,stop)["status"],"NOT_APPLICABLE")

if __name__ == "__main__":
    unittest.main()
