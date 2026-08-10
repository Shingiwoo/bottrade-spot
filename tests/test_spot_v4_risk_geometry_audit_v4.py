from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_risk_geometry_audit_v4.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_risk_geometry_audit_v4_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def candidate(risk: float, cap: float = 4.0, source: str = "CONFIRMED_HIGHER_LOW_5M") -> dict:
    return {
        "source": source,
        "timeframe": "5m",
        "support_price": 99.0,
        "invalid_below": 98.0,
        "risk_pct": risk,
        "mode_risk_cap_pct": cap,
        "acceptance_pass": True,
        "maturity_pass": True,
        "confirmed_at": "2026-08-08T00:00:00+00:00",
    }


def test_risk_gap_class_boundaries() -> None:
    assert MOD.risk_gap_class(0.0) == "EPSILON_BOUNDARY"
    assert MOD.risk_gap_class(0.20) == "NARROW_0_TO_0P25"
    assert MOD.risk_gap_class(0.75) == "MODERATE_0P25_TO_1P0"
    assert MOD.risk_gap_class(1.01) == "MATERIAL_GT_1P0"


def test_candidate_risk_rows_preserves_existing_point_in_time_candidates() -> None:
    row = {
        "execution_support": {
            "mode_risk_cap_pct": 4.0,
            "candidates": [candidate(4.2), candidate(5.4, source="EMA13_15M_ACCEPTED_SUPPORT")],
        }
    }
    result = MOD.candidate_risk_rows(row)
    assert len(result) == 2
    assert result[0]["risk_excess_pct_points"] == 0.2
    assert result[0]["within_mode_risk_cap"] is False
    assert result[0]["risk_gap_class"] == "NARROW_0_TO_0P25"


def test_build_report_excludes_baseline_ready_and_keeps_only_risk_only(monkeypatch) -> None:
    base = {
        ("GOODUSDT", 1): {"strategy_ready_executable_shadow": True},
        ("RISKUSDT", 2): {"strategy_ready_executable_shadow": False},
        ("ROOMUSDT", 3): {"strategy_ready_executable_shadow": False},
    }
    v1 = {
        ("GOODUSDT", 1): {
            "persistent_acceptance": {"accepted_at": "2026-08-08T01:00:00+00:00"},
            "strategy_ready_executable_shadow": False,
            "execution_support": {"state": "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP", "mode_risk_cap_pct": 4.0, "candidates": [candidate(5.0)]},
        },
        ("RISKUSDT", 2): {
            "persistent_acceptance": {"accepted_at": "2026-08-08T02:00:00+00:00"},
            "strategy_ready_executable_shadow": False,
            "trigger_at": "2026-08-08T02:00:00+00:00",
            "entry_reference": 100.0,
            "execution_support": {"state": "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP", "mode_risk_cap_pct": 4.0, "candidates": [candidate(5.2), candidate(4.6)]},
        },
        ("ROOMUSDT", 3): {
            "persistent_acceptance": {"accepted_at": "2026-08-08T03:00:00+00:00"},
            "strategy_ready_executable_shadow": False,
        },
    }

    monkeypatch.setattr(MOD.v3.v2, "index_generations", lambda report: base if report.get("kind") == "base" else v1)

    def categories(row):
        state = row.get("execution_support", {}).get("state")
        return ("RISK",) if state == "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP" else ("ROOM",)

    monkeypatch.setattr(MOD.v3, "refined_blocker_categories", categories)
    report = MOD.build_report({"kind": "base"}, {"kind": "v1"})
    assert report["risk_only_generation_count"] == 1
    assert report["symbol_counts"] == {"RISKUSDT": 1}
    assert report["rows"][0]["minimum_risk_candidate"]["risk_pct"] == 4.6
    assert report["selector_invariant_violation_count"] == 0


def test_selector_invariant_violation_is_visible(monkeypatch) -> None:
    base = {("RISKUSDT", 1): {"strategy_ready_executable_shadow": False}}
    v1 = {
        ("RISKUSDT", 1): {
            "persistent_acceptance": {"accepted_at": "2026-08-08T01:00:00+00:00"},
            "strategy_ready_executable_shadow": False,
            "execution_support": {
                "state": "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP",
                "mode_risk_cap_pct": 4.0,
                "candidates": [candidate(3.9), candidate(5.0)],
            },
        }
    }
    monkeypatch.setattr(MOD.v3.v2, "index_generations", lambda report: base if report.get("kind") == "base" else v1)
    monkeypatch.setattr(MOD.v3, "refined_blocker_categories", lambda row: ("RISK",))
    report = MOD.build_report({"kind": "base"}, {"kind": "v1"})
    assert report["selector_invariant_violation_count"] == 1
