from __future__ import annotations

"""Post-M19 lane-bound weekly structure observation for M37, no trading authority."""

from collections import Counter
from datetime import datetime, UTC
from hashlib import sha256
from typing import Any, Mapping

from screener_v33.spot_v4.fast_conditional_1m_structure_v1 import (
    M18_MODEL, M19_MODEL, _dt, _id, _side, _source_fresh,
)
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_weekly_structure_v1

MODEL = "SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1"
MAX_SWING_PER_RUN = 2


def build_conditional_swing_1w_shadow(
    *, entry_policy_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    client: Any, evaluated_at: Any,
) -> dict[str, Any]:
    now = _dt(evaluated_at)
    output = {
        "model": MODEL, "schema_version": "1.0.0",
        "evaluated_at": now.isoformat().replace("+00:00", "Z") if now else None,
        "source_qualification_evaluated_at": qualification_state.get("evaluated_at"),
        "status": "WAIT_SOURCE", "opt_in_only": True,
        "max_requests_per_run": MAX_SWING_PER_RUN, "fetch_count": 0,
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

    for candidate in selected:
        # A broker 429 / timeout / unavailable market frame cannot interrupt
        # M19 or promote a partial WEEKLY packet. Preserve the next candidate.
        try:
            weekly = build_native_weekly_structure_v1(
                client=client, symbol=candidate["symbol"], as_of=now,
            )
        except Exception as exc:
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
    output["fetch_count"] = len(selected)
    output["status"] = "PASS_OBSERVATION_ONLY" if selected else "WAIT_NO_EXACT_SWING"
    return output


__all__ = ["MODEL", "build_conditional_swing_1w_shadow"]
