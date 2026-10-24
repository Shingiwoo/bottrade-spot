from __future__ import annotations

"""FAST-only current-strength ingress for Spot V4.

This module has no READY/execution authority. It turns current-leader evidence
from Sonar/Micro Sonar/Market Movers into a stable ingress episode that can be
consumed by Unified Opportunity on the next canonical planning cycle.

The contract is intentionally broad at discovery time and strict later:
discovery may open/rearm a FAST opportunity, but canonical planning and the
FAST Strength-First gate still own entry admission.
"""

from datetime import UTC, datetime
import hashlib
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_FAST_STRENGTH_INGRESS_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE = "FAST_STRENGTH"

ACTIVE_SONAR_STATES = {"ARMED", "BUILDING"}
ACTIVE_ACTIVITY_STATES = {"ACTIVE", "SECOND_LEG", "REACCELERATION"}
ACTIVE_MAJOR_MOVER_STATES = {
    "PRE_HYPER_WATCH",
    "HYPER_ARMED",
    "IGNITION_READY",
    "IGNITION_ACTIVE",
}
ACTIVE_MICRO_STATES = {"EARLY_ARMED"}
MAX_GAP_SECONDS = 30 * 60
SONAR_MAX_AGE_SECONDS = 10 * 60
MICRO_MAX_AGE_SECONDS = 3 * 60
FRESH_ROTATION_MAX_AGE_SECONDS = 30 * 60

# Rank-only research calibration from deduplicated forward-v2 first-pulse cohorts.
# NEVER changes attention_score, states, episode admission, READY/PAPER or LIVE.
# Selection/deployment is restricted to observational ordering of active rows.
RANKING_PROFILE = "SONAR_FORWARD_V2_RISK_AWARE_TOP5_20261024"
SONAR_RANK_WEIGHTS = {
    "SOURCE_OVERLAP": 15,
    "WINDOW_ALIGNED_UP": 10,
    "MICRO_PERSISTENCE_UP_5M": 10,
    "MICRO_RANK_ACCEL_1M": 5,
    "EARLY_RANK_ACCELERATION": -5,
}



