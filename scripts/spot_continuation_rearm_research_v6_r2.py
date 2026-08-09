#!/usr/bin/env python3
from __future__ import annotations

"""R2 hardening for SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6.

R2 fixes a research-coverage flaw found by the first TUT replay:
V6/R1 stopped scanning as soon as ``--max-generations`` was reached.  For a
multi-day major mover that can consume the cap during the first portion of the
move and hide later, materially different continuation generations.

R2 keeps every production threshold unchanged.  It only:

* scans the complete requested historical horizon (bounded by the fetched 5M
  frame; the internal safety cap is far above the theoretical 96h event count);
* reports whether the legacy requested generation cap would have truncated a
  lineage;
* links STOP_FIRST shadow plans to the first later READY shadow generation,
  so post-stop rearm can be measured explicitly;
* reports eligible execution-support risk alternatives without selecting them
  using future outcome data;
* makes the V5-only input scope explicit.  It does not pretend the three V5
  macro lineages are the complete high-mover cohort.

The script is read-only and does not modify core READY, lifecycle, Telegram,
executor, room, SMC, chase, or risk policies.
"""

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping, Optional


MAX_INTERNAL_SCAN_GENERATIONS = 4096
MODEL = "SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6_R2"
INPUT_SCOPE = "V5_EARLIEST_BASELINE_PER_MACRO_ONLY"


