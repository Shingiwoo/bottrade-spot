from __future__ import annotations

"""Canonical BS READY -> Signal Dev PAPER adapter.

This module contains no Telegram network calls and no trading-decision logic.
It only validates an immutable Canonical BS READY plan, creates a paper
lifecycle representation, and formats the existing Telegram Presentation V2
decision/update packets.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

from screener_v33.spot_v4.multi_strategy_paper import apply_1m_bar

MODEL = "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1"
SCHEMA_VERSION = "1.2.0"
EXPECTED_READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
SUPPORTED_EXIT_POLICIES = {"FULL_TP1_V1"}
TERMINAL_STATES = {"INVALID", "TARGETS_REACHED", "CLOSED", "WINDOW_COMPLETE"}
POSITION_TERMINAL_STATES = {"CLOSED_TP1", "CLOSED_INVALID", "CLOSED"}


def position_state(signal: Mapping[str, Any]) -> str:
    """Derive real PAPER exposure state without stopping post-exit observation."""
    state = str(signal.get("state") or "")
    if signal.get("invalid_at") or state == "INVALID":
        return "CLOSED_INVALID"
    exit_plan = signal.get("exit_plan") if isinstance(signal.get("exit_plan"), Mapping) else {}
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    if str(exit_plan.get("exit_policy_id") or "") == "FULL_TP1_V1" and first_hit.get("TP1"):
        return "CLOSED_TP1"
    if state in {"CLOSED", "WINDOW_COMPLETE"}:
        return "CLOSED"
    if signal.get("fill_at"):
        return "OPEN"
    return "READY"


def position_is_active(signal: Mapping[str, Any]) -> bool:
    return position_state(signal) not in POSITION_TERMINAL_STATES


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _sha256_json(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_ready_feed(feed: Mapping[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if str(feed.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("READY_OWNER_MISMATCH")
    if str(feed.get("authority_mode") or "") != "CANONICAL_ACTIVE":
        failures.append("READY_AUTHORITY_NOT_CANONICAL_ACTIVE")
    if feed.get("paper_consumer_connected") is True:
        if str(feed.get("paper_consumer_owner") or "") != MODEL:
            failures.append("PAPER_CONSUMER_OWNER_MISMATCH")
    if not isinstance(feed.get("signals"), list):
        failures.append("READY_SIGNALS_MISSING")
    return not failures, failures


def validate_ready_row(row: Mapping[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    plan = row.get("plan") if isinstance(row.get("plan"), Mapping) else {}
    signal_id = str(row.get("signal_id") or "")
    plan_hash = str(row.get("plan_hash") or "")
    ready_at = _parse_ts(row.get("ready_at"))
    entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
    invalidation = plan.get("invalidation") if isinstance(plan.get("invalidation"), Mapping) else {}
    exit_plan = plan.get("exit_plan") if isinstance(plan.get("exit_plan"), Mapping) else {}
    targets = plan.get("targets") if isinstance(plan.get("targets"), list) else []

    if not signal_id.startswith("BSP-"):
        failures.append("CANONICAL_SIGNAL_ID_INVALID")
    if not plan_hash:
        failures.append("PLAN_HASH_MISSING")
    if ready_at is None:
        failures.append("READY_AT_INVALID")
    if row.get("canonical_ready") is not True or plan.get("canonical_ready") is not True:
        failures.append("NOT_CANONICAL_READY")
    if row.get("immutable") is not True or plan.get("immutable") is not True:
        failures.append("PLAN_NOT_IMMUTABLE")
    if str(row.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("ROW_READY_OWNER_MISMATCH")
    if str(plan.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("PLAN_READY_OWNER_MISMATCH")
    if str(row.get("symbol") or "") != str(plan.get("symbol") or ""):
        failures.append("SYMBOL_MISMATCH")
    if str(row.get("side") or "") != str(plan.get("side") or ""):
        failures.append("SIDE_MISMATCH")
    if str(plan.get("side") or "").upper() != "LONG":
        failures.append("UNSUPPORTED_SIDE")

    entry = _float(entry_plan.get("entry_reference"))
    invalid = _float(invalidation.get("structural_price"))
    if entry is None or entry <= 0:
        failures.append("ENTRY_REFERENCE_INVALID")
    if invalid is None or invalid <= 0 or (entry is not None and invalid >= entry):
        failures.append("STRUCTURAL_INVALIDATION_INVALID")

    if not targets:
        failures.append("TARGETS_EMPTY")
    else:
        last = entry or 0.0
        for expected_level, target in enumerate(targets, start=1):
            if not isinstance(target, Mapping):
                failures.append("TARGET_ROW_INVALID")
                continue
            price = _float(target.get("price"))
            if int(target.get("level") or 0) != expected_level:
                failures.append("TARGET_LEVEL_SEQUENCE_INVALID")
            if price is None or price <= last:
                failures.append("TARGET_PRICE_SEQUENCE_INVALID")
            if price is not None:
                last = price

    policy = str(exit_plan.get("exit_policy_id") or "")
    if policy not in SUPPORTED_EXIT_POLICIES:
        failures.append("UNSUPPORTED_EXIT_POLICY")
    if exit_plan.get("runner_allowed") is not False:
        failures.append("UNSUPPORTED_RUNNER_POLICY")
    if exit_plan.get("trailing_allowed") is not False:
        failures.append("UNSUPPORTED_TRAILING_POLICY")
    allocations = exit_plan.get("allocations")
    if not isinstance(allocations, list) or allocations != [{"fraction": 1.0, "target_level": 1}]:
        failures.append("UNSUPPORTED_EXIT_ALLOCATION")
    if exit_plan.get("forbidden_auto_stop_widening") is not True:
        failures.append("STOP_WIDENING_GUARD_MISSING")

    # Recompute plan hash from immutable plan payload. This must exactly match
    # Phase-8's canonical hashing contract for admission.
    if plan and _sha256_json(plan) != plan_hash:
        failures.append("PLAN_HASH_MISMATCH")

    return not failures, sorted(set(failures))


def baseline_activation(feed: Mapping[str, Any], *, activated_at: datetime) -> dict[str, Any]:
    ok, failures = validate_ready_feed(feed)
    if not ok:
        raise ValueError("READY_FEED_INVALID:" + ",".join(failures))
    baseline = {}
    for row in feed.get("signals") or []:
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        plan_hash = str(row.get("plan_hash") or "")
        if signal_id and plan_hash:
            baseline[signal_id] = plan_hash
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "activated_at": activated_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "ready_owner": EXPECTED_READY_OWNER,
        "baseline_signal_count": len(baseline),
        "baseline_signals": baseline,
        "retroactive_admission": False,
    }


def post_activation_rows(
    feed: Mapping[str, Any],
    activation: Mapping[str, Any],
    *,
    already_admitted: set[str],
) -> list[dict[str, Any]]:
    activated_at = _parse_ts(activation.get("activated_at"))
    if activated_at is None:
        raise ValueError("ACTIVATION_TIMESTAMP_INVALID")
    baseline = activation.get("baseline_signals")
    baseline = baseline if isinstance(baseline, Mapping) else {}

    rows: list[dict[str, Any]] = []
    for raw in feed.get("signals") or []:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        signal_id = str(row.get("signal_id") or "")
        ready_at = _parse_ts(row.get("ready_at"))
        if not signal_id or ready_at is None:
            continue
        if signal_id in baseline or signal_id in already_admitted:
            continue
        if ready_at <= activated_at:
            continue
        rows.append(row)
    rows.sort(key=lambda row: (str(row.get("ready_at") or ""), str(row.get("signal_id") or "")))
    return rows


def make_paper_signal(row: Mapping[str, Any], *, admitted_at: datetime) -> dict[str, Any]:
    ok, failures = validate_ready_row(row)
    if not ok:
        raise ValueError("CANONICAL_READY_ROW_INVALID:" + ",".join(failures))

    plan = deepcopy(dict(row["plan"]))
    entry_plan = plan["entry_plan"]
    invalidation = plan["invalidation"]
    raw_targets = plan["targets"]
    targets = []
    first_hit: dict[str, Any] = {}
    for raw in raw_targets:
        target = dict(raw)
        level = int(target["level"])
        label = f"TP{level}"
        target["label"] = label
        targets.append(target)
        first_hit[label] = None

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "environment": "DEV_PAPER_ONLY",
        "decision_owner": EXPECTED_READY_OWNER,
        "signal_id": str(row["signal_id"]),
        "canonical_signal_id": str(row["signal_id"]),
        "plan_hash": str(row["plan_hash"]),
        "opportunity_id": row.get("opportunity_id"),
        "generation_id": row.get("generation_id"),
        "symbol": str(row["symbol"]).upper(),
        "side": str(row.get("side") or "LONG").upper(),
        "decision_at": str(row["ready_at"]),
        "ready_at": str(row["ready_at"]),
        "admitted_at": admitted_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "strategy_id": plan.get("strategy"),
        "lane": plan.get("lane"),
        "profile_id": plan.get("profile"),
        "entry_policy_id": entry_plan.get("entry_policy_id"),
        "entry_reference": float(entry_plan["entry_reference"]),
        "invalid_below": float(invalidation["structural_price"]),
        "targets": targets,
        "targets_sha256": _sha256_json(targets),
        "target_count": len(targets),
        "first_hit_at": first_hit,
        "highest_tp_hit": 0,
        "fill_at": None,
        "fill_price": None,
        "paper_fill_model": None,
        "mfe_pct": 0.0,
        "mae_pct": 0.0,
        "current_price": None,
        "current_move_pct": None,
        "invalid_at": None,
        "state": "READY",
        "observation_state": "READY",
        "position_state": "READY",
        "position_closed_at": None,
        "trigger_count": 0,
        "trigger_signal_ids": [],
        "last_trigger_at": None,
        "observed_at": str(row["ready_at"]),
        "exit_profile": plan.get("exit_profile"),
        "exit_plan": deepcopy(plan.get("exit_plan") or {}),
        "market_context": deepcopy(plan.get("market_context") or {}),
        "source_provenance": deepcopy(plan.get("source_provenance") or {}),
        "sector_authority": deepcopy(plan.get("sector_authority") or {}),
        "canonical_plan": plan,
        "canonical_ready": True,
        "immutable_plan": True,
        "retroactive_admission": False,
        "execution_effect": "PAPER_ONLY",
        "live_order_change": False,
    }


def apply_bar(signal: Mapping[str, Any], bar: Mapping[str, Any]) -> dict[str, Any]:
    before_plan_hash = str(signal.get("plan_hash") or "")
    before_targets_hash = str(signal.get("targets_sha256") or "")
    updated = apply_1m_bar(signal, bar)
    updated["schema_version"] = SCHEMA_VERSION
    updated["observation_state"] = str(updated.get("state") or "")
    derived_position_state = position_state(updated)
    updated["position_state"] = derived_position_state
    if derived_position_state in POSITION_TERMINAL_STATES and not updated.get("position_closed_at"):
        if derived_position_state == "CLOSED_TP1":
            first_hit = updated.get("first_hit_at") if isinstance(updated.get("first_hit_at"), Mapping) else {}
            updated["position_closed_at"] = first_hit.get("TP1") or updated.get("observed_at")
        elif derived_position_state == "CLOSED_INVALID":
            updated["position_closed_at"] = updated.get("invalid_at") or updated.get("observed_at")
        else:
            updated["position_closed_at"] = updated.get("observed_at")
    if str(updated.get("plan_hash") or "") != before_plan_hash:
        raise RuntimeError("CANONICAL_PLAN_HASH_MUTATION_FORBIDDEN")
    if str(updated.get("targets_sha256") or "") != before_targets_hash:
        raise RuntimeError("TARGET_HASH_MUTATION_FORBIDDEN")
    if _sha256_json(updated.get("targets")) != before_targets_hash:
        raise RuntimeError("TARGET_MUTATION_FORBIDDEN")
    return updated


def lifecycle_signature(signal: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        signal.get("state"),
        signal.get("fill_at"),
        int(signal.get("highest_tp_hit") or 0),
        signal.get("invalid_at"),
        position_state(signal),
        signal.get("position_closed_at"),
    )


def _usdt_direction(market: Mapping[str, Any]) -> str:
    regime = str(market.get("macro_regime") or "").upper()
    if regime.endswith("_USDTD_FALLING"):
        return "FALLING"
    if regime.endswith("_USDTD_RISING"):
        return "RISING"
    usdt = market.get("usdt_d") if isinstance(market.get("usdt_d"), Mapping) else {}
    delta = _float(usdt.get("usdt_d_delta_1h_pct_points"))
    if delta is None:
        return "UNKNOWN"
    if delta > 0:
        return "RISING"
    if delta < 0:
        return "FALLING"
    return "STABLE"


def _rs_label(market: Mapping[str, Any]) -> str:
    rs = market.get("relative_strength") if isinstance(market.get("relative_strength"), Mapping) else {}
    state = str(rs.get("relative_strength_1h_state") or "").upper()
    if state in {"OUTPERFORMING", "STRONGER_THAN_BTC"}:
        return "STRONGER_THAN_BTC"
    if state in {"UNDERPERFORMING", "WEAKER_THAN_BTC"}:
        return "WEAKER_THAN_BTC"
    if state in {"INLINE", "INLINE_WITH_BTC"}:
        return "INLINE_WITH_BTC"
    value = _float(rs.get("coin_vs_btc_1h_pct_points"))
    if value is None:
        return "UNKNOWN"
    if value > 0:
        return "STRONGER_THAN_BTC"
    if value < 0:
        return "WEAKER_THAN_BTC"
    return "INLINE_WITH_BTC"


def decision_packet(signal: Mapping[str, Any]) -> dict[str, Any]:
    market = signal.get("market_context") if isinstance(signal.get("market_context"), Mapping) else {}
    btc = market.get("btc") if isinstance(market.get("btc"), Mapping) else {}
    targets = [deepcopy(dict(row)) for row in signal.get("targets") or [] if isinstance(row, Mapping)]
    return {
        "identity": {
            "signal_id": signal.get("signal_id"),
            "symbol": signal.get("symbol"),
            "decision_at": signal.get("decision_at"),
        },
        "state": {
            "strategy": signal.get("strategy_id") or "N/A",
            "lane": signal.get("lane") or "N/A",
            "profile": signal.get("profile_id") or "N/A",
        },
        "price": {
            "entry_reference": signal.get("entry_reference"),
            "fill_price": signal.get("fill_price"),
        },
        "risk": {
            "invalidation": signal.get("invalid_below"),
        },
        "market": {
            "availability": "AVAILABLE_CAUSAL_SOURCE_JOIN" if market.get("context_complete") is True else "UNAVAILABLE",
            "btc_regime": {"value": btc.get("btc_stress_state") or "UNKNOWN"},
            "usdt_d_regime": {"value": _usdt_direction(market)},
            "relative_strength": {"value": _rs_label(market)},
        },
        "targets": targets,
        "canonical": {
            "ready_owner": signal.get("decision_owner"),
            "plan_hash": signal.get("plan_hash"),
            "opportunity_id": signal.get("opportunity_id"),
            "generation_id": signal.get("generation_id"),
        },
    }


def update_packet(signal: Mapping[str, Any]) -> dict[str, Any]:
    target_hits = []
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    for target in signal.get("targets") or []:
        if not isinstance(target, Mapping):
            continue
        label = str(target.get("label") or f"TP{int(target.get('level') or 0)}")
        hit_at = first_hit.get(label)
        target_hits.append({
            "label": label,
            "hit": hit_at is not None,
            "hit_at": hit_at,
        })
    state = str(signal.get("state") or "")
    return {
        "monitoring": {
            "state": state,
            "fill_at": signal.get("fill_at"),
            "fill_price": signal.get("fill_price"),
            "highest_tp_hit": int(signal.get("highest_tp_hit") or 0),
            "invalidated": state == "INVALID",
            "invalid_at": signal.get("invalid_at"),
            "target_hits": target_hits,
            "mfe_pct": signal.get("mfe_pct"),
            "mae_pct": signal.get("mae_pct"),
            "current_price": signal.get("current_price"),
            "current_move_pct": signal.get("current_move_pct"),
            "position_state": position_state(signal),
            "position_closed_at": signal.get("position_closed_at"),
            "observation_state": state,
            "trigger_count": int(signal.get("trigger_count") or 0),
        }
    }
