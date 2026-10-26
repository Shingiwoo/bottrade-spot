from __future__ import annotations

"""Research-only Unified Opportunity registry for Spot V4 Phase 1.

The registry merges the current Pure-BS active scheduler selection with the
Fresh Rotation Top-10 discovery feed.  It is deliberately downstream-neutral:
it does not call strategy routing, mutate READY, create paper orders, publish
Telegram, or hand anything to BE.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"
SCHEMA_VERSION = "1.4.0"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
LIVE_ORDER_CHANGE = False

PURE_BS_MODEL = "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1"
FRESH_ROTATION_MODEL_PREFIX = "FRESH_ROTATION_TOP10_"
FAST_STRENGTH_MODEL = "SPOT_V4_FAST_STRENGTH_INGRESS_V1"
DEFAULT_REENTRY_RESET_HOURS = 24.0


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _f(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _symbol(value: Any) -> str:
    return str(value or "").strip().upper()


def _stable_id(symbol: str, first_seen_at: str) -> str:
    raw = f"{MODEL}|{symbol}|{first_seen_at}".encode("utf-8")
    return "UO-" + hashlib.sha256(raw).hexdigest()[:20]


def _episode_id(symbol: str, episode_index: int, created_at: datetime) -> str:
    raw = (
        f"{MODEL}|{symbol}|episode={int(episode_index)}|"
        f"created={created_at.astimezone(UTC).isoformat()}"
    ).encode("utf-8")
    return "UO-" + hashlib.sha256(raw).hexdigest()[:20]


def _provenance_first_seen(row: Mapping[str, Any], source: str) -> datetime | None:
    explicit_key = {
        "PURE_BS": "pure_bs_first_seen_at",
        "FRESH_ROTATION": "fresh_rotation_first_seen_at",
        "FAST_STRENGTH": "fast_strength_first_seen_at",
    }.get(source)
    if explicit_key is None:
        return None
    explicit = _ts(row.get(explicit_key))
    if explicit is not None:
        return explicit
    for item in row.get("source_provenance") or []:
        if not isinstance(item, Mapping) or str(item.get("source") or "") != source:
            continue
        stamp = _ts(item.get("native_first_seen_at"))
        if stamp is not None:
            return stamp
    return None


def _bootstrap_lineage(prior_state: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    if not isinstance(prior_state, Mapping):
        return records

    lineage = prior_state.get("identity_lineage")
    if isinstance(lineage, Mapping):
        for raw in lineage.get("records") or []:
            if not isinstance(raw, Mapping):
                continue
            symbol = _symbol(raw.get("symbol"))
            if symbol and raw.get("opportunity_id"):
                records[symbol] = dict(raw)

    for row in prior_state.get("opportunities") or []:
        if not isinstance(row, Mapping):
            continue
        symbol = _symbol(row.get("symbol"))
        if not symbol or not row.get("opportunity_id"):
            continue
        if symbol in records:
            records[symbol]["last_pure_bs_rank"] = row.get("pure_bs_rank")
            records[symbol]["last_fresh_rotation_rank"] = row.get("fresh_rotation_rank")
            records[symbol]["fast_strength_episode_id"] = row.get("fast_strength_episode_id")
            records[symbol]["fast_strength_first_seen_at"] = row.get("fast_strength_first_seen_at")
            records[symbol]["active_last_cycle"] = True
            continue
        first_seen = _ts(row.get("first_seen_at"))
        created_at = _ts(row.get("opportunity_id_created_at")) or first_seen
        last_seen = (
            _ts(row.get("last_seen_at"))
            or _ts(row.get("last_evaluated_at"))
            or _ts(prior_state.get("evaluated_at"))
            or created_at
        )
        if created_at is None or last_seen is None:
            continue
        pure_first = _provenance_first_seen(row, "PURE_BS")
        fresh_first = _provenance_first_seen(row, "FRESH_ROTATION")
        fast_first = _provenance_first_seen(row, "FAST_STRENGTH")
        records[symbol] = {
            "symbol": symbol,
            "opportunity_id": str(row.get("opportunity_id")),
            "episode_index": int(row.get("episode_index") or 1),
            "opportunity_id_created_at": created_at.isoformat(),
            "episode_anchor_at": (
                _ts(row.get("episode_anchor_at")) or first_seen or created_at
            ).isoformat(),
            "last_seen_at": last_seen.isoformat(),
            "pure_bs_first_seen_at": pure_first.isoformat() if pure_first else None,
            "fresh_rotation_first_seen_at": (
                fresh_first.isoformat() if fresh_first else None
            ),
            "fast_strength_first_seen_at": fast_first.isoformat() if fast_first else None,
            "fast_strength_episode_id": row.get("fast_strength_episode_id"),
            "last_source_class": row.get("source_class"),
            "last_pure_bs_rank": row.get("pure_bs_rank"),
            "last_fresh_rotation_rank": row.get("fresh_rotation_rank"),
            "active_last_cycle": True,
        }
    return records


def _source_record(
    source: str,
    *,
    symbol: str,
    seen_at: datetime,
    native_first_seen_at: datetime,
    price: Any = None,
    rank: Any = None,
    active: bool = True,
    payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "source": source,
        "symbol": symbol,
        "observed_at": seen_at.isoformat(),
        "native_first_seen_at": native_first_seen_at.isoformat(),
        "price": _f(price),
        "rank": int(rank) if rank not in (None, "") else None,
        "active": bool(active),
        "payload": dict(payload or {}),
    }


def _sources_from_lineage_record(record: Mapping[str, Any]) -> list[str]:
    raw = record.get("last_sources")
    if isinstance(raw, list):
        return sorted({str(value) for value in raw if value})
    source_class = str(record.get("last_source_class") or "")
    mapping = {
        "PURE_BS_ONLY": ["PURE_BS"],
        "FRESH_ROTATION_ONLY": ["FRESH_ROTATION"],
        "FAST_STRENGTH_ONLY": ["FAST_STRENGTH"],
        "BOTH": ["FRESH_ROTATION", "PURE_BS"],
    }
    return list(mapping.get(source_class, []))


def _current_absence_reason_codes(
    symbol: str,
    record: Mapping[str, Any],
    *,
    pure_snapshot: Mapping[str, Any],
    fresh_rows: Iterable[Mapping[str, Any]],
    fast_strength_snapshot: Mapping[str, Any] | None,
) -> list[str]:
    """Explain why a historical lineage record is not in the current union.

    These are current-membership facts only. They never reconstruct an old
    exit timestamp or retroactively bind evidence to a different episode.
    """
    prior_sources = _sources_from_lineage_record(record)
    if not prior_sources:
        return ["SOURCE_MEMBERSHIP_HISTORY_UNAVAILABLE"]

    pure_index = {
        _symbol(row.get("symbol")): row
        for row in pure_snapshot.get("candidates") or []
        if isinstance(row, Mapping) and _symbol(row.get("symbol"))
    }
    fresh_symbols = {
        _symbol(row.get("symbol"))
        for row in fresh_rows
        if isinstance(row, Mapping) and _symbol(row.get("symbol"))
    }
    fast_index = {
        _symbol(row.get("symbol")): row
        for row in ((fast_strength_snapshot or {}).get("rows") or [])
        if isinstance(row, Mapping) and _symbol(row.get("symbol"))
    }

    reasons: list[str] = []
    if "PURE_BS" in prior_sources:
        pure = pure_index.get(symbol)
        if pure is None:
            reasons.append("PURE_BS_NOT_PRESENT_CURRENT")
        elif pure.get("selected") is not True:
            reasons.append("PURE_BS_NOT_SELECTED_CURRENT")
        else:
            reasons.append("PURE_BS_NORMALIZATION_UNAVAILABLE_CURRENT")
    if "FRESH_ROTATION" in prior_sources and symbol not in fresh_symbols:
        reasons.append("FRESH_ROTATION_NOT_CURRENT")
    if "FAST_STRENGTH" in prior_sources:
        fast = fast_index.get(symbol)
        if fast is None:
            reasons.append("FAST_STRENGTH_NOT_PRESENT_CURRENT")
        elif fast.get("active") is not True:
            reasons.append("FAST_STRENGTH_NOT_ACTIVE_CURRENT")
        else:
            reasons.append("FAST_STRENGTH_NORMALIZATION_UNAVAILABLE_CURRENT")
    return reasons or ["CURRENT_UNION_MEMBERSHIP_ENDED"]


def normalize_pure_bs(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    if str(snapshot.get("model") or "") != PURE_BS_MODEL:
        raise ValueError("PURE_BS_MODEL_MISMATCH")
    observed = _ts(snapshot.get("observed_at"))
    if observed is None:
        raise ValueError("PURE_BS_OBSERVED_AT_INVALID")
    rows: list[dict[str, Any]] = []
    for raw in snapshot.get("candidates") or []:
        if not isinstance(raw, Mapping) or not bool(raw.get("selected")):
            continue
        symbol = _symbol(raw.get("symbol"))
        first = _ts(raw.get("first_discovered_at"))
        if not symbol or first is None:
            continue
        rows.append(
            _source_record(
                "PURE_BS",
                symbol=symbol,
                seen_at=observed,
                native_first_seen_at=first,
                price=raw.get("checkpoint_price"),
                rank=raw.get("rank"),
                active=True,
                payload={
                    "selected": True,
                    "watch_rank": raw.get("watch_rank"),
                    "ranking_move_pct": raw.get("ranking_move_pct"),
                    "current_move_pct": raw.get("current_move_pct"),
                    "peak_move_pct": raw.get("peak_move_pct"),
                    "generation_id": raw.get("generation_episode_id"),
                    "generation_trigger_at": raw.get("generation_trigger_at"),
                },
            )
        )
    return rows


def normalize_fresh_rotation(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    meta = snapshot.get("metadata") if isinstance(snapshot.get("metadata"), Mapping) else {}
    model = str(meta.get("model") or "")
    if not model.startswith(FRESH_ROTATION_MODEL_PREFIX):
        raise ValueError("FRESH_ROTATION_MODEL_MISMATCH")
    observed = _ts(meta.get("captured_at_utc"))
    if observed is None:
        raise ValueError("FRESH_ROTATION_CAPTURED_AT_INVALID")
    top_rows = [x for x in (snapshot.get("candidates") or []) if isinstance(x, Mapping)]
    early_rows = [
        x
        for x in (snapshot.get("early_spot_expansion_candidates") or [])
        if isinstance(x, Mapping)
    ]
    early_by_symbol = {
        _symbol(row.get("symbol")): row
        for row in early_rows
        if _symbol(row.get("symbol"))
    }
    top_symbols = {_symbol(row.get("symbol")) for row in top_rows if _symbol(row.get("symbol"))}
    market_movers = (
        snapshot.get("market_movers")
        if isinstance(snapshot.get("market_movers"), Mapping)
        else {}
    )
    mover_index = (
        market_movers.get("rank_index")
        if isinstance(market_movers.get("rank_index"), Mapping)
        else {}
    )
    rows: list[dict[str, Any]] = []
    for rank, raw in enumerate(top_rows, start=1):
        symbol = _symbol(raw.get("symbol"))
        if not symbol:
            continue
        mover = (
            mover_index.get(symbol)
            if isinstance(mover_index.get(symbol), Mapping)
            else {}
        )
        early = early_by_symbol.get(symbol) or {}
        # Fresh Rotation is snapshot based; captured_at is the earliest causal
        # timestamp available in this contract. Persistent first_seen is kept by
        # the registry state once the symbol first appears.
        rows.append(
            _source_record(
                "FRESH_ROTATION",
                symbol=symbol,
                seen_at=observed,
                native_first_seen_at=observed,
                price=raw.get("price"),
                rank=rank,
                active=True,
                payload={
                    "top10": True,
                    "total_score": raw.get("total_score"),
                    "rotation_state": raw.get("rotation_state"),
                    "freshness_state": raw.get("freshness_state"),
                    "room_state": raw.get("room_state"),
                    "room_to_30d_high_pct": raw.get("room_to_30d_high_pct"),
                    "change_24h_pct": raw.get("change_24h_pct"),
                    "rs_24h_vs_btc_pct": raw.get("rs_24h_vs_btc_pct"),
                    "market_mover_model": market_movers.get("model"),
                    "market_mover_observational_only": True,
                    "change_1h_pct": mover.get("change_1h_pct"),
                    "change_4h_pct": mover.get("change_4h_pct"),
                    "gainer_rank": mover.get("gainer_rank"),
                    "loser_rank": mover.get("loser_rank"),
                    "prior_gainer_rank": mover.get("prior_gainer_rank"),
                    "prior_loser_rank": mover.get("prior_loser_rank"),
                    "gainer_rank_delta": mover.get("gainer_rank_delta"),
                    "loser_rank_delta": mover.get("loser_rank_delta"),
                    "gainer_state": mover.get("gainer_state"),
                    "loser_state": mover.get("loser_state"),
                    "gainer_rank_1h": mover.get("gainer_rank_1h"),
                    "gainer_rank_4h": mover.get("gainer_rank_4h"),
                    "gainer_rank_24h": mover.get("gainer_rank_24h"),
                    "loser_rank_1h": mover.get("loser_rank_1h"),
                    "loser_rank_4h": mover.get("loser_rank_4h"),
                    "loser_rank_24h": mover.get("loser_rank_24h"),
                    "gainer_rank_delta_1h": mover.get("gainer_rank_delta_1h"),
                    "gainer_rank_delta_4h": mover.get("gainer_rank_delta_4h"),
                    "gainer_rank_delta_24h": mover.get("gainer_rank_delta_24h"),
                    "loser_rank_delta_1h": mover.get("loser_rank_delta_1h"),
                    "loser_rank_delta_4h": mover.get("loser_rank_delta_4h"),
                    "loser_rank_delta_24h": mover.get("loser_rank_delta_24h"),
                    "gainer_state_1h": mover.get("gainer_state_1h"),
                    "gainer_state_4h": mover.get("gainer_state_4h"),
                    "gainer_state_24h": mover.get("gainer_state_24h"),
                    "loser_state_1h": mover.get("loser_state_1h"),
                    "loser_state_4h": mover.get("loser_state_4h"),
                    "loser_state_24h": mover.get("loser_state_24h"),
                    "prior_gainer_rank_1h": mover.get("prior_gainer_rank_1h"),
                    "prior_gainer_rank_4h": mover.get("prior_gainer_rank_4h"),
                    "prior_gainer_rank_24h": mover.get("prior_gainer_rank_24h"),
                    "prior_loser_rank_1h": mover.get("prior_loser_rank_1h"),
                    "prior_loser_rank_4h": mover.get("prior_loser_rank_4h"),
                    "prior_loser_rank_24h": mover.get("prior_loser_rank_24h"),
                    "window_alignment": mover.get("window_alignment"),
                    "structure_1h": raw.get("structure_1h"),
                    "structure_4h": raw.get("structure_4h"),
                    "reasons": list(raw.get("reasons") or []),
                    "early_spot_expansion_candidate": bool(early),
                    "early_spot_expansion_state": early.get("state"),
                    "early_spot_expansion_model": (
                        "SPOT_V4_EARLY_SPOT_EXPANSION_V1" if early else None
                    ),
                    "early_spot_expansion_evidence": dict(early) if early else None,
                    "futures_data_state": early.get("futures_data_state"),
                    "confirmation_path": early.get("confirmation_path"),
                },
            )
        )

    for raw in early_rows:
        symbol = _symbol(raw.get("symbol"))
        if not symbol or symbol in top_symbols:
            continue
        rows.append(
            _source_record(
                "FRESH_ROTATION",
                symbol=symbol,
                seen_at=observed,
                native_first_seen_at=observed,
                price=raw.get("price"),
                rank=None,
                active=True,
                payload={
                    "top10": False,
                    "total_score": None,
                    "rotation_state": raw.get("state"),
                    "freshness_state": "EARLY_SPOT_EXPANSION",
                    "room_state": (
                        "NO_OVERHEAD_4H_SUPPLY"
                        if raw.get("room_to_4h_supply_pct") is None
                        else "HTF_SUPPLY_ROOM"
                    ),
                    "change_24h_pct": raw.get("change_24h_pct"),
                    "market_mover_model": market_movers.get("model"),
                    "market_mover_observational_only": True,
                    "early_spot_expansion_candidate": True,
                    "early_spot_expansion_state": raw.get("state"),
                    "early_spot_expansion_model": "SPOT_V4_EARLY_SPOT_EXPANSION_V1",
                    "early_spot_expansion_evidence": dict(raw),
                    "futures_data_state": raw.get("futures_data_state"),
                    "confirmation_path": raw.get("confirmation_path"),
                    "reasons": list(raw.get("reasons") or []),
                },
            )
        )
    return rows



def normalize_fast_strength(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    if str(snapshot.get("model") or "") != FAST_STRENGTH_MODEL:
        raise ValueError("FAST_STRENGTH_MODEL_MISMATCH")
    observed = _ts(snapshot.get("evaluated_at"))
    if observed is None:
        raise ValueError("FAST_STRENGTH_EVALUATED_AT_INVALID")
    rows: list[dict[str, Any]] = []
    for raw in snapshot.get("rows") or []:
        if not isinstance(raw, Mapping) or raw.get("active") is not True:
            continue
        symbol = _symbol(raw.get("symbol"))
        episode_id = str(raw.get("episode_id") or "")
        first = _ts(raw.get("episode_started_at")) or observed
        if not symbol or not episode_id:
            continue
        current_strength = (
            raw.get("current_strength")
            if isinstance(raw.get("current_strength"), Mapping)
            else {}
        )
        rows.append(
            _source_record(
                "FAST_STRENGTH",
                symbol=symbol,
                seen_at=observed,
                native_first_seen_at=first,
                price=raw.get("price"),
                rank=current_strength.get("gainer_rank_1h"),
                active=True,
                payload={
                    "episode_id": episode_id,
                    "episode_seq": raw.get("episode_seq"),
                    "reason_codes": list(raw.get("reason_codes") or []),
                    "current_strength": dict(current_strength),
                    "fast_only": True,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                },
            )
        )
    return rows

def build_registry(
    *,
    pure_snapshot: Mapping[str, Any],
    fresh_snapshot: Mapping[str, Any],
    fast_strength_snapshot: Mapping[str, Any] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    pure_max_age_minutes: float = 20.0,
    fresh_max_age_minutes: float = 30.0,
    fast_strength_max_age_minutes: float = 10.0,
    reentry_reset_hours: float = DEFAULT_REENTRY_RESET_HOURS,
) -> dict[str, Any]:
    """Build the current union while preserving explicit opportunity episodes.

    reentry_reset_hours is an identity-continuity rule only. It does not
    expire an active setup, invalidate a thesis, or mutate downstream READY.
    It is consulted only after a symbol has left the current union and later
    reappears.
    """
    now = _ts(evaluated_at) or datetime.now(UTC)
    pure_rows = normalize_pure_bs(pure_snapshot)
    fresh_rows = normalize_fresh_rotation(fresh_snapshot)
    fast_strength_rows: list[dict[str, Any]] = []
    fast_strength_observed = None
    fast_strength_status = "ABSENT_FAIL_OPEN"
    if isinstance(fast_strength_snapshot, Mapping) and fast_strength_snapshot:
        try:
            fast_strength_observed = _ts(fast_strength_snapshot.get("evaluated_at"))
            if fast_strength_observed is None:
                fast_strength_status = "TIMESTAMP_INVALID_FAIL_OPEN"
            elif (now - fast_strength_observed).total_seconds() > float(fast_strength_max_age_minutes) * 60:
                fast_strength_status = "STALE_FAIL_OPEN"
            elif (now - fast_strength_observed).total_seconds() < -5:
                fast_strength_status = "FROM_FUTURE_FAIL_OPEN"
            else:
                fast_strength_rows = normalize_fast_strength(fast_strength_snapshot)
                fast_strength_status = "ACTIVE"
        except ValueError:
            fast_strength_rows = []
            fast_strength_status = "CONTRACT_INVALID_FAIL_OPEN"

    pure_observed = _ts(pure_snapshot.get("observed_at"))
    fresh_meta = fresh_snapshot.get("metadata") if isinstance(fresh_snapshot.get("metadata"), Mapping) else {}
    fresh_observed = _ts(fresh_meta.get("captured_at_utc"))
    if pure_observed is None or (now - pure_observed).total_seconds() > float(pure_max_age_minutes) * 60:
        raise ValueError("PURE_BS_SOURCE_STALE")
    if pure_observed is not None and (now - pure_observed).total_seconds() < -5.0:
        raise ValueError("PURE_BS_SOURCE_FROM_FUTURE")
    if fresh_observed is None or (now - fresh_observed).total_seconds() > float(fresh_max_age_minutes) * 60:
        raise ValueError("FRESH_ROTATION_SOURCE_STALE")
    if fresh_observed is not None and (now - fresh_observed).total_seconds() < -5.0:
        raise ValueError("FRESH_ROTATION_SOURCE_FROM_FUTURE")

    pure_tracker_refresh_max = _f(pure_snapshot.get("tracker_refresh_max_age_minutes"))
    pure_refresh_tolerance = (
        max(0.0, float(pure_max_age_minutes) - pure_tracker_refresh_max)
        if pure_tracker_refresh_max is not None
        else None
    )

    prior_opps: dict[str, dict[str, Any]] = {}
    if isinstance(prior_state, Mapping):
        for row in prior_state.get("opportunities") or []:
            if isinstance(row, Mapping) and _symbol(row.get("symbol")):
                prior_opps[_symbol(row.get("symbol"))] = dict(row)

    lineage = _bootstrap_lineage(prior_state)
    was_active_by_symbol = {
        symbol: bool(record.get("active_last_cycle"))
        for symbol, record in lineage.items()
    }
    for record in lineage.values():
        record["active_last_cycle"] = False

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in [*pure_rows, *fresh_rows, *fast_strength_rows]:
        grouped.setdefault(row["symbol"], []).append(row)

    reset_seconds = max(1.0, float(reentry_reset_hours)) * 3600.0
    opportunities: list[dict[str, Any]] = []

    for symbol, source_rows in grouped.items():
        prior = prior_opps.get(symbol)
        historical = lineage.get(symbol)
        sources = sorted({r["source"] for r in source_rows})
        source_map = {r["source"]: r for r in source_rows}
        pure = source_map.get("PURE_BS")
        fresh = source_map.get("FRESH_ROTATION")
        fast = source_map.get("FAST_STRENGTH")
        pure_native = _ts(pure.get("native_first_seen_at")) if pure else None
        fresh_native = _ts(fresh.get("native_first_seen_at")) if fresh else None
        fast_native = _ts(fast.get("native_first_seen_at")) if fast else None
        current_anchor = min(
            stamp
            for stamp in (pure_native, fresh_native, fast_native)
            if stamp is not None
        )
        fast_payload = (
            fast.get("payload")
            if fast and isinstance(fast.get("payload"), Mapping)
            else {}
        )
        current_fast_episode = (
            str(fast_payload.get("episode_id") or "") if fast else ""
        )

        identity_event = "OPPORTUNITY_CREATED"
        identity_reason = "FIRST_OBSERVATION"
        preserve = False

        base = historical or {}
        historical_pure = (
            _ts((prior or {}).get("pure_bs_first_seen_at"))
            or _ts(base.get("pure_bs_first_seen_at"))
        )
        historical_fast_episode = str(
            (prior or {}).get("fast_strength_episode_id")
            or base.get("fast_strength_episode_id")
            or ""
        )
        pure_episode_changed = (
            pure_native is not None
            and historical_pure is not None
            and pure_native != historical_pure
        )
        fast_episode_changed = bool(
            current_fast_episode
            and current_fast_episode != historical_fast_episode
        )

        # FAST_STRENGTH is a transient micro episode. It may rearm FAST
        # through the separately episode-bound Phase4 Sonar request, but must
        # not erase an independently anchored PURE_BS opportunity/thesis.
        # Never preserve if the PURE source is new, missing or changed.
        independent_pure_continuity = bool(
            prior is not None
            and "PURE_BS" in (prior.get("sources") or [])
            and pure_native is not None
            and historical_pure is not None
            and pure_native == historical_pure
        )
        fast_refresh_on_pure = bool(fast_episode_changed and independent_pure_continuity)
        identity_reset = bool(pure_episode_changed or (fast_episode_changed and not fast_refresh_on_pure))
        if prior and prior.get("opportunity_id") and not identity_reset:
            preserve = True
            identity_event = "OPPORTUNITY_CONTINUED"
            identity_reason = (
                "FAST_EPISODE_REFRESH_PURE_BS_THESIS_CONTINUES"
                if fast_refresh_on_pure else "CURRENT_UNION_CONTINUITY"
            )
        elif prior and prior.get("opportunity_id") and identity_reset:
            identity_reason = (
                "PURE_NATIVE_EPISODE_CHANGED"
                if pure_episode_changed
                else "FAST_STRENGTH_EPISODE_CHANGED"
            )
        elif historical and historical.get("opportunity_id"):
            last_seen = _ts(historical.get("last_seen_at"))
            gap_seconds = (
                max(0.0, (now - last_seen).total_seconds())
                if last_seen is not None
                else float("inf")
            )
            if gap_seconds <= reset_seconds and not identity_reset:
                preserve = True
                identity_event = "OPPORTUNITY_REAPPEARED"
                identity_reason = "REENTRY_WITHIN_IDENTITY_GRACE"
            else:
                identity_reason = (
                    "PURE_NATIVE_EPISODE_CHANGED"
                    if pure_episode_changed
                    else "FAST_STRENGTH_EPISODE_CHANGED"
                    if fast_episode_changed
                    else "REENTRY_GAP_EXCEEDED"
                )

        if preserve:
            opportunity_id = str(
                (prior or {}).get("opportunity_id")
                or base.get("opportunity_id")
            )
            episode_index = int(
                (prior or {}).get("episode_index")
                or base.get("episode_index")
                or 1
            )
            created_at = (
                _ts((prior or {}).get("opportunity_id_created_at"))
                or _ts(base.get("opportunity_id_created_at"))
                or _ts((prior or {}).get("first_seen_at"))
                or _ts(base.get("episode_anchor_at"))
                or current_anchor
            )
            episode_anchor = (
                _ts((prior or {}).get("episode_anchor_at"))
                or _ts(base.get("episode_anchor_at"))
                or _ts((prior or {}).get("first_seen_at"))
                or current_anchor
            )
            pure_first = (
                _ts((prior or {}).get("pure_bs_first_seen_at"))
                or _ts(base.get("pure_bs_first_seen_at"))
                or pure_native
            )
            fresh_first = (
                _ts((prior or {}).get("fresh_rotation_first_seen_at"))
                or _ts(base.get("fresh_rotation_first_seen_at"))
                or fresh_native
            )
            # Update FAST source timestamp for its current episode; do not
            # substitute the older retained opportunity's FAST timestamp.
            fast_first = (
                fast_native if fast_episode_changed else
                _ts((prior or {}).get("fast_strength_first_seen_at"))
                or _ts(base.get("fast_strength_first_seen_at"))
                or fast_native
            )
        else:
            previous_index = int(base.get("episode_index") or 0)
            episode_index = previous_index + 1 if previous_index else 1
            created_at = now
            episode_anchor = current_anchor
            pure_first = pure_native
            fresh_first = fresh_native
            fast_first = fast_native
            opportunity_id = _episode_id(symbol, episode_index, created_at)

        if sources == ["FRESH_ROTATION", "PURE_BS"]:
            source_class = "BOTH"
        elif len(sources) == 1:
            source_class = f"{sources[0]}_ONLY"
        else:
            source_class = "MULTI_SOURCE"

        previous_pure_rank = None
        previous_fresh_rank = None
        if preserve:
            previous_pure_rank = (
                (prior or {}).get("pure_bs_rank")
                if prior is not None
                else base.get("last_pure_bs_rank")
            )
            previous_fresh_rank = (
                (prior or {}).get("fresh_rotation_rank")
                if prior is not None
                else base.get("last_fresh_rotation_rank")
            )

        current_pure_rank = pure.get("rank") if pure else None
        current_fresh_rank = fresh.get("rank") if fresh else None
        fresh_payload = (
            fresh.get("payload")
            if fresh and isinstance(fresh.get("payload"), Mapping)
            else {}
        )
        fresh_top10 = bool(fresh_payload.get("top10")) if fresh else False
        early_spot_expansion = bool(
            fresh_payload.get("early_spot_expansion_candidate")
        )
        early_spot_expansion_state = (
            fresh_payload.get("early_spot_expansion_state")
            if early_spot_expansion
            else None
        )

        def _rank_delta(old: Any, new: Any) -> int | None:
            if old in (None, "") or new in (None, ""):
                return None
            try:
                return int(old) - int(new)
            except (TypeError, ValueError):
                return None

        pure_rank_delta = _rank_delta(previous_pure_rank, current_pure_rank)
        fresh_rank_delta = _rank_delta(previous_fresh_rank, current_fresh_rank)

        row = {
            "opportunity_id": opportunity_id,
            "symbol": symbol,
            "side": "LONG",
            "first_seen_at": episode_anchor.isoformat(),
            "first_seen_scope": "CURRENT_OPPORTUNITY_EPISODE",
            "episode_anchor_at": episode_anchor.isoformat(),
            "opportunity_id_created_at": created_at.isoformat(),
            "episode_index": episode_index,
            "last_seen_at": now.isoformat(),
            "last_evaluated_at": now.isoformat(),
            "pure_bs_first_seen_at": pure_first.isoformat() if pure_first else None,
            "fresh_rotation_first_seen_at": (
                fresh_first.isoformat() if fresh_first else None
            ),
            "fast_strength_first_seen_at": fast_first.isoformat() if fast_first else None,
            "fast_strength_active": fast is not None,
            "fast_strength_episode_id": current_fast_episode or None,
            "fast_strength_evidence": dict(fast_payload) if fast else None,
            "sources": sources,
            "source_count": len(sources),
            "source_class": source_class,
            "pure_bs_selected": pure is not None,
            "pure_bs_rank": current_pure_rank,
            "pure_bs_rank_delta": pure_rank_delta,
            "fresh_rotation_top10": fresh_top10,
            "fresh_rotation_rank": current_fresh_rank,
            "fresh_rotation_rank_delta": fresh_rank_delta,
            "early_spot_expansion": early_spot_expansion,
            "early_spot_expansion_state": early_spot_expansion_state,
            "futures_data_state": fresh_payload.get("futures_data_state"),
            "confirmation_path": fresh_payload.get("confirmation_path"),
            "rank_delta_semantics": "OLD_RANK_MINUS_NEW_RANK_POSITIVE_STRENGTHENED",
            "source_provenance": source_rows,
            "identity_event": identity_event,
            "identity_reason": identity_reason,
            "decision_authority": "NONE",
            "shadow_only": True,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        }
        opportunities.append(row)

        lineage[symbol] = {
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "episode_index": episode_index,
            "opportunity_id_created_at": created_at.isoformat(),
            "episode_anchor_at": episode_anchor.isoformat(),
            "last_seen_at": now.isoformat(),
            "pure_bs_first_seen_at": pure_first.isoformat() if pure_first else None,
            "fresh_rotation_first_seen_at": (
                fresh_first.isoformat() if fresh_first else None
            ),
            "fast_strength_first_seen_at": fast_first.isoformat() if fast_first else None,
            "fast_strength_episode_id": current_fast_episode or None,
            "last_source_class": source_class,
            "last_sources": sources,
            "last_pure_bs_rank": current_pure_rank,
            "last_fresh_rotation_rank": current_fresh_rank,
            "membership_state": "CURRENT",
            "membership_transition": (
                "ENTERED_CURRENT_UNION"
                if historical is None
                else "REENTERED_CURRENT_UNION"
                if not was_active_by_symbol.get(symbol, False)
                else "CURRENT_CONTINUED"
            ),
            "current_absence_reason_codes": [],
            "last_exit_at": base.get("last_exit_at"),
            "last_exit_reason_codes": list(base.get("last_exit_reason_codes") or []),
            "active_last_cycle": True,
        }

    current_symbols = set(grouped)
    for symbol, record in lineage.items():
        if symbol in current_symbols:
            continue
        current_absence = _current_absence_reason_codes(
            symbol,
            record,
            pure_snapshot=pure_snapshot,
            fresh_rows=fresh_rows,
            fast_strength_snapshot=fast_strength_snapshot,
        )
        record["membership_state"] = "INACTIVE_HISTORICAL"
        record["current_absence_reason_codes"] = current_absence
        if was_active_by_symbol.get(symbol, False):
            record["membership_transition"] = "LEFT_CURRENT_UNION"
            record["last_exit_at"] = now.isoformat()
            record["last_exit_reason_codes"] = list(current_absence)
        else:
            record["membership_transition"] = "INACTIVE_CONTINUED"
            if "last_exit_at" not in record:
                record["last_exit_at"] = None
            if not record.get("last_exit_reason_codes"):
                record["last_exit_reason_codes"] = [
                    "PREPATCH_EXIT_REASON_UNAVAILABLE"
                ]
            if not record.get("last_sources"):
                record["last_sources"] = _sources_from_lineage_record(record)

    opportunities.sort(key=lambda r: (r["first_seen_at"], r["symbol"]))
    lineage_records = sorted(lineage.values(), key=lambda r: r["symbol"])
    rank_changes: list[dict[str, Any]] = []
    for row in opportunities:
        for source, field, rank_field in (
            ("PURE_BS", "pure_bs_rank_delta", "pure_bs_rank"),
            ("FRESH_ROTATION", "fresh_rotation_rank_delta", "fresh_rotation_rank"),
        ):
            delta = row.get(field)
            if delta in (None, 0):
                continue
            new_rank = row.get(rank_field)
            rank_changes.append(
                {
                    "model": "SPOT_V4_DISCOVERY_RANK_CHANGE_TELEMETRY_V1",
                    "observed_at": now.isoformat(),
                    "opportunity_id": row.get("opportunity_id"),
                    "symbol": row.get("symbol"),
                    "source": source,
                    "new_rank": new_rank,
                    "old_rank": int(new_rank) + int(delta),
                    "rank_delta": int(delta),
                    "rank_delta_semantics": "OLD_RANK_MINUS_NEW_RANK_POSITIVE_STRENGTHENED",
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                }
            )

    counts = {
        "pure_bs_selected": len(pure_rows),
        "fresh_rotation_top10": sum(
            bool((row.get("payload") or {}).get("top10"))
            for row in fresh_rows
        ),
        "early_spot_expansion": sum(
            bool((row.get("payload") or {}).get("early_spot_expansion_candidate"))
            for row in fresh_rows
        ),
        "early_hyper_watch": sum(
            (row.get("payload") or {}).get("early_spot_expansion_state")
            == "EARLY_HYPER_WATCH"
            for row in fresh_rows
        ),
        "hyper_armed": sum(
            (row.get("payload") or {}).get("early_spot_expansion_state")
            == "HYPER_ARMED"
            for row in fresh_rows
        ),
        "fast_strength_active": len(fast_strength_rows),
        "union": len(opportunities),
        "both": sum(r["source_class"] == "BOTH" for r in opportunities),
        "pure_bs_only": sum(r["source_class"] == "PURE_BS_ONLY" for r in opportunities),
        "fresh_rotation_only": sum(r["source_class"] == "FRESH_ROTATION_ONLY" for r in opportunities),
        "fast_strength_only": sum(r["source_class"] == "FAST_STRENGTH_ONLY" for r in opportunities),
        "multi_source": sum(r["source_class"] == "MULTI_SOURCE" for r in opportunities),
        "lineage_records": len(lineage_records),
        "current_lineage_records": sum(
            r.get("membership_state") == "CURRENT" for r in lineage_records
        ),
        "inactive_lineage_records": sum(
            r.get("membership_state") == "INACTIVE_HISTORICAL"
            for r in lineage_records
        ),
        "left_current_union_count": sum(
            r.get("membership_transition") == "LEFT_CURRENT_UNION"
            for r in lineage_records
        ),
        "reappeared_preserved": sum(
            r["identity_event"] == "OPPORTUNITY_REAPPEARED"
            for r in opportunities
        ),
        "new_episode_count": sum(
            r["identity_event"] == "OPPORTUNITY_CREATED"
            for r in opportunities
        ),
        "rank_changed_count": len(rank_changes),
    }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "evaluated_at": now.isoformat(),
        "source_freshness": {
            "pure_bs_observed_at": pure_observed.isoformat(),
            "fresh_rotation_captured_at": fresh_observed.isoformat(),
            "fast_strength_evaluated_at": fast_strength_observed.isoformat() if fast_strength_observed else None,
            "fast_strength_status": fast_strength_status,
            "pure_max_age_minutes": float(pure_max_age_minutes),
            "fresh_max_age_minutes": float(fresh_max_age_minutes),
            "fast_strength_max_age_minutes": float(fast_strength_max_age_minutes),
            "pure_tracker_refresh_max_age_minutes": pure_tracker_refresh_max,
            "pure_refresh_to_registry_tolerance_minutes": pure_refresh_tolerance,
            "pure_age_semantics": "REGISTRY_ACCEPTANCE_ENVELOPE_AFTER_REFRESH",
        },
        "source_combination_policy": {
            "model": "SPOT_V4_SOURCE_PRESERVING_UNION_V2",
            "mode": "SOURCE_PRESERVING_UNION_NO_SCORE_FUSION",
            "fast_strength_ingress": "FAST_ONLY_DISCOVERY_REARM_NO_DIRECT_READY_AUTHORITY",
            "both_means": "INDEPENDENT_SOURCE_PROVENANCE_AGREEMENT",
            "unified_priority_score_authority": "NONE",
            "overlap_bonus": False,
            "rank_fields_are_observational": True,
        },
        "empty_union_policy": {
            "valid_empty_union": len(opportunities) == 0,
            "valid_empty_reason": (
                "BOTH_SOURCES_FRESH_ZERO_ELIGIBLE"
                if len(opportunities) == 0
                else None
            ),
            "upstream_fail_closed_writes_empty_state": False,
            "upstream_fail_closed_preserves_previous_latest": True,
            "downstream_on_upstream_fail_closed": "SKIP",
        },
        "rank_change_telemetry": rank_changes,
        "identity_policy": {
            "model": "SPOT_V4_OPPORTUNITY_EPISODE_IDENTITY_V1",
            "reentry_reset_hours": float(reentry_reset_hours),
            "reentry_timeout_is_trading_timeout": False,
            "source_specific_first_seen_required": True,
            "current_first_seen_scope": "CURRENT_OPPORTUNITY_EPISODE",
            "inactive_lineage_reason_codes": True,
            "retroactive_history_reconstruction": False,
        },
        "identity_lineage": {
            "model": "SPOT_V4_OPPORTUNITY_EPISODE_LINEAGE_V1",
            "schema_version": "1.0.0",
            "evaluated_at": now.isoformat(),
            "records": lineage_records,
        },
        "counts": counts,
        "opportunities": opportunities,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
    }


def classify_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        _symbol(x.get("symbol")): x
        for x in ((prior_state or {}).get("opportunities") or [])
        if isinstance(x, Mapping)
    }
    events: list[dict[str, Any]] = []
    observed_at = current_state.get("evaluated_at")
    for row in current_state.get("opportunities") or []:
        symbol = _symbol(row.get("symbol"))
        old = prior.get(symbol)
        old_sources = sorted(old.get("sources") or []) if old else []
        new_sources = sorted(row.get("sources") or [])
        identity_event = str(row.get("identity_event") or "")

        if old is None:
            event = (
                "OPPORTUNITY_REAPPEARED"
                if identity_event == "OPPORTUNITY_REAPPEARED"
                else "OPPORTUNITY_CREATED"
            )
        elif old_sources != new_sources:
            event = "SOURCE_PROVENANCE_CHANGED"
        elif str(old.get("opportunity_id") or "") != str(row.get("opportunity_id") or ""):
            # Identity changed despite identical source list. It previously
            # emitted no transition, hiding causal FAST-only / PURE resets.
            event = "OPPORTUNITY_EPISODE_RESET"
        elif (
            "FAST_STRENGTH" in new_sources
            and str(old.get("fast_strength_episode_id") or "")
            != str(row.get("fast_strength_episode_id") or "")
        ):
            # No source count change, but FAST episode changed. This is
            # important provenance for MEDIUM parent persistence auditing.
            event = "FAST_STRENGTH_EPISODE_REFRESHED"
        else:
            continue

        events.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "event": event,
                "observed_at": observed_at,
                "opportunity_id": row.get("opportunity_id"),
                "previous_opportunity_id": old.get("opportunity_id") if old else None,
                "episode_index": row.get("episode_index"),
                "identity_reason": row.get("identity_reason"),
                "symbol": symbol,
                "old_sources": old_sources,
                "new_sources": new_sources,
                "old_fast_strength_episode_id": old.get("fast_strength_episode_id") if old else None,
                "new_fast_strength_episode_id": row.get("fast_strength_episode_id"),
                "pure_bs_first_seen_at": row.get("pure_bs_first_seen_at"),
                "execution_effect": "NONE",
            }
        )

    current_lineage = current_state.get("identity_lineage")
    lineage_records = (
        current_lineage.get("records")
        if isinstance(current_lineage, Mapping)
        else []
    )
    for record in lineage_records or []:
        if not isinstance(record, Mapping):
            continue
        if record.get("membership_transition") != "LEFT_CURRENT_UNION":
            continue
        symbol = _symbol(record.get("symbol"))
        old = prior.get(symbol)
        if old is None:
            # Never synthesize an old current episode from symbol-only history.
            continue
        events.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "event": "OPPORTUNITY_LEFT_CURRENT_UNION",
                "observed_at": observed_at,
                "opportunity_id": record.get("opportunity_id"),
                "previous_opportunity_id": old.get("opportunity_id"),
                "episode_index": record.get("episode_index"),
                "identity_reason": "CURRENT_UNION_MEMBERSHIP_ENDED",
                "reason_codes": list(record.get("last_exit_reason_codes") or []),
                "symbol": symbol,
                "old_sources": sorted(old.get("sources") or []),
                "new_sources": [],
                "old_fast_strength_episode_id": old.get("fast_strength_episode_id"),
                "new_fast_strength_episode_id": None,
                "pure_bs_first_seen_at": old.get("pure_bs_first_seen_at"),
                "execution_effect": "NONE",
            }
        )
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_registry",
    "classify_changes",
    "normalize_fresh_rotation",
    "normalize_pure_bs",
    "DEFAULT_REENTRY_RESET_HOURS",
]


# L3.1: observational lifecycle replay IN the existing Opportunity owner.
# Not called by build_registry() or any canonical signal / READY writer.
MOVEMENT_STAGES_V1 = frozenset({
    "PRE_GAINER", "EARLY_IGNITION", "ACTIVE_MOVER", "HEALTHY_PULLBACK",
    "SECOND_LEG_REACCELERATION", "POST_EXPANSION",
    "POST_EXPANSION_REJECTION", "FAILED_IGNITION",
})
MOVEMENT_EVENT_STAGE_V1 = {
    "BASE_CONFIRMED": "PRE_GAINER",
    "FIRST_RECLAIM_ACCEPTED": "EARLY_IGNITION",
    "IMPULSE_CONTINUATION_ACCEPTED": "ACTIVE_MOVER",
    "PULLBACK_SUPPORT_HELD": "HEALTHY_PULLBACK",
    "SECOND_LEG_RECLAIM_ACCEPTED": "SECOND_LEG_REACCELERATION",
    "EXPANSION_EXTENDED": "POST_EXPANSION",
    "EXPANSION_REJECTED": "POST_EXPANSION_REJECTION",
    "IGNITION_FAILED": "FAILED_IGNITION",
}
# Not a mandatory sequence; ONLY these observed causal transitions are
# allowed to advance a stored observational stage. A first-leg failure
# cannot be replayed as a fresh second leg without a new generation.
_MOVEMENT_TRANSITIONS = {
    "BASE_CONFIRMED": {"UNAVAILABLE", "PRE_GAINER", "FAILED_IGNITION",
                       "POST_EXPANSION", "POST_EXPANSION_REJECTION",
                       "HEALTHY_PULLBACK"},
    "FIRST_RECLAIM_ACCEPTED": {"PRE_GAINER"},
    "IMPULSE_CONTINUATION_ACCEPTED": {"EARLY_IGNITION",
                                      "SECOND_LEG_REACCELERATION"},
    "PULLBACK_SUPPORT_HELD": {"EARLY_IGNITION", "ACTIVE_MOVER",
                              "SECOND_LEG_REACCELERATION", "POST_EXPANSION"},
    "SECOND_LEG_RECLAIM_ACCEPTED": {"HEALTHY_PULLBACK"},
    "EXPANSION_EXTENDED": {"EARLY_IGNITION", "ACTIVE_MOVER",
                           "SECOND_LEG_REACCELERATION"},
    "EXPANSION_REJECTED": {"EARLY_IGNITION", "ACTIVE_MOVER",
                           "SECOND_LEG_REACCELERATION", "POST_EXPANSION"},
    "IGNITION_FAILED": {"EARLY_IGNITION", "SECOND_LEG_REACCELERATION"},
}


def replay_movement_stages_v1(
    opportunity: Mapping[str, Any],
    observations: Iterable[Mapping[str, Any]],
    *,
    evaluated_at: Any,
    prior_stage: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Replay explicit CLOSED-BAR facts as observational stages, never entry.

    The observations must already be causally verified by their existing
    owner. This optional source-only function does NOT generate market
    evidence, connect to READY or override current canonical admission.
    Future facts are excluded; mismatched IDs, bad chronology, missing
    structural anchors and reused Generation IDs fail closed.
    """
    now = _ts(evaluated_at)
    symbol = _symbol(opportunity.get("symbol"))
    identity = str(opportunity.get("opportunity_id") or "").strip()
    if not symbol or not identity or now is None:
        raise ValueError("MOVEMENT_OPPORTUNITY_IDENTITY_OR_AS_OF_REQUIRED")
    state: dict[str, Any] = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1",
        "opportunity_id": identity,
        "symbol": symbol,
        "market_context_id": str(opportunity.get("market_context_id") or "") or None,
        "stage": "UNAVAILABLE",
        "previous_stage": None,
        "stage_observed_at": None,
        "last_source_close_time": None,
        "evaluated_at": now.isoformat(),
        "first_leg_high": None,
        "base_support": None,
        "base_confirmed_at": None,
        "first_generation_id": None,
        "second_leg_generation_id": None,
        "fresh_generation_recheck_required": False,
        "transition_count": 0,
        "transitions": [],
        "blockers": [],
        "recheck": "WAIT_CAUSAL_STAGE_FACTS",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "generation_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if isinstance(prior_stage, Mapping):
        if (
            str(prior_stage.get("model") or "") == state["model"]
            and prior_stage.get("decision_authority") == "NONE"
            and prior_stage.get("ready_mutation") is False
            and str(prior_stage.get("opportunity_id") or "") == identity
            and _symbol(prior_stage.get("symbol")) == symbol
            and (str(prior_stage.get("market_context_id") or "") or None) == state["market_context_id"]
            and prior_stage.get("stage") in MOVEMENT_STAGES_V1
        ):
            prior_close = _ts(prior_stage.get("last_source_close_time"))
            prior_evaluated = _ts(prior_stage.get("evaluated_at"))
            if prior_close is None or prior_close > now or (
                prior_evaluated is not None and prior_evaluated > now
            ):
                state["blockers"].append("INVALID_PRIOR_CAUSAL_TIMESTAMP")
                return state
            for key in (
                "stage", "previous_stage", "stage_observed_at",
                "last_source_close_time", "first_leg_high", "base_support",
                "base_confirmed_at", "first_generation_id",
                "second_leg_generation_id", "fresh_generation_recheck_required",
            ):
                state[key] = prior_stage.get(key)
            state["transition_count"] = int(prior_stage.get("transition_count") or 0)
        else:
            state["blockers"].append("PRIOR_OPPORTUNITY_EPISODE_MISMATCH_DISCARDED")
    last_close = _ts(state["last_source_close_time"])
    for raw in observations:
        if not isinstance(raw, Mapping):
            state["blockers"].append("OBSERVATION_NOT_MAPPING")
            break
        observed = _ts(raw.get("source_close_time"))
        if observed is None:
            state["blockers"].append("CLOSED_BAR_PROVENANCE_MISSING")
            break
        if observed > now:
            # Do NOT read or validate other future event fields.
            continue
        if last_close and observed <= last_close:
            state["blockers"].append("NON_MONOTONIC_OR_DUPLICATE_CLOSED_BAR")
            break
        if (
            _symbol(raw.get("symbol")) != symbol
            or str(raw.get("opportunity_id") or "") != identity
            or (
                state["market_context_id"] is not None
                and str(raw.get("market_context_id") or "") != state["market_context_id"]
            )
        ):
            state["blockers"].append("OPPORTUNITY_EPISODE_IDENTITY_MISMATCH")
            break
        kind = str(raw.get("event_kind") or "")
        if kind not in MOVEMENT_EVENT_STAGE_V1:
            state["blockers"].append("UNRECOGNIZED_MOVEMENT_EVENT")
            break
        if raw.get("closed_bar_validated") is not True:
            state["blockers"].append("UNATTESTED_CLOSED_BAR_FACT")
            break
        price = _f(raw.get("close_price"))
        if price is None or price <= 0:
            state["blockers"].append("INVALID_CLOSED_PRICE")
            break
        source_tf = str(raw.get("timeframe") or "").strip()
        if not source_tf:
            state["blockers"].append("TIMEFRAME_PROVENANCE_REQUIRED")
            break
        current_stage = state["stage"]
        if current_stage not in _MOVEMENT_TRANSITIONS[kind]:
            state["blockers"].append("STAGE_TRANSITION_NOT_SUPPORTED:" + kind)
            break
        first_high = _f(raw.get("first_leg_high"))
        if first_high is not None and first_high <= 0:
            state["blockers"].append("INVALID_FIRST_LEG_HIGH")
            break
        support = _f(raw.get("base_support"))
        if support is not None and support <= 0:
            state["blockers"].append("INVALID_BASE_SUPPORT")
            break
        high = first_high if first_high is not None else _f(state["first_leg_high"])
        base = support if support is not None else _f(state["base_support"])
        generation = str(raw.get("generation_id") or "").strip() or None
        if kind in {"PULLBACK_SUPPORT_HELD", "SECOND_LEG_RECLAIM_ACCEPTED"}:
            if (
                high is None or base is None or not base < high
                or not base < price
                or (kind == "PULLBACK_SUPPORT_HELD" and price > high)
            ):
                state["blockers"].append("MISSING_OR_BROKEN_FIRST_LEG_BASE_STRUCTURE")
                break
        if kind == "SECOND_LEG_RECLAIM_ACCEPTED":
            # A second leg must use a NEW existing Generation from its own
            # owner; this evaluator will never create one or reuse an old one.
            reference_gen = state["first_generation_id"] or state["second_leg_generation_id"]
            reclaim = _f(raw.get("reclaim_level"))
            if reclaim is None or not (base < reclaim < price):
                state["blockers"].append("FRESH_RECLAIM_REQUIRED")
                break
            if generation and (not reference_gen or generation == reference_gen):
                state["blockers"].append("STALE_OR_UNBOUND_SECOND_LEG_GENERATION")
                break
            if not state["base_confirmed_at"]:
                state["blockers"].append("CAUSAL_PULLBACK_BASE_NOT_CONFIRMED")
                break
        # Stage classification is intentionally earlier than Generation:
        # the source may be WATCH-only with no Generation yet. This function
        # NEVER treats absent identity as approval to create/reuse a plan.
        if kind == "BASE_CONFIRMED" and current_stage in (
            "FAILED_IGNITION", "POST_EXPANSION", "POST_EXPANSION_REJECTION",
            "HEALTHY_PULLBACK",
        ):
            if high is None or base is None or price < base or price > high:
                state["blockers"].append("POST_EXPANSION_RESET_NOT_STRUCTURALLY_VALID")
                break
            next_stage = "HEALTHY_PULLBACK"
        else:
            next_stage = MOVEMENT_EVENT_STAGE_V1[kind]
        state["previous_stage"] = current_stage
        state["stage"] = next_stage
        state["stage_observed_at"] = observed.isoformat()
        state["last_source_close_time"] = observed.isoformat()
        if high is not None:
            state["first_leg_high"] = high
        if base is not None:
            state["base_support"] = base
        if kind in {"PULLBACK_SUPPORT_HELD", "BASE_CONFIRMED"} and next_stage == "HEALTHY_PULLBACK":
            state["base_confirmed_at"] = observed.isoformat()
        elif kind == "BASE_CONFIRMED":
            state["base_confirmed_at"] = None
        if kind == "FIRST_RECLAIM_ACCEPTED":
            state["first_generation_id"] = generation
            state["second_leg_generation_id"] = None
        elif kind == "SECOND_LEG_RECLAIM_ACCEPTED":
            state["second_leg_generation_id"] = generation
            state["fresh_generation_recheck_required"] = not bool(generation)
        state["transition_count"] += 1
        state["transitions"].append({
            "from": current_stage, "to": next_stage, "event_kind": kind,
            "source_close_time": observed.isoformat(), "timeframe": source_tf,
            "generation_id": generation,
        })
        last_close = observed
        # Keep a compact replay receipt; caller persists only this state.
        if len(state["transitions"]) > 32:
            state["transitions"] = state["transitions"][-32:]
    if state["blockers"]:
        state["recheck"] = "WAIT_VERIFIED_CAUSAL_EVIDENCE"
    elif state["stage"] == "HEALTHY_PULLBACK":
        state["recheck"] = "WAIT_FRESH_GENERATION_AND_ACCEPTED_RECLAIM"
    elif state["stage"] in {"POST_EXPANSION", "POST_EXPANSION_REJECTION"}:
        state["recheck"] = "WAIT_VALID_BASE_RESET_NO_CHASE"
    elif state["stage"] == "SECOND_LEG_REACCELERATION" and state["fresh_generation_recheck_required"]:
        state["recheck"] = "WATCH_ONLY_WAIT_FRESH_GENERATION_NO_READY_REUSE"
    elif state["stage"] in {"EARLY_IGNITION", "ACTIVE_MOVER", "SECOND_LEG_REACCELERATION"}:
        state["recheck"] = "CANONICAL_QUALIFICATION_REMAINS_INDEPENDENT"
    return state


