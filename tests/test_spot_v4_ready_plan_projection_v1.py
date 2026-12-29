"""Ready plan projection: exact identity only, presentation only (no authority)."""
import unittest
from pathlib import Path

from spot_v4_web.adapter import _canonical_ready_plan_projections
from spot_v4_web.app import _with_ready_plan_projections

ROOT = Path(__file__).resolve().parents[1]


def _context(**patch):
    row = {
        "symbol": "AAAUSDT",
        "opportunity_id": "OPP-1",
        "generation_id": "GEN-1",
        "signal_id": "BSP-1",
        "plan_hash": "HASH-1",
        "plan_status": "CANONICAL_READY",
        "canonical_ready": True,
        "lane": "FAST",
        "decision_at": "2026-12-29T00:00:00Z",
    }
    row.update(patch)
    return row


def _ready(**patch):
    row = {
        "symbol": "AAAUSDT",
        "opportunity_id": "OPP-1",
        "generation_id": "GEN-1",
        "signal_id": "BSP-1",
        "plan_hash": "HASH-1",
        "side": "LONG",
        "decision_at": "2026-12-29T00:00:00Z",
        "plan": {
            "lane": "FAST",
            "exit_profile": "STANDARD_60_20_20_REFERENCE_V1",
            "entry_plan": {"entry_reference": 10.0, "generation_risk_pct": 5.0},
            "invalidation": {
                "selected": {"anchor": {"price": 9.5}},
                "structural_price": 9.5,
                "structural_risk_pct": 5.0,
            },
            "targets": [
                {"label": "TP1", "level": 1, "price": 10.5, "return_pct": 5.0, "net_return_pct": 4.8},
                {"label": "TP2", "level": 2, "price": 11.0, "return_pct": 10.0, "net_return_pct": 9.8},
            ],
        },
    }
    row.update(patch)
    return row


class ReadyPlanProjectionTest(unittest.TestCase):
    def test_exact_identity_projects_geometry_and_paper_state(self):
        contexts = [_context()]
        ready = {"BSP-1": _ready()}
        paper = {"BSP-1": {"position_state": "CLOSED_PRE_TP1_FAILURE", "highest_tp_hit": 1}}
        plans = _canonical_ready_plan_projections(contexts, ready, paper)
        self.assertEqual(len(plans), 1)
        plan = plans[0]
        self.assertEqual(plan["entry_reference"], 10.0)
        self.assertEqual(plan["invalid_below"], 9.5)
        self.assertEqual(plan["risk_pct"], 5.0)
        self.assertEqual([t["price"] for t in plan["targets"]], [10.5, 11.0])
        self.assertEqual(plan["paper_position"]["position_state"], "CLOSED_PRE_TP1_FAILURE")
        self.assertEqual(plan["decision_authority"], "NONE")

    def test_mismatched_identity_is_omitted(self):
        for ready_patch in (
            {"plan_hash": "HASH-OTHER"},
            {"signal_id": "BSP-OTHER"},
            {"generation_id": "GEN-OTHER"},
            {"opportunity_id": "OPP-OTHER"},
            {"symbol": "BBBUSDT"},
        ):
            plans = _canonical_ready_plan_projections(
                [_context()], {"BSP-1": _ready(**ready_patch)}, {}
            )
            self.assertEqual(plans, [], ready_patch)
        plans = _canonical_ready_plan_projections(
            [_context(plan_status="WAIT_TARGET_EXIT_PLAN")], {"BSP-1": _ready()}, {}
        )
        self.assertEqual(plans, [])

    def test_live_root_attaches_plan_and_harmonizes_blocker(self):
        plan = {
            "symbol": "AAAUSDT",
            "opportunity_id": "OPP-1",
            "signal_id": "BSP-1",
            "plan_hash": "HASH-1",
            "entry_reference": 10.0,
            "invalid_below": 9.5,
            "risk_pct": 5.0,
            "targets": [{"label": "TP1", "price": 10.5, "return_pct": 5.0}],
            "paper_position": {"position_state": "CLOSED_PRE_TP1_FAILURE"},
        }
        reconciliation = {
            "rows": [{
                "symbol": "AAAUSDT",
                "opportunity_id": "OPP-1",
                "canonical_ready": True,
                "signal_id": None,
                "plan_hash": None,
                "operational_explanation": {
                    "blocker": {"code": "CURRENT_READY_IDENTITY_UNVERIFIED",
                                "normalized_code": "CURRENT_READY_IDENTITY_UNVERIFIED",
                                "text": "Belum terverifikasi."},
                    "next": {"condition": "WAIT_EXACT_CURRENT_READY", "text": "Tunggu."},
                },
            }],
            "selection": {"slots": [{"slot": 1, "symbol": "AAAUSDT", "opportunity_id": "OPP-1"}]},
        }
        result = _with_ready_plan_projections(reconciliation, [plan])
        row = result["rows"][0]
        self.assertEqual(row["ready_plan"]["signal_id"], "BSP-1")
        self.assertEqual(row["canonical_ready_identity"]["plan_hash"], "HASH-1")
        self.assertEqual(row["operational_explanation"]["blocker"]["normalized_code"],
                         "PAPER_POSITION_NOT_ACTIVE")
        self.assertIn("CLOSED_PRE_TP1_FAILURE", row["operational_explanation"]["blocker"]["text"])
        self.assertEqual(result["selection"]["slots"][0]["ready_plan"]["entry_reference"], 10.0)
        # Original input is never mutated.
        self.assertNotIn("ready_plan", reconciliation["rows"][0])

    def test_ui_shows_plan_fields(self):
        app_js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
        workspace_js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
        self.assertIn("function readyPlanFacts(row)", app_js)
        self.assertIn("ENTRY · READY PLAN", app_js)
        self.assertIn("STATUS PAPER", app_js)
        self.assertIn("canonical_ready_plan", workspace_js)
        self.assertIn("ENTRY · READY PLAN", app_js)

    def test_primary_card_is_compact_and_moves_detail_to_modal(self):
        app_js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
        index_html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
        css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
        self.assertIn("function lifecycleRadarBriefFacts(row)", app_js)
        self.assertIn("function lifecycleRadarExtraFacts(row)", app_js)
        self.assertIn("function primaryMtfBriefFacts(row)", app_js)
        self.assertIn("function primaryMtfExtraFacts(row)", app_js)
        self.assertIn("function primaryDetailFactsHtml(row)", app_js)
        self.assertIn('id="primarySonarDetailFacts"', index_html)
        self.assertIn("primaryDetailFactsHtml(row)", app_js)
        # Card keeps brief facts + READY plan + M10 structure; detail moves to modal.
        card = app_js[app_js.index("function renderPrimary4"):app_js.index("function reconciliationGroup")]
        self.assertIn("${lifecycleRadarBriefFacts(row)}", card)
        self.assertIn("${readyPlanFacts(row)}", card)
        self.assertIn("${primaryMtfBriefFacts(row)}", card)
        self.assertNotIn("${lifecycleRadarFacts(row)}", card)
        self.assertNotIn("${primaryMtfFacts(row)}", card)
        # Modal is wider for readable detail.
        self.assertIn("width:min(940px,calc(100vw - 24px))", css)


if __name__ == "__main__":
    unittest.main()
