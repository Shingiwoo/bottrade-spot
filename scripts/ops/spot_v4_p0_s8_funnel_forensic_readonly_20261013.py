#!/usr/bin/env python3
"""Root-only read-only P0 S8 Phase4-8 cohort audit, aggregated evidence only.

Never executes BS, reads secrets/orders/logs, writes protected state or exports
raw symbol/Opportunity/Generation IDs, individual plans, prices or timestamps
per coin. Intended to be executed by the VPS owner from a SHA-pinned Git tree.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any, Mapping

STATE = Path("/var/lib/bottrade-spot-s8/bs")
BS_UID = 979
SOURCE_SHA = "0e90dfb0889684d185f97d5e8097c054d04e7258"
MAX_FILE = 8 * 1024 * 1024
FILES = {
    "phase4": "research/spot_v4_unified_generation_requalification_v1/latest.json",
    "phase5": "research/spot_v4_final_entry_policy_v1/latest.json",
    "lane_evidence": "research/spot_v4_final_qualification_inputs_v1/latest.json",
    "phase6": "research/spot_v4_unified_final_qualification_v1/latest.json",
    "phase7": "research/spot_v4_final_target_exit_plan_v1/latest.json",
    "phase8": "research/spot_v4_canonical_bs_plan_ready_v1/latest.json",
}
EXPECTED_MODELS = {
    "phase4": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
    "phase5": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
    "lane_evidence": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
    "phase6": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
    "phase7": "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1",
    "phase8": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
}
# Immutable natural cycle window only: no later refresh may mix with it.
CYCLE_START = datetime.fromisoformat("2026-10-13T01:30:00+00:00")
CYCLE_END = datetime.fromisoformat("2026-10-13T01:38:00+00:00")

STATUS_FIELDS = {
    "phase4": "lifecycle_state",
    "phase5": "entry_policy_status",
    "lane_evidence": "evidence_status",
    "phase6": "qualification_status",
    "phase7": "target_exit_status",
    "phase8": "plan_status",
}
# No resource paths are accepted from the caller. Only this fixed allowlist.
ALLOWED_SCALAR = frozenset({
    "WAIT_THESIS_RESET", "WAIT_RETEST", "WAIT_RETEST_CANDIDATE",
    "WAIT_GEOMETRY", "WAIT_REQUALIFICATION", "NO_REVIEWABLE_MATCH",
    "WAIT_15M_STRUCTURE_RESET", "WAIT_LANE_EVIDENCE",
    "WAIT_EXECUTION_READINESS", "WAIT_ENTRY_POLICY",
    "WAIT_FINAL_QUALIFICATION", "WAIT_TARGET_EXIT_PLAN",
    "ENTRYABLE_RESEARCH_CANDIDATE", "QUALIFIED_RESEARCH_CANDIDATE",
})


def _stamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if moment.tzinfo is None:
            return None
        return moment.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def _safe_file(path: Path) -> dict:
    if not path.is_relative_to(STATE):
        raise ValueError("ESCAPE_STATE_ROOT")
    for parent in (STATE, STATE / "research", path.parent):
        try:
            meta = parent.lstat()
        except (OSError, ValueError) as exc:
            raise ValueError("UNTRUSTED_PARENT") from exc
        if (parent.is_symlink() or not stat.S_ISDIR(meta.st_mode)
                or meta.st_uid != BS_UID or meta.st_mode & 0o022):
            raise ValueError("UNTRUSTED_PARENT")
    try:
        meta = path.lstat()
    except OSError as exc:
        raise ValueError("ABSENT_OR_INACCESSIBLE") from exc
    if (path.is_symlink() or not stat.S_ISREG(meta.st_mode)
            or meta.st_uid != BS_UID or meta.st_nlink != 1
            or meta.st_mode & 0o022 or not 2 <= meta.st_size <= MAX_FILE):
        raise ValueError("UNTRUSTED_FILE")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        current = os.fstat(stream.fileno())
        if (not stat.S_ISREG(current.st_mode) or current.st_uid != BS_UID
                or current.st_nlink != 1 or current.st_size != meta.st_size):
            raise ValueError("FILE_IDENTITY_DRIFT")
        body = stream.read(MAX_FILE + 1)
    if len(body) != meta.st_size:
        raise ValueError("FILE_SIZE_DRIFT")
    result = json.loads(body)
    if not isinstance(result, dict) or not isinstance(result.get("contexts"), list):
        raise ValueError("INVALID_STATE_SCHEMA")
    return result


def _rows(source: Mapping[str, Any], label: str) -> list[dict]:
    rows = source.get("contexts") or []
    if not isinstance(rows, list) or any(not isinstance(v, dict) for v in rows):
        raise ValueError(label + "_NON_ROW")
    return rows


def _by_opportunity(rows: list[dict], label: str) -> dict[str, dict]:
    result: dict[str, dict] = {}
    for row in rows:
        oid = row.get("opportunity_id")
        if not isinstance(oid, str) or not oid or len(oid) > 256:
            raise ValueError(label + "_INVALID_OPPORTUNITY")
        if oid in result:
            raise ValueError(label + "_DUPLICATE_OPPORTUNITY")
        result[oid] = row
    return result


def _gid(row: Mapping[str, Any], label: str) -> str | None:
    raw = (row.get("generation") or {}).get("generation_id") if label == "phase4" and isinstance(row.get("generation"), Mapping) else row.get("generation_id")
    return str(raw) if isinstance(raw, str) and raw else None


def _summary_counts(rows: list[dict], field: str) -> dict[str, int]:
    output = Counter()
    for row in rows:
        status = row.get(field)
        key = status if isinstance(status, str) and status.isupper() and len(status) <= 90 else "UNSPECIFIED"
        output[key] += 1
    return dict(sorted(output.items()))


def _reasons(rows: list[dict]) -> dict[str, int]:
    output = Counter()
    for row in rows:
        values = row.get("reason_codes") or []
        if not isinstance(values, list):
            continue
        for value in set(v for v in values if isinstance(v, str)):
            if value in ALLOWED_SCALAR:
                output[value] += 1
            # Dynamic reason codes not disclosed; their existence is counted.
            elif value:
                output["OTHER_REASON_REDACTED"] += 1
    return dict(sorted(output.items()))


# Aggregate only exact source Matrix feature keys, never copy dynamic rule texts,
# thresholds, symbols or any of the research facts_snapshot into stdout.
MATRIX_FIELD_ALLOWLIST = frozenset({
    "above_ema13_5m", "vs_prev1h_high_pct", "vs_prev4h_high_pct",
    "rs_1h_vs_btc_pp", "rs_4h_vs_btc_pp", "ema5_hold", "ema15_hold",
    "dist_ema13_5m_pct", "coin_ret_1h_pct", "coin_ret_4h_pct",
})
REVIEWABLE_CELL_ALLOWLIST = frozenset({
    "FAST_BREAKOUT", "FAST_PULLBACK", "FAST_MOMENTUM",
    "MEDIUM_BREAKOUT", "MEDIUM_PULLBACK", "MEDIUM_MOMENTUM",
    "MEDIUM_TREND_FOLLOWING", "SWING_BREAKOUT", "SWING_PULLBACK",
    "SWING_MOMENTUM", "SWING_TREND_FOLLOWING",
})


def _t0_lane_evidence_detail(
    evidence_rows: list[dict], qualification_by_opportunity: Mapping[str, dict],
    evaluated_at: datetime,
) -> dict[str, Any]:
    """Only counters; no per-coin output or raw reason text."""
    reasons = Counter()
    affected = Counter()
    ingress = Counter()
    t0_proof = Counter()
    n_no_match = 0
    verified_reset = 0
    reset_guard = Counter()
    for row in evidence_rows:
        oid = row.get("opportunity_id")
        assert isinstance(oid, str)  # validated by _by_opportunity in summarize
        q = qualification_by_opportunity.get(oid) or {}
        if "NO_REVIEWABLE_MATCH" in (row.get("reason_codes") or []):
            n_no_match += 1
            t = row.get("lane_conversion_diagnostics")
            if not isinstance(t, Mapping):
                t0_proof["MISSING_T0_DIAGNOSTICS"] += 1
                continue
            if (t.get("policy") != "ASOF_LANE_NATIVE_CONVERSION_TRACE_C3"
                    or t.get("future_source_read") is not False
                    or t.get("outcome_source_read") is not False
                    or t.get("canonical_owner_mutation") is not False
                    or t.get("ready_mutation") is not False):
                t0_proof["INVALID_T0_DIAGNOSTICS"] += 1
                continue
            a = _stamp(t.get("evidence_as_of"))
            b = _stamp(row.get("evidence_as_of"))
            if a is None or b is None or a != b or a > evaluated_at:
                t0_proof["INVALID_OR_FUTURE_T0_TIME"] += 1
                continue
            t0_proof["EXACT_T0_DIAGNOSTIC_PROVEN"] += 1
            key = t.get("source_ingress_scope")
            ingress[key if key in {
                "FAST_STRENGTH_ONLY_FAST_CELLS", "MULTI_SOURCE_FULL_MATRIX",
                "NON_FAST_STRENGTH_FULL_MATRIX"
            } else "UNKNOWN_SCOPE"] += 1
            if t.get("all_matched_cells_before_ingress"):
                ingress["HAS_PRE_INGRESS_MATCH"] += 1
            if t.get("suppressed_by_fast_only_ingress"):
                ingress["SUPPRESSED_AFTER_INGRESS"] += 1
            if t.get("matched_cells_after_ingress"):
                ingress["HAS_POST_INGRESS_MATCH"] += 1
            trace = t.get("reviewable_unmatched_reasons")
            if not isinstance(trace, Mapping):
                t0_proof["NO_VALID_REVIEWABLE_REASON_MAP"] += 1
                continue
            row_missing = set()
            row_failed = set()
            for cell, values in trace.items():
                if cell not in REVIEWABLE_CELL_ALLOWLIST or not isinstance(values, list):
                    reasons["UNREVIEWED_CELL_OR_MALFORMED"] += 1
                    continue
                for text in values[:6]:
                    if not isinstance(text, str) or len(text) > 120:
                        reasons["UNKNOWN_REASON_REDACTED"] += 1
                        continue
                    parts = text.split(":", 2)
                    reason_type = parts[0]
                    feature = parts[1] if len(parts) > 1 else ""
                    if reason_type in ("MISSING", "FAIL") and feature in MATRIX_FIELD_ALLOWLIST:
                        reasons[reason_type + "_CELL_RULE_EVENTS"] += 1
                        if reason_type == "MISSING":
                            row_missing.add(feature)
                        else:
                            row_failed.add(feature)
                    else:
                        reasons["UNKNOWN_REASON_REDACTED"] += 1
            for key in row_missing:
                affected["MISSING_" + key] += 1
            for key in row_failed:
                affected["FAILED_" + key] += 1
            if row_missing:
                t0_proof["HAS_MISSING_FEATURE_REASON"] += 1
            if row_failed:
                t0_proof["HAS_FAILED_THRESHOLD_REASON"] += 1
            if not row_missing and not row_failed:
                t0_proof["NO_EXPLAINABLE_MATRIX_REASON"] += 1
        if (q.get("qualification_status") == "WAIT_EXECUTION_READINESS"
                and "WAIT_15M_STRUCTURE_RESET" in (q.get("reason_codes") or [])):
            verified_reset += 1
            lane_identity = (row.get("evidence_status") == "IDENTITY_EVIDENCE_VERIFIED"
                             and row.get("causal_identity_verified") is True
                             and str(q.get("generation_id") or "") == str(row.get("generation_id") or "")
                             and str(q.get("market_context_id") or "") == str(row.get("market_context_id") or ""))
            reset_guard["EXACT_VERIFIED_LANE" if lane_identity else "LANE_IDENTITY_UNVERIFIED"] += 1
            g = q.get("execution_readiness_gate")
            if not isinstance(g, Mapping):
                reset_guard["GUARD_MISSING"] += 1
            else:
                state = str(g.get("state") or "")
                reset_guard["GUARD_STATE_RESET" if state == "WAIT_15M_STRUCTURE_RESET" else "GUARD_STATE_OTHER"] += 1
                reset_guard["GUARD_PASS_FALSE" if g.get("gate_pass") is False else "GUARD_PASS_NOT_FALSE"] += 1
                reset_guard["CAUSAL_BOUNDARY_TRUE" if g.get("causal_boundary_verified") is True else "CAUSAL_BOUNDARY_NOT_TRUE"] += 1
    return {
        "no_match_rows": n_no_match,
        "t0_trace_counts": dict(sorted(t0_proof.items())),
        "ingress_counts": dict(sorted(ingress.items())),
        "matrix_reason_events": dict(sorted(reasons.items())),
        "affected_opportunities_by_feature": dict(sorted(affected.items())),
        "structure_reset_rows": verified_reset,
        "structure_reset_guard": dict(sorted(reset_guard.items())),
        "classification": "T0_SOURCE_REASON_COUNTERS_ONLY_NO_ENTRY_PROMOTION",
    }


def summarize(states: Mapping[str, Mapping[str, Any]]) -> dict:
    if set(states) != set(FILES):
        raise ValueError("INCOMPLETE_SNAPSHOT")
    data = {name: _rows(states[name], name) for name in FILES}
    lookup = {name: _by_opportunity(data[name], name) for name in FILES}
    stages = {}
    for name in FILES:
        source = states[name]
        age = _stamp(source.get("evaluated_at") or source.get("observed_at"))
        if age is None:
            raise ValueError(name + "_MISSING_ASOF")
        if not CYCLE_START <= age <= CYCLE_END:
            raise ValueError("CROSS_CYCLE_OR_FUTURE_SOURCE")
        if source.get("model") != EXPECTED_MODELS[name]:
            raise ValueError("WRONG_MODEL_OR_OWNER")
        stages[name] = {
            "model": str(source.get("model") or "UNSPECIFIED")[:90],
            "as_of_utc": age.isoformat(),
            "rows": len(data[name]),
            "statuses": _summary_counts(data[name], STATUS_FIELDS[name]),
            "reasons": _reasons(data[name]) if name in ("phase5", "lane_evidence", "phase6") else {},
        }
    p4, p5, p6 = lookup["phase4"], lookup["phase5"], lookup["phase6"]
    cohort_ids = set(p4)
    p4_gen = {oid for oid, row in p4.items() if _gid(row, "phase4")}
    p5_gen = {oid for oid, row in p5.items() if _gid(row, "phase5")}
    p5_entry = {oid for oid, row in p5.items() if row.get("entry_policy_status") == "ENTRYABLE_RESEARCH_CANDIDATE"}
    evidence = lookup["lane_evidence"]
    no_match = [
        row for row in evidence.values()
        if "NO_REVIEWABLE_MATCH" in (row.get("reason_codes") or [])
    ]
    lane_analysis = Counter()
    for row in no_match:
        matched = row.get("matched_cells") or []
        reviewed = row.get("reviewable_matches") or []
        trace = row.get("lane_conversion_diagnostics") or {}
        if not matched:
            lane_analysis["MATCHED_ZERO_AFTER_INGRESS"] += 1
        elif not reviewed:
            lane_analysis["MATCHED_ONLY_NONREVIEWABLE"] += 1
        else:
            lane_analysis["REVIEWABLE_PRESENT_CHECK_OWNER"] += 1
        if trace.get("suppressed_by_fast_only_ingress"):
            lane_analysis["FAST_ONLY_INGRESS_SUPPRESSED_MATCHES"] += 1
        if trace.get("reviewable_unmatched_reasons"):
            lane_analysis["HAS_T0_UNMATCHED_REASON_TRACE"] += 1

    mismatches = Counter()
    for name, by in lookup.items():
        mismatches[name + "_cohort_missing"] = len(cohort_ids - set(by))
        mismatches[name + "_extra_opportunity"] = len(set(by) - cohort_ids)
    for oid in cohort_ids & set(p5):
        if _gid(p4[oid], "phase4") != _gid(p5[oid], "phase5"):
            mismatches["phase4_to_phase5_generation_mismatch"] += 1
        if str(p4[oid].get("market_context_id") or "") != str(p5[oid].get("market_context_id") or ""):
            mismatches["phase4_to_phase5_market_context_mismatch"] += 1
    for oid in set(p5) & set(p6):
        if _gid(p5[oid], "phase5") != _gid(p6[oid], "phase6"):
            mismatches["phase5_to_phase6_generation_mismatch"] += 1
        if str(p5[oid].get("market_context_id") or "") != str(p6[oid].get("market_context_id") or ""):
            mismatches["phase5_to_phase6_market_context_mismatch"] += 1
    for oid in p5_entry & set(evidence):
        if _gid(p5[oid], "phase5") != _gid(evidence[oid], "lane_evidence"):
            mismatches["entryable_lane_generation_mismatch"] += 1
        if str(p5[oid].get("market_context_id") or "") != str(evidence[oid].get("market_context_id") or ""):
            mismatches["entryable_lane_market_context_mismatch"] += 1
    return {
        "model": "S8_P0_COHORT_CAUSAL_FORENSIC_READONLY_V1",
        "source_release_sha": SOURCE_SHA,
        "observer_time_utc": datetime.now(timezone.utc).isoformat(),
        "observation_only": True,
        "ready_authority_changed": False,
        "paper_be_live_access": False,
        "raw_symbol_or_ids_exported": False,
        "cohort_anchor": "PHASE4_OPPORTUNITY_SET_ONLY",
        "phases": stages,
        "funnel": {
            "phase4_total": len(cohort_ids),
            "phase4_has_generation": len(p4_gen),
            "phase4_missing_generation": len(cohort_ids - p4_gen),
            "phase5_has_generation": len(p5_gen),
            "phase5_entryable": len(p5_entry),
            "phase5_wait_or_other": len(p5) - len(p5_entry),
            "lane_evidence_total": len(evidence),
            "lane_no_reviewable_match": len(no_match),
            "lane_no_reviewable_diagnostics": dict(sorted(lane_analysis.items())),
            "phase6_qualified": sum(r.get("qualification_status") == "QUALIFIED_RESEARCH_CANDIDATE" for r in data["phase6"]),
        },
        "lane_t0_detail": _t0_lane_evidence_detail(
            data["lane_evidence"], lookup["phase6"],
            _stamp(states["lane_evidence"].get("evaluated_at")),
        ),
        "phase8_authority_mode": (
            states["phase8"].get("authority_mode")
            if states["phase8"].get("authority_mode") in ("CANONICAL_PENDING", "CANONICAL_ACTIVE")
            else "UNVERIFIED"
        ),
        "phase8_ready_registry_count": (
            len(states["phase8"]["ready_registry"])
            if isinstance(states["phase8"].get("ready_registry"), list)
            else None
        ),
        "phase8_ready_mutation": (
            states["phase8"].get("ready_mutation")
            if isinstance(states["phase8"].get("ready_mutation"), bool)
            else None
        ),
        "identity_check_counts": dict(sorted(mismatches.items())),
        "causal_classification": "COUNTS_ONLY_NO_FALSE_NEGATIVE_CONCLUSION",
    }


def main() -> int:
    if len(sys.argv) != 1:
        print('BLOCKED_ARGUMENTS', file=sys.stderr)
        return 2
    if os.geteuid() != 0:
        print('BLOCKED_ROOT_REQUIRED', file=sys.stderr)
        return 4
    try:
        values = {name: _safe_file(STATE / path) for name, path in FILES.items()}
        output = summarize(values)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        # Do not leak path or payload. Bounded classification only.
        label = str(exc).split(":", 1)[0]
        label = label if label.isupper() and len(label) <= 65 else type(exc).__name__.upper()
        print("BLOCKED_" + label, file=sys.stderr)
        return 4
    print(json.dumps(output, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
