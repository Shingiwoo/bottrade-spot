#!/usr/bin/env python3
from __future__ import annotations

"""Score the pre-registered Continuation Character Profile V3 against V3.2 outcomes.

Profile identity, chronological split and acceptance thresholds come only from
an already-frozen preregistration artifact.  This scorer does not recompute any
causal feature from outcome data.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
from typing import Any, Mapping

MODEL = "SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3_SCORE"
SCHEMA_VERSION = "1.0.0"

EXPECTED_PREREG_FILE_SHA = (
    "f436d35b7a84ac15a81285598ef1b85b2af4d49476ac2a00ad5daaea7fa1d8de"
)
EXPECTED_PREREG_DATASET_SHA = (
    "3b6e1d0e19b2370272a799cb95ccb8e9eedbaf4ef18fa03f5199b0948abd3cbc"
)
PREREG_COMMIT = "fd61d180c9f2d725b7bb6dea3717571475d392bf"

EXPECTED_V32_FILE_SHA = (
    "03dd79a4f2b516bd32412a82400d8b6496953b3efbdb88beb93e55ce0da05cc3"
)
EXPECTED_V32_DATASET_SHA = (
    "853aa7f5da68a73b8af93684268b0e346d4f33a0c268238b23baf5130ee0039e"
)

CONTINUATION_NAMESPACE = "CANONICAL_MSP_CONTINUATION"
DECISIVE = {"TP1_FIRST", "STOP_FIRST"}

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "profile_identity_recomputed_after_outcome": False,
    "acceptance_threshold_recomputed_after_outcome": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "runtime_mutation": False,
    "profile_blocker_promoted": False,
}


def _canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _load_pinned(path: Path, expected_file_sha: str) -> dict[str, Any]:
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != expected_file_sha:
        raise ValueError(f"PINNED_FILE_SHA_DRIFT:{path.name}:{got}")
    obj = json.loads(raw)
    if not isinstance(obj, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(obj)


def _outcome_state(row: Mapping[str, Any]) -> str:
    outcome = row.get("exact_plan_outcome")
    if not isinstance(outcome, Mapping):
        return "NO_EXACT_PLAN_OUTCOME"
    lifecycle = outcome.get("lifecycle")
    if not isinstance(lifecycle, Mapping):
        return "NO_LIFECYCLE"
    return str(lifecycle.get("state") or "UNKNOWN").upper()


def _stats(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    states = Counter(str(row.get("outcome_state") or "UNKNOWN") for row in rows)
    decisive = states["TP1_FIRST"] + states["STOP_FIRST"]
    tp1_rate = (states["TP1_FIRST"] / decisive * 100.0) if decisive else None
    mfe = [
        float(row["mfe_pct"])
        for row in rows
        if row.get("mfe_pct") is not None
    ]
    mae = [
        float(row["mae_pct"])
        for row in rows
        if row.get("mae_pct") is not None
    ]
    return {
        "routed": len(rows),
        "decisive": decisive,
        "tp1_first": states["TP1_FIRST"],
        "stop_first": states["STOP_FIRST"],
        "other": len(rows) - decisive,
        "state_counts": dict(sorted(states.items())),
        "tp1_first_rate_pct_decisive": (
            round(tp1_rate, 6) if tp1_rate is not None else None
        ),
        "median_mfe_pct": round(median(mfe), 6) if mfe else None,
        "median_mae_pct": round(median(mae), 6) if mae else None,
    }


def evaluate_acceptance(
    *,
    development: Mapping[str, Any],
    holdout: Mapping[str, Any],
    development_baseline: Mapping[str, Any],
    holdout_baseline: Mapping[str, Any],
    acceptance: Mapping[str, Any],
) -> dict[str, Any]:
    min_routed = int(acceptance["minimum_routed_each_window"])
    min_decisive = int(acceptance["minimum_decisive_each_window"])
    min_rate = float(acceptance["minimum_tp1_first_rate_pct_each_window"])
    min_uplift = float(acceptance["minimum_tp1_rate_uplift_pp_each_window"])

    def one(
        stats: Mapping[str, Any], baseline: Mapping[str, Any], window: str
    ) -> dict[str, Any]:
        rate = stats.get("tp1_first_rate_pct_decisive")
        base_rate = baseline.get("tp1_first_rate_pct_decisive")
        uplift = (
            float(rate) - float(base_rate)
            if rate is not None and base_rate is not None
            else None
        )
        gates = {
            "routed_gate": int(stats.get("routed") or 0) >= min_routed,
            "decisive_gate": int(stats.get("decisive") or 0) >= min_decisive,
            "tp1_rate_gate": rate is not None and float(rate) >= min_rate,
            "uplift_gate": uplift is not None and uplift >= min_uplift,
        }
        return {
            "window": window,
            "profile_stats": dict(stats),
            "baseline_stats": dict(baseline),
            "tp1_rate_uplift_pp": round(uplift, 6) if uplift is not None else None,
            "gates": gates,
            "passed": all(gates.values()),
        }

    dev = one(development, development_baseline, "DEVELOPMENT")
    hold = one(holdout, holdout_baseline, "HOLDOUT")
    return {
        "development": dev,
        "holdout": hold,
        "passed": bool(dev["passed"] and hold["passed"]),
        "pass_effect": acceptance["pass_effect"],
        "canonical_promotion_allowed": False,
    }


def score(
    prereg_path: Path,
    v32_path: Path,
    *,
    observed_at: str | None = None,
) -> dict[str, Any]:
    prereg = _load_pinned(prereg_path, EXPECTED_PREREG_FILE_SHA)
    v32 = _load_pinned(v32_path, EXPECTED_V32_FILE_SHA)

    if prereg.get("dataset_sha256") != EXPECTED_PREREG_DATASET_SHA:
        raise ValueError("PREREG_DATASET_SHA_DRIFT")
    if prereg.get("outcome_source_read") is not False:
        raise ValueError("PREREG_OUTCOME_BOUNDARY_INVALID")
    if v32.get("dataset_sha256") != EXPECTED_V32_DATASET_SHA:
        raise ValueError("V32_DATASET_SHA_DRIFT")

    v31 = v32.get("v31_feature_freeze")
    if not isinstance(v31, Mapping) or v31.get("dataset_sha256") != (
        prereg.get("source_v31") or {}
    ).get("dataset_sha256"):
        raise ValueError("V31_TO_V32_FEATURE_FREEZE_MISMATCH")

    continuation = [
        row
        for row in v32.get("owner_plan_rows", [])
        if isinstance(row, Mapping)
        and row.get("plan_namespace") == CONTINUATION_NAMESPACE
    ]
    if len(continuation) != 163:
        raise ValueError(f"V32_CONTINUATION_DENOMINATOR_CHANGED:{len(continuation)}")

    index: dict[str, Mapping[str, Any]] = {}
    for row in continuation:
        generation_id = str(row.get("generation_id") or "")
        if not generation_id or generation_id in index:
            raise ValueError("V32_GENERATION_ID_INVALID_OR_DUPLICATE")
        index[generation_id] = row

    scored_rows: list[dict[str, Any]] = []
    for frozen in prereg.get("rows", []):
        if not isinstance(frozen, Mapping):
            raise ValueError("PREREG_ROW_INVALID")
        generation_id = str(frozen.get("generation_id") or "")
        joined = index.get(generation_id)
        if joined is None:
            raise ValueError(f"V32_GENERATION_JOIN_MISSING:{generation_id}")
        if str(joined.get("signal_id") or "") != str(frozen.get("signal_id") or ""):
            raise ValueError(f"V32_SIGNAL_ID_MISMATCH:{generation_id}")
        if str(joined.get("decision_at") or "") != str(frozen.get("decision_at") or ""):
            raise ValueError(f"V32_DECISION_AT_MISMATCH:{generation_id}")

        state = _outcome_state(joined)
        outcome = joined.get("exact_plan_outcome")
        outcome = outcome if isinstance(outcome, Mapping) else {}
        decomposition = joined.get("decomposition")
        decomposition = decomposition if isinstance(decomposition, Mapping) else {}
        scored_rows.append(
            {
                "generation_id": generation_id,
                "signal_id": frozen.get("signal_id"),
                "symbol": frozen.get("symbol"),
                "decision_at": frozen.get("decision_at"),
                "window": frozen.get("window"),
                "profile": frozen.get("profile"),
                "outcome_state": state,
                "mfe_pct": outcome.get("mfe_pct"),
                "mae_pct": outcome.get("mae_pct"),
                "highest_tp_hit": outcome.get("highest_tp_hit"),
                "v32_research_class": decomposition.get("research_class"),
                "profile_identity_source": "PREREGISTERED_V3_1_CAUSAL_FEATURES",
            }
        )

    baselines = {}
    for window in ("DEVELOPMENT", "HOLDOUT"):
        baselines[window] = _stats(
            [row for row in scored_rows if row["window"] == window]
        )

    profiles = {}
    profile_names = list((prereg.get("profile_summary_pre_outcome") or {}).keys())
    for profile in profile_names:
        dev_rows = [
            row
            for row in scored_rows
            if row["profile"] == profile and row["window"] == "DEVELOPMENT"
        ]
        hold_rows = [
            row
            for row in scored_rows
            if row["profile"] == profile and row["window"] == "HOLDOUT"
        ]
        profiles[profile] = {
            "development": _stats(dev_rows),
            "holdout": _stats(hold_rows),
            "combined": _stats(dev_rows + hold_rows),
            "pre_outcome_sample_gate": bool(
                (prereg.get("profile_summary_pre_outcome") or {})
                .get(profile, {})
                .get("pre_outcome_sample_gate")
            ),
            "v32_research_class_counts": dict(
                sorted(
                    Counter(
                        str(row.get("v32_research_class") or "UNKNOWN")
                        for row in dev_rows + hold_rows
                    ).items()
                )
            ),
        }

    acceptance_results = {}
    scoring_profiles = prereg.get(
        "profiles_eligible_for_outcome_acceptance_scoring"
    )
    if not isinstance(scoring_profiles, list):
        raise ValueError("PREREG_SCORING_PROFILE_LIST_INVALID")
    for profile in scoring_profiles:
        current = profiles[str(profile)]
        acceptance_results[str(profile)] = evaluate_acceptance(
            development=current["development"],
            holdout=current["holdout"],
            development_baseline=baselines["DEVELOPMENT"],
            holdout_baseline=baselines["HOLDOUT"],
            acceptance=prereg["acceptance"],
        )

    passed_profiles = [
        profile
        for profile, evaluation in acceptance_results.items()
        if evaluation["passed"]
    ]

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at
        or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "preregistration": {
            "commit": PREREG_COMMIT,
            "file_sha256": EXPECTED_PREREG_FILE_SHA,
            "dataset_sha256": EXPECTED_PREREG_DATASET_SHA,
            "chronological_split": prereg["chronological_split"],
            "acceptance": prereg["acceptance"],
            "scoring_profiles": scoring_profiles,
        },
        "source_v32": {
            "file_sha256": EXPECTED_V32_FILE_SHA,
            "dataset_sha256": EXPECTED_V32_DATASET_SHA,
            "observed_at": v32.get("observed_at"),
        },
        "summary": {
            "eligible_joined_rows": len(scored_rows),
            "baseline": baselines,
            "passed_profile_count": len(passed_profiles),
            "passed_profiles": passed_profiles,
            "p3_research_candidate_available": bool(passed_profiles),
            "p3_implementation_allowed": False,
            "production_promotion_allowed": False,
        },
        "profiles": profiles,
        "acceptance_results": acceptance_results,
        "rows": scored_rows,
        **SAFETY,
    }
    if len(scored_rows) != 77:
        raise ValueError(f"SCORED_DENOMINATOR_CHANGED:{len(scored_rows)}")
    result["dataset_sha256"] = _sha(
        {key: value for key, value in result.items() if key != "dataset_sha256"}
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preregister", type=Path, required=True)
    parser.add_argument("--v32", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at")
    args = parser.parse_args()
    result = score(
        args.preregister,
        args.v32,
        observed_at=args.observed_at,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "model": result["model"],
                "dataset_sha256": result["dataset_sha256"],
                "summary": result["summary"],
                "profiles": result["profiles"],
                "acceptance_results": result["acceptance_results"],
            },
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