def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if out.tzinfo is None:
        out = out.replace(tzinfo=UTC)
    return out.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _f(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _i(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _symbol(value: Any) -> str:
    return str(value or "").strip().upper()


def _source_freshness(
    value: Any,
    *,
    now: datetime,
    max_age_seconds: int,
) -> dict[str, Any]:
    stamp = _ts(value)
    if stamp is None:
        return {
            "status": "TIMESTAMP_MISSING",
            "observed_at": None,
            "age_seconds": None,
            "fresh": False,
        }
    age = (now - stamp).total_seconds()
    fresh = bool(-5.0 <= age <= float(max_age_seconds))
    return {
        "status": "FRESH" if fresh else "FROM_FUTURE" if age < -5.0 else "STALE",
        "observed_at": _iso(stamp),
        "age_seconds": round(age, 3),
        "max_age_seconds": int(max_age_seconds),
        "fresh": fresh,
    }


def _episode_id(symbol: str, seq: int, started_at: datetime) -> str:
    raw = f"{MODEL}|{symbol}|{seq}|{_iso(started_at)}".encode("utf-8")
    return "FSI-" + hashlib.sha256(raw).hexdigest()[:20]


def _rows_by_symbol(payload: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    return {
        _symbol(row.get("symbol")): row
        for row in (_map(payload).get("rows") or [])
        if isinstance(row, Mapping) and _symbol(row.get("symbol"))
    }


def _mover_index(fresh_rotation: Mapping[str, Any] | None) -> Mapping[str, Any]:
    movers = _map(_map(fresh_rotation).get("market_movers"))
    return _map(movers.get("rank_index"))


def _candidate_evidence(
    symbol: str,
    *,
    sonar: Mapping[str, Any],
    micro: Mapping[str, Any],
    mover: Mapping[str, Any],
) -> tuple[bool, list[str], dict[str, Any]]:
    reasons: list[str] = []

    micro_state = str(
        micro.get("micro_state")
        or _map(sonar.get("features")).get("micro_state")
        or sonar.get("micro_state")
        or ""
    ).upper()
    sonar_state = str(sonar.get("sonar_state") or "").upper()
    activity_state = str(sonar.get("activity_state") or "").upper()
    major_state = str(
        sonar.get("major_mover_state")
        or _map(sonar.get("features")).get("major_mover_state")
        or ""
    ).upper()
    attention_score = _i(sonar.get("attention_score")) or 0
    # Empty/stale Sonar is already represented by an empty mapping upstream.
    # No historical outcome or future price enters this live ranking.
    evidence_flags = {
        str(flag) for flag in (sonar.get("evidence_flags") or [])
        if isinstance(flag, str)
    }
    calibrated_rank_score = attention_score + sum(
        weight for flag, weight in SONAR_RANK_WEIGHTS.items()
        if flag in evidence_flags
    )

    gainer_rank_1h = _i(mover.get("gainer_rank_1h"))
    gainer_rank_4h = _i(mover.get("gainer_rank_4h"))
    change_1h = _f(mover.get("change_1h_pct"))
    change_4h = _f(mover.get("change_4h_pct"))
    mover_top10 = bool(
        (gainer_rank_1h is not None and gainer_rank_1h <= 10 and (change_1h or 0.0) > 0.0)
        or (gainer_rank_4h is not None and gainer_rank_4h <= 10 and (change_4h or 0.0) > 0.0)
    )

    if micro_state in ACTIVE_MICRO_STATES:
        reasons.append("MICRO_EARLY_ARMED")
    if (
        sonar_state in ACTIVE_SONAR_STATES
        and activity_state in ACTIVE_ACTIVITY_STATES
        and attention_score >= 30
    ):
        reasons.append("SONAR_CURRENT_STRENGTH_ACTIVE")
    if major_state in ACTIVE_MAJOR_MOVER_STATES:
        reasons.append("MAJOR_MOVER_PRECURSOR_ACTIVE")
    if mover_top10:
        reasons.append("MARKET_MOVER_TOP10_STRENGTH")
    if _map(micro.get("persistence_5m")).get("persistent_up") is True:
        reasons.append("MICRO_PERSISTENCE_UP_5M")

    # Ingress is intentionally narrower than observation. A single broad
    # Sonar BUILDING flag or Micro EARLY_ARMED flag is not enough to mint a
    # canonical opportunity episode. Require an explicit Major-Mover precursor,
    # a Top-10 mover confirmed by another current-strength family, or mutual
    # Micro+Sonar confirmation. This keeps current leaders visible without
    # turning the observer universe into downstream canonical workload.
    has_major = "MAJOR_MOVER_PRECURSOR_ACTIVE" in reasons
    has_micro = "MICRO_EARLY_ARMED" in reasons
    has_sonar = "SONAR_CURRENT_STRENGTH_ACTIVE" in reasons
    has_top10 = "MARKET_MOVER_TOP10_STRENGTH" in reasons
    has_persistence = "MICRO_PERSISTENCE_UP_5M" in reasons

    if has_major:
        ingress_path = "MAJOR_MOVER_PRECURSOR"
    elif has_top10 and (has_micro or has_sonar or has_persistence):
        ingress_path = "MARKET_MOVER_CONFIRMED"
    elif has_micro and has_sonar:
        ingress_path = "MICRO_SONAR_CONFIRMED"
    else:
        ingress_path = None
    active = ingress_path is not None

    price = (
        _f(micro.get("price"))
        or _f(sonar.get("current_price"))
        or _f(mover.get("price"))
    )
    telemetry = {
        "symbol": symbol,
        "micro_state": micro_state or None,
        "sonar_state": sonar_state or None,
        "activity_state": activity_state or None,
        "major_mover_state": major_state or None,
        "attention_score": attention_score,
        "calibrated_rank_score": calibrated_rank_score,
        "gainer_rank_1h": gainer_rank_1h,
        "gainer_rank_4h": gainer_rank_4h,
        "change_1h_pct": change_1h,
        "change_4h_pct": change_4h,
        "price": price,
        "micro_persistent_up_5m": _map(micro.get("persistence_5m")).get("persistent_up") is True,
        "ingress_path": ingress_path,
    }
    return active, sorted(set(reasons)), telemetry


def build_fast_strength_ingress(
    *,
    sonar_payload: Mapping[str, Any] | None,
    micro_payload: Mapping[str, Any] | None,
    fresh_rotation: Mapping[str, Any] | None,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    sonar_freshness = _source_freshness(
        _map(sonar_payload).get("evaluated_at"),
        now=now,
        max_age_seconds=SONAR_MAX_AGE_SECONDS,
    )
    micro_freshness = _source_freshness(
        _map(micro_payload).get("evaluated_at"),
        now=now,
        max_age_seconds=MICRO_MAX_AGE_SECONDS,
    )
    fresh_meta = _map(_map(fresh_rotation).get("metadata"))
    fresh_rotation_freshness = _source_freshness(
        fresh_meta.get("captured_at_utc"),
        now=now,
        max_age_seconds=FRESH_ROTATION_MAX_AGE_SECONDS,
    )

    sonar_by_symbol = (
        _rows_by_symbol(sonar_payload)
        if sonar_freshness["fresh"]
        else {}
    )
    micro_by_symbol = (
        _rows_by_symbol(micro_payload)
        if micro_freshness["fresh"]
        else {}
    )
    mover_by_symbol = (
        _mover_index(fresh_rotation)
        if fresh_rotation_freshness["fresh"]
        else {}
    )
    prior_contexts = dict(_map(prior_state).get("contexts") or {})

    symbols = sorted(
        set(sonar_by_symbol)
        | set(micro_by_symbol)
        | {_symbol(k) for k in mover_by_symbol if _symbol(k)}
    )

    contexts: dict[str, Any] = {}
    rows: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []

    for symbol in symbols:
        sonar = _map(sonar_by_symbol.get(symbol))
        micro = _map(micro_by_symbol.get(symbol))
        mover = _map(mover_by_symbol.get(symbol))
        active, reasons, telemetry = _candidate_evidence(
            symbol, sonar=sonar, micro=micro, mover=mover
        )
        prior = _map(prior_contexts.get(symbol))
        prior_active = prior.get("active") is True
        prior_last = _ts(prior.get("last_seen_at"))
        gap = (
            (now - prior_last).total_seconds()
            if prior_last is not None
            else None
        )
        new_episode = bool(
            active
            and (
                not prior_active
                or not prior.get("episode_id")
                or (gap is not None and gap > MAX_GAP_SECONDS)
            )
        )

        if new_episode:
            seq = int(prior.get("episode_seq") or 0) + 1
            started_at = now
            episode_id = _episode_id(symbol, seq, started_at)
            events.append(
                {
                    "model": f"{MODEL}_EVENT",
                    "schema_version": SCHEMA_VERSION,
                    "event": "FAST_STRENGTH_EPISODE_OPENED",
                    "observed_at": _iso(now),
                    "symbol": symbol,
                    "episode_id": episode_id,
                    "episode_seq": seq,
                    "reason_codes": reasons,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "live_order_change": False,
                }
            )
        elif active:
            seq = int(prior.get("episode_seq") or 1)
            episode_id = str(prior.get("episode_id") or "")
            started_at = _ts(prior.get("episode_started_at")) or now
        else:
            seq = int(prior.get("episode_seq") or 0)
            episode_id = str(prior.get("episode_id") or "")
            started_at = _ts(prior.get("episode_started_at"))

        if prior_active and not active:
            events.append(
                {
                    "model": f"{MODEL}_EVENT",
                    "schema_version": SCHEMA_VERSION,
                    "event": "FAST_STRENGTH_EPISODE_CLOSED",
                    "observed_at": _iso(now),
                    "symbol": symbol,
                    "episode_id": episode_id or None,
                    "episode_seq": seq,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "live_order_change": False,
                }
            )

        context = {
            "symbol": symbol,
            "active": active,
            "episode_id": episode_id or None,
            "episode_seq": seq,
            "episode_started_at": _iso(started_at) if started_at else None,
            "last_seen_at": _iso(now),
            "reason_codes": reasons,
            **telemetry,
        }
        contexts[symbol] = context

        if active and episode_id:
            rows.append(
                {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "source": SOURCE,
                    "symbol": symbol,
                    "active": True,
                    "episode_id": episode_id,
                    "episode_seq": seq,
                    "episode_started_at": context["episode_started_at"],
                    "observed_at": _iso(now),
                    "price": telemetry.get("price"),
                    "reason_codes": reasons,
                    "current_strength": telemetry,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "strategy_mutation": False,
                    "ready_mutation": False,
                    "paper_mutation": False,
                    "telegram_mutation": False,
                    "be_mutation": False,
                    "live_order_change": False,
                }
            )

    rows.sort(
        key=lambda row: (
            -int(_map(row.get("current_strength")).get("calibrated_rank_score") or 0),
            -int(_map(row.get("current_strength")).get("attention_score") or 0),
            str(row.get("symbol") or ""),
        )
    )
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "source": SOURCE,
        "ranking_profile": RANKING_PROFILE,
        "ranking_weights": SONAR_RANK_WEIGHTS,
        "ranking_affects_admission": False,
        "counts": {
            "active": len(rows),
            "episodes_opened": sum(e.get("event") == "FAST_STRENGTH_EPISODE_OPENED" for e in events),
            "episodes_closed": sum(e.get("event") == "FAST_STRENGTH_EPISODE_CLOSED" for e in events),
        },
        "rows": rows,
        "source_freshness": {
            "sonar": sonar_freshness,
            "micro": micro_freshness,
            "fresh_rotation": fresh_rotation_freshness,
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    state = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "contexts": contexts,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "live_order_change": False,
    }
    return snapshot, state, events
