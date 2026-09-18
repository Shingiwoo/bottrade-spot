#!/usr/bin/env python3
from __future__ import annotations

"""Spot V4 Failure Decomposition + Profile Discovery V1.

Research-only decomposition for the current-contract Spot V4 cohort.

The script deliberately separates:
- historical outcome labels used for research discovery; from
- causal features that may later become production profile discriminators.

It does NOT mutate Strategy Matrix, READY, Telegram, paper/live execution, or BE.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1"
SCHEMA_VERSION = "1.0.0"
CURRENT_MACRO_POLICY_ID = "MACRO_SCALP_QUALIFICATION_INVALIDATION_V2"

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "production_eligible": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "telegram_mutation": False,
    "paper_execution_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "outcome_allowed_for_research_discovery": True,
    "outcome_allowed_for_forward_classification": False,
    "global_blocker_from_single_profile_allowed": False,
}

CLASS_ORDER = (
    "GOOD",
    "ENTRY_GEOMETRY_DEFECT",
    "ALT_PROFILE",
    "MANAGEMENT_PROFILE",
    "PROFILE_BLOCKER",
    "UNRESOLVED",
)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _load(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text())
    if not isinstance(raw, Mapping):
        raise ValueError(f"expected object: {path}")
    return dict(raw)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(dict(payload), ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n")
    tmp.replace(path)


def _rows_by_signal(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    rows = payload.get("rows") or []
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        sid = str(row.get("signal_id") or "")
        if sid:
            out[sid] = dict(row)
    return out


def _signals(signal_dir: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for path in sorted(signal_dir.glob("*.json")):
        try:
            raw = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(raw, Mapping):
            continue
        sid = str(raw.get("signal_id") or "")
        if sid:
            out[sid] = dict(raw)
    return out


def _is_current_contract(signal: Mapping[str, Any]) -> bool:
    strategy = str(signal.get("strategy_id") or "")
    if strategy == "CONTINUATION_V4":
        return True
    if strategy != "MACRO_SCALP_V1":
        return False
    provenance = signal.get("provenance")
    policy_id = provenance.get("execution_policy_id") if isinstance(provenance, Mapping) else None
    return str(policy_id or "") == CURRENT_MACRO_POLICY_ID


def _rearm_outcome(row: Mapping[str, Any] | None) -> str | None:
    if not isinstance(row, Mapping):
        return None
    selected = row.get("selected")
    if not isinstance(selected, Mapping):
        return None
    ordered = selected.get("ordered_replay")
    if not isinstance(ordered, Mapping):
        return None
    state = ordered.get("state")
    return str(state) if state else None


def _v4_outcome(row: Mapping[str, Any] | None) -> str | None:
    if not isinstance(row, Mapping):
        return None
    value = row.get("successor_outcome")
    return str(value) if value else None


def _v4_archetype(row: Mapping[str, Any] | None) -> str | None:
    if not isinstance(row, Mapping):
        return None
    value = row.get("successor_archetype")
    return str(value) if value else None


def _compressed(row: Mapping[str, Any] | None) -> bool | None:
    if not isinstance(row, Mapping):
        return None
    position = row.get("position")
    if not isinstance(position, Mapping):
        return None
    if "compressed" not in position:
        return None
    return bool(position.get("compressed"))


def _phase(row: Mapping[str, Any] | None) -> str | None:
    if not isinstance(row, Mapping):
        return None
    value = row.get("phase")
    return str(value) if value else None


def _highest_tp(signal: Mapping[str, Any]) -> int:
    try:
        return int(signal.get("highest_tp_hit") or 0)
    except (TypeError, ValueError):
        return 0


def _classify(
    *,
    signal: Mapping[str, Any],
    baseline: Mapping[str, Any],
    v4: Mapping[str, Any] | None,
    rearm: Mapping[str, Any] | None,
    compressed: Mapping[str, Any] | None,
    impulse: Mapping[str, Any] | None,
) -> dict[str, Any]:
    strategy = str(signal.get("strategy_id") or "")
    baseline_outcome = str(baseline.get("baseline_outcome") or "")
    recovered_old_tp1 = bool(baseline.get("old_tp1_reached_after_decision"))
    v4_outcome = _v4_outcome(v4)
    v4_archetype = _v4_archetype(v4)
    rearm_outcome = _rearm_outcome(rearm)
    phase = _phase(impulse)
    compressed_state = _compressed(compressed)

    secondary: list[str] = []
    evidence: list[str] = []
    candidate_profile = None
    confidence = "DESCRIPTIVE"

    if baseline_outcome == "TP1_FIRST":
        research_class = "GOOD"
        evidence.append("BASELINE_TP1_FIRST")
        if _highest_tp(signal) == 1:
            secondary.append("MANAGEMENT_PROFILE_CANDIDATE")
            evidence.append("TP_DEPTH_ONLY_TP1")
        confidence = "CONTROL"
    else:
        # Strongest entry-geometry evidence:
        # baseline stopped, old TP1 was later reachable, and current-room fresh
        # generation rearm produced TP1_FIRST.
        if recovered_old_tp1 and rearm_outcome == "TP1_FIRST":
            research_class = "ENTRY_GEOMETRY_DEFECT"
            confidence = "STRONG"
            evidence.extend(
                [
                    "BASELINE_STOP_FIRST",
                    "OLD_TP1_LATER_REACHED",
                    "CURRENT_ROOM_FRESH_GENERATION_REARM_TP1_FIRST",
                ]
            )
            candidate_profile = "FRESH_GENERATION_REPAIR"
        # Candidate entry defect: the older causal successor replay repaired the
        # stopped signal, but current rearm did not yet provide equally strong
        # evidence. Keep this as CANDIDATE, not canonical.
        elif recovered_old_tp1 and v4_outcome == "TP1_FIRST":
            research_class = "ENTRY_GEOMETRY_DEFECT"
            confidence = "CANDIDATE"
            evidence.extend(
                [
                    "BASELINE_STOP_FIRST",
                    "OLD_TP1_LATER_REACHED",
                    "CAUSAL_SUCCESSOR_V4_TP1_FIRST",
                ]
            )
            candidate_profile = v4_archetype or "ENTRY_GEOMETRY_REPAIR"
        # Initial impulse is point-in-time evidence that the row may not belong
        # to a continuation character at all. This is a profile hypothesis only.
        elif (
            strategy == "CONTINUATION_V4"
            and phase == "INITIAL_IMPULSE"
            and not recovered_old_tp1
        ):
            research_class = "ALT_PROFILE"
            confidence = "HYPOTHESIS"
            evidence.extend(
                [
                    "BASELINE_STOP_FIRST",
                    "INITIAL_IMPULSE_PHASE_AT_DECISION",
                    "NO_OLD_TP1_RECOVERY",
                ]
            )
            candidate_profile = "INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE"
        else:
            research_class = "UNRESOLVED"
            confidence = "UNRESOLVED"
            evidence.append("INSUFFICIENT_CAUSAL_DECOMPOSITION_EVIDENCE")
            if recovered_old_tp1:
                evidence.append("OLD_TP1_LATER_REACHED_WITHOUT_VALIDATED_REPAIR")

    # Compressed stop is evidence only. Historical probing showed it is not
    # sufficiently discriminatory to become a blocker by itself.
    if compressed_state is True:
        secondary.append("COMPRESSED_STOP_EVIDENCE")
    elif compressed_state is False:
        secondary.append("STRUCTURAL_STOP_ALREADY_ANCHORED_EVIDENCE")

    return {
        "research_class": research_class,
        "confidence": confidence,
        "candidate_profile": candidate_profile,
        "secondary_hypotheses": secondary,
        "evidence": evidence,
        "baseline_outcome": baseline_outcome,
        "old_tp1_reached_after_decision": recovered_old_tp1,
        "v4_successor_outcome": v4_outcome,
        "v4_successor_archetype": v4_archetype,
        "current_room_rearm_outcome": rearm_outcome,
        "impulse_phase": phase,
        "compressed_stop": compressed_state,
        "highest_tp_hit": _highest_tp(signal),
    }


def run(
    *,
    signal_dir: Path,
    p0_replay: Path,
    v4_candidate: Path,
    compressed_probe: Path,
    rearm_probe: Path,
    impulse_phase: Path,
    output_root: Path,
) -> dict[str, Any]:
    signals = _signals(signal_dir)
    p0 = _rows_by_signal(_load(p0_replay))
    v4 = _rows_by_signal(_load(v4_candidate))
    compressed = _rows_by_signal(_load(compressed_probe))
    rearm = _rows_by_signal(_load(rearm_probe))
    impulse = _rows_by_signal(_load(impulse_phase))

    rows: list[dict[str, Any]] = []
    for sid, baseline in sorted(p0.items()):
        signal = signals.get(sid)
        if not signal or not _is_current_contract(signal):
            continue
        result = _classify(
            signal=signal,
            baseline=baseline,
            v4=v4.get(sid),
            rearm=rearm.get(sid),
            compressed=compressed.get(sid),
            impulse=impulse.get(sid),
        )
        row = {
            "signal_id": sid,
            "symbol": signal.get("symbol"),
            "decision_at": signal.get("decision_at"),
            "strategy_id": signal.get("strategy_id"),
            "strategy_version": signal.get("strategy_version"),
            "execution_policy_id": (
                (signal.get("provenance") or {}).get("execution_policy_id")
                if isinstance(signal.get("provenance"), Mapping)
                else None
            ),
            **result,
        }
        rows.append(row)

    class_counts = Counter(str(row["research_class"]) for row in rows)
    strategy_counts: dict[str, dict[str, int]] = {}
    for strategy in sorted({str(row.get("strategy_id") or "") for row in rows}):
        group = [row for row in rows if str(row.get("strategy_id") or "") == strategy]
        counts = Counter(str(row["research_class"]) for row in group)
        strategy_counts[strategy] = {
            "row_count": len(group),
            **{name: counts.get(name, 0) for name in CLASS_ORDER},
        }

    stop_rows = [row for row in rows if row["baseline_outcome"] == "STOP_FIRST"]
    good_rows = [row for row in rows if row["baseline_outcome"] == "TP1_FIRST"]
    management_candidates = [
        row for row in rows if "MANAGEMENT_PROFILE_CANDIDATE" in row["secondary_hypotheses"]
    ]
    strong_entry = [
        row
        for row in rows
        if row["research_class"] == "ENTRY_GEOMETRY_DEFECT" and row["confidence"] == "STRONG"
    ]
    candidate_entry = [
        row
        for row in rows
        if row["research_class"] == "ENTRY_GEOMETRY_DEFECT" and row["confidence"] == "CANDIDATE"
    ]

    summary: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "cohort_contract": {
            "CONTINUATION_V4": "ALL_P0_CURRENT_CRYPTO_DECISIVE_ROWS",
            "MACRO_SCALP_V1": CURRENT_MACRO_POLICY_ID,
        },
        "row_count": len(rows),
        "good_control_count": len(good_rows),
        "failure_pool_count": len(stop_rows),
        "class_counts": {name: class_counts.get(name, 0) for name in CLASS_ORDER},
        "entry_geometry_strong_count": len(strong_entry),
        "entry_geometry_candidate_count": len(candidate_entry),
        "management_profile_candidate_count": len(management_candidates),
        "per_strategy": strategy_counts,
        "research_rules": {
            "bad_case_automatic_blocker": False,
            "unresolved_is_valid_output": True,
            "compressed_stop_is_standalone_blocker": False,
            "historical_outcome_may_discover_profile": True,
            "forward_profile_requires_point_in_time_features": True,
        },
        "p1_verdict": {
            "status": "COMPLETE",
            "production_promotion_allowed": False,
            "next_plan": "P2_POINT_IN_TIME_PROFILE_CHARACTERIZATION",
            "profile_blocker_promoted_count": class_counts.get("PROFILE_BLOCKER", 0),
        },
        "rows": rows,
        **SAFETY,
    }
    summary["snapshot_sha256"] = _sha({k: v for k, v in summary.items() if k != "snapshot_sha256"})
    _atomic_json(output_root / "latest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--signal-dir", type=Path, required=True)
    parser.add_argument("--p0-replay", type=Path, required=True)
    parser.add_argument("--v4-candidate", type=Path, required=True)
    parser.add_argument("--compressed-probe", type=Path, required=True)
    parser.add_argument("--rearm-probe", type=Path, required=True)
    parser.add_argument("--impulse-phase", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()

    result = run(
        signal_dir=args.signal_dir,
        p0_replay=args.p0_replay,
        v4_candidate=args.v4_candidate,
        compressed_probe=args.compressed_probe,
        rearm_probe=args.rearm_probe,
        impulse_phase=args.impulse_phase,
        output_root=args.output_root,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
