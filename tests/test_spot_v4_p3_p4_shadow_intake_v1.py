from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = Path(__file__).resolve().parents[1] / "research" / "spot_v4_p3_p4_shadow_intake_v1.py"
spec = importlib.util.spec_from_file_location("p4_intake", MODULE_PATH)
assert spec and spec.loader
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def p3_base(routes):
    return {
        "model": m.P3_MODEL, "source_integrity": "PASS", "execution_effect": "NONE",
        "ready_allowed": False, "p4_shadow_only": True, "selection_uses_outcome": False,
        "historical_structure_reconstruction": False, "production_mutation": False,
        "strategy_mutation": False, "ready_mutation": False, "paper_execution_mutation": False,
        "telegram_mutation": False, "live_order_change": False, "observed_at": "2026-09-11T01:00:00Z",
        "gate_sha256": "gate-1", "route_count": len(routes),
        "p4_shadow_eligible_count": sum(1 for r in routes if r.get("p4_shadow_eligible") is True), "routes": routes,
    }


def route(*, lane="FAST", cell="FAST_MOMENTUM", eligible=True):
    return {
        "symbol": "ABCUSDT", "detection_id": "DET-1", "signal_id": "MSP-1", "primary_cell": cell,
        "primary_lane": lane, "primary_strategy": cell.split("_", 1)[1] if "_" in cell else "MOMENTUM",
        "p2_promotable": eligible, "ready_allowed": False, "execution_effect": "NONE",
        "state": m.P3_PASS_STATE if eligible else "BLOCKED_BY_P2_ARBITRATION",
        "p4_shadow_eligible": eligible, "provenance_sha256": "prov-1" if eligible else None,
    }


def planner(*, lane="FAST", cell="FAST_MOMENTUM", evidence_missing=None):
    missing = [] if evidence_missing is None else list(evidence_missing)
    state = "WAIT_ENTRY" if not missing else "EVIDENCE_MISSING"
    return {
        "model": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1", "schema_version": "1.0.0", "execution_effect": "NONE",
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "telegram_mutation": False, "live_order_change": False, "selection_uses_outcome": False,
        "current_generation_id": "DET-1", "symbol": "ABCUSDT", "matrix_cell": cell, "lane": lane,
        "entry_plan_id": "EPL-1", "entry_plan_state": state, "status": state, "entry_type": "CURRENT_PRICE",
        "evidence_missing": missing, "plan_sha256": "plan-1",
    }


def timing(*, lane="FAST", provenance_sha="prov-1"):
    return {
        "model": m.TIMING_MODEL, "schema_version": "1.0.0", "execution_effect": "NONE",
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False,
        "selection_uses_outcome": False,
        "identity": {"detection_id": "DET-1", "signal_id": "MSP-1", "symbol": "ABCUSDT"},
        "lane": lane, "provenance_sha256": provenance_sha, "shadow_sha256": "shadow-1",
        "alternative": {"state": "ENTRY_WINDOW_OPEN", "candidate_entry_at": "2026-09-11T00:15:00Z",
                        "candidate_entry_price": 1.0, "candidate_entry_source": "STRUCTURE_PROVENANCE_5M"},
    }


def swing_timing(*, state="SWING_TIMING_ENTRY_WINDOW_OPEN", reviewable=True, provenance_sha="prov-1"):
    return {
        "model": m.SWING_TIMING_MODEL, "schema_version": "1.0.0", "integrity": "PASS", "execution_effect": "NONE",
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False,
        "selection_uses_outcome": False, "historical_structure_reconstruction": False, "market_fetch": False,
        "ready_allowed": False, "adapter_sha256": "adapter-1",
        "routes": [{
            "symbol": "ABCUSDT", "detection_id": "DET-1", "signal_id": "MSP-1", "primary_cell": "SWING_MOMENTUM",
            "primary_lane": "SWING", "p3_provenance_sha256": provenance_sha, "execution_effect": "NONE",
            "ready_allowed": False, "state": state, "swing_timing_reviewable": reviewable,
            "candidate_entry": {"candidate_entry_at": "2026-09-11T01:20:00Z", "candidate_entry_price": 1.0},
            "htf_context": {"mode": "POINT_IN_TIME_CONTEXT_ONLY_NO_NATIVE_1H4H_STRUCTURE"},
            "structure_15m": {"owner_tf": "15m"}
        }]
    }


