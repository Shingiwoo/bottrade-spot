from __future__ import annotations

"""Forward-only FAST Market-Mover false-negative observer.

Registers only the latest active FAST generation that is currently suppressed
or waiting, is a current 1H/4H Market Mover Top-20 candidate, and has a causal
current price. It never changes admission, READY, PAPER, Telegram, BE, or LIVE.
"""

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import UTC, datetime
from statistics import mean
from typing import Any, Mapping

MODEL = "SPOT_V4_FAST_MARKET_MOVER_FALSE_NEGATIVE_V1"
SCHEMA_VERSION = "1.2.0"
LANE_SEMANTICS_ID = "SPOT_V4_LANE_CAPTURE_OBJECTIVES_V2"
HIT_THRESHOLDS = (4.0, 6.0, 8.0, 10.0)
HORIZONS_MIN = (120, 360, 720)
ACTIVE_STATES = {"CURRENT_EVALUABLE", "TEMPORARY_WAIT"}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _mover_index(payload: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return _map(_map(payload).get("market_movers")).get("rank_index") or {}


def _strength_index(payload: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (_map(payload).get("rows") or [])
        if isinstance(row, Mapping) and row.get("symbol")
    }


def _current_price(symbol: str, mover: Mapping[str, Any], strength: Mapping[str, Any]) -> float | None:
    price = _float(mover.get("price"))
    if price is None:
        price = _float(_map(strength.get("current_strength")).get("price"))
    if price is None:
        price = _float(strength.get("price"))
    return price if price is not None and price > 0 else None


def _top20_mover(mover: Mapping[str, Any]) -> bool:
    r1 = _int(mover.get("gainer_rank_1h"))
    r4 = _int(mover.get("gainer_rank_4h"))
    c1 = _float(mover.get("change_1h_pct")) or 0.0
    c4 = _float(mover.get("change_4h_pct")) or 0.0
    return bool(
        (r1 is not None and r1 <= 20 and c1 > 0.0)
        or (r4 is not None and r4 <= 20 and c4 > 0.0)
    )


def _classify(lifecycle: Mapping[str, Any]) -> str:
    action = str(lifecycle.get("decision_action") or "")
    reasons = {str(x) for x in lifecycle.get("gate_reason_codes") or []}
    if "SONAR_DECISION_MISSING" in reasons or not lifecycle.get("decision_id"):
        return "DECISION_MISSING"
    if action in {"WAIT_RETEST", "WAIT_RECLAIM", "WAIT_PULLBACK"}:
        return action
    if action in {"CHASE", "INVALID"}:
        return action
    if action in {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}:
        return "ACTIONABLE_BUT_SUPPRESSED"
    return "OTHER_SUPPRESSED"


def _hit_key(value: float) -> str:
    return f"first_{int(value)}pct_at"


def _horizon_key(value: int) -> str:
    return f"resolved_{value}m"


def _register(
    lifecycle: Mapping[str, Any],
    mover: Mapping[str, Any],
    strength: Mapping[str, Any],
    *,
    now: datetime,
) -> dict[str, Any] | None:
    if lifecycle.get("is_latest_generation_for_symbol") is not True:
        return None
    if str(lifecycle.get("lifecycle_state") or "") not in ACTIVE_STATES:
        return None
    if lifecycle.get("gate_admitted") is True:
        return None
    if not _top20_mover(mover):
        return None
    symbol = str(lifecycle.get("symbol") or "").upper()
    generation_id = str(lifecycle.get("generation_id") or "")
    episode_id = str(lifecycle.get("current_fast_strength_episode_id") or "")
    price = _current_price(symbol, mover, strength)
    if not symbol or not generation_id or not episode_id or price is None:
        return None
    key = f"{generation_id}|{episode_id}"
    row: dict[str, Any] = {
        "registration_id": key,
        "symbol": symbol,
        "generation_id": generation_id,
        "opportunity_id": lifecycle.get("opportunity_id"),
        "signal_id": lifecycle.get("signal_id"),
        "fast_strength_episode_id": episode_id,
        "registered_at": _iso(now),
        "anchor_price": price,
        "classification": _classify(lifecycle),
        "initial_classification": _classify(lifecycle),
        "analysis_classification": _classify(lifecycle),
        "decision_id": lifecycle.get("decision_id"),
        "decision_action": lifecycle.get("decision_action"),
        "initial_decision_id": lifecycle.get("decision_id"),
        "initial_decision_action": lifecycle.get("decision_action"),
        "reconciled_decision_status": (
            "NOT_REQUIRED_INITIAL_DECISION_PRESENT"
            if lifecycle.get("decision_id")
            else "UNRESOLVED_EXACT_DECISION"
        ),
        "reconciled_decision_id": None,
        "reconciled_decision_action": None,
        "reconciled_at": None,
        "decision_latency_from_registration_seconds": None,
        "lifecycle_state_at_registration": lifecycle.get("lifecycle_state"),
        "gate_reason_codes": list(lifecycle.get("gate_reason_codes") or []),
        "mover_context": {
            "gainer_rank_1h": _int(mover.get("gainer_rank_1h")),
            "gainer_rank_4h": _int(mover.get("gainer_rank_4h")),
            "gainer_rank_24h": _int(mover.get("gainer_rank_24h")),
            "change_1h_pct": _float(mover.get("change_1h_pct")),
            "change_4h_pct": _float(mover.get("change_4h_pct")),
            "change_24h_pct": _float(mover.get("change_24h_pct")),
            "window_alignment": mover.get("window_alignment"),
            "gainer_state_1h": mover.get("gainer_state_1h"),
            "gainer_state_4h": mover.get("gainer_state_4h"),
        },
        "fast_strength_reason_codes": list(strength.get("reason_codes") or []),
        "current_return_pct": 0.0,
        "max_return_pct": 0.0,
        "min_return_pct": 0.0,
        "lane_semantics_id": LANE_SEMANTICS_ID,
        "outcome_feedback_to_selection": False,
    }
    for hit in HIT_THRESHOLDS:
        row[_hit_key(hit)] = None
    for horizon in HORIZONS_MIN:
        row[_horizon_key(horizon)] = False
    return row


def _registration_key(lifecycle: Mapping[str, Any]) -> str | None:
    generation_id = str(lifecycle.get("generation_id") or "")
    episode_id = str(lifecycle.get("current_fast_strength_episode_id") or "")
    if not generation_id or not episode_id:
        return None
    return f"{generation_id}|{episode_id}"


def _exact_decision_index(
    lifecycle_payload: Mapping[str, Any],
) -> dict[str, Mapping[str, Any]]:
    index: dict[str, Mapping[str, Any]] = {}
    collisions: set[str] = set()
    for lifecycle in lifecycle_payload.get("rows") or []:
        if not isinstance(lifecycle, Mapping) or not lifecycle.get("decision_id"):
            continue
        key = _registration_key(lifecycle)
        if key is None:
            continue
        if key in index:
            collisions.add(key)
            continue
        index[key] = lifecycle
    for key in collisions:
        index.pop(key, None)
    return index


def _ensure_reconciliation_fields(row: dict[str, Any]) -> None:
    initial = str(
        row.get("initial_classification")
        or row.get("classification")
        or "UNKNOWN"
    )
    row.setdefault("initial_classification", initial)
    row.setdefault("analysis_classification", initial)
    row.setdefault("initial_decision_id", row.get("decision_id"))
    row.setdefault("initial_decision_action", row.get("decision_action"))
    row.setdefault(
        "reconciled_decision_status",
        (
            "NOT_REQUIRED_INITIAL_DECISION_PRESENT"
            if row.get("initial_decision_id")
            else "UNRESOLVED_EXACT_DECISION"
        ),
    )
    row.setdefault("reconciled_decision_id", None)
    row.setdefault("reconciled_decision_action", None)
    row.setdefault("reconciled_at", None)
    row.setdefault("decision_latency_from_registration_seconds", None)


def _reconcile_exact_decision(
    row: dict[str, Any],
    exact_index: Mapping[str, Mapping[str, Any]],
    now: datetime,
) -> bool:
    _ensure_reconciliation_fields(row)
    if row.get("initial_decision_id"):
        return False
    if row.get("reconciled_decision_status") == "RECONCILED_EXACT_DECISION":
        return False
    lifecycle = exact_index.get(str(row.get("registration_id") or ""))
    if not isinstance(lifecycle, Mapping):
        row["reconciled_decision_status"] = "UNRESOLVED_EXACT_DECISION"
        return False

    decision_id = lifecycle.get("decision_id")
    if not decision_id:
        return False
    registered_at = _parse(row.get("registered_at"))
    decision_at = _parse(lifecycle.get("decision_at"))
    if decision_at is None:
        decision_at = now
    if registered_at is not None and decision_at < registered_at:
        row["reconciled_decision_status"] = "REJECTED_PRE_REGISTRATION_DECISION"
        return False

    row["reconciled_decision_status"] = "RECONCILED_EXACT_DECISION"
    row["reconciled_decision_id"] = decision_id
    row["reconciled_decision_action"] = lifecycle.get("decision_action")
    row["reconciled_at"] = _iso(now)
    row["decision_latency_from_registration_seconds"] = (
        round((decision_at - registered_at).total_seconds(), 6)
        if registered_at is not None
        else None
    )
    row["analysis_classification"] = _classify(lifecycle)
    return True


def _update(row: dict[str, Any], price: float | None, now: datetime) -> None:
    if row.get(_horizon_key(720)):
        return
    start = _parse(row.get("registered_at"))
    anchor = _float(row.get("anchor_price"))
    if start is None or anchor is None or anchor <= 0:
        return
    age = max(0.0, (now - start).total_seconds() / 60.0)
    row["age_min"] = round(age, 4)
    row["last_observed_at"] = _iso(now)
    if price is not None and price > 0:
        ret = (price / anchor - 1.0) * 100.0
        row["last_price"] = price
        row["current_return_pct"] = round(ret, 6)
        row["max_return_pct"] = round(max(_float(row.get("max_return_pct")) or 0.0, ret), 6)
        row["min_return_pct"] = round(min(_float(row.get("min_return_pct")) or 0.0, ret), 6)
        for hit in HIT_THRESHOLDS:
            key = _hit_key(hit)
            if row.get(key) is None and ret >= hit:
                row[key] = _iso(now)
    for horizon in HORIZONS_MIN:
        key = _horizon_key(horizon)
        if not row.get(key) and age >= horizon:
            row[key] = True
            row[f"snapshot_{horizon}m"] = {
                "observed_at": _iso(now),
                "age_min": round(age, 4),
                "return_pct": row.get("current_return_pct"),
                "mfe_pct": row.get("max_return_pct"),
                "mae_pct": row.get("min_return_pct"),
            }


def _pct(num: int, den: int) -> float | None:
    return round(100.0 * num / den, 4) if den else None


def _avg(rows: list[Mapping[str, Any]], key: str) -> float | None:
    vals = [_float(row.get(key)) for row in rows]
    vals = [x for x in vals if x is not None]
    return round(mean(vals), 6) if vals else None


def _horizon_group(
    items: list[Mapping[str, Any]],
    horizon_min: int,
) -> dict[str, Any]:
    done = [r for r in items if bool(r.get(_horizon_key(horizon_min)))]
    snapshots = [
        _map(r.get(f"snapshot_{horizon_min}m"))
        for r in done
    ]
    mfes = [
        value
        for value in (_float(s.get("mfe_pct")) for s in snapshots)
        if value is not None
    ]
    maes = [
        value
        for value in (_float(s.get("mae_pct")) for s in snapshots)
        if value is not None
    ]
    out: dict[str, Any] = {
        "registered": len(items),
        "resolved": len(done),
        "unique_symbols_resolved": len(
            {str(r.get("symbol") or "") for r in done if r.get("symbol")}
        ),
        "unique_symbol_episodes_resolved": len(
            {
                (
                    str(r.get("symbol") or ""),
                    str(r.get("fast_strength_episode_id") or ""),
                )
                for r in done
                if r.get("symbol") and r.get("fast_strength_episode_id")
            }
        ),
        "avg_mfe_pct": round(mean(mfes), 6) if mfes else None,
        "avg_mae_pct": round(mean(maes), 6) if maes else None,
        "measurement": f"SNAPSHOT_{horizon_min}M_MFE_MAE",
    }
    for hit in HIT_THRESHOLDS:
        n = sum(
            (_float(snapshot.get("mfe_pct")) or 0.0) >= hit
            for snapshot in snapshots
        )
        out[f"hit_{int(hit)}pct"] = n
        out[f"hit_{int(hit)}pct_rate"] = _pct(n, len(done))
    return out


def _summarize(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    by_class: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    by_analysis_class: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        by_class[str(row.get("classification") or "UNKNOWN")].append(row)
        by_analysis_class[
            str(
                row.get("analysis_classification")
                or row.get("classification")
                or "UNKNOWN"
            )
        ].append(row)

    horizons: dict[str, Any] = {}
    for horizon in HORIZONS_MIN:
        horizons[f"{horizon}m"] = {
            "all": _horizon_group(rows, horizon),
            "by_classification": {
                key: _horizon_group(value, horizon)
                for key, value in sorted(by_class.items())
            },
            "by_analysis_classification": {
                key: _horizon_group(value, horizon)
                for key, value in sorted(by_analysis_class.items())
            },
        }

    resolved_12h = [r for r in rows if bool(r.get(_horizon_key(720)))]
    legacy_all = _horizon_group(rows, 720)
    legacy_by_class = {
        key: _horizon_group(value, 720)
        for key, value in sorted(by_class.items())
    }

    return {
        "registered": len(rows),
        "resolved_2h": sum(bool(r.get(_horizon_key(120))) for r in rows),
        "resolved_6h": sum(bool(r.get(_horizon_key(360))) for r in rows),
        "resolved_12h": len(resolved_12h),
        "classification_counts": dict(
            Counter(str(r.get("classification") or "UNKNOWN") for r in rows)
        ),
        "analysis_classification_counts": dict(
            Counter(
                str(
                    r.get("analysis_classification")
                    or r.get("classification")
                    or "UNKNOWN"
                )
                for r in rows
            )
        ),
        "reconciliation_counts": dict(
            Counter(
                str(r.get("reconciled_decision_status") or "UNAVAILABLE")
                for r in rows
            )
        ),
        "horizon_summary": horizons,
        "all": {
            "registered": legacy_all["registered"],
            "resolved_12h": legacy_all["resolved"],
            "avg_mfe_pct_12h": legacy_all["avg_mfe_pct"],
            "avg_mae_pct_12h": legacy_all["avg_mae_pct"],
            **{
                key: value
                for key, value in legacy_all.items()
                if key.startswith("hit_")
            },
        },
        "by_classification": {
            key: {
                "registered": value["registered"],
                "resolved_12h": value["resolved"],
                "avg_mfe_pct_12h": value["avg_mfe_pct"],
                "avg_mae_pct_12h": value["avg_mae_pct"],
                **{
                    metric: metric_value
                    for metric, metric_value in value.items()
                    if metric.startswith("hit_")
                },
            }
            for key, value in legacy_by_class.items()
        },
    }


def build_false_negative_snapshot(
    lifecycle_payload: Mapping[str, Any],
    fast_strength_payload: Mapping[str, Any],
    market_mover_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    state = deepcopy(dict(prior_state or {}))
    registrations = dict(state.get("registrations") or {})
    mover_idx = _mover_index(market_mover_payload)
    strength_idx = _strength_index(fast_strength_payload)
    exact_decisions = _exact_decision_index(lifecycle_payload)
    events: list[dict[str, Any]] = []

    for lifecycle in lifecycle_payload.get("rows") or []:
        if not isinstance(lifecycle, Mapping):
            continue
        symbol = str(lifecycle.get("symbol") or "").upper()
        mover = _map(mover_idx.get(symbol))
        strength = _map(strength_idx.get(symbol))
        candidate = _register(lifecycle, mover, strength, now=now)
        if candidate is None:
            continue
        key = str(candidate["registration_id"])
        if key not in registrations:
            registrations[key] = candidate
            events.append({
                "model": f"{MODEL}_EVENT",
                "schema_version": SCHEMA_VERSION,
                "event": "FALSE_NEGATIVE_CANDIDATE_REGISTERED",
                "observed_at": _iso(now),
                "registration_id": key,
                "symbol": symbol,
                "classification": candidate["classification"],
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            })

    for row in registrations.values():
        if not isinstance(row, dict):
            continue
        reconciled = _reconcile_exact_decision(row, exact_decisions, now)
        if reconciled:
            events.append({
                "model": f"{MODEL}_EVENT",
                "schema_version": SCHEMA_VERSION,
                "event": "FALSE_NEGATIVE_DECISION_RECONCILED",
                "observed_at": _iso(now),
                "registration_id": row.get("registration_id"),
                "symbol": row.get("symbol"),
                "initial_classification": row.get("initial_classification"),
                "analysis_classification": row.get("analysis_classification"),
                "reconciled_decision_id": row.get("reconciled_decision_id"),
                "reconciled_decision_action": row.get(
                    "reconciled_decision_action"
                ),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            })
        symbol = str(row.get("symbol") or "").upper()
        mover = _map(mover_idx.get(symbol))
        strength = _map(strength_idx.get(symbol))
        _update(row, _current_price(symbol, mover, strength), now)

    rows = sorted(
        (row for row in registrations.values() if isinstance(row, Mapping)),
        key=lambda r: (str(r.get("registered_at") or ""), str(r.get("registration_id") or "")),
    )
    summary = _summarize(rows)
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "cohort": "FORWARD_ONLY_FAST_READY_SUPPRESSED_MARKET_MOVER_TOP20_1H_OR_4H",
        "lane_semantics_id": LANE_SEMANTICS_ID,
        "forward_measurement": {
            "anchor": "CURRENT_MOVER_OR_FAST_STRENGTH_PRICE_AT_FIRST_REGISTRATION",
            "price_source": "MARKET_MOVER_RANK_INDEX_WITH_FAST_STRENGTH_FALLBACK",
            "mfe_mae_semantics": "SNAPSHOT_BASED_NOT_INTRABAR_EXTREME",
            "hit_thresholds_pct": list(HIT_THRESHOLDS),
            "horizons_min": list(HORIZONS_MIN),
            "historical_backfill": False,
        },
        "decision_reconciliation": {
            "key": [
                "generation_id",
                "fast_strength_episode_id",
            ],
            "symbol_only_rebind": False,
            "immutable_registration_rewrite": False,
            "outcome_fields_used_for_reconciliation": False,
            "analysis_classification_is_overlay": True,
        },
        "summary": summary,
        "rows": rows,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "outcome_feedback_to_selection": False,
        "automatic_promotion": False,
        "quality_threshold_change": False,
        "sonar_capacity_change": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    next_state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "registrations": registrations,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    return snapshot, next_state, events
