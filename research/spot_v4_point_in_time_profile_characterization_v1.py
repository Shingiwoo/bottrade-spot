#!/usr/bin/env python3
from __future__ import annotations

"""Point-in-Time Profile Characterization V1.

Research-only characterization of P1 profile hypotheses.
No production classifier or READY authority is created here.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1"
SCHEMA_VERSION = "1.0.0"

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "production_profile_classifier": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "outcome_used_for_characterization_scoring_only": True,
    "forward_classifier_may_use_outcome": False,
}


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, Mapping):
        raise ValueError(path)
    return dict(value)


def rows(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    out = {}
    for row in payload.get("rows") or []:
        if isinstance(row, Mapping) and row.get("signal_id"):
            out[str(row["signal_id"])] = dict(row)
    return out


def sha(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def ratio(a: int, b: int) -> float | None:
    return round(a / b, 6) if b else None


def route_profile(name: str, routed: list[tuple[dict[str, Any], dict[str, Any]]], causal_features: list[str]) -> dict[str, Any]:
    good = [(p, r) for p, r in routed if p.get("research_class") == "GOOD"]
    defects = [(p, r) for p, r in routed if p.get("research_class") == "ENTRY_GEOMETRY_DEFECT"]
    tp1 = [(p, r) for p, r in routed if r.get("successor_outcome") == "TP1_FIRST"]
    good_retained = [(p, r) for p, r in good if r.get("successor_outcome") == "TP1_FIRST"]
    defect_repaired = [(p, r) for p, r in defects if r.get("successor_outcome") == "TP1_FIRST"]
    success_rate = ratio(len(tp1), len(routed))
    retention = ratio(len(good_retained), len(good))
    repair_rate = ratio(len(defect_repaired), len(defects))

    meets = (
        len(routed) >= 5
        and success_rate is not None
        and success_rate >= 0.80
        and retention is not None
        and retention >= 0.80
    )
    return {
        "profile": name,
        "recognition": "CAUSAL_EVENT_SEQUENCE",
        "causal_features": causal_features,
        "routed_count": len(routed),
        "successor_tp1_first_count": len(tp1),
        "successor_tp1_rate": success_rate,
        "positive_control_count": len(good),
        "positive_control_retained_count": len(good_retained),
        "positive_control_retention_rate": retention,
        "entry_geometry_defect_count": len(defects),
        "entry_geometry_repaired_count": len(defect_repaired),
        "entry_geometry_repair_rate": repair_rate,
        "p1_class_mix": dict(Counter(str(p.get("research_class")) for p, _ in routed)),
        "p2_status": "P3_CANDIDATE" if meets else "HOLD",
        "production_eligible": False,
    }


def run(p1_path: Path, v4_path: Path, rearm_path: Path, impulse_path: Path, output: Path) -> dict[str, Any]:
    p1 = rows(load(p1_path))
    v4 = rows(load(v4_path))
    rearm = rows(load(rearm_path))
    impulse = rows(load(impulse_path))

    continuation_ids = {
        sid for sid, row in p1.items() if row.get("strategy_id") == "CONTINUATION_V4"
    }

    profiles: list[dict[str, Any]] = []

    for archetype, causal in [
        (
            "CONFIRMED_HL_BOS_CONTINUATION",
            ["confirmed 5M higher-low", "bullish 5M BOS after structural low", "causal successor entry"],
        ),
        (
            "SWEEP_CHOCH_BOS",
            ["liquidity sweep / pullback resolution", "fresh bullish 5M CHoCH", "fresh bullish 5M BOS"],
        ),
    ]:
        routed = []
        for sid in continuation_ids:
            row = v4.get(sid)
            if row and row.get("successor_archetype") == archetype:
                routed.append((p1[sid], row))
        profiles.append(route_profile(archetype, routed, causal))

    selected = []
    for sid in continuation_ids:
        rr = rearm.get(sid)
        if not rr or not isinstance(rr.get("selected"), Mapping):
            continue
        selected_row = dict(rr["selected"])
        ordered = selected_row.get("ordered_replay")
        selected_row["successor_outcome"] = ordered.get("state") if isinstance(ordered, Mapping) else None
        selected.append((p1[sid], selected_row))
    fresh = route_profile(
        "FRESH_GENERATION_REARM",
        selected,
        [
            "old generation remains terminal",
            "new generation identity",
            "fresh structural trigger",
            "current support / risk / SMC / anti-chase qualification",
        ],
    )
    fresh["recognition"] = "POST_TERMINAL_FRESH_GENERATION"
    profiles.append(fresh)

    initial_ids = [
        sid
        for sid in continuation_ids
        if (impulse.get(sid) or {}).get("phase") == "INITIAL_IMPULSE"
    ]
    alt_hits = [sid for sid in initial_ids if p1[sid].get("research_class") == "ALT_PROFILE"]
    initial = {
        "profile": "INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE",
        "recognition": "POINT_IN_TIME_PHASE_AVAILABLE",
        "causal_features": ["existing recent_impulse_phase == INITIAL_IMPULSE"],
        "routed_count": len(initial_ids),
        "p1_alt_profile_count": len(alt_hits),
        "discovery_purity": ratio(len(alt_hits), len(initial_ids)),
        "p1_class_mix": dict(Counter(str(p1[sid].get("research_class")) for sid in initial_ids)),
        "validation_note": "DISCOVERY_FEATURE_REUSED; NOT AN INDEPENDENT VALIDATION",
        "p2_status": "OWNERSHIP_UNRESOLVED",
        "production_eligible": False,
    }
    profiles.append(initial)

    macro_rows = [row for row in p1.values() if row.get("strategy_id") == "MACRO_SCALP_V1"]
    macro_defects = [row for row in macro_rows if row.get("research_class") == "ENTRY_GEOMETRY_DEFECT"]

    p3_candidates = [p for p in profiles if p.get("p2_status") == "P3_CANDIDATE"]
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "p1_row_count": len(p1),
        "continuation_row_count": len(continuation_ids),
        "macro_current_row_count": len(macro_rows),
        "macro_entry_geometry_defect_count": len(macro_defects),
        "profiles": profiles,
        "acceptance": {
            "minimum_routed_sample": 5,
            "minimum_successor_tp1_rate": 0.80,
            "minimum_positive_control_retention_rate": 0.80,
            "p3_candidate_count": len(p3_candidates),
            "p2_verdict": "HOLD_PROFILE_SPECIFIC_ENTRY_IMPLEMENTATION" if not p3_candidates else "P3_RESEARCH_CANDIDATE_AVAILABLE",
        },
        "macro_verdict": "PRESERVE_CURRENT_V2_INSUFFICIENT_PROFILE_EVIDENCE",
        "next_action": (
            "COLLECT_OR_REPLAY_MORE_CAUSAL_PROFILE_EVIDENCE"
            if not p3_candidates
            else "P3_PROFILE_SPECIFIC_ENTRY_RESEARCH"
        ),
        **SAFETY,
    }
    summary["snapshot_sha256"] = sha({k: v for k, v in summary.items() if k != "snapshot_sha256"})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--p1", type=Path, required=True)
    ap.add_argument("--v4", type=Path, required=True)
    ap.add_argument("--rearm", type=Path, required=True)
    ap.add_argument("--impulse", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    result = run(a.p1, a.v4, a.rearm, a.impulse, a.output)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
