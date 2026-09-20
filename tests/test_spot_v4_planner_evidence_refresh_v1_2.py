from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REFRESH_PATH = ROOT / "research" / "spot_v4_planner_evidence_refresh_v1_2.py"
P4_PATH = ROOT / "research" / "spot_v4_p3_p4_planner_refresh_bridge_v1_2.py"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"IMPORT_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


refresh = load("refresh_v12_test", REFRESH_PATH)
p4 = load("p4_refresh_test", P4_PATH)


class FakeV1:
    def __init__(self):
        self.calls = 0

    def fetch_detection_frames(self, client, *, symbol, cutoff_at):
        self.calls += 1
        return {"5m": "frames", "15m": "frames"}


class FakeGeom:
    def __init__(self, payload):
        self.v1 = FakeV1()
        self.payload = payload

    def freeze_cell_geometry(self, **kwargs):
        return dict(self.payload)


class FakePlanner:
    def build_entry_plan(self, *, early_registration, macro_registration, matrix_cell, decision_at, causal_geometry):
        entry = causal_geometry.get("entry_reference", 10.0)
        inv = causal_geometry.get("invalidation_price", 9.5)
        targets = causal_geometry.get("targets", [{"price": 10.6, "source": "T", "kind": "TARGET"}])
        return {
            "model": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_1",
            "schema_version": "1.1.0",
            "entry_plan_id": "OLD",
            "current_generation_id": early_registration["detection_id"],
            "symbol": early_registration["symbol"],
            "matrix_cell": matrix_cell,
            "lane": matrix_cell.split("_", 1)[0],
            "mode": matrix_cell.split("_", 1)[0],
            "entry_plan_state": "WAITING_FOR_FILL",
            "status": "WAITING_FOR_FILL",
            "entry_type": "CURRENT_PRICE",
            "entry_reference": entry,
            "entry_reference_price": entry,
            "entry_zone_low": entry,
            "entry_zone_high": entry,
            "invalidation_price": inv,
            "execution_invalid": inv,
            "invalidation_source": "STRUCTURAL_SUPPORT",
            "targets": targets,
            "target_sources": ["T"],
            "risk_pct": 5.0,
            "rr_to_tp1": 1.2,
            "remaining_room_pct": causal_geometry.get("remaining_room_pct", 5.0),
            "evidence_missing": [],
            "execution_effect": "NONE",
            "production_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_execution_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "selection_uses_outcome": False,
            "plan_sha256": "oldhash",
        }


def route(sig="SIG-1", prov="prov1"):
    return {
        "state": "PROVENANCE_GATE_PASS_SHADOW",
        "p4_shadow_eligible": True,
        "p2_promotable": True,
        "ready_allowed": False,
        "execution_effect": "NONE",
        "detection_id": "DET-1",
        "signal_id": sig,
        "symbol": "TESTUSDT",
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "provenance_sha256": prov,
    }


def signal(sig="SIG-1", prov="prov1", decision="2026-09-14T00:10:00Z"):
    return {
        "signal_id": sig,
        "detection_id": "DET-1",
        "symbol": "TESTUSDT",
        "lane": "FAST",
        "matrix_cell": "FAST_MOMENTUM",
        "strategy_id": "MOMENTUM",
        "decision_at": decision,
        "entry_reference": 10.0,
        "structure_provenance": {
            "provenance_sha256": prov,
            "structure_provenance_complete": True,
            "identity": {
                "detection_id": "DET-1",
                "symbol": "TESTUSDT",
                "lane": "FAST",
                "matrix_cell": "FAST_MOMENTUM",
                "strategy_id": "MOMENTUM",
            },
        },
        # Explicit outcome-like fields prove they are not copied into selection output.
        "mfe_pct": 99.0,
        "tp1_hit": True,
    }


def early():
    return {
        "detection_id": "DET-1",
        "symbol": "TESTUSDT",
        "checkpoint_price": 9.8,
        "detection_executable_fill_price": 9.9,
        "detection_fill_move_from_checkpoint_pct": (9.9 / 9.8 - 1.0) * 100.0,
        "observer_detection_age_min": 2.5,
        "features_at_detection": {},
    }


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def p3_payload(r):
    return {
        "model": refresh.P3_MODEL,
        "source_integrity": "PASS",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "p4_shadow_only": True,
        "selection_uses_outcome": False,
        "historical_structure_reconstruction": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "observed_at": "2026-09-14T00:11:00Z",
        "routes": [r],
    }


