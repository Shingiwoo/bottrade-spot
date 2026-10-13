"""P0 fail-closed cohort provenance; tests use only temporary synthetic data."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_p0_s8_funnel_forensic_readonly_20261013.py"


def load():
    spec = importlib.util.spec_from_file_location("s8_p0_funnel", SOURCE)
    assert spec and spec.loader
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def states():
    a = "2026-10-13T01:36:00Z"
    def body(rows):
        return {"model": "TEST_SOURCE_V1", "evaluated_at": a, "contexts": rows}
    def row(oid, gen, status, field):
        return {"opportunity_id": oid, "market_context_id": "M1",
                "generation_id": gen, field: status, "reason_codes": []}
    x = {
        "phase4": body([
            {"opportunity_id": "PRIVATE_O1", "market_context_id": "M1",
             "generation": {"generation_id": "PRIVATE_G1"}, "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"},
            {"opportunity_id": "PRIVATE_O2", "market_context_id": "M1",
             "generation": None, "lifecycle_state": "WAIT_RETEST_CANDIDATE"},
        ]),
        "phase5": body([
            row("PRIVATE_O1", "PRIVATE_G1", "ENTRYABLE_RESEARCH_CANDIDATE", "entry_policy_status"),
            row("PRIVATE_O2", None, "WAIT_RETEST", "entry_policy_status"),
        ]),
        "lane_evidence": body([
            {**row("PRIVATE_O1", "PRIVATE_G1", "WAIT_STRATEGY_PROFILE", "evidence_status"),
             "reason_codes": ["NO_REVIEWABLE_MATCH"],
             "matched_cells": [], "reviewable_matches": [],
             "lane_conversion_diagnostics": {"reviewable_unmatched_reasons": {"FAST_MOMENTUM":["NEEDS_CONFIRMED_CLOSE"]}}},
        ]),
        "phase6": body([
            row("PRIVATE_O1", "PRIVATE_G1", "WAIT_LANE_EVIDENCE", "qualification_status"),
            row("PRIVATE_O2", None, "WAIT_ENTRY_POLICY", "qualification_status"),
        ]),
        "phase7": body([
            row("PRIVATE_O1", "PRIVATE_G1", "WAIT_FINAL_QUALIFICATION", "target_exit_status"),
            row("PRIVATE_O2", None, "WAIT_FINAL_QUALIFICATION", "target_exit_status"),
        ]),
        "phase8": body([
            row("PRIVATE_O1", "PRIVATE_G1", "WAIT_TARGET_EXIT_PLAN", "plan_status"),
            row("PRIVATE_O2", None, "WAIT_TARGET_EXIT_PLAN", "plan_status"),
        ])
    }
    x["phase4"]["model"] = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
    x["phase5"]["model"] = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
    x["lane_evidence"]["model"] = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"
    x["phase6"]["model"] = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
    x["phase7"]["model"] = "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1"
    x["phase8"]["model"] = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
    return x


class P0Funnel(unittest.TestCase):
    def test_exact_aggregate_and_no_private_ids(self):
        m = load()
        out = m.summarize(states())
        self.assertEqual(out["funnel"]["phase4_total"], 2)
        self.assertEqual(out["funnel"]["phase4_has_generation"], 1)
        self.assertEqual(out["funnel"]["phase4_missing_generation"], 1)
        self.assertEqual(out["funnel"]["phase5_entryable"], 1)
        self.assertEqual(out["funnel"]["phase6_qualified"], 0)
        self.assertEqual(out["funnel"]["lane_no_reviewable_match"], 1)
        self.assertEqual(out["funnel"]["lane_no_reviewable_diagnostics"]["MATCHED_ZERO_AFTER_INGRESS"], 1)
        raw = json.dumps(out)
        for secret in ("PRIVATE_O1", "PRIVATE_O2", "PRIVATE_G1", "M1", "NEEDS_CONFIRMED_CLOSE"):
            self.assertNotIn(secret, raw)
        self.assertFalse(out["ready_authority_changed"])
        self.assertFalse(out["raw_symbol_or_ids_exported"])

    def test_wrong_generation_only_reports_provenance_error(self):
        m = load()
        x = states()
        x["phase6"]["contexts"][0]["generation_id"] = "FUTURE_OR_WRONG"
        out = m.summarize(x)
        self.assertEqual(out["identity_check_counts"]["phase5_to_phase6_generation_mismatch"], 1)
        self.assertEqual(out["funnel"]["phase6_qualified"], 0)

    def test_wrong_market_context_reports_mismatch(self):
        m = load()
        x = states()
        x["lane_evidence"]["contexts"][0]["market_context_id"] = "FUTURE_CONTEXT"
        self.assertEqual(m.summarize(x)["identity_check_counts"]["entryable_lane_market_context_mismatch"], 1)

    def test_missing_and_duplicate_cohort_refused(self):
        m = load()
        x = states()
        del x["phase5"]
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_SNAPSHOT"):
            m.summarize(x)
        x = states()
        x["phase4"]["contexts"].append(dict(x["phase4"]["contexts"][0]))
        with self.assertRaisesRegex(ValueError, "DUPLICATE_OPPORTUNITY"):
            m.summarize(x)

    def test_missing_causal_asof_refused(self):
        m = load()
        x = states()
        x["phase5"]["evaluated_at"] = "2027-01-01"
        with self.assertRaisesRegex(ValueError, "MISSING_ASOF"):
            m.summarize(x)

    def test_wrong_model_rejected(self):
        m = load()
        x = states()
        x["lane_evidence"]["model"] = "UNTRUSTED_OWNER"
        with self.assertRaisesRegex(ValueError, "WRONG_MODEL_OR_OWNER"):
            m.summarize(x)

    def test_cross_cycle_future_source_rejected(self):
        m = load()
        x = states()
        x["phase8"]["evaluated_at"] = "2026-10-13T01:39:00Z"
        with self.assertRaisesRegex(ValueError, "CROSS_CYCLE_OR_FUTURE_SOURCE"):
            m.summarize(x)

    def test_no_generation_is_watch_not_created(self):
        m = load()
        out = m.summarize(states())
        self.assertEqual(out["funnel"]["phase4_missing_generation"], 1)
        self.assertEqual(out["phases"]["phase5"]["statuses"]["WAIT_RETEST"], 1)
        self.assertNotIn("ready_registry", out)

    def test_no_root_cannot_open_files(self):
        m = load()
        with patch("os.geteuid", return_value=1001):
            with patch("sys.argv", [str(SOURCE)]):
                with patch.object(m, "_safe_file", side_effect=AssertionError("READ_ATTEMPT")):
                    self.assertEqual(m.main(), 4)

    def test_args_fail_closed(self):
        m = load()
        with patch("sys.argv", [str(SOURCE), "--state-root", "/tmp/private"]):
            with patch("os.geteuid", return_value=0):
                with patch.object(m, "_safe_file", side_effect=AssertionError("READ_ATTEMPT")):
                    self.assertEqual(m.main(), 2)

    def test_safe_file_rejects_symlink(self):
        m = load()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "bs"
            dest = root / "research" / "x"
            dest.mkdir(parents=True)
            p = dest / "latest.json"
            linked = dest / "link.json"
            p.write_text(json.dumps(states()["phase5"]))
            linked.symlink_to(p)
            with patch.object(m, "STATE", root), patch.object(m, "BS_UID", os.getuid()):
                with self.assertRaises(ValueError):
                    m._safe_file(linked)

    def test_t0_missing_vs_failed_matrix_reason_is_aggregate_only(self):
        m = load()
        x = states()
        row = x["lane_evidence"]["contexts"][0]
        row["evidence_as_of"] = "2026-10-13T01:35:00Z"
        row["lane_conversion_diagnostics"] = {
            "policy": "ASOF_LANE_NATIVE_CONVERSION_TRACE_C3",
            "evidence_as_of": row["evidence_as_of"],
            "source_ingress_scope": "NON_FAST_STRENGTH_FULL_MATRIX",
            "all_matched_cells_before_ingress": [],
            "matched_cells_after_ingress": [],
            "suppressed_by_fast_only_ingress": [],
            "reviewable_unmatched_reasons": {
                "FAST_BREAKOUT": ["MISSING:rs_1h_vs_btc_pp",
                                  "FAIL:vs_prev1h_high_pct:>=:-1.5"],
                "MEDIUM_MOMENTUM": ["MISSING:rs_1h_vs_btc_pp"],
            },
            "future_source_read": False, "outcome_source_read": False,
            "canonical_owner_mutation": False, "ready_mutation": False,
        }
        out = m.summarize(x)["lane_t0_detail"]
        self.assertEqual(out["t0_trace_counts"]["EXACT_T0_DIAGNOSTIC_PROVEN"], 1)
        self.assertEqual(out["t0_trace_counts"]["HAS_MISSING_FEATURE_REASON"], 1)
        self.assertEqual(out["t0_trace_counts"]["HAS_FAILED_THRESHOLD_REASON"], 1)
        self.assertEqual(out["matrix_reason_events"]["MISSING_CELL_RULE_EVENTS"], 2)
        self.assertEqual(out["affected_opportunities_by_feature"]["MISSING_rs_1h_vs_btc_pp"], 1)
        self.assertNotIn("PRIVATE", json.dumps(out))
        self.assertNotIn("-1.5", json.dumps(out))

    def test_t0_future_or_provenance_mismatch_not_classified_as_rule(self):
        m = load()
        x = states()
        row = x["lane_evidence"]["contexts"][0]
        row["evidence_as_of"] = "2026-10-13T01:34:20Z"
        row["lane_conversion_diagnostics"] = {
            "policy": "ASOF_LANE_NATIVE_CONVERSION_TRACE_C3",
            "evidence_as_of": "2026-10-13T01:37:00Z",
            "reviewable_unmatched_reasons": {"FAST_PULLBACK": ["MISSING:ema5_hold"]},
            "future_source_read": False, "outcome_source_read": False,
            "canonical_owner_mutation": False, "ready_mutation": False,
        }
        out = m.summarize(x)["lane_t0_detail"]
        self.assertEqual(out["t0_trace_counts"]["INVALID_OR_FUTURE_T0_TIME"], 1)
        self.assertEqual(out["affected_opportunities_by_feature"], {})

    def test_unknown_matrix_reason_never_leaks_dynamic_payload(self):
        m = load()
        x = states()
        row = x["lane_evidence"]["contexts"][0]
        row["evidence_as_of"] = "2026-10-13T01:35:00Z"
        row["lane_conversion_diagnostics"] = {
            "policy": "ASOF_LANE_NATIVE_CONVERSION_TRACE_C3",
            "evidence_as_of": row["evidence_as_of"],
            "reviewable_unmatched_reasons": {
                "FAST_PULLBACK": ["MISSING:ULTRA_SECRET_SYMBOL_OR_KEY"],
            },
            "future_source_read": False, "outcome_source_read": False,
            "canonical_owner_mutation": False, "ready_mutation": False,
        }
        obj = m.summarize(x)["lane_t0_detail"]
        self.assertEqual(obj["matrix_reason_events"]["UNKNOWN_REASON_REDACTED"], 1)
        self.assertNotIn("ULTRA_SECRET", json.dumps(obj))

    def test_reset_15m_truthful_causal_guard(self):
        m = load()
        x = states()
        row = x["lane_evidence"]["contexts"][0]
        row["evidence_status"] = "IDENTITY_EVIDENCE_VERIFIED"
        row["causal_identity_verified"] = True
        q = x["phase6"]["contexts"][0]
        q["qualification_status"] = "WAIT_EXECUTION_READINESS"
        q["reason_codes"] = ["WAIT_15M_STRUCTURE_RESET"]
        q["execution_readiness_gate"] = {
            "state": "WAIT_15M_STRUCTURE_RESET",
            "gate_pass": False, "causal_boundary_verified": True,
        }
        out = m.summarize(x)["lane_t0_detail"]
        self.assertEqual(out["structure_reset_rows"], 1)
        self.assertEqual(out["structure_reset_guard"]["EXACT_VERIFIED_LANE"], 1)
        self.assertEqual(out["structure_reset_guard"]["GUARD_STATE_RESET"], 1)
        self.assertEqual(out["structure_reset_guard"]["GUARD_PASS_FALSE"], 1)
        self.assertEqual(out["structure_reset_guard"]["CAUSAL_BOUNDARY_TRUE"], 1)

    def test_reset_mismatched_market_identity_remains_unverified(self):
        m = load()
        x = states()
        row = x["lane_evidence"]["contexts"][0]
        row["evidence_status"] = "IDENTITY_EVIDENCE_VERIFIED"
        row["causal_identity_verified"] = True
        row["market_context_id"] = "WRONG_CONTEXT"
        q = x["phase6"]["contexts"][0]
        q["qualification_status"] = "WAIT_EXECUTION_READINESS"
        q["reason_codes"] = ["WAIT_15M_STRUCTURE_RESET"]
        q["execution_readiness_gate"] = {
            "state": "WAIT_15M_STRUCTURE_RESET",
            "gate_pass": True, "causal_boundary_verified": False,
        }
        out = m.summarize(x)["lane_t0_detail"]
        self.assertEqual(out["structure_reset_guard"]["LANE_IDENTITY_UNVERIFIED"], 1)
        self.assertEqual(out["structure_reset_guard"]["GUARD_PASS_NOT_FALSE"], 1)
        self.assertEqual(out["structure_reset_guard"]["CAUSAL_BOUNDARY_NOT_TRUE"], 1)

    def test_no_runtime_or_paper_capability(self):
        text = SOURCE.read_text()
        for fragment in ("subprocess.run(", "systemctl", "systemd-run", "requests.get(", "write_text(", "os.replace(", "chown("):
            self.assertNotIn(fragment, text)
        m = load()
        self.assertEqual(len(m.FILES), 6)
        self.assertEqual(len(set(m.FILES.values())), 6)

if __name__ == "__main__":
    unittest.main()
