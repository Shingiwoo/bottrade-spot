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
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
LIVE_ORDER_CHANGE = False

PURE_BS_MODEL = "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1"
FRESH_ROTATION_MODEL_PREFIX = "FRESH_ROTATION_TOP10_"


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
    rows: list[dict[str, Any]] = []
    for rank, raw in enumerate(top_rows, start=1):
        symbol = _symbol(raw.get("symbol"))
        if not symbol:
            continue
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
                    "structure_1h": raw.get("structure_1h"),
                    "structure_4h": raw.get("structure_4h"),
                    "reasons": list(raw.get("reasons") or []),
                },
            )
        )
    return rows


def build_registry(
    *,
    pure_snapshot: Mapping[str, Any],
    fresh_snapshot: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    pure_max_age_minutes: float = 20.0,
    fresh_max_age_minutes: float = 30.0,
) -> dict[str, Any]:
    now = _ts(evaluated_at) or datetime.now(UTC)
    pure_rows = normalize_pure_bs(pure_snapshot)
    fresh_rows = normalize_fresh_rotation(fresh_snapshot)

    pure_observed = _ts(pure_snapshot.get("observed_at"))
    fresh_meta = fresh_snapshot.get("metadata") if isinstance(fresh_snapshot.get("metadata"), Mapping) else {}
    fresh_observed = _ts(fresh_meta.get("captured_at_utc"))
    if pure_observed is None or (now - pure_observed).total_seconds() > float(pure_max_age_minutes) * 60:
        raise ValueError("PURE_BS_SOURCE_STALE")
    if fresh_observed is None or (now - fresh_observed).total_seconds() > float(fresh_max_age_minutes) * 60:
        raise ValueError("FRESH_ROTATION_SOURCE_STALE")

    prior_opps = {}
    if isinstance(prior_state, Mapping):
        for row in prior_state.get("opportunities") or []:
            if isinstance(row, Mapping) and _symbol(row.get("symbol")):
                prior_opps[_symbol(row.get("symbol"))] = dict(row)

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in [*pure_rows, *fresh_rows]:
        grouped.setdefault(row["symbol"], []).append(row)

    opportunities: list[dict[str, Any]] = []
    for symbol, source_rows in grouped.items():
        prior = prior_opps.get(symbol)
        native_first = min(_ts(r["native_first_seen_at"]) for r in source_rows)
        if prior and _ts(prior.get("first_seen_at")):
            first_seen = _ts(prior.get("first_seen_at"))
            opportunity_id = str(prior.get("opportunity_id") or _stable_id(symbol, first_seen.isoformat()))
        else:
            first_seen = native_first
            opportunity_id = _stable_id(symbol, first_seen.isoformat())

        sources = sorted({r["source"] for r in source_rows})
        source_map = {r["source"]: r for r in source_rows}
        pure = source_map.get("PURE_BS")
        fresh = source_map.get("FRESH_ROTATION")
        opportunities.append(
            {
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "side": "LONG",
                "first_seen_at": first_seen.isoformat(),
                "last_evaluated_at": now.isoformat(),
                "sources": sources,
                "source_count": len(sources),
                "source_class": (
                    "BOTH"
                    if len(sources) == 2
                    else "PURE_BS_ONLY"
                    if "PURE_BS" in sources
                    else "FRESH_ROTATION_ONLY"
                ),
                "pure_bs_selected": pure is not None,
                "pure_bs_rank": pure.get("rank") if pure else None,
                "fresh_rotation_top10": fresh is not None,
                "fresh_rotation_rank": fresh.get("rank") if fresh else None,
                "source_provenance": source_rows,
                "decision_authority": "NONE",
                "shadow_only": True,
                "strategy_mutation": False,
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "live_order_change": False,
            }
        )

    opportunities.sort(key=lambda r: (r["first_seen_at"], r["symbol"]))
    counts = {
        "pure_bs_selected": len(pure_rows),
        "fresh_rotation_top10": len(fresh_rows),
        "union": len(opportunities),
        "both": sum(r["source_class"] == "BOTH" for r in opportunities),
        "pure_bs_only": sum(r["source_class"] == "PURE_BS_ONLY" for r in opportunities),
        "fresh_rotation_only": sum(r["source_class"] == "FRESH_ROTATION_ONLY" for r in opportunities),
    }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "evaluated_at": now.isoformat(),
        "source_freshness": {
            "pure_bs_observed_at": pure_observed.isoformat(),
            "fresh_rotation_captured_at": fresh_observed.isoformat(),
            "pure_max_age_minutes": float(pure_max_age_minutes),
            "fresh_max_age_minutes": float(fresh_max_age_minutes),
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
        if old is None:
            event = "OPPORTUNITY_CREATED"
        elif old_sources != new_sources:
            event = "SOURCE_PROVENANCE_CHANGED"
        else:
            continue
        events.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "event": event,
                "observed_at": observed_at,
                "opportunity_id": row.get("opportunity_id"),
                "symbol": symbol,
                "old_sources": old_sources,
                "new_sources": new_sources,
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
]