def timing_pair(sig="SIG-1", prov="prov1"):
    return {
        "model": p4.BASE.TIMING_MODEL,
        "schema_version": "1.0.0",
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "lane": "FAST",
        "provenance_sha256": prov,
        "identity": {"detection_id": "DET-1", "signal_id": sig, "symbol": "TESTUSDT"},
        "alternative": {
            "state": "ENTRY_WINDOW_OPEN",
            "candidate_entry_at": "2026-09-14T00:10:00Z",
            "candidate_entry_price": 10,
            "candidate_entry_source": "TEST",
        },
        "shadow_sha256": "x",
    }


def v12_plan(sig="SIG-1", prov="prov1", missing=None):
    missing = list(missing or [])
    state = "EVIDENCE_MISSING" if missing else "WAITING_FOR_FILL"
    return {
        "model": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_2",
        "schema_version": "1.2.0",
        "planner_refresh_authority": "SIGNAL_TIME_CAUSAL_EVIDENCE_REFRESH",
        "current_generation_id": "DET-1",
        "source_signal_id": sig,
        "source_provenance_sha256": prov,
        "signal_decision_at": "2026-09-14T00:10:00Z",
        "geometry_cutoff_at": "2026-09-14T00:10:00Z",
        "symbol": "TESTUSDT",
        "matrix_cell": "FAST_MOMENTUM",
        "lane": "FAST",
        "entry_plan_id": "EPLR-x",
        "entry_plan_state": state,
        "status": state,
        "entry_type": "CURRENT_PRICE",
        "plan_sha256": "x",
        "evidence_missing": missing,
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "historical_backfill": False,
        "historical_structure_reconstruction": False,
    }


