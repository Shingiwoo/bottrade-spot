#!/usr/bin/env python3
from __future__ import annotations

"""RR-corrected wrapper for generation-anchored invalidation forensic V1.

V1 correctly separated compressed invalidation from structural-stop-then-rearm,
but its counterfactual anchored plan enforced the existing risk cap without
failing closed when widening the stop reduced reward:risk below the canonical
minimum.  That made SNDK (RR ~1.65) and PLUME (RR ~1.55) appear
``COUNTERFACTUAL_READY`` even though the active Spot contract requires RR >= 2.

R1 preserves V1 evidence and methodology, patches only the anchored-plan
eligibility contract, and writes a separately versioned report.  It does not
change canonical READY, the paper executor, Telegram, runtime ownership, or live
orders.
"""

import importlib.util
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1"
SCHEMA_VERSION = "1.1.0"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"
MIN_RR = 2.0
DEFAULT_OUTPUT = Path(
    "/mnt/spot/ext/replay/spot_v4_generation_anchored_invalidation_forensic_v1_r1.json"
)


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
BASE = _load(
    SCRIPT_DIR / "spot_v4_generation_anchored_invalidation_forensic_v1.py",
    "spot_v4_generation_anchored_invalidation_forensic_v1_dep_rr_r1",
)

_ORIGINAL_BUILD_ANCHORED_PLAN = BASE.build_anchored_plan
_ORIGINAL_BUILD_REPORT = BASE.build_report
_ORIGINAL_PRINT_COMPACT = BASE.print_compact


def fnum(value: Any):
    return BASE.fnum(value)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def build_anchored_plan(
    *,
    baseline: Mapping[str, Any],
    support_geometry: Mapping[str, Any],
    risk_cap_pct: float,
    entry_zone_pct: float,
) -> dict[str, Any]:
    """Preserve V1 geometry, then enforce the existing canonical RR minimum."""
    plan = dict(
        _ORIGINAL_BUILD_ANCHORED_PLAN(
            baseline=baseline,
            support_geometry=support_geometry,
            risk_cap_pct=risk_cap_pct,
            entry_zone_pct=entry_zone_pct,
        )
    )
    plan["rr_min"] = MIN_RR
    failures = list(plan.get("failures") or [])
    rr = fnum(plan.get("rr_tp1"))
    if plan.get("state") != "ANCHOR_UNAVAILABLE":
        if rr is None:
            if "REWARD_RISK_UNAVAILABLE" not in failures:
                failures.append("REWARD_RISK_UNAVAILABLE")
        elif rr + 1e-9 < MIN_RR:
            if "REWARD_RISK_BELOW_MIN" not in failures:
                failures.append("REWARD_RISK_BELOW_MIN")
    plan["failures"] = sorted(set(failures))
    if plan.get("state") != "ANCHOR_UNAVAILABLE":
        plan["state"] = "COUNTERFACTUAL_READY" if not plan["failures"] else "COUNTERFACTUAL_NOT_READY"
    return plan


def build_report(**kwargs: Any) -> dict[str, Any]:
    BASE.build_anchored_plan = build_anchored_plan
    report = dict(_ORIGINAL_BUILD_REPORT(**kwargs))
    report["model"] = MODEL
    report["schema_version"] = SCHEMA_VERSION
    report["execution_effect"] = EXECUTION_EFFECT
    report["strategy_change"] = STRATEGY_CHANGE
    report["cohort_reset"] = COHORT_RESET
    report["live_order_change"] = LIVE_ORDER_CHANGE
    report["production_gate_change"] = PRODUCTION_GATE_CHANGE

    methodology = dict(amap(report.get("methodology")))
    methodology["minimum_rr_enforced"] = MIN_RR
    methodology["anchored_plan_rr_policy"] = "PRESERVE_BASELINE_TP1_AND_FAIL_CLOSED_IF_RR_BELOW_EXISTING_MINIMUM"
    report["methodology"] = methodology

    rows = list(report.get("rows") or [])
    rr_fail_count = sum(
        "REWARD_RISK_BELOW_MIN" in list(amap(row.get("anchored_plan")).get("failures") or [])
        for row in rows
        if isinstance(row, Mapping)
    )
    summary = dict(amap(report.get("summary")))
    summary["anchored_rr_fail_count"] = rr_fail_count
    report["summary"] = summary

    promotion = dict(amap(report.get("promotion_contract")))
    promotion["do_not_relax_existing_rr_min"] = True
    promotion["minimum_rr"] = MIN_RR
    report["promotion_contract"] = promotion
    return report


def print_compact(report: Mapping[str, Any]) -> None:
    _ORIGINAL_PRINT_COMPACT(report)
    summary = amap(report.get("summary"))
    print(f"ANCHORED_RR_FAIL_COUNT={summary.get('anchored_rr_fail_count', 0)}")
    print(f"ANCHORED_MIN_RR={MIN_RR}")


def _install() -> None:
    BASE.MODEL = MODEL
    BASE.SCHEMA_VERSION = SCHEMA_VERSION
    BASE.DEFAULT_OUTPUT = DEFAULT_OUTPUT
    BASE.build_anchored_plan = build_anchored_plan
    BASE.build_report = build_report
    BASE.print_compact = print_compact


_install()


def main() -> int:
    return BASE.main()


if __name__ == "__main__":
    raise SystemExit(main())
