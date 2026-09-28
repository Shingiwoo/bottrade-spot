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
import tempfile
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R4_ROOT = APP_ROOT / "research/spot_v4_r4_exact_forward_outcome_adjudicator_v1"
DEFAULT_READY = APP_ROOT / "research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_A2_ROOT = APP_ROOT / "research/spot_v4_multi_horizon_outcome_dataset_v1"
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_r4_1_target_depth_profile_evidence_v1"

LANE_TARGET_CAP = {"FAST": 3, "MEDIUM": 5, "SWING": 10}
EPS = 1e-12

MUTATION_CONTRACT = {
    "production_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "target_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "outcome_feedback_to_strategy": False,
    "outcome_feedback_to_profile": False,
}


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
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
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, Mapping):
            rows.append(dict(value))
    return rows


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
            raise RuntimeError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def ready_by_signal(feed: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for raw in feed.get("signals") or []:
        if not isinstance(raw, Mapping):
            continue
        sid = str(raw.get("signal_id") or "")
        if sid:
            out[sid] = dict(raw)
    return out


def a2_by_signal(rows: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for raw in rows:
        identity = raw.get("identity") if isinstance(raw.get("identity"), Mapping) else {}
        sid = str(identity.get("signal_id") or "")
        if sid:
            out[sid] = dict(raw)
    return out


def verify_r4_registration(raw: Mapping[str, Any]) -> None:
    if str(raw.get("model") or "") != "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1":
        raise RuntimeError("R4_REGISTRATION_MODEL_MISMATCH")
    stored = str(raw.get("registration_sha256") or "")
    check = dict(raw)
    check.pop("registration_sha256", None)
    if not stored or digest(check) != stored:
        raise RuntimeError("R4_REGISTRATION_HASH_MISMATCH")
    if raw.get("signal_plan_fingerprint_verified") is not True:
        raise RuntimeError("R4_PLAN_FINGERPRINT_NOT_VERIFIED")
    if raw.get("legacy_paper_outcome_read") is not False:
        raise RuntimeError("R4_LEGACY_OUTCOME_BOUNDARY_UNSAFE")
    if raw.get("outcome_feedback_to_strategy") is not False:
        raise RuntimeError("R4_OUTCOME_FEEDBACK_BOUNDARY_UNSAFE")


def extract_targets(plan: Mapping[str, Any]) -> list[dict[str, Any]]:
    lane = str(plan.get("lane") or "").upper()
    cap = LANE_TARGET_CAP.get(lane)
    if cap is None:
        raise RuntimeError("TARGET_LANE_UNSUPPORTED")
    rows = [x for x in plan.get("targets") or [] if isinstance(x, Mapping)]
    if not rows:
        raise RuntimeError("TARGET_LADDER_EMPTY")

    entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
    entry = fnum(entry_plan.get("entry_reference"))
    if entry is None or entry <= 0:
        raise RuntimeError("TARGET_ENTRY_INVALID")

    targets: list[dict[str, Any]] = []
    previous = entry
    for index, raw in enumerate(rows, start=1):
        level = int(raw.get("level") or index)
        price = fnum(raw.get("price"))
        if level != index:
            raise RuntimeError("TARGET_LEVEL_SEQUENCE_INVALID")
        if price is None or price <= previous + EPS:
            raise RuntimeError("TARGET_PRICE_SEQUENCE_INVALID")
        targets.append({
            "level": level,
            "label": f"TP{level}",
            "price": price,
            "return_pct": fnum(raw.get("return_pct")),
            "rr": fnum(raw.get("rr")),
            "kind": raw.get("kind"),
            "source": raw.get("source"),
        })
        previous = price

    if len(targets) > cap:
        raise RuntimeError("TARGET_LADDER_EXCEEDS_LANE_CAP")
    return targets


def profile_snapshot(plan: Mapping[str, Any], r4: Mapping[str, Any]) -> dict[str, Any]:
    annotations = plan.get("research_annotations") if isinstance(plan.get("research_annotations"), Mapping) else {}
    raw = annotations.get("strategy_profile") if isinstance(annotations.get("strategy_profile"), Mapping) else {}
    decision = parse_dt(plan.get("decision_at"))
    evidence_at = parse_dt(raw.get("evidence_as_of"))
    owner_strategy = str(r4.get("origin_primary_strategy") or "")
    annotated_strategy = str(raw.get("strategy_id") or "")
    owner_lane = str(r4.get("owner_lane") or r4.get("canonical_lane") or "").upper()
    annotated_lane = str(raw.get("lane") or "").upper()
    profile_id = str(raw.get("profile_id") or "")

    reasons: list[str] = []
    if not raw:
        reasons.append("PROFILE_ANNOTATION_UNAVAILABLE")
    if str(raw.get("status") or "") != "AVAILABLE_EXACT_IDENTITY":
        reasons.append("PROFILE_STATUS_NOT_EXACT_AVAILABLE")
    if not profile_id:
        reasons.append("PROFILE_ID_MISSING")
    if annotated_strategy != owner_strategy:
        reasons.append("PROFILE_STRATEGY_MISALIGNED_WITH_R3_OWNER")
    if annotated_lane != owner_lane:
        reasons.append("PROFILE_LANE_MISALIGNED_WITH_R3_OWNER")
    if decision is None or evidence_at is None or evidence_at > decision:
        reasons.append("PROFILE_EVIDENCE_NOT_CAUSAL_PRE_DECISION")
    if raw.get("used_for_decision") is not False:
        reasons.append("PROFILE_DECISION_DEPENDENCY_UNSAFE")

    eligible = not reasons
    return {
        "profile_id": profile_id or None,
        "annotated_strategy_id": annotated_strategy or None,
        "annotated_lane": annotated_lane or None,
        "evidence_as_of": iso(evidence_at),
        "source_evidence_status": raw.get("source_evidence_status"),
        "source_reason_codes": list(raw.get("source_reason_codes") or []),
        "profile_evaluation_eligible": eligible,
        "profile_evaluation_reason_codes": reasons if reasons else ["ALIGNED_CAUSAL_EXACT_PROFILE_ANNOTATION"],
        "profile_authority": "RESEARCH_ANNOTATION_ONLY",
        "profile_snapshot_sha256": digest(dict(raw)) if raw else None,
        "raw_profile_annotation": dict(raw),
    }


def freeze_registration(
    *,
    r4: Mapping[str, Any],
    ready: Mapping[str, Any],
    activated_at: datetime,
    registered_at: datetime,
) -> dict[str, Any]:
    verify_r4_registration(r4)
    sid = str(r4.get("signal_id") or "")
    if sid != str(ready.get("signal_id") or ""):
        raise RuntimeError("SIGNAL_ID_MISMATCH")
    if ready.get("canonical_ready") is not True or ready.get("immutable") is not True:
        raise RuntimeError("READY_NOT_IMMUTABLE_CANONICAL")
    plan = ready.get("plan")
    if not isinstance(plan, Mapping):
        raise RuntimeError("READY_PLAN_MISSING")
    plan_hash = str(ready.get("plan_hash") or "")
    if not plan_hash or digest(plan) != plan_hash:
        raise RuntimeError("READY_PLAN_HASH_MISMATCH")
    if plan_hash != str(r4.get("signal_plan_hash") or ""):
        raise RuntimeError("R4_READY_PLAN_HASH_MISMATCH")

    for name, ready_value in (
        ("opportunity_id", plan.get("opportunity_id")),
        ("generation_id", plan.get("generation_id")),
        ("market_context_id", (plan.get("market_context") or {}).get("market_context_id")),
        ("entry_plan_id", (plan.get("entry_plan") or {}).get("entry_policy_id")),
    ):
        if str(r4.get(name) or "") != str(ready_value or ""):
            raise RuntimeError(f"R4_READY_IDENTITY_MISMATCH:{name}")

    targets = extract_targets(plan)
    decision = parse_dt(plan.get("decision_at"))
    if decision is None:
        raise RuntimeError("DECISION_AT_MISSING")
    profile = profile_snapshot(plan, r4)

    r5_eligible = bool(r4.get("promotion_cohort_eligible") is True and decision >= activated_at)
    reg = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "EXACT_EVALUATION_PLAN_FROZEN",
        "registered_at": iso(registered_at),
        "activated_at": iso(activated_at),
        "signal_id": sid,
        "symbol": str(plan.get("symbol") or ready.get("symbol") or "").upper(),
        "side": str(plan.get("side") or ready.get("side") or "").upper(),
        "decision_at": iso(decision),
        "signal_plan_hash": plan_hash,
        "r4_registration_sha256": r4.get("registration_sha256"),
        "origin_event_id": r4.get("origin_event_id"),
        "origin_primary_strategy": r4.get("origin_primary_strategy"),
        "owner_cell": r4.get("owner_cell"),
        "owner_lane": r4.get("owner_lane"),
        "canonical_lane": r4.get("canonical_lane"),
        "promotion_semantics_eligible": r4.get("promotion_semantics_eligible"),
        "opportunity_id": r4.get("opportunity_id"),
        "generation_id": r4.get("generation_id"),
        "generation_instance_id": r4.get("generation_instance_id"),
        "market_context_id": r4.get("market_context_id"),
        "entry_plan_id": r4.get("entry_plan_id"),
        "entry_reference": r4.get("entry_reference"),
        "structural_stop": r4.get("structural_stop"),
        "target_count": len(targets),
        "targets": targets,
        "target_ladder_sha256": digest(targets),
        "target_ladder_source": "IMMUTABLE_CANONICAL_READY_PLAN",
        "target_mutation": False,
        "r4_promotion_cohort_eligible": r4.get("promotion_cohort_eligible"),
        "r5_cohort_eligible": r5_eligible,
        "r5_cohort_reason": "POST_R4_1_ACTIVATION_EXACT_EVALUATION_PLAN" if r5_eligible else "PRE_R4_1_ACTIVATION_VALIDATION_ONLY",
        "profile": profile,
        "profile_used_for_outcome": False,
        "strategy_used_for_outcome": False,
        "a2_market_path_source": "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1_CACHE",
        "network_fetch_by_r4_1": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    reg["registration_sha256"] = digest(reg)
    return reg


def read_cache(path: Path) -> list[dict[str, Any]]:
    rows = load_jsonl(path)
    unique: dict[int, dict[str, Any]] = {}
    for row in rows:
        try:
            open_ms = int(row["open_ms"])
            close_ms = int(row["close_ms"])
            high = float(row["high"])
            low = float(row["low"])
            close = float(row["close"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        unique[open_ms] = {
            "open_ms": open_ms,
            "close_ms": close_ms,
            "high": high,
            "low": low,
            "close": close,
        }
    return [unique[k] for k in sorted(unique)]


def eligible_new_bars(
    registration: Mapping[str, Any],
    cached: list[Mapping[str, Any]],
    prior: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], str | None]:
    decision = parse_dt(registration.get("decision_at"))
    if decision is None:
        return [], "DECISION_AT_INVALID"
    first_open_ms = ((int(decision.timestamp() * 1000) // 60_000) + 1) * 60_000
    prior_close = prior.get("last_processed_close_ms")
    expected_open = int(prior_close) + 1 if prior_close is not None else first_open_ms

    rows = [dict(x) for x in cached if int(x.get("open_ms") or -1) >= expected_open]
    if not rows:
        return [], None
    if int(rows[0]["open_ms"]) != expected_open:
        return [], "A2_CACHE_START_GAP"
    previous = expected_open
    for index, row in enumerate(rows):
        if index and int(row["open_ms"]) != previous + 60_000:
            return [], "A2_CACHE_SEQUENCE_GAP"
        previous = int(row["open_ms"])
    return rows, None


def new_depth_state(registration: Mapping[str, Any]) -> dict[str, Any]:
    targets = []
    for raw in registration.get("targets") or []:
        targets.append({
            **dict(raw),
            "hit": False,
            "hit_at": None,
            "time_to_hit_bar_close_min": None,
        })
    entry = float(registration["entry_reference"])
    return {
        "signal_id": registration["signal_id"],
        "registration_sha256": registration["registration_sha256"],
        "first_edge_outcome": "WAIT_MATURITY",
        "first_edge_event_at": None,
        "first_edge_decisive": False,
        "first_edge_reason": "NO_TP1_OR_STOP_FIRST_TOUCH_YET",
        "depth_state": "COLLECTING",
        "depth_terminal": False,
        "depth_terminal_reason": None,
        "depth_terminal_at": None,
        "depth_ambiguous": False,
        "highest_tp_hit": 0,
        "target_leader": None,
        "highest_target_return_pct": None,
        "target_hits": targets,
        "later_invalidation_at": None,
        "path_max_high": entry,
        "path_min_low": entry,
        "mfe_pct": 0.0,
        "mae_pct": 0.0,
        "last_processed_close_ms": None,
        "evaluated_through": None,
        "processed_bar_count_total": 0,
    }


def _refresh_target_summary(state: dict[str, Any]) -> None:
    hit = [x for x in state["target_hits"] if x.get("hit") is True]
    highest = max((int(x["level"]) for x in hit), default=0)
    state["highest_tp_hit"] = highest
    state["target_leader"] = f"TP{highest}" if highest else None
    highest_row = next((x for x in hit if int(x["level"]) == highest), None)
    state["highest_target_return_pct"] = highest_row.get("return_pct") if highest_row else None


def advance_depth(
    registration: Mapping[str, Any],
    prior: Mapping[str, Any] | None,
    bars: list[Mapping[str, Any]],
) -> dict[str, Any]:
    state = dict(prior) if prior else new_depth_state(registration)
    if state.get("registration_sha256") != registration.get("registration_sha256"):
        raise RuntimeError("DEPTH_REGISTRATION_DRIFT")
    if state.get("depth_terminal") is True:
        return state

    entry = float(registration["entry_reference"])
    stop = float(registration["structural_stop"])
    decision = parse_dt(registration["decision_at"])
    if decision is None:
        raise RuntimeError("DEPTH_DECISION_INVALID")

    targets = state.get("target_hits")
    if not isinstance(targets, list) or not targets:
        raise RuntimeError("DEPTH_TARGET_STATE_INVALID")
    tp1 = float(targets[0]["price"])
    max_high = float(state.get("path_max_high") or entry)
    min_low = float(state.get("path_min_low") or entry)
    first_edge = str(state.get("first_edge_outcome") or "WAIT_MATURITY")

    for row in bars:
        high = float(row["high"])
        low = float(row["low"])
        close_ms = int(row["close_ms"])
        event_dt = datetime.fromtimestamp(close_ms / 1000.0, tz=UTC)
        event_at = iso(event_dt)
        max_high = max(max_high, high)
        min_low = min(min_low, low)
        hit_stop = low <= stop + EPS

        if first_edge == "WAIT_MATURITY":
            hit_tp1 = high + EPS >= tp1
            if hit_tp1 and hit_stop:
                state.update({
                    "first_edge_outcome": "AMBIGUOUS",
                    "first_edge_event_at": event_at,
                    "first_edge_decisive": False,
                    "first_edge_reason": "TP1_AND_STOP_TOUCH_SAME_CLOSED_1M_ORDER_UNKNOWN",
                    "depth_state": "TERMINAL_AMBIGUOUS",
                    "depth_terminal": True,
                    "depth_terminal_reason": "FIRST_EDGE_TP1_STOP_SAME_CLOSED_1M_ORDER_UNKNOWN",
                    "depth_terminal_at": event_at,
                    "depth_ambiguous": True,
                })
                first_edge = "AMBIGUOUS"
            elif hit_stop:
                state.update({
                    "first_edge_outcome": "STOP_FIRST",
                    "first_edge_event_at": event_at,
                    "first_edge_decisive": True,
                    "first_edge_reason": "STRUCTURAL_STOP_TOUCH_FIRST_CLOSED_1M",
                    "depth_state": "TERMINAL_STOP_BEFORE_TP1",
                    "depth_terminal": True,
                    "depth_terminal_reason": "STOP_BEFORE_TP1",
                    "depth_terminal_at": event_at,
                })
                first_edge = "STOP_FIRST"
            elif hit_tp1:
                state.update({
                    "first_edge_outcome": "TP1_FIRST",
                    "first_edge_event_at": event_at,
                    "first_edge_decisive": True,
                    "first_edge_reason": "TP1_TOUCH_FIRST_CLOSED_1M",
                    "depth_state": "COLLECTING_POST_TP1",
                })
                first_edge = "TP1_FIRST"
                for target in targets:
                    if high + EPS >= float(target["price"]):
                        target["hit"] = True
                        if target.get("hit_at") is None:
                            target["hit_at"] = event_at
                            target["time_to_hit_bar_close_min"] = round((event_dt - decision).total_seconds() / 60.0, 6)
                    else:
                        break
                _refresh_target_summary(state)
                if int(state["highest_tp_hit"]) >= int(registration["target_count"]):
                    state.update({
                        "depth_state": "TERMINAL_ALL_DEFINED_TARGETS_HIT",
                        "depth_terminal": True,
                        "depth_terminal_reason": "ALL_DEFINED_TARGETS_HIT",
                        "depth_terminal_at": event_at,
                    })
        elif first_edge == "TP1_FIRST":
            new_hits = [
                target for target in targets
                if target.get("hit") is not True and high + EPS >= float(target["price"])
            ]
            if hit_stop and new_hits:
                state.update({
                    "depth_state": "TERMINAL_AMBIGUOUS",
                    "depth_terminal": True,
                    "depth_terminal_reason": "NEW_TARGET_AND_STOP_SAME_CLOSED_1M_ORDER_UNKNOWN",
                    "depth_terminal_at": event_at,
                    "depth_ambiguous": True,
                })
            elif hit_stop:
                state.update({
                    "depth_state": "TERMINAL_STOP_AFTER_TP",
                    "depth_terminal": True,
                    "depth_terminal_reason": "STRUCTURAL_STOP_AFTER_TP",
                    "depth_terminal_at": event_at,
                    "later_invalidation_at": event_at,
                })
            else:
                for target in targets:
                    if target.get("hit") is True:
                        continue
                    if high + EPS >= float(target["price"]):
                        target["hit"] = True
                        target["hit_at"] = event_at
                        target["time_to_hit_bar_close_min"] = round((event_dt - decision).total_seconds() / 60.0, 6)
                    else:
                        break
                _refresh_target_summary(state)
                if int(state["highest_tp_hit"]) >= int(registration["target_count"]):
                    state.update({
                        "depth_state": "TERMINAL_ALL_DEFINED_TARGETS_HIT",
                        "depth_terminal": True,
                        "depth_terminal_reason": "ALL_DEFINED_TARGETS_HIT",
                        "depth_terminal_at": event_at,
                    })

        state["last_processed_close_ms"] = close_ms
        state["evaluated_through"] = event_at
        state["processed_bar_count_total"] = int(state.get("processed_bar_count_total") or 0) + 1
        if state.get("depth_terminal") is True:
            break

    state["path_max_high"] = max_high
    state["path_min_low"] = min_low
    state["mfe_pct"] = round((max_high / entry - 1.0) * 100.0, 8)
    state["mae_pct"] = round((min_low / entry - 1.0) * 100.0, 8)
    _refresh_target_summary(state)
    return state


def validate_a2_row(registration: Mapping[str, Any], row: Mapping[str, Any] | None) -> tuple[dict[str, Any] | None, str]:
    if not isinstance(row, Mapping):
        return None, "A2_ROW_UNAVAILABLE"
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    if str(identity.get("signal_id") or "") != str(registration.get("signal_id") or ""):
        return None, "A2_SIGNAL_ID_MISMATCH"
    if str(identity.get("plan_hash") or "") != str(registration.get("signal_plan_hash") or ""):
        return None, "A2_PLAN_HASH_MISMATCH"
    if str(identity.get("opportunity_id") or "") != str(registration.get("opportunity_id") or ""):
        return None, "A2_OPPORTUNITY_ID_MISMATCH"
    if str(identity.get("generation_id") or "") != str(registration.get("generation_id") or ""):
        return None, "A2_GENERATION_ID_MISMATCH"
    return dict(row), "A2_EXACT_IDENTITY_PASS"


def build_evaluation_row(
    registration: Mapping[str, Any],
    depth: Mapping[str, Any],
    *,
    r4_terminal: Mapping[str, Any] | None,
    r4_current: Mapping[str, Any] | None,
    a2_row: Mapping[str, Any] | None,
    observed_at: datetime,
) -> dict[str, Any]:
    exact_a2, a2_status = validate_a2_row(registration, a2_row)
    r4_reference = r4_terminal if isinstance(r4_terminal, Mapping) and r4_terminal else r4_current
    r4_first_edge = str((r4_reference or {}).get("outcome_state") or "")
    depth_first_edge = str(depth.get("first_edge_outcome") or "")
    terminal_states = {"TP1_FIRST", "STOP_FIRST", "AMBIGUOUS"}
    r4_event_at = parse_dt((r4_reference or {}).get("event_at"))
    r4_evaluated_through = parse_dt((r4_reference or {}).get("evaluated_through"))
    depth_event_at = parse_dt(depth.get("first_edge_event_at"))
    depth_evaluated_through = parse_dt(depth.get("evaluated_through"))

    if r4_first_edge in terminal_states and depth_first_edge in terminal_states:
        parity = "PASS" if r4_first_edge == depth_first_edge else "FAIL"
    elif r4_first_edge in terminal_states and depth_first_edge == "WAIT_MATURITY":
        parity = (
            "WAIT_A2_SOURCE_LAG"
            if r4_event_at is not None
            and (depth_evaluated_through is None or depth_evaluated_through < r4_event_at)
            else "FAIL"
        )
    elif r4_first_edge in {"", "WAIT_MATURITY"} and depth_first_edge in terminal_states:
        parity = (
            "WAIT_R4_SOURCE_LAG"
            if depth_event_at is not None
            and (r4_evaluated_through is None or r4_evaluated_through < depth_event_at)
            else "FAIL"
        )
    elif r4_first_edge in {"", "WAIT_MATURITY"} and depth_first_edge == "WAIT_MATURITY":
        parity = "PASS_WAIT_BOTH_NONTERMINAL"
    else:
        parity = "NOT_COMPARABLE"

    horizons = dict(exact_a2.get("horizons") or {}) if exact_a2 else {}
    thresholds = dict(exact_a2.get("thresholds") or {}) if exact_a2 else {}
    seven = horizons.get("7d") if isinstance(horizons.get("7d"), Mapping) else {}
    a2_7d_complete = bool(seven.get("state") == "MATURE_COMPLETE" and seven.get("data_complete") is True)

    row = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": iso(observed_at),
        "identity": {
            key: registration.get(key)
            for key in (
                "signal_id", "symbol", "signal_plan_hash", "origin_event_id",
                "opportunity_id", "generation_id", "generation_instance_id",
                "market_context_id", "entry_plan_id",
            )
        },
        "strategy": {
            "owner_cell": registration.get("owner_cell"),
            "origin_primary_strategy": registration.get("origin_primary_strategy"),
            "owner_lane": registration.get("owner_lane"),
            "promotion_semantics_eligible": registration.get("promotion_semantics_eligible"),
        },
        "profile": registration.get("profile"),
        "plan": {
            "entry_reference": registration.get("entry_reference"),
            "structural_stop": registration.get("structural_stop"),
            "target_count": registration.get("target_count"),
            "targets": registration.get("targets"),
            "target_ladder_sha256": registration.get("target_ladder_sha256"),
        },
        "first_edge": {
            "outcome": depth.get("first_edge_outcome"),
            "event_at": depth.get("first_edge_event_at"),
            "decisive": depth.get("first_edge_decisive"),
            "reason": depth.get("first_edge_reason"),
            "r4_parity": parity,
        },
        "target_depth": {
            "state": depth.get("depth_state"),
            "terminal": depth.get("depth_terminal"),
            "terminal_reason": depth.get("depth_terminal_reason"),
            "terminal_at": depth.get("depth_terminal_at"),
            "ambiguous": depth.get("depth_ambiguous"),
            "highest_tp_hit": depth.get("highest_tp_hit"),
            "target_leader": depth.get("target_leader"),
            "highest_target_return_pct": depth.get("highest_target_return_pct"),
            "target_hits": depth.get("target_hits"),
            "later_invalidation_at": depth.get("later_invalidation_at"),
            "mfe_pct_until_depth_terminal_or_latest": depth.get("mfe_pct"),
            "mae_pct_until_depth_terminal_or_latest": depth.get("mae_pct"),
            "evaluated_through": depth.get("evaluated_through"),
            "processed_bar_count_total": depth.get("processed_bar_count_total"),
        },
        "multi_horizon": {
            "a2_status": a2_status,
            "a2_row_sha256": exact_a2.get("row_sha256") if exact_a2 else None,
            "horizons": horizons,
            "thresholds": thresholds,
            "seven_day_complete": a2_7d_complete,
        },
        "cohort": {
            "r4_promotion_cohort_eligible": registration.get("r4_promotion_cohort_eligible"),
            "r5_cohort_eligible": registration.get("r5_cohort_eligible"),
            "r5_cohort_reason": registration.get("r5_cohort_reason"),
            "profile_evaluation_eligible": (registration.get("profile") or {}).get("profile_evaluation_eligible"),
            "historical_rows_count_as_forward_promotion_evidence": False,
        },
        "single_evidence_path": True,
        "network_fetch_by_r4_1": False,
        "outcome_feedback_to_strategy": False,
        "outcome_feedback_to_profile": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    row["row_sha256"] = digest(row)
    return row


def registration_path(root: Path, signal_id: str) -> Path:
    return root / "registrations" / f"{signal_id}.json"


def current_path(root: Path, signal_id: str) -> Path:
    return root / "current" / f"{signal_id}.json"


def run_once(
    *,
    r4_root: Path,
    ready_path: Path,
    a2_root: Path,
    state_root: Path,
    now: datetime | None = None,
) -> dict[str, Any]:
    observed = (now or datetime.now(UTC)).astimezone(UTC)
    state_path = state_root / "state.json"
    state = load_json(state_path)
    if not state:
        state = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activated_at": iso(observed),
            "activation_policy": "FIRST_R4_1_RUNTIME_START_R5_COHORT_BOUNDARY",
            "market_path_reuse": "A2_BINANCE_SPOT_1M_CACHE_NO_R4_1_NETWORK_FETCH",
        }
        atomic_json(state_path, state)
    activated = parse_dt(state.get("activated_at"))
    if activated is None:
        raise RuntimeError("R4_1_ACTIVATION_STATE_INVALID")

    ready_index = ready_by_signal(load_json(ready_path))
    a2_rows = load_jsonl(a2_root / "dataset.jsonl")
    a2_index = a2_by_signal(a2_rows)

    source_errors: list[dict[str, Any]] = []
    created = 0
    r4_reg_paths = sorted((r4_root / "registrations").glob("BSP-*.json"))
    for path in r4_reg_paths:
        r4 = load_json(path)
        sid = str(r4.get("signal_id") or "")
        if not sid:
            continue
        out_path = registration_path(state_root, sid)
        if out_path.is_file():
            continue
        ready = ready_index.get(sid)
        if ready is None:
            source_errors.append({"signal_id": sid, "error": "READY_SOURCE_MISSING"})
            continue
        try:
            reg = freeze_registration(
                r4=r4,
                ready=ready,
                activated_at=activated,
                registered_at=observed,
            )
            if immutable_json(out_path, reg):
                created += 1
        except RuntimeError as exc:
            source_errors.append({"signal_id": sid, "error": str(exc)})

    registrations = [load_json(p) for p in sorted((state_root / "registrations").glob("BSP-*.json"))]
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for reg in registrations:
        by_symbol[str(reg.get("symbol") or "")].append(reg)

    cache_by_symbol: dict[str, list[dict[str, Any]]] = {}
    for symbol in by_symbol:
        cache_by_symbol[symbol] = read_cache(a2_root / "cache/binance_spot_1m" / f"{symbol}.jsonl")

    evaluation_rows: list[dict[str, Any]] = []
    cycle_errors = list(source_errors)
    for reg in registrations:
        sid = str(reg["signal_id"])
        prior = load_json(current_path(state_root, sid))
        bars, gap = eligible_new_bars(reg, cache_by_symbol.get(str(reg["symbol"]), []), prior)
        if gap:
            cycle_errors.append({"signal_id": sid, "error": gap})
            depth = prior or new_depth_state(reg)
            depth["observation_status"] = gap
        else:
            try:
                depth = advance_depth(reg, prior, bars)
                depth["observation_status"] = "PASS" if bars or prior else "WAIT_A2_CACHE_DATA"
            except RuntimeError as exc:
                cycle_errors.append({"signal_id": sid, "error": str(exc)})
                depth = prior or new_depth_state(reg)
                depth["observation_status"] = f"ERROR_FAIL_CLOSED:{exc}"
        depth["observed_at"] = iso(observed)
        atomic_json(current_path(state_root, sid), depth)

        r4_terminal = load_json(r4_root / "terminal" / f"{sid}.json")
        r4_current = load_json(r4_root / "current" / f"{sid}.json")
        row = build_evaluation_row(
            reg,
            depth,
            r4_terminal=r4_terminal,
            r4_current=r4_current,
            a2_row=a2_index.get(sid),
            observed_at=observed,
        )
        evaluation_rows.append(row)

    evaluation_rows.sort(key=lambda x: (str((x.get("identity") or {}).get("signal_id") or "")))
    atomic_jsonl(state_root / "evaluation_dataset.jsonl", evaluation_rows)

    first_edge = Counter(str((x.get("first_edge") or {}).get("outcome") or "") for x in evaluation_rows)
    leaders = Counter(str((x.get("target_depth") or {}).get("target_leader") or "NONE") for x in evaluation_rows)
    r5_rows = [x for x in evaluation_rows if (x.get("cohort") or {}).get("r5_cohort_eligible") is True]
    r5_leaders = Counter(str((x.get("target_depth") or {}).get("target_leader") or "NONE") for x in r5_rows)
    profile_eligible = [x for x in evaluation_rows if (x.get("cohort") or {}).get("profile_evaluation_eligible") is True]
    r4_parity_fail = [x for x in evaluation_rows if (x.get("first_edge") or {}).get("r4_parity") == "FAIL"]
    r4_parity_lag = [
        x for x in evaluation_rows
        if str((x.get("first_edge") or {}).get("r4_parity") or "").startswith("WAIT_")
    ]

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_R4_1_UNIFIED_EVALUATION" if not cycle_errors and not r4_parity_fail else "R4_1_FAIL_CLOSED_ERRORS",
        "observed_at": iso(observed),
        "activated_at": state.get("activated_at"),
        "registration_count": len(registrations),
        "new_registration_count": created,
        "evaluation_row_count": len(evaluation_rows),
        "r5_cohort_eligible_count": len(r5_rows),
        "pre_r4_1_validation_count": len(evaluation_rows) - len(r5_rows),
        "profile_evaluation_eligible_count": len(profile_eligible),
        "first_edge_outcome_counts": dict(sorted(first_edge.items())),
        "target_leader_distribution": dict(sorted(leaders.items())),
        "r5_target_leader_distribution": dict(sorted(r5_leaders.items())),
        "r4_first_edge_parity_fail_count": len(r4_parity_fail),
        "r4_first_edge_parity_source_lag_count": len(r4_parity_lag),
        "a2_exact_join_count": sum((x.get("multi_horizon") or {}).get("a2_status") == "A2_EXACT_IDENTITY_PASS" for x in evaluation_rows),
        "a2_7d_complete_count": sum((x.get("multi_horizon") or {}).get("seven_day_complete") is True for x in evaluation_rows),
        "market_path_source": "A2_BINANCE_SPOT_1M_CACHE",
        "network_fetch_by_r4_1": False,
        "single_evidence_path": True,
        "cycle_error_count": len(cycle_errors),
        "cycle_errors": cycle_errors,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    atomic_json(state_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--r4-root", type=Path, default=DEFAULT_R4_ROOT)
    p.add_argument("--ready", type=Path, default=DEFAULT_READY)
    p.add_argument("--a2-root", type=Path, default=DEFAULT_A2_ROOT)
    p.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    args = p.parse_args()
    summary = run_once(
        r4_root=args.r4_root,
        ready_path=args.ready,
        a2_root=args.a2_root,
        state_root=args.state_root,
    )
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