class PlannerEvidenceRefreshV12Tests(unittest.TestCase):
    def test_geometry_blocker_is_never_dropped(self):
        blocker = "TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE"
        geom = FakeGeom({
            "status": "EVIDENCE_MISSING",
            "entry_reference": 10.0,
            "invalidation_price": 9.5,
            "targets": [{"price": 10.6}],
            "remaining_room_pct": 0.0,
            "evidence_missing": [blocker],
        })
        plan, _ = refresh.build_refresh_plan(route(), signal(), early(), None, geometry_module=geom, planner_module=FakePlanner(), client=object())
        self.assertEqual(plan["entry_plan_state"], "EVIDENCE_MISSING")
        self.assertIn(blocker, plan["evidence_missing"])
        self.assertEqual(plan["invalidation_price"], 9.5)
        self.assertTrue(plan["targets"])

    def test_complete_signal_time_geometry_can_build_complete_v12_plan(self):
        geom = FakeGeom({
            "status": "READY_FOR_PLANNER",
            "entry_reference": 10.0,
            "invalidation_price": 9.5,
            "targets": [{"price": 10.8}],
            "remaining_room_pct": 0.2,
            "evidence_missing": [],
        })
        plan, _ = refresh.build_refresh_plan(route(), signal(), early(), None, geometry_module=geom, planner_module=FakePlanner(), client=object())
        self.assertEqual(plan["model"], refresh.MODEL)
        self.assertEqual(plan["entry_plan_state"], "WAITING_FOR_FILL")
        self.assertEqual(plan["evidence_missing"], [])
        self.assertEqual(plan["source_signal_id"], "SIG-1")
        self.assertEqual(plan["source_provenance_sha256"], "prov1")
        self.assertEqual(plan["signal_decision_at"], plan["geometry_cutoff_at"])
        self.assertNotIn("mfe_pct", plan)
        self.assertNotIn("tp1_hit", plan)

    def test_p3_contract_is_fail_closed(self):
        payload = p3_payload(route())
        payload.pop("p4_shadow_only")
        self.assertIn("P3_P4_SHADOW_ONLY_REQUIRED", refresh._validate_p3(payload))

    def test_run_refresh_fails_closed_on_signal_identity_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p3 = root / "p3.json"
            write_json(p3, p3_payload(route()))
            sr = root / "signals"
            write_json(sr / "SIG-1.json", signal(prov="WRONG"))
            er = root / "early"
            write_json(er / "DET-1.json", early())
            result = refresh.run_refresh(
                p3_path=p3, signal_roots=[sr], early_root=er, macro_root=root / "macro",
                baseline_root=root / "base", output_root=root / "out",
                observed_at="2026-09-14T00:12:00Z", geometry_module=FakeGeom({}),
                planner_module=FakePlanner(), client=object(), dependency_actual={},
            )
            self.assertEqual(result["state_counts"], {"REJECT_SIGNAL_IDENTITY": 1})
            self.assertFalse(list((root / "out" / "plan_attempts").glob("*.json")))

    def test_run_refresh_rejects_future_signal_decision(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p3 = root / "p3.json"
            write_json(p3, p3_payload(route()))
            sr = root / "signals"
            write_json(sr / "SIG-1.json", signal(decision="2026-09-14T00:20:00Z"))
            er = root / "early"
            write_json(er / "DET-1.json", early())
            result = refresh.run_refresh(
                p3_path=p3, signal_roots=[sr], early_root=er, macro_root=root / "macro",
                baseline_root=root / "base", output_root=root / "out",
                observed_at="2026-09-14T00:12:00Z", geometry_module=FakeGeom({}),
                planner_module=FakePlanner(), client=object(), dependency_actual={},
            )
            self.assertEqual(result["state_counts"], {"WAIT_SIGNAL_DECISION_CAUSALITY": 1})

    def test_complete_detection_baseline_is_preserved_but_signal_time_refresh_still_runs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p3 = root / "p3.json"
            write_json(p3, p3_payload(route()))
            sr = root / "signals"
            write_json(sr / "SIG-1.json", signal())
            er = root / "early"
            write_json(er / "DET-1.json", early())
            base = root / "base"
            baseline_path = base / "plan_attempts" / "DET-1__FAST_MOMENTUM.json"
            baseline = {
                "entry_plan_state": "WAITING_FOR_FILL",
                "evidence_missing": [],
                "entry_reference_price": 10,
                "invalidation_price": 9.5,
                "targets": [{"price": 11}],
                "risk_pct": 5,
                "rr_to_tp1": 2,
            }
            write_json(baseline_path, baseline)
            original = baseline_path.read_bytes()
            geom = FakeGeom({
                "status": "READY_FOR_PLANNER",
                "entry_reference": 10.0,
                "invalidation_price": 9.5,
                "targets": [{"price": 10.8}],
                "remaining_room_pct": 0.2,
                "evidence_missing": [],
            })
            result = refresh.run_refresh(
                p3_path=p3, signal_roots=[sr], early_root=er, macro_root=root / "macro",
                baseline_root=base, output_root=root / "out",
                observed_at="2026-09-14T00:12:00Z", geometry_module=geom,
                planner_module=FakePlanner(), client=object(), dependency_actual={},
            )
            self.assertEqual(result["state_counts"], {"REFRESH_PLAN_COMPLETE": 1})
            self.assertEqual(geom.v1.calls, 1)
            self.assertTrue(result["rows"][0]["baseline_complete_at_refresh"])
            self.assertEqual(baseline_path.read_bytes(), original)



    def test_origin_observability_uses_source_checkpoint_not_surrogate_checkpoint(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p3 = root / "p3.json"
            write_json(p3, p3_payload(route()))
            sr = root / "signals"
            write_json(sr / "SIG-1.json", signal())
            er = root / "early"
            write_json(er / "DET-1.json", early())
            geom = FakeGeom({
                "status": "READY_FOR_PLANNER",
                "entry_reference": 10.0,
                "invalidation_price": 9.5,
                "targets": [{"price": 10.8}],
                "remaining_room_pct": 0.2,
                "evidence_missing": [],
            })
            result = refresh.run_refresh(
                p3_path=p3, signal_roots=[sr], early_root=er, macro_root=root / "macro",
                baseline_root=root / "base", output_root=root / "out",
                observed_at="2026-09-14T00:12:00Z", geometry_module=geom,
                planner_module=FakePlanner(), client=object(), dependency_actual={},
            )
            obs = result["rows"][0]["origin_observability"]
            self.assertEqual(obs["version"], "1.0.0")
            self.assertEqual(obs["source_checkpoint_price"], 9.8)
            self.assertEqual(obs["source_detection_executable_fill_price"], 9.9)
            self.assertTrue(obs["source_detection_fill_move_consistent"])
            self.assertEqual(obs["planner_entry_reference"], 10.0)
            self.assertEqual(
                obs["planner_entry_chase_from_source_checkpoint_pct"],
                2.040816,
            )
            self.assertEqual(
                obs["planner_entry_drift_from_source_detection_fill_pct"],
                1.010101,
            )
            self.assertFalse(obs["immutable_plan_bytes_mutated"])
            self.assertFalse(obs["selection_uses_outcome"])

            plan_path = root / "out" / "plan_attempts" / "DET-1__FAST_MOMENTUM__SIG-1.json"
            plan = json.loads(plan_path.read_text())
            self.assertNotIn("origin_observability", plan)
            self.assertNotIn("planner_entry_chase_from_source_checkpoint_pct", plan)

    def test_origin_observability_contract_is_behavior_neutral(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p3 = root / "p3.json"
            write_json(p3, p3_payload(route()))
            sr = root / "signals"
            write_json(sr / "SIG-1.json", signal())
            er = root / "early"
            write_json(er / "DET-1.json", early())
            geom = FakeGeom({
                "status": "READY_FOR_PLANNER",
                "entry_reference": 10.0,
                "invalidation_price": 9.5,
                "targets": [{"price": 10.8}],
                "remaining_room_pct": 0.2,
                "evidence_missing": [],
            })
            result = refresh.run_refresh(
                p3_path=p3, signal_roots=[sr], early_root=er, macro_root=root / "macro",
                baseline_root=root / "base", output_root=root / "out",
                observed_at="2026-09-14T00:12:00Z", geometry_module=geom,
                planner_module=FakePlanner(), client=object(), dependency_actual={},
            )
            contract = result["origin_observability_contract"]
            self.assertEqual(contract["scope"], "MUTABLE_REFRESH_SUMMARY_ONLY")
            self.assertFalse(contract["immutable_plan_bytes_mutated"])
            self.assertFalse(contract["selection_uses_outcome"])
            plan_path = root / "out" / "plan_attempts" / "DET-1__FAST_MOMENTUM__SIG-1.json"
            plan = json.loads(plan_path.read_text())
            self.assertEqual(plan["entry_reference"], 10.0)
            self.assertEqual(plan["invalidation_price"], 9.5)
            self.assertEqual(plan["targets"], [{"price": 10.8}])

    def test_p4_accepts_exact_v12_plan_and_timing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rr, tr = root / "refresh", root / "timing"
            write_json(rr / "plan_attempts" / "DET-1__FAST_MOMENTUM__SIG-1.json", v12_plan())
            write_json(tr / "pairs" / "SIG-1.json", timing_pair())
            row = p4.evaluate_route(route(), planner_root=root / "base", planner_refresh_root=rr, timing_root=tr)
            self.assertEqual(row["planner_source"], "SIGNAL_TIME_REFRESH_V1_2")
            self.assertEqual(row["state"], "P4_SHADOW_INTAKE_REVIEWABLE")
            self.assertTrue(row["p4_reviewable"])

    def test_p4_keeps_inside_resistance_refresh_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rr, tr = root / "refresh", root / "timing"
            blocker = "TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE"
            write_json(rr / "plan_attempts" / "DET-1__FAST_MOMENTUM__SIG-1.json", v12_plan(missing=[blocker]))
            write_json(tr / "pairs" / "SIG-1.json", timing_pair())
            row = p4.evaluate_route(route(), planner_root=root / "base", planner_refresh_root=rr, timing_root=tr)
            self.assertEqual(row["state"], "P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE")
            self.assertFalse(row["p4_reviewable"])
            self.assertIn(blocker, row["planner_evidence_missing"])

    def test_p4_rejects_refresh_signal_identity_drift(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rr, tr = root / "refresh", root / "timing"
            write_json(rr / "plan_attempts" / "DET-1__FAST_MOMENTUM__SIG-1.json", v12_plan(sig="OTHER"))
            write_json(tr / "pairs" / "SIG-1.json", timing_pair())
            row = p4.evaluate_route(route(), planner_root=root / "base", planner_refresh_root=rr, timing_root=tr)
            self.assertEqual(row["state"], "P4_SHADOW_INTAKE_REJECTED_PLANNER_CONTRACT")
            self.assertIn("PLANNER_REFRESH_SIGNAL_IDENTITY_MISMATCH", row["errors"])


if __name__ == "__main__":
    unittest.main()
