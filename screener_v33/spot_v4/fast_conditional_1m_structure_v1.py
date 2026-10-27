from __future__ import annotations

"""Bounded closed-1m FAST entry timing observation after canonical M18/M19.

This is a non-authoritative post-qualification sidecar: it cannot change M19,
M21, Primary-4, Telegram, PAPER, BE, or LIVE orders. It must be explicitly
opted into by its owner; no broad one-minute scanning is performed.
"""

from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
from math import isfinite
from typing import Any, Mapping

from screener_v33.spot_v4.native_htf_structure_v1 import _timeframe_snapshot

MODEL = "SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1"
SCHEMA_VERSION = "1.0.0"
M18_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
M19_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
MAX_CANDIDATES = 3
KLINE_LIMIT = 80
MIN_CLOSED_BARS = 40
MAX_SOURCE_AGE_SECONDS = 300
MAX_CLOSED_1M_AGE_SECONDS = 120
NEAR_ENTRY_MAX_DEVIATION_PCT = 1.25


def _dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif value:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    else:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _number(value: Any) -> float | None:
    try:
        result = float(value)
    except (ValueError, TypeError):
        return None
    return result if isfinite(result) else None


def _id(row: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(row.get("opportunity_id") or ""),
        str(row.get("generation_id") or ""),
        str(row.get("market_context_id") or ""),
        str(row.get("symbol") or "").upper().strip(),
    )


def _source_fresh(state: Mapping[str, Any], now: datetime) -> bool:
    stamp = _dt(state.get("evaluated_at"))
    return bool(stamp and 0 <= (now - stamp).total_seconds() <= MAX_SOURCE_AGE_SECONDS)


def _side(value: Any) -> str:
    side = str(value or "").upper()
    return "LONG" if side == "BUY" else side


