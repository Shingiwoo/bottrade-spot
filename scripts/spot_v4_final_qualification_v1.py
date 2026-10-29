from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime
import fcntl
import json
from hashlib import sha256
from math import isfinite
import os
from pathlib import Path
import time
from typing import Any, Mapping

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.final_qualification_research_v1 import (
    build_qualification_registry,
    classify_qualification_changes,
)
from screener_v33.spot_v4.native_htf_structure_v1 import (
    _timeframe_snapshot,
    build_native_weekly_structure_v1,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_ENTRY_STATE = APP_ROOT / "research" / "spot_v4_final_entry_policy_v1" / "latest.json"
DEFAULT_MARKET_STATE = APP_ROOT / "research" / "spot_v4_unified_market_context_v1" / "latest.json"
DEFAULT_EVIDENCE_STATE = APP_ROOT / "research" / "spot_v4_final_qualification_inputs_v1" / "latest.json"
DEFAULT_OWNER_STATE = APP_ROOT / "paper" / "latest_states.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1"


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _read_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return _read_json(path)


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _append_events(path: Path, events: list[dict[str, Any]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


@contextmanager
def _exclusive_state_lock(state_root: Path):
    state_root.mkdir(parents=True, exist_ok=True)
    lock_path = state_root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _liquidity_for_entryable(
    entry_state: dict[str, Any],
    client: BinancePublicClient,
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    observed_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    for row in entry_state.get("contexts") or []:
        if not isinstance(row, dict):
            continue
        if row.get("entry_policy_status") != "ENTRYABLE_RESEARCH_CANDIDATE":
            continue
        symbol = str(row.get("symbol") or "")
        if not symbol:
            continue
        try:
            ticker = client.get_ticker(symbol)
            result[symbol] = {
                "observed_at": observed_at,
                "exchange_status": ticker.get("exchange_status"),
                "is_spot_trading_allowed": ticker.get("is_spot_trading_allowed"),
                "bid_price": ticker.get("bidPrice"),
                "ask_price": ticker.get("askPrice"),
                "bid_qty": ticker.get("bidQty"),
                "ask_qty": ticker.get("askQty"),
                "quote_volume_24h": ticker.get("quoteVolume"),
                "source": "BINANCE_SPOT_PUBLIC_TICKER_24HR_PLUS_EXCHANGE_INFO",
            }
        except Exception as exc:
            result[symbol] = {
                "observed_at": observed_at,
                "error": f"{type(exc).__name__}:{exc}",
                "source": "BINANCE_SPOT_PUBLIC_TICKER_24HR_PLUS_EXCHANGE_INFO",
            }
    return result


def _p2a_qualification_gate_diagnostics(registry: dict[str, Any]) -> dict[str, Any]:
    """Describe existing Phase-6 qualification blockers; never decide or promote.

    Only reads the already-built native BS P6 registry. The fields are
    operational telemetry, not inputs to qualification/READY/target engines.
    """
    if (not isinstance(registry, dict)
        or registry.get("model") != "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
        or registry.get("decision_authority") != "RESEARCH_ONLY"
        or registry.get("execution_effect") != "NONE"
        or registry.get("shadow_only") is not True
        or registry.get("ready_mutation") is not False
        or registry.get("paper_mutation") is not False
        or registry.get("live_order_change") is not False
        or not isinstance(registry.get("contexts"), list)):
        return {
            "status": "SOURCE_UNVERIFIED",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    from collections import Counter

    entryable = [
        row for row in registry["contexts"]
        if isinstance(row, dict)
        and row.get("entry_policy_status") == "ENTRYABLE_RESEARCH_CANDIDATE"
    ]
    statuses: Counter[str] = Counter()
    blockers: Counter[str] = Counter()
    cases: list[dict[str, Any]] = []
    for row in entryable:
        status = row.get("qualification_status")
        status_label = status if isinstance(status, str) and status else "UNKNOWN"
        statuses[status_label] += 1
        codes = row.get("reason_codes")
        safe_codes = sorted({
            code for code in codes
            if isinstance(code, str) and code
        }) if isinstance(codes, list) else []
        if not safe_codes:
            safe_codes = ["REASON_NOT_RECORDED"]
        if row.get("qualification_pass") is not True:
            blockers.update(safe_codes)
        cases.append({
            "symbol": row.get("symbol") if isinstance(row.get("symbol"), str) else None,
            "opportunity_id": row.get("opportunity_id") if isinstance(row.get("opportunity_id"), str) else None,
            "generation_id": row.get("generation_id") if isinstance(row.get("generation_id"), str) else None,
            "qualification_status": status_label,
            "qualification_pass": row.get("qualification_pass") is True,
            "reason_codes": safe_codes,
            "approved_structural_risk_present": (
                row.get("selected_structural_risk_pct") is not None
                and row.get("candidate_invalidation") is not None
                and row.get("risk_policy") is not None
            ),
        })
    cases.sort(key=lambda row: (
        row["symbol"] or "", row["opportunity_id"] or "",
        row["generation_id"] or ""
    ))
    return {
        "status": "PASS_RESEARCH_GATE_DIAGNOSTICS",
        "source_model": registry["model"],
        "source_evaluated_at": registry.get("evaluated_at"),
        "entryable_research_count": len(entryable),
        "entryable_qualified_count": sum(x["qualification_pass"] for x in cases),
        "entryable_blocked_count": sum(not x["qualification_pass"] for x in cases),
        "entryable_without_approved_structural_risk_count": sum(
            not x["approved_structural_risk_present"] for x in cases
        ),
        "entryable_by_qualification_status": dict(sorted(statuses.items())),
        "blocked_reason_code_counts": dict(sorted(blockers.items())),
        "entryable_source_cases": cases,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "trade_ranking": None,
        "promotion_allowed": False,
    }



# Existing M19-owned optional timeframe observations. No separate runtime module/state owner.
FAST_1M_MODEL = "SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1"
FAST_1M_SCHEMA_VERSION = "1.0.0"
M18_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
M19_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
MAX_CANDIDATES = 2
KLINE_LIMIT = 80
MIN_CLOSED_BARS = 40
MAX_SOURCE_AGE_SECONDS = 300
MAX_CLOSED_1M_AGE_SECONDS = 120
NEAR_ENTRY_MAX_DEVIATION_PCT = 1.25
# UDS timeout is 12s; 2 FAST + 1 SWING caps optional broker wait at 36s.
MAX_COMBINED_CONDITIONAL_REQUESTS = 3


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
        "model": FAST_1M_MODEL,
        "schema_version": FAST_1M_SCHEMA_VERSION,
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


SWING_1W_MODEL = "SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1"
MAX_SWING_PER_RUN = 1


def build_conditional_swing_1w_shadow(
    *, entry_policy_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    client: Any, evaluated_at: Any,
    qualification_evidence_state: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    now = _dt(evaluated_at)
    output = {
        "model": SWING_1W_MODEL, "schema_version": "1.0.0",
        "evaluated_at": now.isoformat().replace("+00:00", "Z") if now else None,
        "source_qualification_evaluated_at": qualification_state.get("evaluated_at"),
        "status": "WAIT_SOURCE", "opt_in_only": True,
        "max_requests_per_run": MAX_SWING_PER_RUN, "fetch_count": 0,
        "reused_from_qin_count": 0,
        "contexts": [], "skip_reasons": {},
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False, "m19_qualification_recalculated": False,
        "m21_ready_mutated": False,
    }
    reasons: Counter[str] = Counter()
    if now is None:
        output["status"] = "WAIT_EVALUATED_AT"
        return output
    if (entry_policy_state.get("model") != M18_MODEL
            or qualification_state.get("model") != M19_MODEL
            or not _source_fresh(entry_policy_state, now)
            or not _source_fresh(qualification_state, now)
            or entry_policy_state.get("execution_effect") != "NONE"
            or qualification_state.get("execution_effect") != "NONE"
            or entry_policy_state.get("ready_mutation") is not False
            or qualification_state.get("ready_mutation") is not False):
        output["status"] = "WAIT_UPSTREAM_IDENTITY_OR_FRESHNESS"
        return output

    policies: dict[str, Mapping[str, Any]] = {}
    duplicates: set[str] = set()
    for p in entry_policy_state.get("contexts") or []:
        if not isinstance(p, Mapping):
            continue
        oid = str(p.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in policies:
            duplicates.add(oid)
        policies[oid] = p

    selected = []
    seen_ids: set[str] = set()
    symbols: set[str] = set()
    for q in qualification_state.get("contexts") or []:
        if not isinstance(q, Mapping):
            continue
        oid, gid, mcid, sym = _id(q)
        if not all((oid, gid, mcid, sym)) or oid in seen_ids:
            reasons["IDENTITY_MISSING_OR_DUPLICATE"] += 1
            continue
        seen_ids.add(oid)
        if str(q.get("lane") or "").upper() != "SWING" or _side(q.get("side")) != "LONG":
            reasons["NOT_EXACT_SWING_LONG"] += 1
            continue
        p = policies.get(oid)
        if oid in duplicates or not isinstance(p, Mapping):
            reasons["M18_MISSING_OR_DUPLICATE"] += 1
            continue
        if (
            _id(p) != (oid, gid, mcid, sym)
            or not p.get("entry_policy_id")
            or p.get("entry_policy_id") != q.get("entry_policy_id")
            or p.get("generation_seq") != q.get("generation_seq")
            or _side(p.get("side")) != "LONG"
            or p.get("entry_policy_status") != "ENTRYABLE_RESEARCH_CANDIDATE"
            or str(q.get("entry_policy_status")) != "ENTRYABLE_RESEARCH_CANDIDATE"
            or not _source_fresh(p, now)
            or not _source_fresh(q, now)
        ):
            reasons["EXACT_M18_M19_MISMATCH"] += 1
            continue
        if sym in symbols:
            reasons["DUPLICATE_SYMBOL_NO_REBIND"] += 1
            continue
        if len(selected) >= MAX_SWING_PER_RUN:
            reasons["CAP_NOT_FETCHED"] += 1
            continue
        symbols.add(sym)
        selected.append({
            "symbol": sym, "opportunity_id": oid, "generation_id": gid,
            "market_context_id": mcid, "generation_seq": q.get("generation_seq"),
            "entry_policy_id": q.get("entry_policy_id"),
            "qualification_id": q.get("qualification_id"), "lane": "SWING",
            "qualification_status": q.get("qualification_status"),
            "qualification_pass": q.get("qualification_pass") is True,
        })

    # With the existing QIN upstream state wired, M19 NEVER performs a second
    # 1W request. Exact identity mismatch, stale evidence or missing packet
    # stays WAIT, not a fallback network fetch or symbol-only rebinding.
    qin = qualification_evidence_state
    qin_weekly = qin.get("conditional_swing_1w") if isinstance(qin, Mapping) else None
    qin_fresh = (
        isinstance(qin, Mapping)
        and qin.get("model") == "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"
        and qin.get("execution_effect") == "NONE"
        and qin.get("ready_mutation") is False
        and _source_fresh(qin, now)
        and isinstance(qin_weekly, Mapping)
        and qin_weekly.get("model") == SWING_1W_MODEL
        and qin_weekly.get("source_evidence_evaluated_at") == qin.get("evaluated_at")
        and qin_weekly.get("fetch_count") in (0, 1)
        and len(qin_weekly.get("contexts") or []) <= 1
        and qin_weekly.get("execution_effect") == "NONE"
        and qin_weekly.get("decision_authority") == "NONE"
        and qin_weekly.get("ready_mutation") is False
        and qin_weekly.get("paper_mutation") is False
        and qin_weekly.get("be_mutation") is False
        and qin_weekly.get("live_order_change") is False
    )
    for candidate in selected:
        weekly = {}
        if qin is not None:
            weekly = {
                "status": "WAIT_QIN_1W_MISSING_OR_STALE",
                "available": False, "causal_boundary_verified": False,
            }
            if qin_fresh:
                records = qin_weekly.get("contexts") or []
                exact = [
                    r for r in records if isinstance(r, Mapping)
                    and all(r.get(k) == candidate.get(k) for k in (
                        "symbol", "opportunity_id", "generation_id",
                        "market_context_id", "entry_policy_id", "generation_seq",
                    ))
                ]
                exact_qin = [
                    r for r in (qin.get("contexts") or [])
                    if isinstance(r, Mapping)
                    and all(r.get(k) == candidate.get(k) for k in (
                        "symbol", "opportunity_id", "generation_id",
                        "market_context_id", "entry_policy_id", "generation_seq",
                    ))
                    and r.get("lane") == "SWING"
                    and r.get("causal_identity_verified") is True
                ]
                if len(exact) == 1 and len(exact_qin) == 1:
                    row = exact[0]
                    src_asof = _dt(row.get("source_evidence_as_of"))
                    packet = row.get("weekly")
                    cutoff = _dt(packet.get("closed_bar_cutoff")) if isinstance(packet, Mapping) else None
                    source_valid = src_asof is not None and src_asof <= now
                    positive_valid = (
                        isinstance(packet, Mapping)
                        and packet.get("status") == "PASS"
                        and packet.get("model") == "SPOT_V4_NATIVE_WEEKLY_STRUCTURE_V1"
                        and packet.get("symbol") == candidate["symbol"]
                        and packet.get("timeframe") == "1w"
                        and packet.get("available") is True
                        and packet.get("causal_boundary_verified") is True
                        and cutoff is not None and cutoff <= src_asof
                    ) if source_valid else False
                    negative_valid = (
                        isinstance(packet, Mapping)
                        and str(packet.get("status") or "").startswith("WAIT_")
                        and packet.get("available") is False
                        and packet.get("causal_boundary_verified") is False
                        and (cutoff is None or cutoff <= src_asof)
                    ) if source_valid else False
                    if positive_valid or negative_valid:
                        weekly = dict(packet)
                        alignment = row.get("reference_timeframe_alignment_v1")
                        if (isinstance(alignment, Mapping)
                                and alignment.get("decision_authority") == "NONE"
                                and alignment.get("execution_effect") == "NONE"
                                and alignment.get("ready_mutation") is False
                                and alignment.get("paper_mutation") is False
                                and alignment.get("be_mutation") is False
                                and alignment.get("live_order_change") is False
                                and alignment.get("canonical_entry_authority") is False):
                            weekly["reference_timeframe_alignment_v1"] = dict(alignment)
                        output["reused_from_qin_count"] += 1
                    else:
                        weekly["status"] = "WAIT_QIN_1W_CAUSAL_INTEGRITY"
                else:
                    weekly["status"] = "WAIT_QIN_1W_EXACT_IDENTITY"
        else:
            # Legacy direct-call testing path without an upstream QIN binding.
            # Unified BS always supplies an explicit QIN state (or empty state).
            try:
                weekly = build_native_weekly_structure_v1(
                    client=client, symbol=candidate["symbol"], as_of=now,
                )
                output["fetch_count"] += 1
            except Exception as exc:
                output["fetch_count"] += 1
                weekly = {
                    "status": "WAIT_WEEKLY_BROKER_FAILURE",
                    "available": False,
                    "causal_boundary_verified": False,
                    "error_type": type(exc).__name__,
                }
        success = (
            weekly.get("available") is True
            and weekly.get("causal_boundary_verified") is True
            and weekly.get("status") == "PASS"
            and weekly.get("timeframe") == "1w"
            and _dt(weekly.get("closed_bar_cutoff")) is not None
            and _dt(weekly.get("closed_bar_cutoff")) <= now
        )
        output["contexts"].append({
            **candidate, "timeframe": "1w",
            "status": "EXACT_1W_OBSERVATION" if success else str(weekly.get("status")),
            "available": success,
            "closed_bar_cutoff": weekly.get("closed_bar_cutoff"),
            "causal_boundary_verified": success,
            "structure": weekly.get("structure") if success else None,
            "support_resistance": weekly.get("support_demand") if success else None,
            "reference_timeframe_alignment_v1": weekly.get(
                "reference_timeframe_alignment_v1"
            ) if success else None,
            "event_id": (
                "SW1-" + sha256((
                    "|".join((candidate["opportunity_id"], candidate["generation_id"],
                              candidate["market_context_id"], str(weekly.get("closed_bar_cutoff"))))
                ).encode()).hexdigest()[:20]
                if success else None
            ),
            "decision_authority": "NONE", "execution_effect": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "telegram_mutation": False, "be_mutation": False,
            "live_order_change": False,
        })
    output["skip_reasons"] = dict(sorted(reasons.items()))
    output["status"] = "PASS_OBSERVATION_ONLY" if selected else "WAIT_NO_EXACT_SWING"
    return output


def _swing_1w_observation_events(packet: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """Archive exact shadow-only weekly packets in M19's existing event journal.

    No qualification status, lane owner, READY, or order authority is derived here.
    A no-candidate cycle emits no event to avoid growing the journal with noise.
    """
    if not isinstance(packet, Mapping) or (
        packet.get("model") != SWING_1W_MODEL
        or packet.get("status") != "PASS_OBSERVATION_ONLY"
        or packet.get("decision_authority") != "NONE"
        or packet.get("execution_effect") != "NONE"
        or any(packet.get(key) is not False for key in (
            "ready_mutation", "paper_mutation", "telegram_mutation",
            "be_mutation", "live_order_change", "m19_qualification_recalculated",
            "m21_ready_mutated",
        ))
    ):
        return []
    as_of = _dt(packet.get("evaluated_at"))
    if as_of is None:
        return []
    observations: list[dict[str, Any]] = []
    for row in (packet.get("contexts") or [])[:MAX_SWING_PER_RUN]:
        if (not isinstance(row, Mapping) or row.get("lane") != "SWING"
                or row.get("timeframe") != "1w"):
            continue
        keys = ("opportunity_id", "generation_id", "market_context_id",
                "entry_policy_id", "qualification_id", "symbol")
        if any(not isinstance(row.get(key), str) or not row.get(key) for key in keys):
            continue
        status = str(row.get("status") or "")
        if status != "EXACT_1W_OBSERVATION" and not status.startswith("WAIT_"):
            continue
        cutoff = _dt(row.get("closed_bar_cutoff"))
        verified = (
            status == "EXACT_1W_OBSERVATION"
            and row.get("available") is True
            and row.get("causal_boundary_verified") is True
            and cutoff is not None and cutoff <= as_of
            and isinstance(row.get("structure"), Mapping)
            and isinstance(row.get("event_id"), str)
            and row["event_id"].startswith("SW1-")
        )
        # Never persist an invalid claimed PASS as positive closed-candle evidence.
        if status == "EXACT_1W_OBSERVATION" and not verified:
            status = "WAIT_OBSERVATION_INTEGRITY"
        observations.append({
            "model": SWING_1W_MODEL, "schema_version": "1.0.0",
            "event": "SWING_1W_SHADOW_OBSERVATION",
            "evaluated_at": packet["evaluated_at"],
            **{key: row[key] for key in keys},
            "generation_seq": row.get("generation_seq"),
            "lane": "SWING",
            "qualification_status": row.get("qualification_status"),
            "qualification_pass": row.get("qualification_pass") is True,
            "status": status,
            "timeframe": "1w",
            "event_id": row.get("event_id") if verified else None,
            "closed_bar_cutoff": row.get("closed_bar_cutoff") if verified else None,
            "causal_boundary_verified": verified,
            "structure": dict(row["structure"]) if verified else None,
            "support_resistance": row.get("support_resistance") if verified else None,
            "reference_timeframe_alignment_v1": (
                row.get("reference_timeframe_alignment_v1") if verified else None
            ),
            "decision_authority": "NONE", "execution_effect": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "telegram_mutation": False, "be_mutation": False,
            "live_order_change": False,
        })
    return observations


def _run_once(args) -> int:
    started = time.monotonic()
    latest_path = args.state_root / "latest.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"

    prior = _read_optional(latest_path)
    entry_state = _read_json(args.entry_state)
    market_state = _read_json(args.market_state)
    evidence_state = _read_optional(args.evidence_state)
    owner_state = _read_optional(args.owner_state) or {}

    client = BinancePublicClient()
    liquidity = _liquidity_for_entryable(entry_state, client)

    current = build_qualification_registry(
        entry_policy_state=entry_state,
        market_context_state=market_state,
        qualification_evidence_state=evidence_state,
        liquidity_by_symbol=liquidity,
        owner_state=owner_state,
        prior_state=prior,
        upstream_max_age_minutes=args.upstream_max_age_min,
        evidence_max_age_minutes=args.evidence_max_age_min,
    )
    conditional_timeframe_observations: dict[str, Any] = {}
    if getattr(args, "fast_1m_shadow", False):
        try:
            conditional_timeframe_observations["fast_1m"] = build_conditional_fast_1m_shadow(
                entry_policy_state=entry_state,
                qualification_state=current,
                client=client,
                evaluated_at=current["evaluated_at"],
            )
        except Exception as exc:
            conditional_timeframe_observations["fast_1m"] = {
                "model": FAST_1M_MODEL,
                "schema_version": FAST_1M_SCHEMA_VERSION,
                "evaluated_at": current.get("evaluated_at"),
                "source_qualification_evaluated_at": current.get("evaluated_at"),
                "status": "WAIT_OBSERVER_ERROR",
                "error_type": type(exc).__name__,
                "contexts": [],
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
    if getattr(args, "swing_1w_shadow", False):
        try:
            conditional_timeframe_observations["swing_1w"] = build_conditional_swing_1w_shadow(
                entry_policy_state=entry_state,
                qualification_state=current,
                client=client,
                evaluated_at=current["evaluated_at"],
                qualification_evidence_state=(
                    evidence_state if isinstance(evidence_state, Mapping) else {}
                ),
            )
        except Exception as exc:
            conditional_timeframe_observations["swing_1w"] = {
                "model": SWING_1W_MODEL,
                "schema_version": "1.0.0",
                "evaluated_at": current.get("evaluated_at"),
                "source_qualification_evaluated_at": current.get("evaluated_at"),
                "status": "WAIT_OBSERVER_ERROR",
                "error_type": type(exc).__name__,
                "contexts": [],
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
    if conditional_timeframe_observations:
        current["conditional_timeframe_observations"] = conditional_timeframe_observations

    events = classify_qualification_changes(prior, current)
    _atomic_json(latest_path, current)
    # Keep the qualification event count/semantics unchanged. Archive the
    # existing 1W shadow packet only after M19 has completed its normal decision.
    # No candidate or disabled observer => no additional journal entry.
    swing_observation_events = _swing_1w_observation_events(
        conditional_timeframe_observations.get("swing_1w")
    )
    _append_events(events_path, events + swing_observation_events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "activation_watermark": current["activation_watermark"],
        "counts": current["counts"],
        "events_emitted": len(events),
        "p2a_qualification_gate_diagnostics": _p2a_qualification_gate_diagnostics(current),
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "identity_strategy_join": "OPTIONAL_RESEARCH_ANNOTATION_EXACT_IDENTITY_ONLY",
        "research_sector_decision_dependency": "FORBIDDEN_UNTIL_EXPLICIT_CANONICAL_PROMOTION",
        "symbol_only_strategy_join": "FORBIDDEN",
        "minimum_room_pct": 4.0,
        "exchange_order_filters": "DEFER_TO_BE",
        "targets_exit": "DEFER_PHASE7",
        "canonical_ready": "DEFER_PHASE8",
        "decision_authority": "RESEARCH_ONLY",
        "execution_effect": "NONE",
        "shadow_only": True,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "target_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if conditional_timeframe_observations:
        summary["conditional_timeframe_observations"] = {
            name: {
                "status": packet.get("status"),
                "fetch_count": packet.get("fetch_count", 0),
                "contexts": len(packet.get("contexts") or []),
                "decision_authority": "NONE",
            }
            for name, packet in conditional_timeframe_observations.items()
        }
    _atomic_json(summary_path, summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--entry-state", type=Path, default=DEFAULT_ENTRY_STATE)
    parser.add_argument("--market-state", type=Path, default=DEFAULT_MARKET_STATE)
    parser.add_argument("--evidence-state", type=Path, default=DEFAULT_EVIDENCE_STATE)
    parser.add_argument("--owner-state", type=Path, default=DEFAULT_OWNER_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    parser.add_argument("--evidence-max-age-min", type=float, default=15.0)
    parser.add_argument(
        "--fast-1m-shadow", action="store_true", default=False,
        help="Opt-in closed-1m FAST observation inside the existing M19 packet",
    )
    parser.add_argument(
        "--swing-1w-shadow", action="store_true", default=False,
        help="Opt-in closed-1W SWING observation inside the existing M19 packet",
    )
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
