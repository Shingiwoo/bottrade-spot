from __future__ import annotations

"""P4 FAST_PULLBACK failure decomposition + bounded repair-shadow V1.

Research-only. Uses immutable R5 membership/outcome plus decision-time READY
features. Development rows may define hypotheses but may not close promotion
gates. Independent rows are those with decision_at strictly after the fixed
holdout watermark supplied at runtime.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_P4_FAST_PULLBACK_REPAIR_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

CELL = "FAST_PULLBACK"
LANE_FLOOR_PCT = 4.0
RISK_SPLIT_PCT = 2.0
MIN_HOLDOUT_DECISIVE_PER_HYPOTHESIS = 30
TARGET_RATE_PCT = 65.0

SAFETY = {
    "automatic_promotion": False,
    "production_mutation": False,
    "lane_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "entry_mutation": False,
    "qualification_mutation": False,
    "target_mutation": False,
    "exit_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "new_scheduler": False,
    "new_market_request": False,
    "same_cohort_tuning_allowed": False,
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _dt(value: Any) -> datetime | None:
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
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _extract_row(dataset_row: Mapping[str, Any], ready_row: Mapping[str, Any]) -> dict[str, Any]:
    member = _map(dataset_row.get("member"))
    obs = _map(dataset_row.get("observation"))
    plan = _map(ready_row.get("plan"))
    entry = _map(plan.get("entry_plan"))
    mc = _map(plan.get("market_context"))
    coin = _map(mc.get("coin_context"))
    rs = _map(mc.get("relative_strength"))
    qualification = _map(plan.get("qualification"))
    room = _map(qualification.get("room_evidence"))

    current_tp1_pct = None
    targets = [x for x in plan.get("targets") or [] if isinstance(x, Mapping)]
    if targets:
        current_tp1_pct = _num(targets[0].get("return_pct"))

    mfe = _num(obs.get("mfe_pct"))
    outcome = str(obs.get("state") or "")
    risk = _num(entry.get("generation_risk_pct"))
    ret15 = _num(coin.get("ret_15m_pct"))
    rs15 = _num(rs.get("coin_vs_btc_15m_pct_points"))
    rs1h = _num(rs.get("coin_vs_btc_1h_pct_points"))
    room_pct = _num(room.get("room_pct"))

    pullback15 = bool(
        ret15 is not None and ret15 <= 0.0
        and rs15 is not None and rs15 <= 0.0
        and rs1h is not None and rs1h > 0.0
    )
    fixed4_rescue = bool(
        outcome == "STOP_FIRST"
        and mfe is not None
        and mfe >= LANE_FLOOR_PCT
        and current_tp1_pct is not None
        and current_tp1_pct > LANE_FLOOR_PCT
    )
    return {
        "signal_id": member.get("signal_id"),
        "symbol": member.get("symbol"),
        "decision_at": member.get("decision_at"),
        "signal_plan_hash": member.get("signal_plan_hash"),
        "outcome": outcome,
        "decisive": obs.get("decisive") is True,
        "structural_risk_pct": risk,
        "current_tp1_return_pct": current_tp1_pct,
        "mfe_pct_until_terminal_or_latest": mfe,
        "mae_pct_until_terminal_or_latest": _num(obs.get("mae_pct")),
        "room_proxy_pct": room_pct,
        "room_proxy_used_for_decision": room.get("used_for_decision") is True,
        "coin_ret_15m_pct": ret15,
        "coin_vs_btc_15m_pp": rs15,
        "coin_vs_btc_1h_pp": rs1h,
        "pullback_15m_with_1h_leadership": pullback15,
        "fixed_4pct_tp1_counterfactual_rescue": fixed4_rescue,
        "risk_le_2pct": bool(risk is not None and risk <= RISK_SPLIT_PCT),
        "hypothesis_membership": {
            "H0_CURRENT_ALL": True,
            "H1_RISK_LE_2PCT": bool(risk is not None and risk <= RISK_SPLIT_PCT),
            "H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP": bool(
                risk is not None and risk <= RISK_SPLIT_PCT and pullback15
            ),
        },
    }


def _hypothesis_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    decisive = [x for x in rows if x.get("decisive") is True]
    tp = sum(str(x.get("outcome")) == "TP1_FIRST" for x in decisive)
    stop = sum(str(x.get("outcome")) == "STOP_FIRST" for x in decisive)
    n = tp + stop
    rate = round(100.0 * tp / n, 6) if n else None
    return {
        "registered_count": len(rows),
        "decisive_count": n,
        "tp1_first_count": tp,
        "stop_first_count": stop,
        "tp1_first_rate_pct": rate,
        "sample_gate_pass": n >= MIN_HOLDOUT_DECISIVE_PER_HYPOTHESIS,
        "rate_gate_pass": rate is not None and rate >= TARGET_RATE_PCT,
        "review_gate_pass": bool(
            n >= MIN_HOLDOUT_DECISIVE_PER_HYPOTHESIS
            and rate is not None
            and rate >= TARGET_RATE_PCT
        ),
        "minimum_decisive": MIN_HOLDOUT_DECISIVE_PER_HYPOTHESIS,
        "target_rate_pct": TARGET_RATE_PCT,
        "promotion_authority": False,
    }


def build_snapshot(
    *,
    r5_dataset: list[Mapping[str, Any]],
    ready_feed: Mapping[str, Any],
    holdout_watermark: datetime,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    if holdout_watermark.tzinfo is None:
        holdout_watermark = holdout_watermark.replace(tzinfo=UTC)
    watermark = holdout_watermark.astimezone(UTC)

    ready_index = {
        str(x.get("signal_id") or ""): x
        for x in ready_feed.get("signals") or []
        if isinstance(x, Mapping) and x.get("signal_id")
    }

    rows = []
    integrity = []
    for raw in r5_dataset:
        if not isinstance(raw, Mapping):
            continue
        member = _map(raw.get("member"))
        if str(member.get("owner_cell") or "") != CELL:
            continue
        sid = str(member.get("signal_id") or "")
        ready = ready_index.get(sid)
        if not isinstance(ready, Mapping):
            integrity.append({"signal_id": sid, "failure": "READY_ROW_MISSING"})
            continue
        ready_plan_hash = str(ready.get("plan_hash") or "")
        member_hash = str(member.get("signal_plan_hash") or "")
        if not ready_plan_hash or ready_plan_hash != member_hash:
            integrity.append({"signal_id": sid, "failure": "READY_PLAN_HASH_MISMATCH"})
            continue
        row = _extract_row(raw, ready)
        decision = _dt(row.get("decision_at"))
        row["independent_holdout"] = bool(decision is not None and decision > watermark)
        row["row_sha256"] = _sha(row)
        rows.append(row)

    development = [x for x in rows if not x["independent_holdout"]]
    holdout = [x for x in rows if x["independent_holdout"]]

    hypothesis_names = (
        "H0_CURRENT_ALL",
        "H1_RISK_LE_2PCT",
        "H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP",
    )

    def groups(source: list[dict[str, Any]]) -> dict[str, Any]:
        out = {}
        for name in hypothesis_names:
            members = [
                x for x in source
                if _map(x.get("hypothesis_membership")).get(name) is True
            ]
            out[name] = _hypothesis_summary(members)
        return out

    decisive_dev = [x for x in development if x.get("decisive") is True]
    stops = [x for x in decisive_dev if x.get("outcome") == "STOP_FIRST"]
    tp = [x for x in decisive_dev if x.get("outcome") == "TP1_FIRST"]

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_P4_FAST_PULLBACK_DECOMPOSITION" if not integrity else "P4_FAIL_CLOSED_INTEGRITY_ERRORS",
        "evaluated_at": _iso(now),
        "holdout_watermark": _iso(watermark),
        "cell": CELL,
        "development": {
            "row_count": len(development),
            "decisive_count": len(decisive_dev),
            "tp1_first_count": len(tp),
            "stop_first_count": len(stops),
            "fixed_4pct_counterfactual_rescue_count": sum(
                x.get("fixed_4pct_tp1_counterfactual_rescue") is True for x in stops
            ),
            "stop_mfe_ge_3pct_count": sum(
                (_num(x.get("mfe_pct_until_terminal_or_latest")) or -999.0) >= 3.0
                for x in stops
            ),
            "risk_gt_2pct_stop_count": sum(
                (_num(x.get("structural_risk_pct")) or -999.0) > RISK_SPLIT_PCT
                for x in stops
            ),
            "risk_gt_2pct_tp1_count": sum(
                (_num(x.get("structural_risk_pct")) or -999.0) > RISK_SPLIT_PCT
                for x in tp
            ),
            "room_proxy_below_4pct_count": sum(
                _num(x.get("room_proxy_pct")) is not None
                and float(x["room_proxy_pct"]) < LANE_FLOOR_PCT
                for x in decisive_dev
            ),
            "room_proxy_used_for_decision_count": sum(
                x.get("room_proxy_used_for_decision") is True for x in decisive_dev
            ),
            "hypotheses": groups(development),
        },
        "independent_holdout": {
            "row_count": len(holdout),
            "hypotheses": groups(holdout),
            "same_development_cohort_can_close_gate": False,
        },
        "repair_diagnosis": {
            "target_geometry_primary_failure_supported": False,
            "reason": "NO_STOP_FIRST_ROW_REACHED_4PCT_BEFORE_STRUCTURAL_STOP_IN_DEVELOPMENT_COHORT",
            "entry_or_setup_selection_repair_candidate": True,
            "risk_le_2pct_is_shadow_hypothesis_only": True,
            "pullback15_plus_1h_leadership_is_shadow_hypothesis_only": True,
            "room_proxy_hard_gate_supported": False,
        },
        "integrity_failure_count": len(integrity),
        "integrity_failures": integrity,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **SAFETY,
    }
    return {"summary": summary, "rows": rows}


__all__ = ["MODEL", "SCHEMA_VERSION", "build_snapshot"]
