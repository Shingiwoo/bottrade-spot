#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import tempfile
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R41_ROOT = APP_ROOT / "research/spot_v4_r4_1_target_depth_profile_evidence_v1"
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_r5_rebuild_forward_promotion_cohort_v1"

MIN_DECISIVE_PER_CELL = 30
MIN_TP1_FIRST_RATE_PCT = 65.0
REVIEW_CELLS = (
    "FAST_BREAKOUT",
    "FAST_PULLBACK",
    "FAST_MOMENTUM",
    "FAST_REVERSAL_EXHAUSTION",
    "MEDIUM_BREAKOUT",
    "MEDIUM_PULLBACK",
    "MEDIUM_MOMENTUM",
    "MEDIUM_TREND_FOLLOWING",
    "MEDIUM_REVERSAL_EXHAUSTION",
    "SWING_BREAKOUT",
    "SWING_PULLBACK",
    "SWING_MOMENTUM",
    "SWING_TREND_FOLLOWING",
    "SWING_REVERSAL_RECLAIM",
)
HORIZON_KEYS = ("1h","3h","6h","12h","24h","48h","72h","5d","7d")

SAFETY = {
    "automatic_promotion": False,
    "historical_backfill": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "target_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "outcome_feedback_to_membership": False,
    "outcome_feedback_to_strategy": False,
    "outcome_feedback_to_profile": False,
}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def iso(value: Any) -> str | None:
    dt = parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def fnum(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, Mapping):
            out.append(dict(value))
    return out


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(dict(payload), handle, indent=2, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def atomic_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(dict(row), sort_keys=True, ensure_ascii=False))
                handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        existing = load_json(path)
        if digest(existing) != digest(dict(payload)):
            raise RuntimeError(f"IMMUTABLE_MEMBERSHIP_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def verify_r41_registration(reg: Mapping[str, Any], *, cutover_at: datetime) -> list[str]:
    failures: list[str] = []
    if str(reg.get("model") or "") != "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1":
        failures.append("R41_MODEL_MISMATCH")
    if str(reg.get("status") or "") != "EXACT_EVALUATION_PLAN_FROZEN":
        failures.append("R41_STATUS_INVALID")
    stored = str(reg.get("registration_sha256") or "")
    check = dict(reg)
    check.pop("registration_sha256", None)
    if not stored or digest(check) != stored:
        failures.append("R41_REGISTRATION_HASH_MISMATCH")
    if reg.get("r5_cohort_eligible") is not True:
        failures.append("R5_ELIGIBILITY_FALSE")
    if reg.get("r4_promotion_cohort_eligible") is not True:
        failures.append("R4_PROMOTION_ELIGIBILITY_FALSE")
    decision = parse_dt(reg.get("decision_at"))
    if decision is None:
        failures.append("DECISION_AT_INVALID")
    elif decision < cutover_at:
        failures.append("DECISION_BEFORE_R41_CUTOVER")
    if str(reg.get("r5_cohort_reason") or "") != "POST_R4_1_ACTIVATION_EXACT_EVALUATION_PLAN":
        failures.append("R5_COHORT_REASON_INVALID")
    cell = str(reg.get("owner_cell") or "")
    lane = str(reg.get("owner_lane") or reg.get("canonical_lane") or "").upper()
    strategy = str(reg.get("origin_primary_strategy") or "").upper()
    if cell not in REVIEW_CELLS:
        failures.append("OWNER_CELL_INVALID")
    if cell and lane and not cell.startswith(lane + "_"):
        failures.append("OWNER_LANE_CELL_MISMATCH")
    if cell and strategy and cell != f"{lane}_{strategy}":
        failures.append("OWNER_STRATEGY_CELL_MISMATCH")
    for key in (
        "signal_id","signal_plan_hash","origin_event_id","opportunity_id","generation_id",
        "generation_instance_id","market_context_id","entry_plan_id"
    ):
        if not str(reg.get(key) or ""):
            failures.append(f"IDENTITY_MISSING:{key}")
    if reg.get("network_fetch_by_r4_1") is not False:
        failures.append("R41_NETWORK_BOUNDARY_INVALID")
    return sorted(set(failures))


def freeze_member(reg: Mapping[str, Any], *, captured_at: datetime, cutover_at: datetime) -> dict[str, Any]:
    failures = verify_r41_registration(reg, cutover_at=cutover_at)
    if failures:
        raise RuntimeError("MEMBERSHIP_REJECTED:" + ",".join(failures))
    profile = reg.get("profile") if isinstance(reg.get("profile"), Mapping) else {}
    member = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "R5_MEMBER_FROZEN",
        "captured_at": iso(captured_at),
        "cohort_cutover_at": iso(cutover_at),
        "membership_source": "R4_1_OUTCOME_INDEPENDENT_REGISTRATION",
        "r41_registration_sha256": reg.get("registration_sha256"),
        "signal_id": reg.get("signal_id"),
        "symbol": reg.get("symbol"),
        "decision_at": reg.get("decision_at"),
        "signal_plan_hash": reg.get("signal_plan_hash"),
        "origin_event_id": reg.get("origin_event_id"),
        "opportunity_id": reg.get("opportunity_id"),
        "generation_id": reg.get("generation_id"),
        "generation_instance_id": reg.get("generation_instance_id"),
        "market_context_id": reg.get("market_context_id"),
        "entry_plan_id": reg.get("entry_plan_id"),
        "owner_cell": reg.get("owner_cell"),
        "owner_lane": reg.get("owner_lane"),
        "origin_primary_strategy": reg.get("origin_primary_strategy"),
        "promotion_semantics_eligible": reg.get("promotion_semantics_eligible") is True,
        "profile_id": profile.get("profile_id"),
        "profile_evaluation_eligible": profile.get("profile_evaluation_eligible") is True,
        "profile_snapshot_sha256": profile.get("profile_snapshot_sha256"),
        "target_count": reg.get("target_count"),
        "target_ladder_sha256": reg.get("target_ladder_sha256"),
        "membership_reads_outcome": False,
        "historical_backfill": False,
        "automatic_promotion": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **SAFETY,
    }
    member["membership_sha256"] = digest(member)
    return member