def _shortlist(
    *,
    entry_policy_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    now: datetime,
) -> tuple[list[dict[str, Any]], Counter[str]]:
    skipped: Counter[str] = Counter()
    if (entry_policy_state.get("model") != M18_MODEL
            or qualification_state.get("model") != M19_MODEL):
        skipped["UPSTREAM_MODEL_MISMATCH"] += 1
        return [], skipped
    if not (_source_fresh(entry_policy_state, now)
            and _source_fresh(qualification_state, now)):
        skipped["UPSTREAM_STALE_OR_FUTURE"] += 1
        return [], skipped
    if (entry_policy_state.get("execution_effect") != "NONE"
            or qualification_state.get("execution_effect") != "NONE"
            or entry_policy_state.get("ready_mutation") is not False
            or qualification_state.get("ready_mutation") is not False):
        skipped["UPSTREAM_AUTHORITY_MISMATCH"] += 1
        return [], skipped

    policies: dict[str, Mapping[str, Any]] = {}
    duplicate_policies: set[str] = set()
    for raw in entry_policy_state.get("contexts") or []:
        if not isinstance(raw, Mapping):
            continue
        oid = str(raw.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in policies:
            duplicate_policies.add(oid)
        policies[oid] = raw

    candidates: list[dict[str, Any]] = []
    seen_qualifications: set[str] = set()
    for row in qualification_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid, gid, mcid, symbol = _id(row)
        if not all((oid, gid, mcid, symbol)) or oid in seen_qualifications:
            skipped["IDENTITY_MISSING_OR_DUPLICATE"] += 1
            continue
        seen_qualifications.add(oid)
        if str(row.get("lane") or "").upper() != "FAST" or _side(row.get("side")) != "LONG":
            skipped["NOT_FAST_SPOT_LONG"] += 1
            continue
        status = str(row.get("qualification_status") or "")
        if status not in {"QUALIFIED_RESEARCH_CANDIDATE", "WAIT_EXECUTION_READINESS"}:
            skipped["NOT_NEAR_QUALIFICATION"] += 1
            continue
        if (status == "QUALIFIED_RESEARCH_CANDIDATE") != (row.get("qualification_pass") is True):
            skipped["QUALIFICATION_CONTRADICTION"] += 1
            continue
        if str(row.get("entry_policy_status") or "") != "ENTRYABLE_RESEARCH_CANDIDATE":
            skipped["M18_NOT_ENTRYABLE"] += 1
            continue
        p = policies.get(oid)
        if oid in duplicate_policies or not isinstance(p, Mapping):
            skipped["M18_MISSING_OR_DUPLICATE"] += 1
            continue
        if (_id(p) != (oid, gid, mcid, symbol)
                or str(p.get("entry_policy_id") or "") != str(row.get("entry_policy_id") or "")
                or not p.get("entry_policy_id")
                or p.get("generation_seq") != row.get("generation_seq")
                or _side(p.get("side")) != "LONG"
                or p.get("entry_policy_status") != "ENTRYABLE_RESEARCH_CANDIDATE"):
            skipped["EXACT_M18_M19_IDENTITY_MISMATCH"] += 1
            continue
        if not (_source_fresh(p, now) and _source_fresh(row, now)):
            skipped["ROW_STALE_OR_FUTURE"] += 1
            continue
        anti = row.get("anti_chase") if isinstance(row.get("anti_chase"), Mapping) else {}
        if str(anti.get("state") or "").upper() in {
            "CHASE", "CHASE_PREMIUM_WITHOUT_REBASE", "DO_NOT_CHASE", "INVALID",
        }:
            skipped["ANTI_CHASE_BLOCK"] += 1
            continue
        observed = _number(p.get("entry_reference_observed"))
        frozen = _number(p.get("candidate_entry_reference"))
        if observed is None or frozen is None or frozen <= 0 or observed <= 0:
            skipped["NEAR_ENTRY_GEOMETRY_MISSING"] += 1
            continue
        deviation = abs(observed / frozen - 1.0) * 100.0
        if deviation > NEAR_ENTRY_MAX_DEVIATION_PCT:
            skipped["FAR_FROM_FROZEN_ENTRY"] += 1
            continue
        candidates.append({
            "opportunity_id": oid,
            "generation_id": gid,
            "market_context_id": mcid,
            "symbol": symbol,
            "generation_seq": row.get("generation_seq"),
            "lane": "FAST",
            "entry_policy_id": p.get("entry_policy_id"),
            "qualification_id": row.get("qualification_id"),
            "qualification_status": status,
            "qualification_pass": row.get("qualification_pass") is True,
            "entry_reference": frozen,
            "observed_reference": observed,
            "deviation_pct": round(deviation, 6),
        })
    candidates.sort(key=lambda r: (
        not r["qualification_pass"],
        r["deviation_pct"],
        r["symbol"],
        r["opportunity_id"],
    ))
    selected: list[dict[str, Any]] = []
    symbols: set[str] = set()
    for row in candidates:
        if row["symbol"] in symbols:
            skipped["DUPLICATE_SYMBOL_DROPPED_NO_REBIND"] += 1
            continue
        if len(selected) >= MAX_CANDIDATES:
            skipped["CAP_NOT_FETCHED"] += 1
            continue
        symbols.add(row["symbol"])
        selected.append(row)
    return selected, skipped


def _observe_one(*, client: Any, candidate: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    result = {
        **dict(candidate),
        "timeframe": "1m",
        "status": "WAIT_CLOSED_1M",
        "trigger_observed": False,
        "closed_bar_cutoff": None,
        "causal_boundary_verified": False,
        "structure": None,
        "support_resistance": None,
        "event_id": None,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    try:
        import pandas as pd

        frame = client.get_klines(
            str(candidate["symbol"]), "1m", KLINE_LIMIT, as_of=pd.Timestamp(now)
        )
    except Exception as exc:
        result["status"] = "WAIT_1M_FETCH_ERROR"
        result["error_type"] = type(exc).__name__
        return result
    if (frame is None or getattr(frame, "empty", True)
            or len(frame) < MIN_CLOSED_BARS
            or any(col not in frame for col in ("open", "high", "low", "close", "volume", "close_time"))):
        result["status"] = "WAIT_1M_CLOSED_BARS"
        return result
    stamps = [_dt(v.to_pydatetime() if hasattr(v, "to_pydatetime") else v)
              for v in frame["close_time"]]
    if any(v is None for v in stamps) or any(a >= b for a, b in zip(stamps, stamps[1:])):
        result["status"] = "WAIT_1M_CAUSAL_CHRONOLOGY"
        return result
    cutoff = stamps[-1]
    if cutoff > now:
        result["status"] = "WAIT_1M_UNCLOSED_FUTURE_BAR"
        return result
    if not 0 <= (now - cutoff).total_seconds() <= MAX_CLOSED_1M_AGE_SECONDS:
        result["status"] = "WAIT_1M_STALE_CLOSED_BAR"
        return result
    close = _number(frame["close"].iloc[-1])
    highs = [_number(v) for v in frame["high"].iloc[-6:-1]]
    lows = [_number(v) for v in frame["low"].iloc[-5:]]
    if close is None or close <= 0 or any(v is None or v <= 0 for v in highs + lows):
        result["status"] = "WAIT_1M_INVALID_OHLC"
        return result
    try:
        snapshot = _timeframe_snapshot(
            frame, timeframe="1m", left=3, right=2,
            as_of=now, include_pattern_evidence=False,
        )
    except Exception as exc:
        result["status"] = "WAIT_1M_STRUCTURE_ERROR"
        result["error_type"] = type(exc).__name__
        return result
    if (snapshot.get("status") != "PASS"
            or snapshot.get("available") is not True
            or snapshot.get("causal_boundary_verified") is not True
            or _dt(snapshot.get("closed_bar_cutoff")) != cutoff):
        result["status"] = "WAIT_1M_STRUCTURE_UNVERIFIED"
        return result
    structure = snapshot.get("structure") if isinstance(snapshot.get("structure"), Mapping) else {}
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    breakout = close > max(highs)
    result.update({
        "status": "CLOSED_1M_BREAKOUT_OBSERVED" if breakout else "WAIT_1M_MICRO_BREAKOUT",
        "trigger_observed": breakout,
        "closed_bar_cutoff": _iso(cutoff),
        "causal_boundary_verified": True,
        "latest_closed_1m_price": close,
        "prior_5_closed_1m_high": max(highs),
        "last_1m_event_kind": event.get("kind"),
        "last_1m_event_direction": event.get("direction"),
        "structure": {
            "latest_high_label": structure.get("latest_high_label"),
            "latest_low_label": structure.get("latest_low_label"),
            "bias": structure.get("bias"),
            "last_event": dict(event),
        },
        "support_resistance": {
            "available": (snapshot.get("support_demand") or {}).get("available"),
            "causal_boundary_verified": (snapshot.get("support_demand") or {}).get("causal_boundary_verified"),
        },
        "event_id": "FM1-" + sha256(
            ("|".join((str(candidate["opportunity_id"]), str(candidate["generation_id"]),
                       str(candidate["market_context_id"]), _iso(cutoff)))).encode()
        ).hexdigest()[:20],
    })
    return result


def build_conditional_fast_1m_shadow(
    *,
    entry_policy_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    client: Any,
    evaluated_at: Any,
) -> dict[str, Any]:
    """Read-only post-M19 sidecar; never feed its observations back to M19."""
    now = _dt(evaluated_at)
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now) if now else None,
        "source_qualification_evaluated_at": qualification_state.get("evaluated_at"),
        "status": "WAIT_SOURCE",
        "opt_in_only": True,
        "max_requests_per_run": MAX_CANDIDATES,
        "fetch_count": 0,
        "contexts": [],
        "skip_reasons": {},
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "m19_qualification_recalculated": False,
        "m21_ready_mutated": False,
    }
    if now is None:
        base["status"] = "WAIT_EVALUATED_AT"
        return base
    shortlist, skipped = _shortlist(
        entry_policy_state=entry_policy_state,
        qualification_state=qualification_state,
        now=now,
    )
    base["skip_reasons"] = dict(sorted(skipped.items()))
    if not shortlist:
        base["status"] = "WAIT_NO_EXACT_NEAR_ENTRY_FAST"
        return base
    base["contexts"] = [
        _observe_one(client=client, candidate=row, now=now) for row in shortlist
    ]
    base["fetch_count"] = len(shortlist)
    base["status"] = "PASS_OBSERVATION_ONLY"
    return base


__all__ = ["MODEL", "MAX_CANDIDATES", "build_conditional_fast_1m_shadow"]