__all__.extend(["MOVEMENT_STAGES_V1", "replay_movement_stages_v1"])


# L3.2 uses existing read-only Native HTF and Generation packets ONLY. The
# function is deliberately not called by any live Opportunity/READY pipeline.
_L32_BULLISH_SHAPES = (
    "DOUBLE_BOTTOM", "BULLISH_FLAG", "ASCENDING_TRIANGLE",
    "FALLING_WEDGE", "INVERSE_HEAD_AND_SHOULDERS",
    "CUP_AND_HANDLE", "SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT",
)
_L32_NATIVE_MODEL = "SPOT_V4_NATIVE_HTF_STRUCTURE_V1"
_L32_GENERATION_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
_L32_TF_MAX_AGE_MINUTES = {"1h": 120, "4h": 480, "1d": 2880}


def derive_movement_stage_facts_v1(
    opportunity: Mapping[str, Any],
    native_htf: Mapping[str, Any],
    *,
    evaluated_at: Any,
    prior_stage: Mapping[str, Any] | None = None,
    generation_state: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert verified native source receipts into at most one WATCH event.

    A fact is emitted only for a *new* closed 1h bar with a corresponding
    newly confirmed SMC pivot, accepted pattern, or BOS event. All facts
    retain native source lineage. This is not a signal creator: no calls to
    external exchanges, no indicator inference, no READY or writer changes.
    """
    now = _ts(evaluated_at)
    symbol = _symbol(opportunity.get("symbol"))
    opportunity_id = str(opportunity.get("opportunity_id") or "").strip()
    context_id = str(opportunity.get("market_context_id") or "").strip() or None
    if now is None or not symbol or not opportunity_id:
        raise ValueError("L32_OPPORTUNITY_IDENTITY_OR_ASOF_MISSING")
    out: dict[str, Any] = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_STAGE_FACT_ADAPTER_V1",
        "symbol": symbol,
        "opportunity_id": opportunity_id,
        "market_context_id": context_id,
        "evaluated_at": now.isoformat(),
        "native_model": _L32_NATIVE_MODEL,
        "generation_model": _L32_GENERATION_MODEL if generation_state is not None else None,
        "status": "WAIT_VERIFIED_NATIVE_EVIDENCE",
        "blockers": [],
        "facts": [],
        "source_close_time": None,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "generation_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }

    def block(reason: str) -> dict[str, Any]:
        out["status"] = "WAIT_VERIFIED_NATIVE_EVIDENCE"
        out["blockers"].append(reason)
        return out

    if not isinstance(native_htf, Mapping) or (
        native_htf.get("model") != _L32_NATIVE_MODEL
        or _symbol(native_htf.get("symbol")) != symbol
        or native_htf.get("status") != "PASS"
        or native_htf.get("complete") is not True
        or native_htf.get("causal_boundary_verified") is not True
        or native_htf.get("decision_authority") != "NONE"
        or native_htf.get("ready_mutation") is not False
        or native_htf.get("paper_mutation") is not False
        or native_htf.get("be_mutation") is not False
        or native_htf.get("live_order_change") is not False
    ):
        return block("NATIVE_PACKET_IDENTITY_OR_CAUSAL_GATE_FAILED")
    packet_asof = _ts(native_htf.get("market_data_as_of"))
    if packet_asof is None or packet_asof > now:
        return block("NATIVE_PACKET_ASOF_MISSING_OR_FUTURE")
    frames = native_htf.get("timeframes")
    if not isinstance(frames, Mapping):
        return block("NATIVE_TIMEFRAMES_MISSING")
    stamps: dict[str, datetime] = {}
    for tf, max_age in _L32_TF_MAX_AGE_MINUTES.items():
        payload = frames.get(tf)
        if not isinstance(payload, Mapping) or (
            payload.get("timeframe") != tf
            or payload.get("status") != "PASS"
            or payload.get("available") is not True
            or payload.get("causal_boundary_verified") is not True
        ):
            return block("NATIVE_TIMEFRAME_UNATTESTED:" + tf)
        close_at = _ts(payload.get("closed_bar_cutoff"))
        if close_at is None or close_at > packet_asof or close_at > now:
            return block("NATIVE_TIMEFRAME_FUTURE_OR_MISSING:" + tf)
        if (now - close_at).total_seconds() > max_age * 60:
            return block("NATIVE_TIMEFRAME_STALE:" + tf)
        if (
            not isinstance(native_htf.get("closed_bar_cutoffs"), Mapping)
            or _ts(native_htf["closed_bar_cutoffs"].get(tf)) != close_at
        ):
            return block("NATIVE_TOP_LEVEL_CUTOFF_PARITY_MISMATCH:" + tf)
        stamps[tf] = close_at
    one = frames["1h"]
    one_close = stamps["1h"]
    out["source_close_time"] = one_close.isoformat()
    price = _f(one.get("latest_close"))
    if price is None or price <= 0:
        return block("NATIVE_CLOSE_PRICE_MISSING")
    prev_stage = str((prior_stage or {}).get("stage") or "UNAVAILABLE")
    if prior_stage is not None:
        if not isinstance(prior_stage, Mapping) or (
            str(prior_stage.get("opportunity_id") or "") != opportunity_id
            or _symbol(prior_stage.get("symbol")) != symbol
            or (str(prior_stage.get("market_context_id") or "") or None) != context_id
            or prior_stage.get("model") != "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1"
            or prior_stage.get("decision_authority") != "NONE"
            or prior_stage.get("ready_mutation") is not False
        ):
            return block("PRIOR_STAGE_PROVENANCE_MISMATCH")
        previous_cutoff = _ts(prior_stage.get("last_source_close_time"))
        prior_asof = _ts(prior_stage.get("evaluated_at"))
        if prior_asof is None or prior_asof > now:
            return block("PRIOR_STAGE_ASOF_FROM_FUTURE")
        if previous_cutoff is not None and previous_cutoff > now:
            return block("PRIOR_STAGE_SOURCE_FROM_FUTURE")
        if previous_cutoff and one_close <= previous_cutoff:
            out["status"] = "NO_NEW_CLOSED_HTF_BAR"
            return out

    # This adapter must reject mismatched Generation registries. A generation
    # is evidence of existing lineage only, not permission to mint or promote.
    current_gen = None
    if generation_state is not None:
        if not isinstance(generation_state, Mapping) or (
            generation_state.get("model") != _L32_GENERATION_MODEL
            or generation_state.get("decision_authority") != "NONE"
            or generation_state.get("ready_mutation") is not False
            or generation_state.get("paper_mutation") is not False
            or generation_state.get("be_mutation") is not False
            or generation_state.get("live_order_change") is not False
            or _ts(generation_state.get("evaluated_at")) is None
            or _ts(generation_state["evaluated_at"]) > now
        ):
            return block("GENERATION_PACKET_MODEL_OR_ASOF_INVALID")
        if not isinstance(generation_state.get("contexts"), list):
            return block("GENERATION_CONTEXT_ROWS_INVALID")
        matches = [
            row for row in generation_state["contexts"]
            if isinstance(row, Mapping)
            and str(row.get("opportunity_id") or "") == opportunity_id
        ]
        if len(matches) != 1 or (
            _symbol(matches[0].get("symbol")) != symbol
            or (str(matches[0].get("market_context_id") or "") or None) != context_id
        ):
            return block("GENERATION_EXACT_OPPORTUNITY_CONTEXT_JOIN_FAILED")
        row = matches[0]
        candidate = row.get("generation")
        if (
            row.get("generation_alive") is True
            and isinstance(candidate, Mapping)
            and candidate.get("status") == "ACTIVE_RESEARCH"
        ):
            started = _ts(candidate.get("started_at"))
            if started is None or started > one_close:
                return block("GENERATION_STARTED_AFTER_SOURCE_BAR")
            current_gen = candidate

    structure = one.get("structure")
    if not isinstance(structure, Mapping):
        return block("NATIVE_STRUCTURE_MISSING")
    high = structure.get("latest_high")
    low = structure.get("latest_low")
    high_price = _f(high.get("price")) if isinstance(high, Mapping) else None
    low_price = _f(low.get("price")) if isinstance(low, Mapping) else None
    if (
        high_price is not None and low_price is not None
        and not (0 < low_price < high_price)
    ):
        return block("NATIVE_STRUCTURE_HIGH_LOW_INVALID")
    low_confirmed = _ts(low.get("confirmed_at")) if isinstance(low, Mapping) else None
    high_confirmed = _ts(high.get("confirmed_at")) if isinstance(high, Mapping) else None
    if low_confirmed is not None and low_confirmed > one_close:
        return block("NATIVE_LOW_PIVOT_CONFIRMATION_FROM_FUTURE")
    if high_confirmed is not None and high_confirmed > one_close:
        return block("NATIVE_HIGH_PIVOT_CONFIRMATION_FROM_FUTURE")
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    event_time = _ts(event.get("event_at"))
    if event_time is not None and event_time > one_close:
        return block("NATIVE_BOS_EVENT_FROM_FUTURE")

    patterns = one.get("pattern_evidence")
    if not isinstance(patterns, Mapping):
        return block("NATIVE_PATTERN_EVIDENCE_MISSING")
    forming: list[tuple[str, Mapping[str, Any]]] = []
    confirmed: list[tuple[str, Mapping[str, Any]]] = []
    for label in _L32_BULLISH_SHAPES:
        evidence = patterns.get(label)
        if not isinstance(evidence, Mapping):
            return block("PATTERN_EVIDENCE_MISSING:" + label)
        if (
            evidence.get("pattern_label") != label
            or evidence.get("timeframe") != "1h"
            or evidence.get("source_close_time") is None
            or _ts(evidence.get("source_close_time")) != one_close
            or evidence.get("causal_boundary_verified") is not True
            or evidence.get("decision_authority") != "NONE"
            or evidence.get("ready_mutation") is not False
        ):
            return block("PATTERN_PROVENANCE_INVALID:" + label)
        status = evidence.get("pattern_status")
        direction = evidence.get("direction")
        if status not in ("FORMING", "CONFIRMED", "FAILED", "UNAVAILABLE"):
            return block("PATTERN_STATUS_UNKNOWN:" + label)
        if status in ("FORMING", "CONFIRMED"):
            if direction != "BULLISH" and not (
                status == "FORMING" and direction == "UNRESOLVED"
                and label in ("SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT")
            ):
                continue
            anchors = evidence.get("pivot_anchors")
            pivot_time = _ts(evidence.get("pivot_confirmation_time"))
            if (
                not isinstance(anchors, list) or not anchors
                or pivot_time is None or pivot_time > one_close
                or any(
                    not isinstance(anchor, Mapping)
                    or _ts(anchor.get("confirmed_at")) is None
                    or _ts(anchor["confirmed_at"]) > pivot_time
                    for anchor in anchors
                )
            ):
                return block("PATTERN_PIVOT_CONFIRMATION_INVALID:" + label)
            if status == "FORMING" and pivot_time == one_close and direction == "BULLISH":
                # Bilateral triangle/pennant can have a bearish pole and
                # cannot become a bullish PRE_GAINER without directional
                # evidence. They remain UNRESOLVED until a closed breakout.
                forming.append((label, evidence))
            if status == "CONFIRMED":
                if label in ("SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT") and (
                    evidence.get("breakout_direction") != "BULLISH"
                ):
                    return block("BILATERAL_BREAKOUT_DIRECTION_MISMATCH:" + label)
                confirmation = _ts(evidence.get("confirmation_close_time"))
                if confirmation is None or confirmation > one_close or confirmation < pivot_time:
                    return block("PATTERN_BREAKOUT_TIME_INVALID:" + label)
                if confirmation == one_close:
                    confirmed.append((label, evidence))

    kind = None
    selected: tuple[str, Mapping[str, Any]] | None = None
    extra: dict[str, Any] = {}
    if prev_stage in ("UNAVAILABLE", "FAILED_IGNITION") and forming:
        kind = "BASE_CONFIRMED"
        selected = forming[0]
    elif prev_stage in ("PRE_GAINER",) and confirmed:
        kind = "FIRST_RECLAIM_ACCEPTED"
        selected = confirmed[0]
    elif (
        prev_stage == "EARLY_IGNITION"
        and event_time == one_close
        and event.get("kind") == "BOS"
        and event.get("direction") == "BULLISH"
        and price > (_f(event.get("level")) or float("inf"))
        and _ts(event.get("pivot_confirmed_at")) is not None
        and _ts(event["pivot_confirmed_at"]) < event_time
    ):
        kind = "IMPULSE_CONTINUATION_ACCEPTED"
        extra["first_leg_high"] = high_price
    elif prev_stage in ("ACTIVE_MOVER", "POST_EXPANSION", "POST_EXPANSION_REJECTION") and (
        isinstance(low, Mapping)
        and low.get("label") == "HL"
        and low_confirmed == one_close
        and high_price is not None and low_price is not None
        and low_price < price <= high_price
    ):
        kind = "PULLBACK_SUPPORT_HELD" if prev_stage == "ACTIVE_MOVER" else "BASE_CONFIRMED"
        extra.update(first_leg_high=high_price, base_support=low_price)
    elif prev_stage == "HEALTHY_PULLBACK" and confirmed:
        kind = "SECOND_LEG_RECLAIM_ACCEPTED"
        selected = confirmed[0]
        prior_support = _f((prior_stage or {}).get("base_support"))
        if prior_support is None or prior_support >= price:
            return block("SECOND_LEG_PRIOR_SUPPORT_NOT_VALID")
        line = _f(selected[1].get("neckline"))
        if line is None:
            lines = selected[1].get("trendlines")
            if isinstance(lines, Mapping):
                up = lines.get("upper")
                line = _f(up.get("projected_at_source_close")) if isinstance(up, Mapping) else None
        if line is None or not prior_support < line < price:
            return block("SECOND_LEG_ACCEPTED_RECLAIM_LINE_UNPROVEN")
        extra["reclaim_level"] = line

    if kind is None:
        out["status"] = "NO_NEW_VERIFIED_STAGE_EVENT"
        return out
    new_gen = str(current_gen.get("generation_id") or "") if current_gen else ""
    if kind == "SECOND_LEG_RECLAIM_ACCEPTED" and new_gen:
        prior_first = str((prior_stage or {}).get("first_generation_id") or "")
        prior_second = str((prior_stage or {}).get("second_leg_generation_id") or "")
        if (
            new_gen in {prior_first, prior_second}
            or not current_gen.get("parent_generation_id")
            or str(current_gen.get("parent_generation_id")) not in {prior_first, prior_second}
        ):
            # Do not emit a stale Generation reference, even as WATCH evidence.
            return block("SECOND_LEG_GENERATION_PARENT_LINEAGE_INVALID")
    fact = {
        "event_kind": kind,
        "symbol": symbol,
        "opportunity_id": opportunity_id,
        "market_context_id": context_id,
        "source_close_time": one_close.isoformat(),
        "timeframe": "1h",
        "close_price": price,
        "closed_bar_validated": True,
        "generation_id": new_gen or None,
        "native_model": _L32_NATIVE_MODEL,
        "native_market_data_as_of": packet_asof.isoformat(),
        "source_timeframe_cutoffs": {
            tf: time.isoformat() for tf, time in stamps.items()
        },
        "pattern_label": selected[0] if selected else None,
        "provenance_reason": "NATIVE_CLOSED_BAR_MATCHED_SELECTED_STRUCTURAL_EVENT",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        **extra,
    }
    if selected is not None:
        out["selected_pattern_status"] = selected[1]["pattern_status"]
    out["facts"] = [fact]
    out["status"] = "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    return out


__all__.append("derive_movement_stage_facts_v1")


# L3.3 deliberately projects a persistent *read model*, NOT a writer.
# It is not wired into build_registry(), a cron, READY, PAPER, or BE.
_MOVEMENT_PROJECTION_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_PROJECTION_V1"
_MOVEMENT_STAGE_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1"
_MAX_MOVEMENT_PROJECTION_SYMBOLS = 1000


def project_movement_stage_registry_v1(
    opportunity_state: Mapping[str, Any],
    native_htf_by_symbol: Mapping[str, Mapping[str, Any]],
    *,
    evaluated_at: Any,
    generation_state: Mapping[str, Any] | None = None,
    prior_projection: Mapping[str, Any] | None = None,
    registry_max_age_minutes: float = 35.0,
) -> dict[str, Any]:
    """Optional deterministic Opportunity-owned stage continuity projection.

    Exactly one retained observational stage per symbol: when its Opportunity
    disappears the record becomes DORMANT (not an active WATCH); reappearance
    can resume ONLY the identical Opportunity ID and market context.
    A new episode supersedes and discards the old stage. Unverified or stale
    Native packets can never promote a retained historical stage.

    This function is source-only: it neither writes the returned payload
    nor changes build_registry, READY/Telegram/PAPER/BE/LIVE or schedules.
    """
    now = _ts(evaluated_at)
    if now is None:
        raise ValueError("L33_EVALUATED_AT_REQUIRED")
    if not isinstance(opportunity_state, Mapping) or (
        opportunity_state.get("model") != MODEL
        or opportunity_state.get("schema_version") != SCHEMA_VERSION
        or opportunity_state.get("execution_effect") != "NONE"
        or opportunity_state.get("ready_mutation") is not False
        or opportunity_state.get("paper_mutation") is not False
        or opportunity_state.get("live_order_change") is not False
    ):
        raise ValueError("L33_OPPORTUNITY_REGISTRY_CONTRACT_INVALID")
    source_time = _ts(opportunity_state.get("evaluated_at"))
    if (
        source_time is None or source_time > now
        or registry_max_age_minutes <= 0
        or (now - source_time).total_seconds() > registry_max_age_minutes * 60
    ):
        raise ValueError("L33_OPPORTUNITY_SOURCE_FUTURE_OR_STALE")
    if not isinstance(native_htf_by_symbol, Mapping):
        raise ValueError("L33_NATIVE_SOURCE_MAP_REQUIRED")
    raw_opps = opportunity_state.get("opportunities")
    lineage = opportunity_state.get("identity_lineage")
    if not isinstance(raw_opps, list) or not isinstance(lineage, Mapping) or (
        not isinstance(lineage.get("records"), list)
        or lineage.get("model") != "SPOT_V4_OPPORTUNITY_EPISODE_LINEAGE_V1"
    ):
        raise ValueError("L33_OPPORTUNITY_LINEAGE_REQUIRED")
    by_symbol: dict[str, Mapping[str, Any]] = {}
    lineage_by_symbol: dict[str, Mapping[str, Any]] = {}
    for item in lineage["records"]:
        if not isinstance(item, Mapping):
            raise ValueError("L33_INVALID_LINEAGE_RECORD")
        symbol = _symbol(item.get("symbol"))
        if not symbol or symbol in lineage_by_symbol:
            raise ValueError("L33_DUPLICATE_OR_INVALID_LINEAGE_SYMBOL")
        lineage_by_symbol[symbol] = item
    for item in raw_opps:
        if not isinstance(item, Mapping):
            raise ValueError("L33_INVALID_OPPORTUNITY_RECORD")
        symbol = _symbol(item.get("symbol"))
        oid = str(item.get("opportunity_id") or "").strip()
        if not symbol or not oid or symbol in by_symbol:
            raise ValueError("L33_DUPLICATE_OR_INVALID_OPPORTUNITY_IDENTITY")
        linked = lineage_by_symbol.get(symbol)
        if not isinstance(linked, Mapping) or str(linked.get("opportunity_id") or "") != oid:
            raise ValueError("L33_ACTIVE_OPPORTUNITY_LINEAGE_IDENTITY_MISMATCH")
        if linked.get("active_last_cycle") is not True:
            raise ValueError("L33_ACTIVE_LINEAGE_FLAG_MISMATCH")
        if (
            item.get("episode_index") is not None
            and linked.get("episode_index") is not None
            and item.get("episode_index") != linked.get("episode_index")
        ):
            raise ValueError("L33_ACTIVE_EPISODE_INDEX_MISMATCH")
        by_symbol[symbol] = item

    previous: dict[str, Mapping[str, Any]] = {}
    if prior_projection is not None:
        if not isinstance(prior_projection, Mapping) or (
            prior_projection.get("model") != _MOVEMENT_PROJECTION_MODEL
            or prior_projection.get("schema_version") != "1.0.0"
            or prior_projection.get("decision_authority") != "NONE"
            or prior_projection.get("ready_mutation") is not False
            or prior_projection.get("paper_mutation") is not False
            or prior_projection.get("be_mutation") is not False
            or prior_projection.get("live_order_change") is not False
        ):
            raise ValueError("L33_PRIOR_PROJECTION_CONTRACT_INVALID")
        last_eval = _ts(prior_projection.get("evaluated_at"))
        if last_eval is None or last_eval > now:
            raise ValueError("L33_PRIOR_PROJECTION_FUTURE")
        rows = prior_projection.get("records")
        if not isinstance(rows, list):
            raise ValueError("L33_PRIOR_PROJECTION_RECORDS_INVALID")
        for record in rows:
            if not isinstance(record, Mapping):
                raise ValueError("L33_PRIOR_ROW_NOT_MAPPING")
            symbol = _symbol(record.get("symbol"))
            if not symbol or symbol in previous:
                raise ValueError("L33_PRIOR_DUPLICATE_SYMBOL")
            state = record.get("stage_state")
            if (
                record.get("decision_authority") != "NONE"
                or record.get("ready_mutation") is not False
                or record.get("presence") not in ("ACTIVE", "DORMANT")
                or not isinstance(state, Mapping)
                or state.get("model") != _MOVEMENT_STAGE_MODEL
                or state.get("decision_authority") != "NONE"
                or state.get("ready_mutation") is not False
                or state.get("paper_mutation") is not False
                or state.get("be_mutation") is not False
                or state.get("live_order_change") is not False
                or _symbol(state.get("symbol")) != symbol
                or str(state.get("opportunity_id") or "")
                != str(record.get("opportunity_id") or "")
                or (str(state.get("market_context_id") or "") or None)
                != (str(record.get("market_context_id") or "") or None)
                or _ts(state.get("evaluated_at")) is None
                or _ts(state.get("evaluated_at")) > now
                or _ts(state.get("evaluated_at")) > last_eval
                or state.get("stage") not in (MOVEMENT_STAGES_V1 | {"UNAVAILABLE"})
                or (
                    state.get("last_source_close_time") is not None
                    and (
                        _ts(state.get("last_source_close_time")) is None
                        or _ts(state.get("last_source_close_time")) > now
                        or _ts(state.get("last_source_close_time")) > last_eval
                    )
                )
            ):
                raise ValueError("L33_PRIOR_STAGE_PROVENANCE_INVALID")
            previous[symbol] = record

    if len(set(by_symbol) | set(previous)) > _MAX_MOVEMENT_PROJECTION_SYMBOLS:
        raise ValueError("L33_PROJECTION_SYMBOL_CAP_EXCEEDED")
    records: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []

    for symbol in sorted(set(by_symbol) | set(previous)):
        current = by_symbol.get(symbol)
        old = previous.get(symbol)
        if current is None:
            # Historical stage retained for possible identical-episode return.
            # Not an active WATCH, even if the previous stage was bullish.
            assert old is not None
            records.append({
                **{k: old.get(k) for k in (
                    "symbol", "opportunity_id", "market_context_id",
                    "episode_index", "stage_state",
                )},
                "presence": "DORMANT",
                "stage": old["stage_state"]["stage"],
                "phase_status": "DORMANT_NOT_ACTIVE_WATCH",
                "currently_verified": False,
                "last_seen_at": old.get("last_seen_at"),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            })
            if old.get("presence") == "ACTIVE":
                events.append({
                    "symbol": symbol,
                    "event": "OPPORTUNITY_DORMANT",
                    "opportunity_id": old["opportunity_id"],
                })
            continue

        oid = str(current["opportunity_id"])
        ctx = str(current.get("market_context_id") or "").strip() or None
        prev_state = None
        if old is not None and (
            str(old.get("opportunity_id") or "") == oid
            and (str(old.get("market_context_id") or "") or None) == ctx
        ):
            # Unknown/unavailable observation is not a causal stage and
            # must never be passed as persisted confirmed stage to L3.1.
            prev_state = (
                old["stage_state"]
                if old["stage_state"].get("stage") in MOVEMENT_STAGES_V1
                else None
            )
        elif old is not None:
            events.append({
                "symbol": symbol,
                "event": "STAGE_EPISODE_SUPERSEDED",
                "previous_opportunity_id": old["opportunity_id"],
                "opportunity_id": oid,
                "reason": "EXACT_OPPORTUNITY_OR_CONTEXT_CHANGED",
            })
        elif current.get("identity_event") == "OPPORTUNITY_REAPPEARED":
            # A reappeared Opportunity without trusted previous L3 state
            # is a fresh UNKNOWN stage, not invented historical movement.
            events.append({
                "symbol": symbol,
                "event": "STAGE_HISTORY_UNAVAILABLE",
                "opportunity_id": oid,
            })
        stage = replay_movement_stages_v1(
            current, [], evaluated_at=now, prior_stage=prev_state,
        )
        phase = "WAIT_NATIVE_PACKET"
        verified = False
        packet = native_htf_by_symbol.get(symbol)
        if packet is not None:
            receipt = derive_movement_stage_facts_v1(
                current, packet, evaluated_at=now,
                prior_stage=prev_state, generation_state=generation_state,
            )
            phase = receipt["status"]
            if phase == "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY":
                candidate = replay_movement_stages_v1(
                    current, receipt["facts"], evaluated_at=now,
                    prior_stage=prev_state,
                )
                if candidate["blockers"]:
                    phase = "WAIT_STAGE_TRANSITION_REJECTED"
                    # No accepted event or mutation; retain known state.
                else:
                    stage = candidate
                    verified = True
                    events.append({
                        "symbol": symbol,
                        "opportunity_id": oid,
                        "event": "STAGE_TRANSITION_OBSERVED",
                        "stage": stage["stage"],
                        "source_close_time": stage["last_source_close_time"],
                    })
            elif phase in ("NO_NEW_VERIFIED_STAGE_EVENT", "NO_NEW_CLOSED_HTF_BAR"):
                verified = True
            elif phase == "WAIT_VERIFIED_NATIVE_EVIDENCE":
                # Store only a compact reason, never fake an old stage as
                # current if source is stale, missing, or future.
                reason = list(receipt.get("blockers") or [])
                phase += ":" + ",".join(reason[:3]) if reason else ""
        records.append({
            "symbol": symbol,
            "opportunity_id": oid,
            "market_context_id": ctx,
            "episode_index": current.get("episode_index"),
            "presence": "ACTIVE",
            "stage": stage["stage"],
            "stage_state": stage,
            "phase_status": phase,
            "currently_verified": verified,
            "last_seen_at": current.get("last_seen_at"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })
        if old is not None and old.get("presence") == "DORMANT" and prev_state is not None:
            events.append({
                "symbol": symbol,
                "event": "OPPORTUNITY_RESUMED_SAME_EPISODE",
                "opportunity_id": oid,
            })

    return {
        "model": _MOVEMENT_PROJECTION_MODEL,
        "schema_version": "1.0.0",
        "evaluated_at": now.isoformat(),
        "source_registry_model": MODEL,
        "source_registry_evaluated_at": source_time.isoformat(),
        "records": records,
        "events": events,
        "counts": {
            "active": sum(r["presence"] == "ACTIVE" for r in records),
            "dormant": sum(r["presence"] == "DORMANT" for r in records),
            "currently_verified": sum(bool(r["currently_verified"]) for r in records),
            "stage_transitions": sum(e["event"] == "STAGE_TRANSITION_OBSERVED" for e in events),
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "persistence_effect": "NONE_SOURCE_ONLY_PROJECTION",
    }


__all__.append("project_movement_stage_registry_v1")


# L3.4: OPTIONAL phase evidence from existing Phase3/Market Context owners.
# All numerical gates below are SHADOW RESEARCH CONTROLS, not canonical
# trading thresholds. No subscription, market fetch, scheduler or LIVE path.
_L34_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_PHASE_FACT_RESEARCH_V1"
_L34_PHASE3_MODEL = "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
_L34_CONTEXT_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"


def derive_movement_phase_facts_v1(
    opportunity: Mapping[str, Any],
    phase3: Mapping[str, Any],
    market_context: Mapping[str, Any],
    prior_stage: Mapping[str, Any],
    *,
    evaluated_at: Any,
) -> dict[str, Any]:
    """Causal shadow-only 3-phase classifier; no future outcome or trade plan.

    Uses exact producer-shaped Phase3 (closed 5m/15m RSI/MACD, flow,
    confirmed swing pivots and thesis invalidation) and Market Context
    (forward relative-strength, BTC/USDT.D). Emits <= 1 event for the
    current closed 5m bar and ONLY if multiple independent confirmations
    agree. Does not emit signals from isolated RSI or a 24h price spike.
    """
    now = _ts(evaluated_at)
    symbol = _symbol(opportunity.get("symbol"))
    oid = str(opportunity.get("opportunity_id") or "")
    ctx = str(opportunity.get("market_context_id") or "")
    if not symbol or not oid or not ctx or now is None:
        raise ValueError("L34_OPPORTUNITY_CONTEXT_AND_ASOF_REQUIRED")
    base = {
        "model": _L34_MODEL, "opportunity_id": oid, "symbol": symbol,
        "market_context_id": ctx, "evaluated_at": now.isoformat(),
        "status": "WAIT_PHASE_CAUSAL_EVIDENCE", "blockers": [],
        "facts": [], "source_models": [_L34_PHASE3_MODEL, _L34_CONTEXT_MODEL],
        "decision_authority": "NONE", "execution_effect": "NONE",
        "strategy_mutation": False, "generation_mutation": False,
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }

    def wait(reason: str) -> dict[str, Any]:
        base["blockers"].append(reason)
        return base

    if not isinstance(prior_stage, Mapping) or (
        prior_stage.get("model") != _MOVEMENT_STAGE_MODEL
        or prior_stage.get("opportunity_id") != oid
        or _symbol(prior_stage.get("symbol")) != symbol
        or str(prior_stage.get("market_context_id") or "") != ctx
        or prior_stage.get("decision_authority") != "NONE"
        or prior_stage.get("ready_mutation") is not False
        or prior_stage.get("paper_mutation") is not False
        or prior_stage.get("be_mutation") is not False
        or prior_stage.get("live_order_change") is not False
    ):
        return wait("PRIOR_STAGE_IDENTITY_OR_AUTHORITY_INVALID")
    old_close = _ts(prior_stage.get("last_source_close_time"))
    old_eval = _ts(prior_stage.get("evaluated_at"))
    if old_close is None or old_eval is None or old_close > now or old_eval > now:
        return wait("PRIOR_STAGE_TIMESTAMP_INVALID")
    stage = str(prior_stage.get("stage") or "")
    if stage not in {
        "ACTIVE_MOVER", "SECOND_LEG_REACCELERATION", "POST_EXPANSION",
        "EARLY_IGNITION",
    }:
        base["status"] = "NO_APPLICABLE_PHASE_TRANSITION"
        return base
    if (
        not isinstance(phase3, Mapping)
        or phase3.get("model") != _L34_PHASE3_MODEL
        or phase3.get("opportunity_id") != oid
        or _symbol(phase3.get("symbol")) != symbol
        or str(phase3.get("market_context_id") or "") != ctx
        or phase3.get("causal_boundary_verified") is not True
        or phase3.get("future_source_read") is not False
        or phase3.get("outcome_source_read") is not False
        or phase3.get("decision_authority") != "NONE"
        or phase3.get("execution_effect") != "NONE"
        or phase3.get("ready_mutation") is not False
        or phase3.get("paper_mutation") is not False
        or phase3.get("be_mutation") is not False
        or phase3.get("live_order_change") is not False
    ):
        return wait("PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED")
    if (
        not isinstance(market_context, Mapping)
        or market_context.get("model") != _L34_CONTEXT_MODEL
        or market_context.get("opportunity_id") != oid
        or _symbol(market_context.get("symbol")) != symbol
        or str(market_context.get("market_context_id") or "") != ctx
        or market_context.get("context_complete") is not True
        or market_context.get("causal_boundary_verified") is not True
        or market_context.get("future_source_read") is not False
        or market_context.get("outcome_source_read") is not False
        or market_context.get("decision_authority") != "NONE"
        or market_context.get("execution_effect") != "NONE"
        or market_context.get("ready_mutation") is not False
        or market_context.get("paper_mutation") is not False
        or market_context.get("be_mutation") is not False
        or market_context.get("live_order_change") is not False
    ):
        return wait("MARKET_CONTEXT_IDENTITY_OR_CAUSAL_GATE_FAILED")

    phase_at = _ts(phase3.get("market_data_as_of"))
    context_at = _ts(market_context.get("market_data_as_of"))
    cutoffs = phase3.get("source_cutoffs")
    source_cutoffs = market_context.get("source_cutoffs")
    if not isinstance(cutoffs, Mapping) or not isinstance(source_cutoffs, Mapping):
        return wait("MISSING_EXACT_SOURCE_CUTOFFS")
    close5 = _ts(cutoffs.get("5m_closed_bar_cutoff_at"))
    close15 = _ts(cutoffs.get("15m_closed_bar_cutoff_at"))
    coin_cutoff = _ts(source_cutoffs.get("coin_closed_bar_cutoff_at"))
    btc_cutoff = _ts(source_cutoffs.get("btc_closed_bar_cutoff_at"))
    usdt_sample = _ts(source_cutoffs.get("usdt_d_sample_at"))
    btc = market_context.get("btc")
    if any(v is None for v in (phase_at, context_at, close5, close15, coin_cutoff, btc_cutoff)):
        return wait("SOURCE_TIMESTAMP_MISSING")
    if not isinstance(btc, Mapping) or btc.get("btc_stress_state") not in {
        "STRONG", "NEUTRAL", "WEAK", "STRESS",
    } or btc.get("btc_context_complete") is not True:
        return wait("BTC_CONTEXT_STATE_OR_COMPLETENESS_INVALID")
    if (
        phase_at > now or context_at > now
        or close5 > phase_at or close15 > phase_at or coin_cutoff > context_at
        or btc_cutoff > context_at or btc_cutoff > now
        or (now-btc_cutoff).total_seconds() > 20 * 60
        or (usdt_sample is not None and usdt_sample > context_at)
        or close5 <= old_close or close15 > close5
        or (now-close5).total_seconds() > 10 * 60
        or (now-close15).total_seconds() > 20 * 60
        or (now-context_at).total_seconds() > 20 * 60
        or abs((close5-coin_cutoff).total_seconds()) > 20 * 60
    ):
        return wait("NONCAUSAL_STALE_OR_DUPLICATE_SOURCE")
    guard = phase3.get("momentum_flow_guard")
    if not isinstance(guard, Mapping) or (
        guard.get("policy") != "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1"
        or guard.get("closed_bar_only") is not True
    ):
        return wait("UNVERIFIED_MOMENTUM_FLOW_GUARD")
    m5 = guard.get("momentum_5m")
    m15 = guard.get("momentum_15m")
    flow = guard.get("flow")
    strength = market_context.get("relative_strength")
    context_strength = guard.get("relative_strength")
    if not all(isinstance(x, Mapping) for x in (m5, m15, flow, strength, context_strength)):
        return wait("MOMENTUM_FLOW_RS_UNAVAILABLE")
    if any(x.get("available") is not True or x.get("closed_bar_only") is not True for x in (m5, m15, flow)):
        return wait("MOMENTUM_OR_FLOW_INCOMPLETE")
    if (
        strength.get("relative_strength_complete") is not True
        or _f(strength.get("rs_slope_15m_pp")) is None
        or _f(strength.get("rs_slope_1h_pp")) is None
        or _f(context_strength.get("rs_slope_15m_pp")) != _f(strength.get("rs_slope_15m_pp"))
        or _f(context_strength.get("rs_slope_1h_pp")) != _f(strength.get("rs_slope_1h_pp"))
    ):
        return wait("RELATIVE_STRENGTH_MISSING_OR_SOURCE_MISMATCH")
    momentum_fields = [
        _f(m5.get("rsi14")), _f(m15.get("rsi14")),
        _f(m5.get("macd_hist")), _f(m15.get("macd_hist")),
        _f(m15.get("macd_hist_slope")),
        _f(m5.get("rsi_slope")), _f(m15.get("rsi_slope")),
        _f(m15.get("price_vs_ema13_pct")),
        _f(flow.get("rvol_1h_vs_prior3h")),
        _f(flow.get("taker_buy_ratio_1h")),
        _f(strength.get("rs_slope_15m_pp")),
        _f(strength.get("rs_slope_1h_pp")),
    ]
    if any(v is None for v in momentum_fields):
        return wait("INDICATOR_OR_FLOW_MEASUREMENT_MISSING")
    (rsi5,rsi15,h5,h15,slope15,rsi5s,rsi15s,ema15,
     rvol,taker,rs15,rs1h) = momentum_fields
    if not all(0 <= r <= 100 for r in (rsi5,rsi15)) or not 0 <= taker <= 1 or rvol < 0:
        return wait("INVALID_MOMENTUM_OR_TAKER_BOUNDS")

    price = _f(phase3.get("entry_reference_observed"))
    high = _f(prior_stage.get("first_leg_high"))
    support = _f(prior_stage.get("base_support"))
    if (
        price is None or high is None or support is None
        or not 0 < support < high or price <= 0
    ):
        return wait("FIRST_LEG_HIGH_AND_BASE_SUPPORT_REQUIRED")
    struct = phase3.get("structure")
    frame15 = struct.get("15m") if isinstance(struct, Mapping) else None
    pivots = frame15.get("latest_points") if isinstance(frame15, Mapping) else None
    if not isinstance(pivots, list):
        return wait("CONFIRMED_15M_PIVOTS_REQUIRED")
    relevant = [
        p for p in pivots
        if isinstance(p, Mapping)
        and p.get("kind") == "LOW"
        and p.get("label") == "LL"
        and _ts(p.get("confirmed_at")) is not None
        and close15 >= _ts(p.get("confirmed_at")) > old_close
    ]
    bearish_ll = bool(relevant)
    bad_future = any(
        isinstance(p, Mapping)
        and _ts(p.get("confirmed_at")) is not None
        and _ts(p.get("confirmed_at")) > close15
        for p in pivots
    )
    if bad_future:
        return wait("PIVOT_CONFIRMATION_AFTER_CLOSED_BAR")
    thesis = phase3.get("thesis_invalidation")
    anchor = thesis.get("anchor") if isinstance(thesis, Mapping) else None
    thesis_price = _f(anchor.get("price")) if isinstance(anchor, Mapping) else None
    anchor_at = _ts(anchor.get("confirmed_at")) if isinstance(anchor, Mapping) else None
    if thesis_price is not None and (anchor_at is None or anchor_at > close15):
        return wait("THESIS_ANCHOR_NOT_CAUSALLY_CONFIRMED")

    # Research-only, multi-factor gates: no universal +/- RSI signal.
    strong_flow = rvol >= 1.5 and taker >= .55
    weak_flow = rvol < 1.0 and taker < .48
    cooling = h5 < 0 and h15 < 0 and slope15 < 0 and rsi5s < 0
    rs_failing = rs15 < 0 and rs1h < 0
    riskoff = btc["btc_stress_state"] in {"STRESS", "WEAK"}
    kind = None
    reason = None
    extra: dict[str, Any] = {}
    if (
        stage in ("ACTIVE_MOVER","SECOND_LEG_REACCELERATION")
        and price > high * 1.12
        and (price/support-1) >= .20
        and strong_flow and rsi15 >= 65
        and h5 > 0 and h15 > 0 and slope15 >= 0
        and rs15 > 0 and rs1h > 0
        and not riskoff
    ):
        kind = "EXPANSION_EXTENDED"
        reason = "EXTENDED_ABOVE_CONFIRMED_FIRST_HIGH_WITH_RS_FLOW_MOMENTUM"
        extra["first_leg_high"] = price
    elif (
        stage == "POST_EXPANSION"
        and price < high
        and price > support
        and cooling and rs_failing and weak_flow
        and rsi15 < 50 and ema15 < 0
        and bearish_ll
    ):
        kind = "EXPANSION_REJECTED"
        reason = "POST_EXPANSION_CLOSE_WITH_CONFIRMED_LL_AND_MULTIFACTOR_DETERIORATION"
    elif (
        stage in ("EARLY_IGNITION", "SECOND_LEG_REACCELERATION")
        and thesis_price is not None
        and price < min(support, thesis_price)
        and bearish_ll and cooling and rs_failing and weak_flow
        and rsi15 < 50 and ema15 < 0
    ):
        kind = "IGNITION_FAILED"
        reason = "CONFIRMED_BASE_BREAKDOWN_WITH_MACD_RS_TAKER_DETERIORATION"
    if kind is None:
        base["status"] = "NO_MULTI_FACTOR_PHASE_CONFIRMATION"
        return base

    base["facts"] = [{
        "symbol": symbol, "opportunity_id": oid,
        "market_context_id": ctx,
        "event_kind": kind, "timeframe": "5m",
        "source_close_time": close5.isoformat(), "close_price": price,
        "closed_bar_validated": True,
        "phase3_model": _L34_PHASE3_MODEL,
        "context_model": _L34_CONTEXT_MODEL,
        "phase3_as_of": phase_at.isoformat(),
        "context_as_of": context_at.isoformat(),
        "source_cutoffs": {
            "5m": close5.isoformat(), "15m": close15.isoformat(),
            "coin": coin_cutoff.isoformat(),
            "btc": btc_cutoff.isoformat(),
            "usdt_d_sample": usdt_sample.isoformat() if usdt_sample else None,
        },
        "reason": reason,
        "research_only_thresholds": True,
        "decision_authority": "NONE", "execution_effect": "NONE",
        **extra,
    }]
    base["status"] = "PASS_RESEARCH_PHASE_FACT_WATCH_ONLY"
    return base


__all__.append("derive_movement_phase_facts_v1")


# Chat C L3 identity bridge, OPTIONAL source-only audit. No stage mutation,
# no production caller and no bypass of the strict L3.1–L3.4 context gates.
def validate_movement_episode_snapshot_join_v1(
    opportunity: Mapping[str, Any],
    market_context: Mapping[str, Any],
    *,
    evaluated_at: Any,
    phase3: Mapping[str, Any] | None = None,
    generation: Mapping[str, Any] | None = None,
    prior_episode: Mapping[str, Any] | None = None,
    max_age_minutes: float = 20.0,
) -> dict[str, Any]:
    """Attest a same-episode CURRENT snapshot join; never transfer stage."""
    from .unified_market_context_v1 import _snapshot_id

    now = _ts(evaluated_at)
    symbol = _symbol(opportunity.get("symbol"))
    oid = str(opportunity.get("opportunity_id") or "").strip()
    index = opportunity.get("episode_index")
    receipt: dict[str, Any] = {
        "model": "SPOT_V4_MOVEMENT_EPISODE_SNAPSHOT_JOIN_AUDIT_V1",
        "symbol": symbol,
        "opportunity_id": oid,
        "episode_index": index,
        "market_context_id": None,
        "status": "WAIT_EXACT_SOURCE_JOIN",
        "blockers": [],
        "same_episode_as_prior": False,
        "snapshot_rotated": False,
        "stage_carryover_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }

    def block(reason: str) -> dict[str, Any]:
        receipt["blockers"].append(reason)
        return receipt

    if now is None or not symbol or not oid or not isinstance(index, int) or index < 1:
        return block("OPPORTUNITY_EPISODE_IDENTITY_INVALID")
    if (
        opportunity.get("decision_authority") != "NONE"
        or opportunity.get("ready_mutation") is not False
        or opportunity.get("paper_mutation") is not False
        or opportunity.get("live_order_change") is not False
    ):
        return block("OPPORTUNITY_OWNER_AUTHORITY_INVALID")
    observed = _ts(market_context.get("observed_at"))
    mc = str(market_context.get("market_context_id") or "").strip()
    if (
        market_context.get("model") != "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
        or _symbol(market_context.get("symbol")) != symbol
        or str(market_context.get("opportunity_id") or "") != oid
        or not mc or observed is None
    ):
        return block("MARKET_SNAPSHOT_IDENTITY_INVALID")
    if max_age_minutes <= 0 or observed > now or (
        now - observed
    ).total_seconds() > max_age_minutes * 60:
        return block("MARKET_SNAPSHOT_FUTURE_OR_STALE")
    if mc != _snapshot_id(oid, observed):
        return block("MARKET_SNAPSHOT_ID_HASH_MISMATCH")
    if (
        market_context.get("causal_boundary_verified") is not True
        or market_context.get("context_complete") is not True
        or market_context.get("decision_authority") != "NONE"
        or market_context.get("ready_mutation") is not False
        or market_context.get("paper_mutation") is not False
        or market_context.get("be_mutation") is not False
        or market_context.get("live_order_change") is not False
    ):
        return block("MARKET_SNAPSHOT_CAUSAL_OR_AUTHORITY_INVALID")
    data_asof = _ts(market_context.get("market_data_as_of"))
    source_opp_at = _ts(market_context.get("source_opportunity_evaluated_at"))
    if (
        data_asof is None or data_asof > observed
        or source_opp_at is None or source_opp_at > observed
    ):
        return block("MARKET_SOURCE_CUTOFF_OR_OWNER_PROVENANCE_INVALID")
    for key in ("btc_closed_bar_cutoff_at", "coin_closed_bar_cutoff_at"):
        v = _ts((market_context.get("source_cutoffs") or {}).get(key))
        if v is None or v > data_asof:
            return block("MARKET_CLOSED_BAR_CUTOFF_INVALID:" + key)
    for optional, model, timekey in (
        (phase3, "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1", "market_data_as_of"),
        (generation, "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1", "evaluated_at"),
    ):
        if optional is None:
            continue
        t = _ts(optional.get(timekey))
        if (
            optional.get("model") != model
            or _symbol(optional.get("symbol")) != symbol
            or str(optional.get("opportunity_id") or "") != oid
            or str(optional.get("market_context_id") or "") != mc
            or t is None or t > now or t < observed
            or optional.get("decision_authority") != "NONE"
            or optional.get("ready_mutation") is not False
            or optional.get("paper_mutation") is not False
            or optional.get("be_mutation") is not False
            or optional.get("live_order_change") is not False
        ):
            return block("DOWNSTREAM_CURRENT_SNAPSHOT_JOIN_INVALID:" + model)
        if model == "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1":
            g = optional.get("generation")
            if optional.get("generation_alive") is True:
                if not isinstance(g, Mapping):
                    return block("GENERATION_ACTIVE_IDENTITY_MISSING")
                started = _ts(g.get("started_at"))
                if (
                    not g.get("generation_id") or started is None
                    or started > observed
                ):
                    return block("GENERATION_START_TIME_OR_ID_INVALID")
    receipt["market_context_id"] = mc
    if prior_episode is not None:
        prev_time = _ts(prior_episode.get("snapshot_observed_at"))
        if (
            _symbol(prior_episode.get("symbol")) != symbol
            or str(prior_episode.get("opportunity_id") or "") != oid
            or prior_episode.get("episode_index") != index
            or prior_episode.get("decision_authority") != "NONE"
            or prev_time is None or prev_time >= observed
            or prev_time > now
        ):
            return block("PRIOR_EPISODE_OR_CHRONOLOGY_MISMATCH")
        old_mc = str(prior_episode.get("market_context_id") or "")
        if not old_mc or old_mc != _snapshot_id(oid, prev_time):
            return block("PRIOR_SNAPSHOT_HASH_INVALID")
        receipt["same_episode_as_prior"] = True
        receipt["snapshot_rotated"] = old_mc != mc
    receipt["snapshot_observed_at"] = observed.isoformat()
    receipt["status"] = "PASS_CURRENT_SNAPSHOT_JOIN_WATCH_ONLY"
    return receipt


__all__.append("validate_movement_episode_snapshot_join_v1")


# L3.6: isolated causal transition REVIEW, never the existing stage writer.
# In particular L3.5's stage_carryover_authorized remains ALWAYS false.
def review_movement_stage_provenance_v1(
    opportunity: Mapping[str, Any],
    current_market_context: Mapping[str, Any],
    phase3: Mapping[str, Any],
    native_htf: Mapping[str, Any],
    prior_stage: Mapping[str, Any],
    prior_episode: Mapping[str, Any],
    stage_fact_receipt: Mapping[str, Any],
    *,
    evaluated_at: Any,
    generation: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Review a transition after snapshot rotation, without replay mutation.

    All positive outputs are PARTIAL research-only proposals: source snapshots
    do not contain an exhaustive history of intermediate structure events.
    This does not call L3.1 with rewritten context IDs or authorize carryover.
    """
    now = _ts(evaluated_at)
    symbol = _symbol(opportunity.get("symbol"))
    oid = str(opportunity.get("opportunity_id") or "")
    result: dict[str, Any] = {
        "model": "SPOT_V4_MOVEMENT_STAGE_PROVENANCE_REPLAY_REVIEW_V1",
        "symbol": symbol, "opportunity_id": oid,
        "status": "UNAVAILABLE_CAUSAL_PROVENANCE",
        "blockers": [], "prior_stage": None, "candidate_stage": None,
        "prior_market_context_id": None, "current_market_context_id": None,
        "stage_carryover_authorized": False,
        "transition_applied": False,
        "requires_complete_intervening_structure_history": True,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }

    def block(reason: str) -> dict[str, Any]:
        result["blockers"].append(reason)
        return result

    if now is None or not isinstance(prior_stage, Mapping) or not isinstance(
        prior_episode, Mapping
    ):
        return block("PRIOR_STAGE_OR_EPISODE_MISSING")
    identity = validate_movement_episode_snapshot_join_v1(
        opportunity, current_market_context, evaluated_at=now,
        phase3=phase3, generation=generation, prior_episode=prior_episode,
    )
    if identity["status"] != "PASS_CURRENT_SNAPSHOT_JOIN_WATCH_ONLY" or (
        identity["stage_carryover_authorized"] is not False
        or identity["same_episode_as_prior"] is not True
    ):
        result["blockers"].extend(
            identity.get("blockers") or ["L35_EPISODE_SNAPSHOT_JOIN_NOT_PROVEN"]
        )
        return result
    prior_ctx = str(prior_episode.get("market_context_id") or "")
    current_ctx = str(identity["market_context_id"])
    result["prior_market_context_id"] = prior_ctx
    result["current_market_context_id"] = current_ctx
    previous_close = _ts(prior_stage.get("last_source_close_time"))
    previous_asof = _ts(prior_stage.get("evaluated_at"))
    previous_snapshot_at = _ts(prior_episode.get("snapshot_observed_at"))
    if (
        prior_stage.get("model") != _MOVEMENT_STAGE_MODEL
        or prior_stage.get("stage") not in MOVEMENT_STAGES_V1
        or str(prior_stage.get("opportunity_id") or "") != oid
        or _symbol(prior_stage.get("symbol")) != symbol
        or prior_stage.get("market_context_id") != prior_ctx
        or prior_stage.get("decision_authority") != "NONE"
        or prior_stage.get("ready_mutation") is not False
        or prior_stage.get("paper_mutation") is not False
        or prior_stage.get("be_mutation") is not False
        or prior_stage.get("live_order_change") is not False
        or previous_close is None or previous_asof is None
        or previous_snapshot_at is None
        or previous_close > previous_asof
        or previous_asof > previous_snapshot_at
    ):
        return block("PRIOR_STAGE_ASOF_EPISODE_OR_AUTHORITY_INVALID")
    result["prior_stage"] = prior_stage["stage"]

    if not isinstance(native_htf, Mapping) or (
        native_htf.get("model") != _L32_NATIVE_MODEL
        or _symbol(native_htf.get("symbol")) != symbol
        or native_htf.get("status") != "PASS"
        or native_htf.get("complete") is not True
        or native_htf.get("causal_boundary_verified") is not True
        or native_htf.get("decision_authority") != "NONE"
        or native_htf.get("ready_mutation") is not False
        or native_htf.get("paper_mutation") is not False
        or native_htf.get("be_mutation") is not False
        or native_htf.get("live_order_change") is not False
    ):
        return block("NATIVE_HTF_UNATTESTED")
    native_asof = _ts(native_htf.get("market_data_as_of"))
    current_asof = _ts(current_market_context.get("market_data_as_of"))
    frames = native_htf.get("timeframes")
    cutoffs = native_htf.get("closed_bar_cutoffs")
    if (
        native_asof is None or current_asof is None
        or native_asof > now or native_asof > current_asof
        or not isinstance(frames, Mapping)
        or not isinstance(cutoffs, Mapping)
    ):
        return block("NATIVE_HTF_SOURCE_TIMING_INVALID")
    closes = {}
    for tf, max_age in _L32_TF_MAX_AGE_MINUTES.items():
        frame = frames.get(tf)
        c = _ts(frame.get("closed_bar_cutoff")) if isinstance(frame, Mapping) else None
        if (
            not isinstance(frame, Mapping)
            or frame.get("status") != "PASS"
            or frame.get("causal_boundary_verified") is not True
            or frame.get("available") is not True
            or c is None or c != _ts(cutoffs.get(tf))
            or c > native_asof or c > now
            or (now-c).total_seconds() > max_age*60
        ):
            return block("NATIVE_HTF_CLOSED_FRAME_INVALID:" + tf)
        closes[tf] = c
    one = frames["1h"]
    at = closes["1h"]
    if at <= previous_close:
        return block("NO_NEW_CLOSED_BAR_AFTER_PRIOR_STAGE")
    close = _f(one.get("latest_close"))
    support = _f(prior_stage.get("base_support"))
    first_high = _f(prior_stage.get("first_leg_high"))
    if close is None or close <= 0:
        return block("CURRENT_CLOSED_PRICE_INVALID")
    if support is None or first_high is None or not 0 < support < first_high:
        return block("PRIOR_STRUCTURAL_ANCHORS_UNAVAILABLE")
    if close <= support:
        return block("SUPPORT_BREACH_INVALIDATES_PRIOR_STAGE")

    phase_asof = _ts(phase3.get("market_data_as_of"))
    phase_cuts = phase3.get("source_cutoffs")
    if (
        phase3.get("causal_boundary_verified") is not True
        or phase3.get("geometry_complete") is not True
        or phase_asof is None or phase_asof > now
        or not isinstance(phase_cuts, Mapping)
        or any(
            _ts(phase_cuts.get(key)) is None
            or _ts(phase_cuts.get(key)) > phase_asof
            or _ts(phase_cuts.get(key)) > now
            for key in ("5m_closed_bar_cutoff_at", "15m_closed_bar_cutoff_at")
        )
    ):
        return block("PHASE3_CLOSED_SOURCE_OR_GEOMETRY_UNATTESTED")
    thesis = phase3.get("thesis_invalidation")
    anchor = thesis.get("anchor") if isinstance(thesis, Mapping) else None
    level = _f(anchor.get("price")) if isinstance(anchor, Mapping) else None
    confirmed = _ts(anchor.get("confirmed_at")) if isinstance(anchor, Mapping) else None
    if (
        not isinstance(thesis, Mapping) or thesis.get("scope") != "THESIS"
        or thesis.get("timeframe") != "15m"
        or thesis.get("canonical_sl") is not False
        or not isinstance(anchor, Mapping)
        or anchor.get("timeframe") != "15m"
        or level is None or level <= 0 or confirmed is None
        or confirmed > at
        or close <= level
    ):
        return block("THESIS_INVALIDATION_OR_CONFIRMATION_FAILED")
    structure = one.get("structure")
    if not isinstance(structure, Mapping):
        return block("CURRENT_STRUCTURE_MISSING")
    event = structure.get("last_event")
    if isinstance(event, Mapping):
        event_at = _ts(event.get("event_at"))
        if event_at is None or event_at > at:
            return block("STRUCTURE_EVENT_FUTURE_OR_UNDATED")
        if (
            event_at > previous_close
            and event.get("kind") in ("BOS", "CHOCH", "CHoCH")
            and event.get("direction") == "BEARISH"
        ):
            return block("BEARISH_CHOCH_OR_BOS_INVALIDATES_STAGE")
    # The 15M Phase3 owner exposes right-confirmed points, not an
    # exhaustive list of every intervening CHoCH/BOS event.
    p15 = (phase3.get("structure") or {}).get("15m")
    points = p15.get("latest_points") if isinstance(p15, Mapping) else None
    if not isinstance(points, list) or not points:
        return block("PHASE3_15M_CONFIRMED_PIVOTS_MISSING")
    for point in points:
        if not isinstance(point, Mapping):
            return block("PHASE3_15M_PIVOT_INVALID")
        t = _ts(point.get("confirmed_at"))
        if t is None or t > at:
            return block("PHASE3_15M_PIVOT_FUTURE")
        if t > previous_close and point.get("kind") == "LOW" and point.get("label") == "LL":
            return block("NEW_BEARISH_LOWER_LOW_INVALIDATES_STAGE")

    if not isinstance(stage_fact_receipt, Mapping) or (
        stage_fact_receipt.get("model")
        != "SPOT_V4_UNIFIED_OPPORTUNITY_STAGE_FACT_ADAPTER_V1"
        or stage_fact_receipt.get("status") != "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
        or stage_fact_receipt.get("decision_authority") != "NONE"
        or stage_fact_receipt.get("ready_mutation") is not False
        or _symbol(stage_fact_receipt.get("symbol")) != symbol
        or str(stage_fact_receipt.get("opportunity_id") or "") != oid
        or stage_fact_receipt.get("market_context_id") != current_ctx
        or _ts(stage_fact_receipt.get("evaluated_at")) is None
        or _ts(stage_fact_receipt.get("evaluated_at")) > now
        or _ts(stage_fact_receipt.get("source_close_time")) != at
    ):
        return block("CURRENT_STAGE_FACT_RECEIPT_INVALID")
    facts = stage_fact_receipt.get("facts")
    if not isinstance(facts, list) or len(facts) != 1:
        return block("EXACTLY_ONE_STAGE_FACT_REQUIRED")
    fact = facts[0]
    if not isinstance(fact, Mapping) or (
        fact.get("closed_bar_validated") is not True
        or fact.get("decision_authority") != "NONE"
        or _symbol(fact.get("symbol")) != symbol
        or str(fact.get("opportunity_id") or "") != oid
        or fact.get("market_context_id") != current_ctx
        or fact.get("timeframe") != "1h"
        or _ts(fact.get("source_close_time")) != at
        or _f(fact.get("close_price")) != close
        or fact.get("native_model") != _L32_NATIVE_MODEL
        or _ts(fact.get("native_market_data_as_of")) != native_asof
        or fact.get("execution_effect") != "NONE"
    ):
        return block("STAGE_FACT_SOURCE_PARITY_INVALID")
    prov = fact.get("source_timeframe_cutoffs")
    if not isinstance(prov, Mapping) or any(
        _ts(prov.get(tf)) != stamp for tf, stamp in closes.items()
    ):
        return block("STAGE_FACT_FRAME_PROVENANCE_INVALID")
    kind = str(fact.get("event_kind") or "")
    if kind not in MOVEMENT_EVENT_STAGE_V1 or (
        prior_stage["stage"] not in _MOVEMENT_TRANSITIONS.get(kind, set())
    ):
        return block("STAGE_TRANSITION_NOT_CAUSALLY_ALLOWED")
    if kind in ("FIRST_RECLAIM_ACCEPTED", "SECOND_LEG_RECLAIM_ACCEPTED"):
        label = str(fact.get("pattern_label") or "")
        patterns = one.get("pattern_evidence")
        shape = patterns.get(label) if isinstance(patterns, Mapping) else None
        if not isinstance(shape, Mapping) or (
            shape.get("pattern_label") != label
            or shape.get("timeframe") != "1h"
            or _ts(shape.get("source_close_time")) != at
            or shape.get("causal_boundary_verified") is not True
            or shape.get("decision_authority") != "NONE"
            or shape.get("ready_mutation") is not False
            or not isinstance(shape.get("pivot_anchors"), list)
            or not shape["pivot_anchors"]
            or _ts(shape.get("pivot_confirmation_time")) is None
            or any(
                not isinstance(pivot, Mapping)
                or _ts(pivot.get("confirmed_at")) is None
                or _ts(pivot.get("confirmed_at")) >
                   _ts(shape.get("pivot_confirmation_time"))
                for pivot in shape["pivot_anchors"]
            )
            or shape.get("pattern_status") != "CONFIRMED"
            or shape.get("direction") != "BULLISH"
            or _ts(shape.get("confirmation_close_time")) != at
            or _ts(shape.get("pivot_confirmation_time")) is None
            or _ts(shape.get("pivot_confirmation_time")) >= at
            or (
                label in ("SYMMETRICAL_PENNANT", "SYMMETRICAL_TRIANGLE")
                and shape.get("breakout_direction") != "BULLISH"
            )
        ):
            return block("FALSE_OR_UNCONFIRMED_RECLAIM")
        if kind == "SECOND_LEG_RECLAIM_ACCEPTED":
            reclaim = _f(fact.get("reclaim_level"))
            if reclaim is None or not support < reclaim < close:
                return block("FALSE_RECLAIM_LEVEL")
            g = generation.get("generation") if isinstance(generation, Mapping) else None
            if (
                not isinstance(generation, Mapping)
                or generation.get("generation_alive") is not True
                or generation.get("lifecycle_state") in ("EXPIRED", "TERMINAL", "INVALIDATED")
                or not isinstance(g, Mapping)
                or g.get("status") != "ACTIVE_RESEARCH"
                or not g.get("generation_id")
                or g.get("generation_id") != fact.get("generation_id")
                or g.get("generation_id") in (
                    prior_stage.get("first_generation_id"),
                    prior_stage.get("second_leg_generation_id"),
                )
                or g.get("parent_generation_id") not in (
                    prior_stage.get("first_generation_id"),
                    prior_stage.get("second_leg_generation_id"),
                )
                or _ts(g.get("started_at")) is None
                or _ts(g.get("started_at")) <= previous_close
                or _ts(g.get("started_at")) > at
            ):
                return block("GENERATION_EXPIRED_STALE_OR_UNBOUND")
    elif kind == "IMPULSE_CONTINUATION_ACCEPTED":
        if not isinstance(event, Mapping) or (
            event.get("kind") != "BOS"
            or event.get("direction") != "BULLISH"
            or _ts(event.get("event_at")) != at
            or _ts(event.get("pivot_confirmed_at")) is None
            or _ts(event.get("pivot_confirmed_at")) >= at
            or close <= (_f(event.get("level")) or float("inf"))
        ):
            return block("BULLISH_BOS_NOT_CONFIRMED")
    elif kind == "PULLBACK_SUPPORT_HELD":
        low = structure.get("latest_low")
        if not isinstance(low, Mapping) or (
            low.get("label") != "HL"
            or _ts(low.get("confirmed_at")) != at
            or close > first_high
        ):
            return block("HIGHER_LOW_SUPPORT_NOT_CONFIRMED")
    else:
        return block("TRANSITION_REQUIRES_DIFFERENT_EVIDENCE_OWNER")

    result["candidate_stage"] = MOVEMENT_EVENT_STAGE_V1[kind]
    result["status"] = "PARTIAL_CAUSAL_TRANSITION_PROPOSAL_NO_CARRYOVER"
    result["evidence_source_close_time"] = at.isoformat()
    result["event_kind"] = kind
    return result


__all__.append("review_movement_stage_provenance_v1")

# Research-only Stage receipt belongs to the ORIGINAL Unified Opportunity owner.
# This is opt-in to the existing runner after same-cycle Phase4. Not a READY gate.
def build_stage_provenance_receipt_v1(
    opportunity, market_context, phase3, generation, native_htf, *,
    evaluated_at, previous_receipt=None,
):
    import hashlib
    import json
    from pathlib import Path

    def hash_json(value):
        return hashlib.sha256(json.dumps(
            value,sort_keys=True,separators=(",",":"),allow_nan=False,
        ).encode()).hexdigest()

    now=_ts(evaluated_at)
    oid=str(opportunity.get("opportunity_id") or "")
    symbol=_symbol(opportunity.get("symbol"))
    episode=opportunity.get("episode_index")
    mcid=str(market_context.get("market_context_id") or "")
    result={
        "model":"SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1",
        "schema_version":"1.0.0","event":None,
        "status":"WAIT_CAUSAL_STAGE_PROVENANCE","blockers":[],
        "opportunity_id":oid,"symbol":symbol,"episode_index":episode,
        "market_context_id":mcid or None,
        "stage_carryover_authorized":False,
        "decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,
        "telegram_mutation":False,"be_mutation":False,
        "live_order_change":False,
    }
    def block(reason):
        result["blockers"].append(reason)
        return result
    if now is None or not symbol or not oid or not isinstance(episode,int) or episode<1:
        return block("ORIGINAL_EPISODE_IDENTITY_REQUIRED")
    op=dict(opportunity,market_context_id=mcid)
    join=validate_movement_episode_snapshot_join_v1(
        op,market_context,evaluated_at=now,phase3=phase3,generation=generation,
    )
    if join["status"]!="PASS_CURRENT_SNAPSHOT_JOIN_WATCH_ONLY":
        return block("EXACT_OWNER_SNAPSHOT_JOIN_FAILED:"+",".join(join["blockers"][:2]))
    context_asof=_ts(market_context.get("market_data_as_of"))
    native_asof=_ts(native_htf.get("market_data_as_of"))
    phase_asof=_ts(phase3.get("market_data_as_of"))
    if (context_asof is None or native_asof!=context_asof
        or context_asof>now or phase_asof is None or phase_asof>now):
        return block("SOURCE_ASOF_INVALID_OR_STALE")
    if (phase3.get("causal_boundary_verified") is not True
        or phase3.get("geometry_complete") is not True
        or not phase3.get("invalidation_research_id")
        or phase3.get("market_context_id")!=mcid
        or generation.get("invalidation_research_id")!=phase3["invalidation_research_id"]
        or generation.get("market_context_id")!=mcid):
        return block("PHASE3_GENERATION_EXACT_CAUSAL_JOIN_FAILED")
    one=(native_htf.get("timeframes") or {}).get("1h")
    if not isinstance(one,Mapping) or one.get("causal_boundary_verified") is not True:
        return block("CLOSED_1H_STRUCTURE_REQUIRED")
    close_at=_ts(one.get("closed_bar_cutoff"))
    close=_f(one.get("latest_close"))
    if close_at is None or close_at>context_asof or close is None or close<=0:
        return block("CLOSED_1H_ASOF_OR_PRICE_INVALID")
    thesis=phase3.get("thesis_invalidation")
    anchor=thesis.get("anchor") if isinstance(thesis,Mapping) else None
    invalid=_f(anchor.get("price")) if isinstance(anchor,Mapping) else None
    invalid_confirmed=_ts(anchor.get("confirmed_at")) if isinstance(anchor,Mapping) else None
    phase_cutoffs=phase3.get("source_cutoffs")
    if (
        not isinstance(phase_cutoffs,Mapping)
        or any(
            _ts(phase_cutoffs.get(key)) is None
            or _ts(phase_cutoffs[key])>phase_asof
            for key in ("5m_closed_bar_cutoff_at","15m_closed_bar_cutoff_at")
        )
    ):
        return block("PHASE3_CAUSAL_CLOSED_BAR_SOURCE_MISSING")
    if (not isinstance(thesis,Mapping) or thesis.get("scope")!="THESIS"
        or thesis.get("canonical_sl") is not False
        or not isinstance(anchor,Mapping) or anchor.get("timeframe")!="15m"
        or invalid is None or invalid<=0 or close<=invalid
        or invalid_confirmed is None or invalid_confirmed>close_at):
        return block("BROKEN_SUPPORT_OR_INVALIDATION")
    event=((one.get("structure") or {}).get("last_event"))
    if isinstance(event,Mapping):
        evtime=_ts(event.get("event_at"))
        if evtime is None or evtime>close_at or (
            evtime==close_at and event.get("direction")=="BEARISH"
            and event.get("kind") in ("BOS","CHOCH","CHoCH")
        ):
            return block("BEARISH_BOS_OR_FUTURE_STRUCTURE")
    prev=None
    context_rollover_from=None
    if previous_receipt is not None:
        if (not isinstance(previous_receipt,Mapping)
            or previous_receipt.get("model")!=result["model"]
            or previous_receipt.get("status")!="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY"
            or previous_receipt.get("opportunity_id")!=oid
            or previous_receipt.get("symbol")!=symbol
            or previous_receipt.get("episode_index")!=episode
            or previous_receipt.get("stage_carryover_authorized") not in (False,True)
            or any(previous_receipt.get(k) is not False for k in (
                "ready_mutation","paper_mutation","be_mutation","live_order_change"
            ))):
            return block("EPISODE_OR_SNAPSHOT_ROTATED_NO_CARRYOVER")
        expected=previous_receipt.get("receipt_id")
        body=dict(previous_receipt)
        body.pop("receipt_id",None)
        if not expected or expected!=hash_json(body):
            return block("PREVIOUS_RECEIPT_TAMPERED")
        prev=previous_receipt.get("stage_state")
        if (not isinstance(prev,Mapping)
            or prev.get("model")!="SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1"
            or prev.get("opportunity_id")!=oid
            or prev.get("symbol")!=symbol
            or prev.get("market_context_id")!=previous_receipt.get("market_context_id")
            or prev.get("stage") not in MOVEMENT_STAGES_V1
            or prev.get("decision_authority")!="NONE"
            or any(prev.get(k) is not False for k in (
                "ready_mutation","paper_mutation","be_mutation","live_order_change"
            ))):
            return block("PREVIOUS_STAGE_STATE_PROVENANCE_INVALID")
        last_close=_ts(prev.get("last_source_close_time"))
        if last_close is None or close_at<=last_close:
            return block("DUPLICATE_OR_NON_MONOTONIC_CLOSED_BAR")
        previous_mcid=str(previous_receipt.get("market_context_id") or "")
        if previous_mcid!=mcid:
            # Market Context IDs are SHA IDs of per-cycle snapshot timestamps;
            # they cannot serve as stable Opportunity episode IDs. Cross-snapshot
            # continuation is permitted ONLY for a signed, same-episode prior
            # WATCH receipt and a strictly later current owner snapshot/bar.
            # No trading/READY authority crosses this boundary.
            from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
            old_observed=_ts(previous_receipt.get("market_context_observed_at"))
            new_observed=_ts(market_context.get("observed_at"))
            old_asof=_ts(previous_receipt.get("source_as_of"))
            old_evaluated=_ts(previous_receipt.get("evaluated_at"))
            if (old_observed is None or new_observed is None
                or old_asof is None or old_evaluated is None
                or previous_mcid!=_snapshot_id(oid,old_observed)
                or mcid!=_snapshot_id(oid,new_observed)
                or not old_observed<new_observed<=now
                or not old_asof<=context_asof
                or not last_close<=old_asof
                or not _ts(prev.get("evaluated_at"))
                or _ts(prev["evaluated_at"])>old_evaluated
                or not old_evaluated<=now
                or (now-old_evaluated).total_seconds()>24*3600):
                return block("CONTEXT_ROLLOVER_CAUSAL_PROVENANCE_INVALID")
            context_rollover_from=previous_mcid
            # Rebind the observation-only Stage to the independently joined
            # current snapshot after signed lineage and causal checks. The
            # original prior context remains in the hashed receipt ancestry.
            prev=dict(prev,market_context_id=mcid)
    gen_state={
        "model":_L32_GENERATION_MODEL,"contexts":[dict(generation)],
        "evaluated_at":generation.get("evaluated_at"),
        "decision_authority":"NONE",
        "ready_mutation":False,"paper_mutation":False,
        "be_mutation":False,"live_order_change":False,
    }
    fact=derive_movement_stage_facts_v1(
        op,native_htf,evaluated_at=now,prior_stage=prev,
        generation_state=gen_state,
    )
    if fact["status"]!="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY":
        return block("NO_CAUSAL_NEW_STAGE_EVENT:"+fact["status"])
    stage=replay_movement_stages_v1(
        op,fact["facts"],evaluated_at=now,prior_stage=prev,
    )
    if stage["blockers"] or len(stage["transitions"])!=1:
        return block("STAGE_REPLAY_REJECTED:"+",".join(stage["blockers"][:2]))
    transition=stage["transitions"][0]
    if (transition["from"]==transition["to"]
        or transition["from"]!=(prev["stage"] if prev else "UNAVAILABLE")):
        return block("STAGE_TRANSITION_PREVIOUS_STATE_UNVERIFIED")
    files=(
      "screener_v33/spot_v4/unified_opportunity_v1.py",
      "screener_v33/smc.py",
      "screener_v33/spot_v4/unified_market_context_v1.py",
      "screener_v33/spot_v4/native_htf_structure_v1.py",
      "screener_v33/spot_v4/unified_invalidation_research_v1.py",
      "screener_v33/spot_v4/unified_generation_requalification_v1.py",
      "scripts/spot_v4_unified_opportunity_v1.py",
      "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    )
    root=Path(__file__).resolve().parents[2]
    source_hashes={
        name:hashlib.sha256((root/name).read_bytes()).hexdigest()
        for name in files
    }
    result.update({
        "status":"PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
        "event":"STAGE_PROVENANCE_OBSERVED",
        "evaluated_at":now.isoformat(),
        "market_context_observed_at":market_context.get("observed_at"),
        "source_as_of":native_htf["market_data_as_of"],
        "source_close_time":close_at.isoformat(),
        "pattern_label":fact["facts"][0].get("pattern_label"),
        "structure_signature":native_htf.get("structure_signature"),
        "previous_stage":transition["from"],"stage":transition["to"],
        "event_kind":transition["event_kind"],
        "invalidation_research_id":phase3["invalidation_research_id"],
        "invalidation_level":invalid,
        "generation_id":(generation.get("generation") or {}).get("generation_id")
                        if isinstance(generation.get("generation"),Mapping) else None,
        "generation_seq":generation.get("generation_seq"),
        "generation_alive":generation.get("generation_alive"),
        "generation_lifecycle_state":generation.get("lifecycle_state"),
        "generation_started_at":(
            (generation.get("generation") or {}).get("started_at")
            if isinstance(generation.get("generation"),Mapping) else None
        ),
        "generation_parent_id":(
            (generation.get("generation") or {}).get("parent_generation_id")
            if isinstance(generation.get("generation"),Mapping) else None
        ),
        "generation_source":(
            (generation.get("generation") or {}).get("generation_source")
            if isinstance(generation.get("generation"),Mapping) else None
        ),
        "previous_receipt_id":previous_receipt.get("receipt_id") if previous_receipt else None,
        "previous_market_context_id":context_rollover_from,
        "context_snapshot_rollover_verified":context_rollover_from is not None,
        "stage_carryover_authorized":context_rollover_from is not None,
        "stage_state":stage,
        "source_packet_sha256":{
            "opportunity":hash_json(opportunity),
            "market_context":hash_json(market_context),
            "phase3":hash_json(phase3),
            "generation":hash_json(generation),
            "native_htf":hash_json(native_htf),
            "stage_fact":hash_json(fact),
        },
        "source_file_sha256":source_hashes,
    })
    result["receipt_id"]=hash_json(result)
    return result

__all__.append("build_stage_provenance_receipt_v1")
