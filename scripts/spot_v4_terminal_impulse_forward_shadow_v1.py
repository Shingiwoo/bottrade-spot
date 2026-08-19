#!/usr/bin/env python3
from __future__ import annotations

"""Strictly-later forward/shadow collector for frozen terminal-impulse features.

The collector is research-only. It records point-in-time features for persistent
acceptance generations strictly after an immutable cutover, before +4% or the
structural invalidation has become observable. Outcomes are resolved later.
No feature value is used to select candidates and no production policy changes.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import median
import sys
import tempfile
from typing import Any, Mapping, Optional

import pandas as pd

from scripts import spot_v4_promotion_bottleneck_forensic_v3 as promotion
from scripts import spot_v4_resistance_ladder_clearance_forensic_v1 as ladder
from scripts import spot_v4_terminal_impulse_deceleration_forensic_v1 as terminal

MODEL = "SPOT_V4_TERMINAL_IMPULSE_FORWARD_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = terminal.MODEL
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
COHORT_RESET = "NO"
TARGET_PCT = 4.0
DEFAULT_HORIZON_HOURS = 24.0
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
DEFAULT_CAPTURE_LAG_MINUTES = 20
DEFAULT_EPISODE_WINDOW_HOURS = 72.0
DEFAULT_MAX_GENERATIONS = 64

FEATURE_CONTRACT: dict[str, Any] = {
    "source_model": SOURCE_MODEL,
    "closed_candle_only": True,
    "candidate_selection_uses_feature_values": False,
    "primary_features": {
        "ratio_3_to_12": {
            "formula": "displacement_3bar_atr / displacement_12bar_atr",
            "availability": "displacement_12bar_atr > 0",
            "failure_risk_direction": "LOWER_FAILURE_RISK",
        },
        "ratio_6_to_12": {
            "formula": "displacement_6bar_atr / displacement_12bar_atr",
            "availability": "displacement_12bar_atr > 0",
            "failure_risk_direction": "LOWER_FAILURE_RISK",
        },
    },
    "secondary_features": {
        "gap_12_minus_3": {
            "formula": "displacement_12bar_atr - displacement_3bar_atr",
            "failure_risk_direction": "HIGHER_FAILURE_RISK",
        },
        "gap_12_minus_6": {
            "formula": "displacement_12bar_atr - displacement_6bar_atr",
            "failure_risk_direction": "HIGHER_FAILURE_RISK",
        },
    },
    "context_only": [
        "displacement_3bar_atr",
        "displacement_6bar_atr",
        "displacement_12bar_atr",
        "deceleration_fraction_6_vs_12",
        "volume_vs_prior20_median",
        "volume_vs_prior20_mean",
        "volume_climax_ge_2_5x",
        "interaction_long_impulse_x_volume_median",
        "interaction_decel6_x_volume_median",
        "interaction_long_impulse_x_decel6_x_volume_median",
    ],
    "volume_role": "CONTEXT_ONLY_NO_HARD_GATE",
    "target_proxy": "+4% from frozen entry_reference",
    "invalidation_proxy": "fresh canonical structural_invalid frozen at accepted_at",
    "threshold_sweep": False,
    "classifier_training": False,
    "aggregate_score": False,
}


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_payload(payload: Any) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


FEATURE_CONTRACT_SHA256 = sha256_payload(FEATURE_CONTRACT)


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, ensure_ascii=False, default=str)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass


def append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json(payload) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def initial_state(*, cutover_at: datetime, journal_path: Path, created_at: datetime) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "cohort_reset": COHORT_RESET,
        "cutover_at": cutover_at.isoformat(),
        "created_at": created_at.isoformat(),
        "feature_contract_sha256": FEATURE_CONTRACT_SHA256,
        "feature_contract": FEATURE_CONTRACT,
        "journal_path": str(journal_path),
        "records": {},
        "skipped": {},
    }


def load_or_initialize_state(
    *,
    state_path: Path,
    journal_path: Path,
    now: datetime,
    initialize_cutover_now: bool,
    explicit_cutover: str,
) -> tuple[dict[str, Any], bool]:
    if state_path.exists():
        payload = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise RuntimeError("STATE_INVALID_ROOT")
        if payload.get("model") != MODEL or payload.get("schema_version") != SCHEMA_VERSION:
            raise RuntimeError("STATE_MODEL_OR_SCHEMA_MISMATCH")
        if payload.get("feature_contract_sha256") != FEATURE_CONTRACT_SHA256:
            raise RuntimeError("FEATURE_CONTRACT_DRIFT")
        stored_cutover = ts(payload.get("cutover_at"))
        if stored_cutover is None:
            raise RuntimeError("STATE_CUTOVER_INVALID")
        if explicit_cutover:
            requested = ts(explicit_cutover)
            if requested is None or requested != stored_cutover:
                raise RuntimeError("IMMUTABLE_CUTOVER_MISMATCH")
        stored_journal = Path(str(payload.get("journal_path") or ""))
        if stored_journal != journal_path:
            raise RuntimeError("IMMUTABLE_JOURNAL_PATH_MISMATCH")
        return payload, False

    if explicit_cutover:
        cutover = ts(explicit_cutover)
        if cutover is None:
            raise RuntimeError("CUTOVER_INVALID")
    elif initialize_cutover_now:
        cutover = now
    else:
        raise RuntimeError("STATE_NOT_FOUND_USE_INITIALIZE_CUTOVER_NOW_OR_CUTOVER")
    if cutover > now:
        raise RuntimeError("CUTOVER_IN_FUTURE")

    state = initial_state(cutover_at=cutover, journal_path=journal_path, created_at=now)
    atomic_json(state_path, state)
    append_jsonl(journal_path, {
        "event": "INIT",
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "cutover_at": cutover.isoformat(),
        "created_at": now.isoformat(),
        "feature_contract_sha256": FEATURE_CONTRACT_SHA256,
    })
    return state, True


def row_time(row: Mapping[str, Any]) -> Optional[datetime]:
    for key in ("last_observed_at", "checkpoint_at", "first_ready_at", "first_armed_at", "first_watch_at", "first_discovered_at"):
        parsed = ts(row.get(key))
        if parsed is not None:
            return parsed
    return None


def recent_episode_anchors(
    rows: list[Mapping[str, Any]],
    *,
    cutover_at: datetime,
    as_of: datetime,
    episode_window_hours: float,
) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        symbol = str(row.get("symbol") or "").upper()
        if symbol:
            grouped[symbol].append(row)

    output: dict[str, dict[str, Any]] = {}
    window = timedelta(hours=max(24.0, float(episode_window_hours)))
    for symbol, items in grouped.items():
        stamped = [(row_time(item), item) for item in items]
        stamped = [(stamp, item) for stamp, item in stamped if stamp is not None and stamp <= as_of]
        if not stamped:
            continue
        latest = max(stamp for stamp, _ in stamped)
        if latest < cutover_at - window:
            continue
        local_cutoff = latest - window
        recent = [item for stamp, item in stamped if stamp >= local_cutoff]

        candidates: list[datetime] = []
        for item in recent:
            for key in ("first_discovered_at", "first_watch_at", "first_armed_at", "checkpoint_at"):
                parsed = ts(item.get(key))
                if parsed is not None:
                    candidates.append(parsed)
        if not candidates:
            continue
        anchor = min(candidates)
        origin_ids = [str(item.get("observation_id") or "") for item in recent if item.get("observation_id")]
        output[symbol] = {
            "symbol": symbol,
            "anchor_at": anchor.isoformat(),
            "latest_tracker_at": latest.isoformat(),
            "origin_observation_id": min(origin_ids) if origin_ids else None,
            "tracker_row_count": len(recent),
        }
    return output


def candidate_id(payload: Mapping[str, Any]) -> str:
    identity = {
        "symbol": str(payload.get("symbol") or "").upper(),
        "episode_anchor_at": payload.get("episode_anchor_at"),
        "generation_number": int(payload.get("generation_number") or 0),
        "trigger_at": payload.get("trigger_at"),
        "accepted_at": payload.get("accepted_at"),
    }
    return "TIFWD-" + sha256_payload(identity)[:24]


def capture_temporal_decision(
    *,
    accepted_at: datetime,
    cutover_at: datetime,
    as_of: datetime,
    max_capture_lag_minutes: int,
    pre_capture_outcome_state: str,
) -> tuple[bool, str, float]:
    delay_seconds = (as_of - accepted_at).total_seconds()
    if accepted_at <= cutover_at:
        return False, "NOT_STRICTLY_LATER_THAN_CUTOVER", delay_seconds
    if delay_seconds < -1e-9:
        return False, "ACCEPTANCE_IN_FUTURE", delay_seconds
    if delay_seconds > max(1, int(max_capture_lag_minutes)) * 60.0 + 1e-9:
        return False, "CAPTURE_LAG_EXCEEDED", delay_seconds
    if pre_capture_outcome_state in {"TARGET4_FIRST", "INVALIDATION_FIRST", "BOTH_SAME_BAR"}:
        return False, "OUTCOME_ALREADY_OBSERVABLE_AT_CAPTURE", delay_seconds
    return True, "ELIGIBLE", delay_seconds


def configure_runtime(target: Path):
    core = promotion.PERSIST.v6.v5.v4._load_core(target)
    checkout_root = str(Path(__file__).resolve().parents[1])
    runtime_root = str(target.resolve())
    if checkout_root in sys.path:
        sys.path.remove(checkout_root)
    sys.path.insert(0, checkout_root)
    if runtime_root not in sys.path:
        sys.path.append(runtime_root)
    from screener_v33.high_mover_continuation import tracker_rows  # type: ignore
    from screener_v33.spot_v4.contracts import continuation_acceptance_proxy  # type: ignore
    return core, tracker_rows, continuation_acceptance_proxy


def discover_acceptances(
    *,
    target: Path,
    tracker: Path,
    cutover_at: datetime,
    as_of: datetime,
    acceptance_window_minutes: int,
    episode_window_hours: float,
    max_generations: int,
) -> tuple[Any, list[dict[str, Any]], list[dict[str, Any]]]:
    core, tracker_rows, continuation_acceptance_proxy = configure_runtime(target)
    source_rows = tracker_rows(tracker)
    anchors = recent_episode_anchors(
        source_rows,
        cutover_at=cutover_at,
        as_of=as_of,
        episode_window_hours=episode_window_hours,
    )
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    candidates: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    rewind = timedelta(minutes=max(20, int(acceptance_window_minutes)) + 60)

    for symbol, anchor in sorted(anchors.items()):
        anchor_at = ts(anchor.get("anchor_at"))
        if anchor_at is None:
            continue
        start_at = max(anchor_at, cutover_at - rewind)
        if start_at >= as_of:
            continue
        try:
            frames, frame_errors = promotion.PERSIST.v6._fetch_frames(client, symbol, start_at, as_of)
            errors.extend({"symbol": symbol, **item} for item in frame_errors)
            detections = promotion.PERSIST.r2.detect_generation_triggers_full_horizon(
                frames.get("5m"),
                frames.get("15m"),
                start_at=start_at,
                config=config,
                max_generations=max(1, int(max_generations)),
            )
            for index, original in enumerate(detections):
                trigger_at = promotion.ts(original.get("trigger_at"))
                if trigger_at is None:
                    continue
                next_at = promotion.ts(detections[index + 1].get("trigger_at")) if index + 1 < len(detections) else None
                acceptance = promotion.PERSIST.find_persistent_acceptance(
                    frames.get("5m"),
                    frames.get("15m"),
                    trigger_at=trigger_at,
                    next_generation_at=next_at,
                    higher_low_evidence=amap(original.get("higher_low")),
                    acceptance_window_minutes=max(20, int(acceptance_window_minutes)),
                    continuation_acceptance_proxy=continuation_acceptance_proxy,
                )
                if not acceptance:
                    continue
                accepted = ts(acceptance.get("accepted_at"))
                if accepted is None or accepted <= cutover_at or accepted > as_of:
                    continue
                item = {
                    "symbol": symbol,
                    "episode_anchor_at": anchor_at.isoformat(),
                    "origin_observation_id": anchor.get("origin_observation_id"),
                    "generation_number": index + 1,
                    "trigger_at": trigger_at.isoformat(),
                    "accepted_at": accepted.isoformat(),
                    "entry_reference": fnum(acceptance.get("entry_reference")),
                    "acceptance_evidence": dict(acceptance),
                }
                item["candidate_id"] = candidate_id(item)
                candidates.append(item)
        except Exception as exc:
            errors.append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})
        finally:
            try:
                promotion.PERSIST.v6.v5._clear_client_kline_cache(client)
            except Exception:
                pass
    candidates.sort(key=lambda row: (str(row.get("accepted_at") or ""), str(row.get("symbol") or ""), int(row.get("generation_number") or 0)))
    return client, candidates, errors


def point_in_time_payload(client: Any, candidate: Mapping[str, Any]) -> tuple[Optional[dict[str, Any]], list[dict[str, Any]]]:
    accepted = ts(candidate.get("accepted_at"))
    entry = fnum(candidate.get("entry_reference"))
    symbol = str(candidate.get("symbol") or "").upper()
    if accepted is None or entry is None or entry <= 0:
        return None, [{"symbol": symbol, "error": "ACCEPTANCE_OR_ENTRY_INVALID"}]
    canonical, frames, errors = ladder.fetch_snapshot(
        client,
        symbol=symbol,
        at=accepted,
        timeframes=ladder.CANONICAL_TIMEFRAMES,
    )
    features = terminal.point_in_time_features(frames.get("5m", pd.DataFrame()))
    if features.get("available") is not True:
        errors.append({"symbol": symbol, "error": f"FEATURES_UNAVAILABLE:{features.get('reason')}"})
        return None, errors
    recomputed = ladder.recompute_support_resistance(canonical, entry_reference=entry)
    structural_invalid = fnum(recomputed.get("structural_invalid"))
    payload = {
        "candidate_id": candidate.get("candidate_id"),
        "symbol": symbol,
        "episode_anchor_at": candidate.get("episode_anchor_at"),
        "origin_observation_id": candidate.get("origin_observation_id"),
        "generation_number": candidate.get("generation_number"),
        "trigger_at": candidate.get("trigger_at"),
        "accepted_at": accepted.isoformat(),
        "entry_reference": round(entry, 12),
        "target4_reference": round(entry * (1.0 + TARGET_PCT / 100.0), 12),
        "structural_invalid": round(structural_invalid, 12) if structural_invalid is not None else None,
        "canonical_room_at_acceptance": {
            "room_pct": fnum(recomputed.get("nearest_resistance_room_pct")),
            "room_gate_pass": recomputed.get("room_gate_pass"),
            "inside_resistance": recomputed.get("inside_resistance"),
            "minimum_room_pct": fnum(recomputed.get("minimum_room_pct")),
            "gate_effect": "NONE_FORWARD_RESEARCH_CONTEXT_ONLY",
        },
        "acceptance_evidence": candidate.get("acceptance_evidence"),
        "features": features,
        "feature_contract_sha256": FEATURE_CONTRACT_SHA256,
        "closed_candle_only": True,
        "feature_timestamp": accepted.isoformat(),
        "features_use_future_outcome": False,
    }
    return payload, errors


def observed_outcome_until(
    client: Any,
    *,
    symbol: str,
    accepted_at: datetime,
    end_at: datetime,
    entry_reference: float,
    structural_invalid: Optional[float],
) -> dict[str, Any]:
    try:
        frame = client.get_klines(symbol, "5m", 1000, as_of=pd.Timestamp(end_at))
    except Exception as exc:
        return {"state": "FETCH_ERROR", "error": f"{type(exc).__name__}:{exc}"}
    return ladder.ordered_target4_vs_invalid(
        frame,
        accepted_at=accepted_at,
        end_at=end_at,
        entry_reference=entry_reference,
        structural_invalid=structural_invalid,
    )


def feature_hash(feature_payload: Mapping[str, Any]) -> str:
    return sha256_payload(feature_payload)


def register_skip(state: dict[str, Any], journal: Path, candidate: Mapping[str, Any], *, reason: str, as_of: datetime) -> None:
    cid = str(candidate.get("candidate_id") or "")
    if not cid or cid in amap(state.get("skipped")):
        return
    row = {
        "candidate_id": cid,
        "symbol": candidate.get("symbol"),
        "accepted_at": candidate.get("accepted_at"),
        "reason": reason,
        "recorded_at": as_of.isoformat(),
    }
    state.setdefault("skipped", {})[cid] = row
    append_jsonl(journal, {"event": "SKIP", **row})


def capture_candidates(
    *,
    state: dict[str, Any],
    journal: Path,
    client: Any,
    candidates: list[dict[str, Any]],
    as_of: datetime,
    max_capture_lag_minutes: int,
    horizon_hours: float,
) -> dict[str, int]:
    cutover = ts(state.get("cutover_at"))
    if cutover is None:
        raise RuntimeError("STATE_CUTOVER_INVALID")
    counts = Counter()
    records = state.setdefault("records", {})
    skipped = state.setdefault("skipped", {})

    for candidate in candidates:
        cid = str(candidate.get("candidate_id") or "")
        if not cid or cid in records or cid in skipped:
            counts["already_known"] += 1
            continue
        accepted = ts(candidate.get("accepted_at"))
        if accepted is None:
            counts["invalid_candidate"] += 1
            continue
        payload, errors = point_in_time_payload(client, candidate)
        if payload is None:
            counts["feature_unavailable"] += 1
            continue
        entry = fnum(payload.get("entry_reference"))
        invalid = fnum(payload.get("structural_invalid"))
        if entry is None:
            counts["feature_unavailable"] += 1
            continue
        pre = observed_outcome_until(
            client,
            symbol=str(payload.get("symbol") or ""),
            accepted_at=accepted,
            end_at=as_of,
            entry_reference=entry,
            structural_invalid=invalid,
        )
        pre_state = str(pre.get("state") or "UNKNOWN")
        if pre_state == "FETCH_ERROR":
            counts["outcome_precheck_fetch_error"] += 1
            continue
        eligible, reason, delay = capture_temporal_decision(
            accepted_at=accepted,
            cutover_at=cutover,
            as_of=as_of,
            max_capture_lag_minutes=max_capture_lag_minutes,
            pre_capture_outcome_state=pre_state,
        )
        if not eligible:
            if reason in {"CAPTURE_LAG_EXCEEDED", "OUTCOME_ALREADY_OBSERVABLE_AT_CAPTURE"}:
                register_skip(state, journal, candidate, reason=reason, as_of=as_of)
            counts[reason] += 1
            continue

        fhash = feature_hash(payload)
        capture = {
            "captured_at": as_of.isoformat(),
            "capture_delay_seconds": round(delay, 3),
            "feature_hash": fhash,
            "feature_payload": payload,
            "feature_errors": errors,
            "pre_capture_outcome_state": pre_state,
            "outcome_observable_at_capture": False,
            "strictly_later_than_cutover": True,
        }
        record = {
            "candidate_id": cid,
            "symbol": payload.get("symbol"),
            "accepted_at": payload.get("accepted_at"),
            "horizon_end_at": (accepted + timedelta(hours=float(horizon_hours))).isoformat(),
            "feature_hash": fhash,
            "capture": capture,
            "outcome": {"state": "PENDING", "resolved_at": None, "event_at": None},
        }
        records[cid] = record
        append_jsonl(journal, {
            "event": "CAPTURE",
            "candidate_id": cid,
            "symbol": record["symbol"],
            "accepted_at": record["accepted_at"],
            "captured_at": as_of.isoformat(),
            "feature_hash": fhash,
            "feature_payload": payload,
        })
        counts["captured"] += 1
    return dict(counts)


def verify_record_feature_hash(record: Mapping[str, Any]) -> bool:
    payload = amap(amap(record.get("capture")).get("feature_payload"))
    expected = str(record.get("feature_hash") or "")
    return bool(payload and expected and feature_hash(payload) == expected)


def resolve_pending(
    *,
    state: dict[str, Any],
    journal: Path,
    client: Any,
    as_of: datetime,
) -> dict[str, int]:
    counts = Counter()
    for cid, raw in list(amap(state.get("records")).items()):
        if not isinstance(raw, dict):
            continue
        record = raw
        if not verify_record_feature_hash(record):
            raise RuntimeError(f"FEATURE_HASH_INTEGRITY_FAILED:{cid}")
        if str(amap(record.get("outcome")).get("state") or "") != "PENDING":
            counts["already_resolved"] += 1
            continue
        payload = amap(amap(record.get("capture")).get("feature_payload"))
        accepted = ts(payload.get("accepted_at"))
        horizon = ts(record.get("horizon_end_at"))
        entry = fnum(payload.get("entry_reference"))
        invalid = fnum(payload.get("structural_invalid"))
        symbol = str(payload.get("symbol") or "")
        if accepted is None or horizon is None or entry is None:
            counts["invalid_record"] += 1
            continue
        end_at = min(as_of, horizon)
        if end_at <= accepted:
            counts["pending"] += 1
            continue
        observed = observed_outcome_until(
            client,
            symbol=symbol,
            accepted_at=accepted,
            end_at=end_at,
            entry_reference=entry,
            structural_invalid=invalid,
        )
        state_name = str(observed.get("state") or "UNKNOWN")
        if state_name == "FETCH_ERROR":
            counts["fetch_error"] += 1
            continue
        terminal_state = state_name in {"TARGET4_FIRST", "INVALIDATION_FIRST", "BOTH_SAME_BAR"}
        horizon_reached = as_of >= horizon
        if not terminal_state and not horizon_reached:
            counts["pending"] += 1
            continue
        if not terminal_state:
            state_name = "HORIZON"
        resolution = {
            "state": state_name,
            "resolved_at": as_of.isoformat(),
            "event_at": observed.get("event_at") if terminal_state else horizon.isoformat(),
            "feature_hash": record.get("feature_hash"),
            "target4_reference": observed.get("target4_reference"),
            "structural_invalid": observed.get("structural_invalid"),
            "canonical_tp1": False,
        }
        record["outcome"] = resolution
        append_jsonl(journal, {
            "event": "RESOLUTION",
            "candidate_id": cid,
            "symbol": symbol,
            "feature_hash": record.get("feature_hash"),
            "outcome": resolution,
        })
        counts[state_name] += 1
    return dict(counts)


def risk_auc(rows: list[Mapping[str, Any]], feature: str, direction: str) -> Optional[float]:
    winners: list[float] = []
    failures: list[float] = []
    for row in rows:
        state = str(amap(row.get("outcome")).get("state") or "")
        value = fnum(amap(amap(amap(row.get("capture")).get("feature_payload")).get("features")).get(feature))
        if value is None:
            continue
        if state == "TARGET4_FIRST":
            winners.append(value)
        elif state == "INVALIDATION_FIRST":
            failures.append(value)
    if not winners or not failures:
        return None
    favorable = 0.0
    total = 0
    higher = direction == "HIGHER_FAILURE_RISK"
    for failure in failures:
        for winner in winners:
            total += 1
            if (failure > winner and higher) or (failure < winner and not higher):
                favorable += 1.0
            elif failure == winner:
                favorable += 0.5
    return round(favorable / total, 6) if total else None


def feature_summary(rows: list[Mapping[str, Any]], feature: str, direction: str) -> dict[str, Any]:
    grouped: dict[str, list[float]] = {"TARGET4_FIRST": [], "INVALIDATION_FIRST": []}
    for row in rows:
        outcome = str(amap(row.get("outcome")).get("state") or "")
        if outcome not in grouped:
            continue
        value = fnum(amap(amap(amap(row.get("capture")).get("feature_payload")).get("features")).get(feature))
        if value is not None:
            grouped[outcome].append(value)
    return {
        "failure_risk_direction": direction,
        "target4_coverage": len(grouped["TARGET4_FIRST"]),
        "invalidation_coverage": len(grouped["INVALIDATION_FIRST"]),
        "target4_median": round(float(median(grouped["TARGET4_FIRST"])), 6) if grouped["TARGET4_FIRST"] else None,
        "invalidation_median": round(float(median(grouped["INVALIDATION_FIRST"])), 6) if grouped["INVALIDATION_FIRST"] else None,
        "risk_pairwise_auc": risk_auc(rows, feature, direction),
    }


def build_report(
    *,
    state: Mapping[str, Any],
    as_of: datetime,
    discovery_errors: list[Mapping[str, Any]],
    capture_counts: Mapping[str, int],
    resolution_counts: Mapping[str, int],
) -> dict[str, Any]:
    records = [row for row in amap(state.get("records")).values() if isinstance(row, Mapping)]
    outcomes = Counter(str(amap(row.get("outcome")).get("state") or "UNKNOWN") for row in records)
    binary = [row for row in records if str(amap(row.get("outcome")).get("state") or "") in {"TARGET4_FIRST", "INVALIDATION_FIRST"}]
    symbols = Counter(str(row.get("symbol") or "") for row in records)
    max_symbol_share = max(symbols.values()) / len(records) if records and symbols else None
    all_hashes_valid = all(verify_record_feature_hash(row) for row in records)
    cutover = ts(state.get("cutover_at"))
    strict_later = bool(cutover is not None and all((ts(row.get("accepted_at")) or cutover) > cutover for row in records))

    specs: dict[str, str] = {
        "ratio_3_to_12": "LOWER_FAILURE_RISK",
        "ratio_6_to_12": "LOWER_FAILURE_RISK",
        "gap_12_minus_3": "HIGHER_FAILURE_RISK",
        "gap_12_minus_6": "HIGHER_FAILURE_RISK",
    }
    effects = {feature: feature_summary(binary, feature, direction) for feature, direction in specs.items()}
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": as_of.isoformat(),
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "cohort_reset": COHORT_RESET,
        "feature_contract_sha256": FEATURE_CONTRACT_SHA256,
        "cutover_at": state.get("cutover_at"),
        "methodology": {
            "strictly_later_than_cutover": True,
            "capture_before_outcome_observable": True,
            "max_capture_lag_enforced": True,
            "feature_values_used_for_candidate_selection": False,
            "closed_candle_only": True,
            "future_outcome_used_only_after_capture": True,
            "target_proxy_pct": TARGET_PCT,
            "canonical_tp1": False,
            "threshold_sweep": False,
            "classifier_training": False,
            "production_policy_effect": "NONE",
        },
        "summary": {
            "capture_count": len(records),
            "pending_count": outcomes.get("PENDING", 0),
            "target4_first_count": outcomes.get("TARGET4_FIRST", 0),
            "invalidation_first_count": outcomes.get("INVALIDATION_FIRST", 0),
            "horizon_count": outcomes.get("HORIZON", 0),
            "both_same_bar_count": outcomes.get("BOTH_SAME_BAR", 0),
            "binary_resolved_count": len(binary),
            "symbol_count": len(symbols),
            "max_symbol_share_pct": round(max_symbol_share * 100.0, 3) if max_symbol_share is not None else None,
            "skipped_count": len(amap(state.get("skipped"))),
            "discovery_error_count": len(discovery_errors),
            "feature_hash_integrity_pass": all_hashes_valid,
            "strictly_later_integrity_pass": strict_later,
            "research_decision": "FORWARD_COLLECTION_ONLY_NO_POLICY_DECISION",
            "room_threshold_recommendation": "KEEP_4PCT",
            "production_change_recommendation": "NO",
        },
        "run_counts": {
            "capture": dict(capture_counts),
            "resolution": dict(resolution_counts),
        },
        "feature_effects_binary_resolved": effects,
        "symbol_capture_counts": dict(sorted(symbols.items())),
        "discovery_errors": list(discovery_errors),
        "records": records,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print(f"CUTOVER_AT={report.get('cutover_at')}")
    print(f"FEATURE_CONTRACT_SHA256={report.get('feature_contract_sha256')}")
    print("READ_ONLY=TRUE")
    print("EXECUTION_EFFECT=NONE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print("COHORT_RESET=NO")
    print(f"CAPTURE_COUNT={summary.get('capture_count')}")
    print(f"PENDING_COUNT={summary.get('pending_count')}")
    print(f"BINARY_RESOLVED_COUNT={summary.get('binary_resolved_count')}")
    print(f"TARGET4_FIRST_COUNT={summary.get('target4_first_count')}")
    print(f"INVALIDATION_FIRST_COUNT={summary.get('invalidation_first_count')}")
    print(f"HORIZON_COUNT={summary.get('horizon_count')}")
    print(f"SKIPPED_COUNT={summary.get('skipped_count')}")
    print(f"DISCOVERY_ERROR_COUNT={summary.get('discovery_error_count')}")
    print(f"FEATURE_HASH_INTEGRITY={'PASS' if summary.get('feature_hash_integrity_pass') else 'FAIL'}")
    print(f"STRICTLY_LATER_INTEGRITY={'PASS' if summary.get('strictly_later_integrity_pass') else 'FAIL'}")
    print(f"RESEARCH_DECISION={summary.get('research_decision')}")
    print(f"ROOM_THRESHOLD_RECOMMENDATION={summary.get('room_threshold_recommendation')}")
    print(f"PRODUCTION_CHANGE_RECOMMENDATION={summary.get('production_change_recommendation')}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Strictly-later Spot V4 terminal-impulse forward shadow collector")
    parser.add_argument("--target", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--initialize-cutover-now", action="store_true")
    parser.add_argument("--cutover", default="")
    parser.add_argument("--as-of", default="")
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--capture-lag-minutes", type=int, default=DEFAULT_CAPTURE_LAG_MINUTES)
    parser.add_argument("--episode-window-hours", type=float, default=DEFAULT_EPISODE_WINDOW_HOURS)
    parser.add_argument("--horizon-hours", type=float, default=DEFAULT_HORIZON_HOURS)
    parser.add_argument("--max-generations", type=int, default=DEFAULT_MAX_GENERATIONS)
    args = parser.parse_args()

    as_of = ts(args.as_of) if args.as_of else datetime.now(UTC)
    if as_of is None:
        raise RuntimeError(f"AS_OF_INVALID:{args.as_of}")
    target, tracker = args.target.resolve(), args.tracker.resolve()
    state_path, journal_path, json_out = args.state.resolve(), args.journal.resolve(), args.json_out.resolve()
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")
    if not tracker.is_file():
        raise RuntimeError(f"TRACKER_NOT_FOUND:{tracker}")

    state, initialized = load_or_initialize_state(
        state_path=state_path,
        journal_path=journal_path,
        now=as_of,
        initialize_cutover_now=bool(args.initialize_cutover_now),
        explicit_cutover=str(args.cutover or ""),
    )
    cutover = ts(state.get("cutover_at"))
    if cutover is None:
        raise RuntimeError("STATE_CUTOVER_INVALID")

    client, candidates, discovery_errors = discover_acceptances(
        target=target,
        tracker=tracker,
        cutover_at=cutover,
        as_of=as_of,
        acceptance_window_minutes=max(20, int(args.acceptance_window_minutes)),
        episode_window_hours=max(24.0, float(args.episode_window_hours)),
        max_generations=max(1, int(args.max_generations)),
    )
    capture_counts = capture_candidates(
        state=state,
        journal=journal_path,
        client=client,
        candidates=candidates,
        as_of=as_of,
        max_capture_lag_minutes=max(1, int(args.capture_lag_minutes)),
        horizon_hours=max(1.0, float(args.horizon_hours)),
    )
    resolution_counts = resolve_pending(
        state=state,
        journal=journal_path,
        client=client,
        as_of=as_of,
    )
    state["updated_at"] = as_of.isoformat()
    atomic_json(state_path, state)

    report = build_report(
        state=state,
        as_of=as_of,
        discovery_errors=discovery_errors,
        capture_counts=capture_counts,
        resolution_counts=resolution_counts,
    )
    json_out.parent.mkdir(parents=True, exist_ok=True)
    atomic_json(json_out, report)
    print(f"STATE={state_path}")
    print(f"JOURNAL={journal_path}")
    print(f"FULL_REPORT={json_out}")
    print(f"STATE_INITIALIZED={initialized}")
    print_compact(report)
    summary = amap(report.get("summary"))
    if summary.get("feature_hash_integrity_pass") is not True or summary.get("strictly_later_integrity_pass") is not True:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