def eval_index(rows: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
        sid = str(identity.get("signal_id") or "")
        if sid:
            out[sid] = dict(row)
    return out


def verify_eval(member: Mapping[str, Any], row: Mapping[str, Any]) -> list[str]:
    failures: list[str] = []
    if str(row.get("model") or "") != "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1":
        failures.append("EVAL_MODEL_MISMATCH")
    stored = str(row.get("row_sha256") or "")
    check = dict(row)
    check.pop("row_sha256", None)
    if not stored or digest(check) != stored:
        failures.append("EVAL_ROW_HASH_MISMATCH")
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    pairs = {
        "signal_id": member.get("signal_id"),
        "signal_plan_hash": member.get("signal_plan_hash"),
        "origin_event_id": member.get("origin_event_id"),
        "opportunity_id": member.get("opportunity_id"),
        "generation_id": member.get("generation_id"),
        "generation_instance_id": member.get("generation_instance_id"),
        "market_context_id": member.get("market_context_id"),
        "entry_plan_id": member.get("entry_plan_id"),
    }
    for key, expected in pairs.items():
        if str(identity.get(key) or "") != str(expected or ""):
            failures.append(f"EVAL_IDENTITY_MISMATCH:{key}")
    cohort = row.get("cohort") if isinstance(row.get("cohort"), Mapping) else {}
    if cohort.get("r5_cohort_eligible") is not True:
        failures.append("EVAL_R5_ELIGIBILITY_FALSE")
    strategy = row.get("strategy") if isinstance(row.get("strategy"), Mapping) else {}
    if str(strategy.get("owner_cell") or "") != str(member.get("owner_cell") or ""):
        failures.append("EVAL_OWNER_CELL_MISMATCH")
    if str(strategy.get("origin_primary_strategy") or "") != str(member.get("origin_primary_strategy") or ""):
        failures.append("EVAL_STRATEGY_MISMATCH")
    return sorted(set(failures))


def classify_observation(member: Mapping[str, Any], row: Mapping[str, Any] | None) -> dict[str, Any]:
    base = {
        "signal_id": member.get("signal_id"),
        "owner_cell": member.get("owner_cell"),
        "profile_id": member.get("profile_id"),
        "promotion_semantics_eligible": member.get("promotion_semantics_eligible"),
        "profile_evaluation_eligible": member.get("profile_evaluation_eligible"),
    }
    if not isinstance(row, Mapping):
        return {**base, "state": "WAIT_EVALUATION_ROW", "decisive": False, "integrity_errors": []}
    failures = verify_eval(member, row)
    if failures:
        return {**base, "state": "INTEGRITY_ERROR", "decisive": False, "integrity_errors": failures}

    first = row.get("first_edge") if isinstance(row.get("first_edge"), Mapping) else {}
    target = row.get("target_depth") if isinstance(row.get("target_depth"), Mapping) else {}
    parity = str(first.get("r4_parity") or "")
    outcome = str(first.get("outcome") or "")
    if parity == "FAIL":
        state = "INTEGRITY_ERROR"
        decisive = False
        errors = ["R4_R41_FIRST_EDGE_PARITY_FAIL"]
    elif parity in {"WAIT_A2_SOURCE_LAG", "WAIT_R4_SOURCE_LAG"}:
        state = "WAIT_SOURCE_SYNC"
        decisive = False
        errors = []
    elif outcome in {"TP1_FIRST", "STOP_FIRST"} and parity == "PASS":
        state = outcome
        decisive = True
        errors = []
    elif outcome == "AMBIGUOUS" and parity == "PASS":
        state = "AMBIGUOUS"
        decisive = False
        errors = []
    elif outcome == "WAIT_MATURITY" and parity == "PASS_WAIT_BOTH_NONTERMINAL":
        state = "WAIT_MATURITY"
        decisive = False
        errors = []
    elif outcome == "WAIT_MATURITY" and parity in {"WAIT_R4_TERMINAL", ""}:
        state = "WAIT_MATURITY"
        decisive = False
        errors = []
    else:
        state = "WAIT_SYNC_OR_OUTCOME"
        decisive = False
        errors = []

    return {
        **base,
        "state": state,
        "decisive": decisive,
        "integrity_errors": errors,
        "first_edge_outcome": outcome,
        "first_edge_event_at": first.get("event_at"),
        "r4_parity": parity,
        "highest_tp_hit": int(target.get("highest_tp_hit") or 0),
        "target_leader": target.get("target_leader"),
        "highest_target_return_pct": target.get("highest_target_return_pct"),
        "target_hits": target.get("target_hits") if isinstance(target.get("target_hits"), list) else [],
        "depth_state": target.get("state"),
        "depth_terminal": target.get("terminal"),
        "later_invalidation_at": target.get("later_invalidation_at"),
        "mfe_pct": target.get("mfe_pct_until_depth_terminal_or_latest"),
        "mae_pct": target.get("mae_pct_until_depth_terminal_or_latest"),
        "multi_horizon": row.get("multi_horizon") if isinstance(row.get("multi_horizon"), Mapping) else {},
        "profile": row.get("profile") if isinstance(row.get("profile"), Mapping) else {},
        "evaluation_row_sha256": row.get("row_sha256"),
        "evaluation_observed_at": row.get("observed_at"),
    }


def gate_row(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    states = Counter(str(x.get("state") or "UNKNOWN") for x in rows)
    semantic_rows = [x for x in rows if x.get("promotion_semantics_eligible") is True]
    semantic_decisive = [x for x in semantic_rows if x.get("decisive") is True]
    tp1 = sum(x.get("state") == "TP1_FIRST" for x in semantic_decisive)
    stop = sum(x.get("state") == "STOP_FIRST" for x in semantic_decisive)
    decisive = tp1 + stop
    rate = 100.0 * tp1 / decisive if decisive else None
    semantics_gate = bool(rows) and bool(semantic_rows)
    sample_gate = decisive >= MIN_DECISIVE_PER_CELL
    rate_gate = rate is not None and rate >= MIN_TP1_FIRST_RATE_PCT
    gate_met = bool(semantics_gate and sample_gate and rate_gate)

    if not semantics_gate:
        gate_status = "WAIT_STRATEGY_SEMANTICS"
    elif not sample_gate:
        gate_status = "WAIT_SAMPLE"
    elif not rate_gate:
        gate_status = "WAIT_RATE"
    else:
        gate_status = "REVIEW_GATE_MET_NO_AUTOMATIC_PROMOTION"

    highest = Counter(str(int(x.get("highest_tp_hit") or 0)) for x in rows)
    max_target = max((int(x.get("highest_tp_hit") or 0) for x in rows), default=0)
    reach = {
        f"TP{level}": sum(int(x.get("highest_tp_hit") or 0) >= level for x in rows)
        for level in range(1, max(10, max_target) + 1)
    }
    tp1_reach = reach.get("TP1", 0)
    conversion = {
        key: (round(100.0 * count / tp1_reach, 6) if tp1_reach else None)
        for key, count in reach.items()
    }

    horizon: dict[str, Any] = {}
    for key in HORIZON_KEYS:
        mature: list[Mapping[str, Any]] = []
        for obs in rows:
            mh = obs.get("multi_horizon") if isinstance(obs.get("multi_horizon"), Mapping) else {}
            horizons = mh.get("horizons") if isinstance(mh.get("horizons"), Mapping) else {}
            h = horizons.get(key) if isinstance(horizons.get(key), Mapping) else {}
            if h.get("state") == "MATURE_COMPLETE" and h.get("data_complete") is True:
                mature.append(h)
        mfes = [fnum(x.get("mfe_pct")) for x in mature]
        maes = [fnum(x.get("mae_pct")) for x in mature]
        closes = [fnum(x.get("close_return_pct")) for x in mature]
        mfes = [x for x in mfes if x is not None]
        maes = [x for x in maes if x is not None]
        closes = [x for x in closes if x is not None]
        horizon[key] = {
            "mature_complete_count": len(mature),
            "median_mfe_pct": round(statistics.median(mfes), 8) if mfes else None,
            "median_mae_pct": round(statistics.median(maes), 8) if maes else None,
            "median_close_return_pct": round(statistics.median(closes), 8) if closes else None,
        }

    return {
        "registered_count": len(rows),
        "promotion_semantics_eligible_count": len(semantic_rows),
        "decisive_count_all_research": sum(x.get("decisive") is True for x in rows),
        "promotion_gate_decisive_count": decisive,
        "tp1_first_count": tp1,
        "stop_first_count": stop,
        "ambiguous_count": states["AMBIGUOUS"],
        "wait_maturity_count": states["WAIT_MATURITY"] + states["WAIT_SYNC_OR_OUTCOME"],
        "source_sync_wait_count": states["WAIT_SOURCE_SYNC"],
        "integrity_error_count": states["INTEGRITY_ERROR"],
        "tp1_first_rate_pct_decisive": round(rate, 6) if rate is not None else None,
        "strategy_semantics_gate_pass": semantics_gate,
        "sample_gate_pass": sample_gate,
        "rate_gate_pass": rate_gate,
        "gate_pass": gate_met,
        "gate_status": gate_status,
        "state_counts": dict(sorted(states.items())),
        "highest_tp_hit_distribution": dict(sorted(highest.items(), key=lambda x: int(x[0]))),
        "tp_reach_counts": reach,
        "tp_conversion_from_tp1_pct": conversion,
        "multi_horizon": horizon,
    }


def profile_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    states = Counter(str(x.get("state") or "UNKNOWN") for x in rows)
    decisive = [x for x in rows if x.get("decisive") is True]
    tp1 = sum(x.get("state") == "TP1_FIRST" for x in decisive)
    stop = sum(x.get("state") == "STOP_FIRST" for x in decisive)
    highest = Counter(str(int(x.get("highest_tp_hit") or 0)) for x in rows)
    return {
        "registered_count": len(rows),
        "decisive_count": len(decisive),
        "tp1_first_count": tp1,
        "stop_first_count": stop,
        "tp1_first_rate_pct_decisive": round(100.0 * tp1 / len(decisive), 6) if decisive else None,
        "highest_tp_hit_distribution": dict(sorted(highest.items(), key=lambda x: int(x[0]))),
        "source_sync_wait_count": states["WAIT_SOURCE_SYNC"],
        "integrity_error_count": states["INTEGRITY_ERROR"],
        "promotion_authority": False,
    }


def run_once(*, r41_root: Path, state_root: Path, now: datetime | None = None) -> dict[str, Any]:
    observed = (now or datetime.now(UTC)).astimezone(UTC)
    upstream_state = load_json(r41_root / "state.json")
    cutover = parse_dt(upstream_state.get("activated_at"))
    if cutover is None:
        raise RuntimeError("R41_CUTOVER_MISSING")

    state_path = state_root / "state.json"
    state = load_json(state_path)
    if not state:
        state = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activated_at": iso(observed),
            "cohort_cutover_at": iso(cutover),
            "cohort_cutover_source": "R4_1_ACTIVATED_AT",
            "minimum_decisive_per_review_cell": MIN_DECISIVE_PER_CELL,
            "minimum_tp1_first_rate_pct": MIN_TP1_FIRST_RATE_PCT,
            "review_cells": list(REVIEW_CELLS),
            **SAFETY,
        }
        atomic_json(state_path, state)
    state_cutover = parse_dt(state.get("cohort_cutover_at"))
    if state_cutover != cutover:
        raise RuntimeError("R5_CUTOVER_DRIFT")
    if int(state.get("minimum_decisive_per_review_cell") or 0) != MIN_DECISIVE_PER_CELL:
        raise RuntimeError("R5_SAMPLE_GATE_DRIFT")
    if float(state.get("minimum_tp1_first_rate_pct") or 0.0) != MIN_TP1_FIRST_RATE_PCT:
        raise RuntimeError("R5_RATE_GATE_DRIFT")
    if tuple(state.get("review_cells") or []) != REVIEW_CELLS:
        raise RuntimeError("R5_REVIEW_CELL_DRIFT")

    errors: list[dict[str, Any]] = []
    created = 0
    source_regs = [load_json(p) for p in sorted((r41_root / "registrations").glob("BSP-*.json"))]
    eligible_source = [x for x in source_regs if x.get("r5_cohort_eligible") is True]
    for reg in eligible_source:
        sid = str(reg.get("signal_id") or "")
        if not sid:
            continue
        path = state_root / "members" / f"{sid}.json"
        if path.is_file():
            continue
        try:
            member = freeze_member(reg, captured_at=observed, cutover_at=cutover)
            if immutable_json(path, member):
                created += 1
        except RuntimeError as exc:
            errors.append({"signal_id": sid, "error": str(exc)})

    members = [load_json(p) for p in sorted((state_root / "members").glob("BSP-*.json"))]
    evals = eval_index(load_jsonl(r41_root / "evaluation_dataset.jsonl"))
    observations: list[dict[str, Any]] = []
    for member in members:
        obs = classify_observation(member, evals.get(str(member.get("signal_id") or "")))
        observations.append(obs)

    dataset: list[dict[str, Any]] = []
    for member, obs in zip(members, observations):
        row = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "observed_at": iso(observed),
            "member": member,
            "observation": obs,
            "membership_outcome_independent": True,
            "automatic_promotion": False,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            **SAFETY,
        }
        row["row_sha256"] = digest(row)
        dataset.append(row)
    atomic_jsonl(state_root / "cohort_dataset.jsonl", dataset)

    by_cell_rows: dict[str, list[dict[str, Any]]] = {cell: [] for cell in REVIEW_CELLS}
    by_profile_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_strategy_profile_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for member, obs in zip(members, observations):
        cell = str(member.get("owner_cell") or "")
        if cell in by_cell_rows:
            by_cell_rows[cell].append(obs)
        if member.get("profile_evaluation_eligible") is True and member.get("profile_id"):
            pid = str(member["profile_id"])
            by_profile_rows[pid].append(obs)
            by_strategy_profile_rows[f"{cell}|{pid}"].append(obs)

    by_cell = {cell: gate_row(by_cell_rows[cell]) for cell in REVIEW_CELLS}
    by_profile = {key: profile_summary(rows) for key, rows in sorted(by_profile_rows.items())}
    by_strategy_profile = {key: profile_summary(rows) for key, rows in sorted(by_strategy_profile_rows.items())}
    passed = [cell for cell in REVIEW_CELLS if by_cell[cell]["gate_pass"]]

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_R5_COHORT" if not errors else "R5_COHORT_WITH_FAIL_CLOSED_ERRORS",
        "observed_at": iso(observed),
        "activated_at": state.get("activated_at"),
        "cohort_cutover_at": state.get("cohort_cutover_at"),
        "source_r41_registration_count": len(source_regs),
        "source_r41_r5_eligible_count": len(eligible_source),
        "member_count": len(members),
        "new_member_count": created,
        "decisive_count": sum(x.get("decisive") is True for x in observations),
        "source_sync_wait_count": sum(x.get("state") == "WAIT_SOURCE_SYNC" for x in observations),
        "integrity_error_count": sum(x.get("state") == "INTEGRITY_ERROR" for x in observations),
        "minimum_decisive_per_review_cell": MIN_DECISIVE_PER_CELL,
        "minimum_tp1_first_rate_pct": MIN_TP1_FIRST_RATE_PCT,
        "review_cells": list(REVIEW_CELLS),
        "cells_passing_frozen_gate": passed,
        "by_cell": by_cell,
        "by_profile": by_profile,
        "by_strategy_profile": by_strategy_profile,
        "promotion_decision": "NOT_PERFORMED",
        "automatic_promotion": False,
        "membership_source": "R4_1_OUTCOME_INDEPENDENT_REGISTRATION",
        "market_data_fetch": False,
        "network_fetch": False,
        "cycle_error_count": len(errors),
        "cycle_errors": errors,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **SAFETY,
    }
    atomic_json(state_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--r4-1-root", dest="r41_root", type=Path, default=DEFAULT_R41_ROOT)
    p.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    args = p.parse_args()
    summary = run_once(r41_root=args.r41_root, state_root=args.state_root)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