def _load_r1():
    path = Path(__file__).resolve().parent / "spot_continuation_rearm_research_v6_r1.py"
    spec = importlib.util.spec_from_file_location(
        "spot_continuation_rearm_research_v6_r1_dep_r2",
        path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("DEPENDENCY_LOAD_FAILED:spot_continuation_rearm_research_v6_r1.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


r1 = _load_r1()
v6 = r1.v6
_original_detect_generation_triggers = v6.detect_generation_triggers
_original_build_report = v6.build_report
_original_print_compact = v6.print_compact

# Re-export deterministic helpers for targeted tests.
select_execution_support = v6.select_execution_support
build_execution_support_candidates = v6.build_execution_support_candidates


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _float(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _timestamp(value: Any):
    if value in (None, ""):
        return None
    try:
        import pandas as pd

        stamp = pd.Timestamp(value)
        return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    except Exception:
        return None


def detect_generation_triggers_full_horizon(
    frame5: Any,
    frame15: Any,
    *,
    start_at: Any,
    config: Mapping[str, Any],
    max_generations: int,
) -> list[dict[str, Any]]:
    """Scan the full bounded horizon instead of truncating at the CLI cap.

    The base detector is already closed-candle/point-in-time.  R2 deliberately
    supplies an internal cap greater than the maximum practical number of
    cooldown-separated events in the fetched replay window.  ``max_generations``
    is retained only as a comparison cap in the report.
    """
    del max_generations
    return _original_detect_generation_triggers(
        frame5,
        frame15,
        start_at=start_at,
        config=config,
        max_generations=MAX_INTERNAL_SCAN_GENERATIONS,
    )


def support_risk_diagnostics(generation: Mapping[str, Any]) -> dict[str, Any]:
    execution = _mapping(generation.get("execution_support"))
    selected = _mapping(execution.get("selected"))
    eligible: list[dict[str, Any]] = []
    for candidate in _list(execution.get("candidates")):
        if not isinstance(candidate, Mapping):
            continue
        risk = _float(candidate.get("risk_pct"))
        if risk is None:
            continue
        if not bool(candidate.get("acceptance_pass", False)):
            continue
        if not bool(candidate.get("maturity_pass", False)):
            continue
        if not bool(candidate.get("within_mode_risk_cap", False)):
            continue
        eligible.append(
            {
                "source": candidate.get("source"),
                "timeframe": candidate.get("timeframe"),
                "support_price": candidate.get("support_price"),
                "invalid_below": candidate.get("invalid_below"),
                "risk_pct": round(risk, 6),
                "priority": candidate.get("priority"),
            }
        )
    eligible.sort(key=lambda row: (float(row["risk_pct"]), -int(row.get("priority") or 0)))
    selected_risk = _float(selected.get("risk_pct"))
    minimum_risk = _float(eligible[0].get("risk_pct")) if eligible else None
    return {
        "eligible_support_count": len(eligible),
        "selected_source": selected.get("source"),
        "selected_risk_pct": round(selected_risk, 6) if selected_risk is not None else None,
        "minimum_eligible_risk_pct": round(minimum_risk, 6) if minimum_risk is not None else None,
        "selected_minus_minimum_risk_pp": (
            round(selected_risk - minimum_risk, 6)
            if selected_risk is not None and minimum_risk is not None
            else None
        ),
        "selected_is_minimum_risk": bool(
            selected_risk is not None
            and minimum_risk is not None
            and abs(selected_risk - minimum_risk) <= 1e-9
        ),
        "eligible_supports_by_risk": eligible,
        "selection_remains_ex_ante": True,
        "outcome_used_for_selection": False,
    }


def _post_stop_rearm_pairs(generations: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    ordered = sorted(
        [g for g in generations if isinstance(g, Mapping)],
        key=lambda g: _timestamp(g.get("trigger_at")) or _timestamp("1970-01-01T00:00:00Z"),
    )
    ready = [g for g in ordered if bool(g.get("strategy_ready_executable_shadow"))]
    pairs: list[dict[str, Any]] = []
    for stopped in ready:
        outcome = _mapping(stopped.get("ordered_tp1_replay"))
        if str(outcome.get("state") or "") != "STOP_FIRST":
            continue
        stop_at = _timestamp(outcome.get("event_at"))
        if stop_at is None:
            continue
        later = next(
            (
                candidate
                for candidate in ready
                if _timestamp(candidate.get("trigger_at")) is not None
                and _timestamp(candidate.get("trigger_at")) > stop_at
            ),
            None,
        )
        pairs.append(
            {
                "stopped_generation_number": stopped.get("generation_number"),
                "stopped_generation_id": stopped.get("rearm_generation_id"),
                "stop_at": stop_at.isoformat(),
                "later_ready_found": later is not None,
                "later_ready_generation_number": later.get("generation_number") if later else None,
                "later_ready_generation_id": later.get("rearm_generation_id") if later else None,
                "later_ready_at": later.get("trigger_at") if later else None,
                "later_ready_entry": later.get("entry_reference") if later else None,
                "later_ready_outcome": (
                    _mapping(later.get("ordered_tp1_replay")).get("state") if later else None
                ),
            }
        )
    return pairs


def annotate_report(report: Mapping[str, Any], *, requested_generation_cap: int) -> dict[str, Any]:
    result = dict(report)
    result["schema_version"] = "1.1.0"
    result["model"] = MODEL
    params = dict(_mapping(result.get("parameters")))
    params.update(
        {
            "requested_generation_cap_for_comparison": int(requested_generation_cap),
            "generation_scan_full_horizon": True,
            "internal_generation_scan_safety_cap": MAX_INTERNAL_SCAN_GENERATIONS,
        }
    )
    result["parameters"] = params

    audit = dict(_mapping(result.get("generation_audit")))
    rows = [dict(row) for row in _list(audit.get("rows")) if isinstance(row, Mapping)]
    truncating_lineages = 0
    post_stop_pair_count = 0
    post_stop_later_ready_count = 0
    ready_with_lower_risk_alternative = 0
    total_generations = 0

    for row in rows:
        generations = [
            dict(g) for g in _list(row.get("generations")) if isinstance(g, Mapping)
        ]
        total_generations += len(generations)
        cap_would_truncate = len(generations) > int(requested_generation_cap)
        if cap_would_truncate:
            truncating_lineages += 1
        for generation in generations:
            diagnostics = support_risk_diagnostics(generation)
            generation["support_risk_diagnostics"] = diagnostics
            selected_risk = _float(diagnostics.get("selected_risk_pct"))
            minimum_risk = _float(diagnostics.get("minimum_eligible_risk_pct"))
            if (
                bool(generation.get("strategy_ready_executable_shadow"))
                and selected_risk is not None
                and minimum_risk is not None
                and minimum_risk + 1e-9 < selected_risk
            ):
                ready_with_lower_risk_alternative += 1

        pairs = _post_stop_rearm_pairs(generations)
        post_stop_pair_count += len(pairs)
        post_stop_later_ready_count += sum(bool(pair.get("later_ready_found")) for pair in pairs)
        trigger_times = [
            _timestamp(g.get("trigger_at")) for g in generations if _timestamp(g.get("trigger_at")) is not None
        ]
        row["generations"] = generations
        row["r2_generation_coverage"] = {
            "full_horizon_scan": True,
            "generation_count": len(generations),
            "requested_generation_cap_for_comparison": int(requested_generation_cap),
            "legacy_cap_would_have_truncated": cap_would_truncate,
            "first_generation_at": min(trigger_times).isoformat() if trigger_times else None,
            "last_generation_at": max(trigger_times).isoformat() if trigger_times else None,
            "internal_scan_safety_cap_hit": len(generations) >= MAX_INTERNAL_SCAN_GENERATIONS,
        }
        row["post_stop_rearm_audit"] = {
            "stop_first_ready_count": len(pairs),
            "later_ready_after_stop_count": sum(bool(pair.get("later_ready_found")) for pair in pairs),
            "pairs": pairs,
        }

    audit["rows"] = rows
    audit["generation_count"] = total_generations
    audit["r2_generation_coverage"] = {
        "full_horizon_scan": True,
        "lineage_count_where_legacy_cap_would_truncate": truncating_lineages,
        "post_stop_pair_count": post_stop_pair_count,
        "post_stop_later_ready_count": post_stop_later_ready_count,
        "ready_generations_with_lower_risk_eligible_alternative_count": ready_with_lower_risk_alternative,
    }
    result["generation_audit"] = audit

    summary = dict(_mapping(result.get("input_summary")))
    summary.update(
        {
            "input_scope": INPUT_SCOPE,
            "complete_high_mover_cohort": False,
            "complete_high_mover_cohort_reason": (
                "V6_R2_CONSUMES_PERSISTED_V5_TRIGGER_CONTEXTS_ONLY; "
                "BROADER_12_SYMBOL_HIGH_MOVER_CONTROL_REPLAY_REQUIRES_SEPARATE_INPUT_EXPANSION."
            ),
        }
    )
    result["input_summary"] = summary

    safety = dict(_mapping(result.get("safety")))
    safety.update(
        {
            "r2_full_horizon_generation_scan": True,
            "production_generation_cap_changed": False,
            "support_selection_policy_changed": False,
            "outcome_used_for_support_selection": False,
            "input_scope_expanded": False,
        }
    )
    result["safety"] = safety

    # Rebind TUT to the annotated row so compact output sees the R2 fields.
    result["tut_positive_control"] = next(
        (row for row in rows if row.get("symbol") == "TUTUSDT"),
        None,
    )
    return result


def build_report(
    target: Path,
    symbols: set[str],
    replay_horizon_hours: float,
    max_generations: int,
    extension_cap_pct: float,
    v5_report_path: str = "",
) -> dict[str, Any]:
    report = _original_build_report(
        target,
        symbols,
        replay_horizon_hours,
        max_generations,
        extension_cap_pct,
        v5_report_path,
    )
    return annotate_report(report, requested_generation_cap=max_generations)


def print_compact(report: Mapping[str, Any]) -> None:
    _original_print_compact(report)
    audit = _mapping(report.get("generation_audit"))
    coverage = _mapping(audit.get("r2_generation_coverage"))
    summary = _mapping(report.get("input_summary"))
    print("V6_R2_HARDENING=FULL_HORIZON_GENERATION_SCAN")
    print(f"V6_R2_INPUT_SCOPE={summary.get('input_scope')}")
    print(f"V6_R2_COMPLETE_HIGH_MOVER_COHORT={str(bool(summary.get('complete_high_mover_cohort', False))).upper()}")
    print(f"V6_R2_LEGACY_CAP_TRUNCATING_LINEAGE_COUNT={coverage.get('lineage_count_where_legacy_cap_would_truncate', 0)}")
    print(f"V6_R2_POST_STOP_PAIR_COUNT={coverage.get('post_stop_pair_count', 0)}")
    print(f"V6_R2_POST_STOP_LATER_READY_COUNT={coverage.get('post_stop_later_ready_count', 0)}")
    print(f"V6_R2_READY_WITH_LOWER_RISK_ALTERNATIVE_COUNT={coverage.get('ready_generations_with_lower_risk_eligible_alternative_count', 0)}")

    tut = _mapping(report.get("tut_positive_control"))
    if not tut:
        return
    tut_cov = _mapping(tut.get("r2_generation_coverage"))
    tut_post = _mapping(tut.get("post_stop_rearm_audit"))
    print(f"TUT_V6_R2_FULL_HORIZON_GENERATION_COUNT={tut_cov.get('generation_count', 0)}")
    print(f"TUT_V6_R2_LEGACY_CAP_WOULD_TRUNCATE={str(bool(tut_cov.get('legacy_cap_would_have_truncated', False))).upper()}")
    print(f"TUT_V6_R2_LAST_GENERATION_AT={tut_cov.get('last_generation_at')}")
    print(f"TUT_V6_R2_POST_STOP_LATER_READY_COUNT={tut_post.get('later_ready_after_stop_count', 0)}")

    ready = [
        g for g in _list(tut.get("generations"))
        if isinstance(g, Mapping) and bool(g.get("strategy_ready_executable_shadow"))
    ]
    for generation in ready[:8]:
        diag = _mapping(generation.get("support_risk_diagnostics"))
        outcome = _mapping(generation.get("ordered_tp1_replay"))
        print(
            "TUT_V6_R2_READY_GEN="
            + json.dumps(
                {
                    "generation": generation.get("generation_number"),
                    "at": generation.get("trigger_at"),
                    "entry": generation.get("entry_reference"),
                    "selected_support": diag.get("selected_source"),
                    "selected_risk_pct": diag.get("selected_risk_pct"),
                    "min_eligible_risk_pct": diag.get("minimum_eligible_risk_pct"),
                    "outcome": outcome.get("state"),
                    "event_at": outcome.get("event_at"),
                },
                sort_keys=True,
            )
        )


# Patch the references used by v6.main/build_report.  R1 has already patched
# the target-depth replay helper before these assignments execute.
v6.detect_generation_triggers = detect_generation_triggers_full_horizon
v6.build_report = build_report
v6.print_compact = print_compact


def main() -> int:
    return v6.main()


if __name__ == "__main__":
    raise SystemExit(main())