def write_json(path: Path, payload):
    import json
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class IntakeTests(unittest.TestCase):
    def run_case(self, p3, *, planner_payload=None, timing_payload=None, swing_timing_payload=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); planner_root = root / "planner"; timing_root = root / "timing"
            if planner_payload is not None:
                rr = p3["routes"][0]
                write_json(planner_root / "plan_attempts" / f"{rr['detection_id']}__{rr['primary_cell']}.json", planner_payload)
            if timing_payload is not None:
                rr = p3["routes"][0]
                write_json(timing_root / "pairs" / f"{rr['signal_id']}.json", timing_payload)
            return m.run_intake(p3, planner_root=planner_root, timing_root=timing_root, swing_timing_payload=swing_timing_payload, observed_at="2026-09-11T02:00:00Z")

    def test_upstream_blocked_is_not_admitted(self):
        out = self.run_case(p3_base([route(eligible=False)]))
        self.assertEqual(out["integrity"], "PASS"); self.assertEqual(out["p4_intake_accepted_count"], 0)
        self.assertEqual(out["routes"][0]["state"], "UPSTREAM_BLOCKED")

    def test_eligible_fast_exact_join_becomes_reviewable(self):
        out = self.run_case(p3_base([route()]), planner_payload=planner(), timing_payload=timing())
        self.assertEqual(out["integrity"], "PASS"); self.assertEqual(out["p4_intake_accepted_count"], 1)
        self.assertEqual(out["p4_reviewable_count"], 1); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_REVIEWABLE")
        self.assertFalse(out["canonical_ready_eligible"]); self.assertFalse(out["ready_allowed"])

    def test_missing_planner_waits_without_integrity_failure(self):
        out = self.run_case(p3_base([route()]))
        self.assertEqual(out["integrity"], "PASS"); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_WAIT_PLANNER_ARTIFACT")
        self.assertEqual(out["p4_intake_accepted_count"], 1); self.assertEqual(out["p4_reviewable_count"], 0)

    def test_planner_evidence_missing_waits(self):
        out = self.run_case(p3_base([route()]), planner_payload=planner(evidence_missing=["TARGET_PROVIDER_EVIDENCE_MISSING"]), timing_payload=timing())
        self.assertEqual(out["integrity"], "PASS"); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE")

    def test_timing_pair_missing_waits(self):
        out = self.run_case(p3_base([route()]), planner_payload=planner())
        self.assertEqual(out["integrity"], "PASS"); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_WAIT_TIMING_PAIR")

    def test_timing_provenance_mismatch_fails_closed(self):
        out = self.run_case(p3_base([route()]), planner_payload=planner(), timing_payload=timing(provenance_sha="other"))
        self.assertEqual(out["integrity"], "FAIL"); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_REJECTED_TIMING_CONTRACT")
        self.assertIn("TIMING_PROVENANCE_SHA256_MISMATCH", out["routes"][0]["errors"])

    def test_planner_identity_mismatch_fails_closed(self):
        bad = planner(); bad["current_generation_id"] = "DET-OTHER"
        out = self.run_case(p3_base([route()]), planner_payload=bad, timing_payload=timing())
        self.assertEqual(out["integrity"], "FAIL"); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_REJECTED_PLANNER_CONTRACT")

    def test_swing_waits_for_separate_timing_adapter(self):
        out = self.run_case(p3_base([route(lane="SWING", cell="SWING_MOMENTUM")]), planner_payload=planner(lane="SWING", cell="SWING_MOMENTUM"))
        self.assertEqual(out["integrity"], "PASS"); self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_WAIT_SWING_TIMING_ADAPTER")
        self.assertEqual(out["p4_reviewable_count"], 0)

    def test_swing_adapter_open_becomes_reviewable(self):
        out = self.run_case(
            p3_base([route(lane="SWING", cell="SWING_MOMENTUM")]),
            planner_payload=planner(lane="SWING", cell="SWING_MOMENTUM"),
            swing_timing_payload=swing_timing(),
        )
        self.assertEqual(out["integrity"], "PASS")
        self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_REVIEWABLE")
        self.assertEqual(out["p4_reviewable_count"], 1)

    def test_swing_adapter_wait_evidence_stays_wait(self):
        out = self.run_case(
            p3_base([route(lane="SWING", cell="SWING_MOMENTUM")]),
            planner_payload=planner(lane="SWING", cell="SWING_MOMENTUM"),
            swing_timing_payload=swing_timing(state="SWING_TIMING_WAIT_15M_STRUCTURE", reviewable=False),
        )
        self.assertEqual(out["integrity"], "PASS")
        self.assertEqual(out["routes"][0]["state"], "P4_SHADOW_INTAKE_WAIT_SWING_TIMING_EVIDENCE")

    def test_swing_adapter_provenance_mismatch_fails_closed(self):
        out = self.run_case(
            p3_base([route(lane="SWING", cell="SWING_MOMENTUM")]),
            planner_payload=planner(lane="SWING", cell="SWING_MOMENTUM"),
            swing_timing_payload=swing_timing(provenance_sha="other"),
        )
        self.assertEqual(out["integrity"], "FAIL")
        self.assertIn("SWING_TIMING_PROVENANCE_SHA256_MISMATCH", out["routes"][0]["errors"])

    def test_unsafe_p3_stops_all_routes(self):
        p3 = p3_base([route()]); p3["ready_allowed"] = True
        out = self.run_case(p3, planner_payload=planner(), timing_payload=timing())
        self.assertEqual(out["integrity"], "FAIL"); self.assertEqual(out["route_count"], 0)
        self.assertIn("P3_READY_ALLOWED_UNSAFE", out["integrity_errors"])

    def test_no_cohort_or_watermark_mutation(self):
        out = self.run_case(p3_base([route(eligible=False)]))
        self.assertFalse(out["existing_p4_cohort_mutation"]); self.assertFalse(out["existing_p4_watermark_mutation"])
        self.assertFalse(out["market_fetch"]); self.assertEqual(out["execution_effect"], "NONE")


if __name__ == "__main__":
    unittest.main()