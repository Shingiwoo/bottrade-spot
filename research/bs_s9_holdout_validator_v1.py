from __future__ import annotations

"""S9 independent-of-S8 four-case observational holdout consistency validator.

This intentionally cannot measure trading performance, READY recall or a
challenger improvement: underlying registry only contains original READY.
"""

from collections import Counter
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from hashlib import sha256
import json
import statistics
from typing import Any, Mapping

MODEL = "BS_S9_PRE_REGISTERED_BASELINE_HOLDOUT_AUDIT_V1"
STATUS = {"SL_FIRST", "TP1_FIRST", "NEITHER_IN_24H",
          "AMBIGUOUS_BOTH_SAME_5M", "AMBIGUOUS_BOTH_SAME_1M",
          "AMBIGUOUS_INSUFFICIENT_1M_DATA", "AMBIGUOUS_5M_1M_DISAGREE",
          "DATA_UNAVAILABLE"}
REACH = {"POSSIBLE_PRIOR_TO_FIRST_BARRIER",
         "BARRIER_BEFORE_ENTRY_REFERENCE_REACHED",
         "SAME_BAR_ORDER_UNKNOWN","NOT_REACHED_IN_24H","NOT_ESTABLISHED"}
SAFETY = {
    "authority": "HISTORICAL_BASELINE_ONLY",
    "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "stop_widening": False,
    "selection_uses_outcome": False, "challenger_executed": False,
    "actual_fills_verified": False, "realized_pnl_verified": False,
    "ready_recall_measured": False, "missed_winners_measured": False,
    "canonical_promotion_allowed": False,
}
LOCKED_SEED = "BS_S9_FREEZE_PRE_OUTCOME_20261019_V1"
LOCKED_MANIFEST_SHA = "b93debb24c44fb6353c85c73e0524e42919a3b85b38e9b065698546ebd0f467c"


def _utc(raw: Any) -> datetime:
    t = datetime.fromisoformat(str(raw).replace("Z","+00:00"))
    if t.tzinfo is None:
        raise ValueError("AWARE_UTC_TIMESTAMP_REQUIRED")
    return t.astimezone(timezone.utc)


def _dec(x: Any) -> Decimal:
    d=Decimal(str(x))
    if not d.is_finite() or d<=0:
        raise ValueError("FINITE_POSITIVE_PRICE_REQUIRED")
    return d


def audit_holdout(
    manifest: Mapping[str,Any], outcomes: Mapping[str,Any],
    *, manifest_sha256: str,
) -> dict[str,Any]:
    if manifest.get("model")!="BS_S9_FROZEN_PREOUTCOME_HOLDOUT_SELECTION_V1":
        raise ValueError("UNKNOWN_PREREGISTRATION_CONTRACT")
    if manifest_sha256!=LOCKED_MANIFEST_SHA:
        raise ValueError("ORIGINAL_OUTCOME_BLIND_MANIFEST_DIGEST_REQUIRED")
    if manifest.get("selection_seed")!=LOCKED_SEED:
        raise ValueError("PREREGISTERED_SELECTION_SEED_MISMATCH")
    if manifest.get("horizon_hours")!=24 or manifest.get("forward_candle_tf")!="5m":
        raise ValueError("PREREGISTERED_HORIZON_MISMATCH")
    selected=manifest.get("signals")
    if not isinstance(selected,list) or len(selected)!=30 or manifest.get("selected_n")!=30:
        raise ValueError("LOCKED_EXACT_30_COHORT_REQUIRED")
    frozen={(r["signal_id"],r["generation_id"]):r for r in selected}
    if len(frozen)!=30 or len({r["symbol"] for r in selected})!=30:
        raise ValueError("COHORT_DUPLICATE_SIGNAL_OR_SYMBOL")
    banned=set(manifest.get("excluded_four_s8_signal_ids",[]))
    if len(banned)!=4 or any(r["signal_id"] in banned for r in selected):
        raise ValueError("S8_CONTAMINATION")
    for row in selected:
        if (not row.get("plan_hash") or not row.get("opportunity_id") or
            not row.get("market_context_id")):
            raise ValueError("FROZEN_PLAN_SOURCE_IDENTITY_REQUIRED")
        seed=sha256(f"{LOCKED_SEED}|{row['signal_id']}|{row['generation_id']}".encode()).hexdigest()
        if row.get("selection_key_sha256")!=seed:
            raise ValueError("POST_OUTCOME_SAMPLE_SELECTION_DETECTED")
        if not (manifest["candidate_window_start_utc"] <= row["ready_at"] <
                manifest["candidate_window_end_exclusive_utc"]):
            raise ValueError("PREREGISTRATION_COHORT_DATE_VIOLATION")
        if not (_dec(row["selected_sl"]) < _dec(row["entry_reference"]) <
                _dec(row["tp1"])):
            raise ValueError("ORIGINAL_PLAN_GEOMETRY_CHANGED")
        if row.get("entry_mode") not in ("NORMAL_RETEST","REACCELERATION","SHALLOW_ACCEPTANCE"):
            raise ValueError("UNSUPPORTED_PRESELECTED_MODE")
    if outcomes.get("model")!="BS_S9_PRE_REGISTERED_BASELINE_24H_SPOT_FIRSTHIT_RECEIPT_V1":
        raise ValueError("UNKNOWN_OUTCOME_CONTRACT")
    if outcomes.get("preoutcome_manifest_commit_sha")!="b2eed30338e46322aa1798a41ecff07c32d5a8a8":
        raise ValueError("MANIFEST_MUST_PRECEDE_OUTCOMES")
    if outcomes.get("preoutcome_protocol_commit_sha")!="52fe1b338ff173671644b1ae0519ea25eb36fedc":
        raise ValueError("PRE_OUTCOME_PROTOCOL_COMMIT_REQUIRED")
    if outcomes.get("preoutcome_manifest_sha256")!=manifest_sha256:
        raise ValueError("POST_OUTCOME_MANIFEST_CHANGED")
    if outcomes.get("source_registry_sha256_at_freeze")!=manifest.get("source_registry_sha256"):
        raise ValueError("ORIGINAL_REGISTRY_SNAPSHOT_CHANGED")
    if outcomes.get("horizon_hours")!=24 or outcomes.get("interval")!="5m":
        raise ValueError("OUTCOME_HORIZON_TF_MISMATCH")
    if any(outcomes.get(key) is not False for key in
           ("fill_verified","fees_verified","realized_pnl_verified","challenger_run",
            "ready_recall_measurement","missed_winners_measurement","selection_uses_outcome")):
        raise ValueError("UNSUPPORTED_PERFORMANCE_CLAIM")
    rows=outcomes.get("rows")
    if not isinstance(rows,list) or len(rows)!=30:
        raise ValueError("MISSING_OR_ADDED_OUTCOME_ROWS")
    results=[]
    counts=Counter()
    reach=Counter()
    mode_totals={}
    for row in rows:
        key=(row.get("signal_id"),row.get("generation_id"))
        if key not in frozen:
            raise ValueError("UNREGISTERED_POST_OUTCOME_SIGNAL")
        pre=frozen.pop(key)
        for k in ("symbol","entry_mode","macro_regime","day_utc",
                  "entry_reference","selected_sl","tp1"):
            if row.get(k)!=pre.get(k):
                raise ValueError("POST_OUTCOME_PLAN_OR_STRATUM_CHANGED")
        status=row.get("status")
        if status not in STATUS:
            raise ValueError("UNKNOWN_FIRST_HIT_OUTCOME")
        counts[status]+=1
        reach_state=row.get("entry_reachability_status")
        if reach_state not in REACH:
            raise ValueError("UNKNOWN_ENTRY_REACHABILITY")
        reach[reach_state]+=1
        if status!="DATA_UNAVAILABLE":
            if row.get("closed_bar_count")!=287:
                raise ValueError("INCOMPLETE_24H_CLOSED_WINDOW")
            if len(row.get("public_5m_array_sha256",""))!=64:
                raise ValueError("PUBLIC_SPOT_5M_HASH_REQUIRED")
            first_open=_utc(row["first_5m_open_utc"])
            endclose=_utc(row["last_5m_close_utc"])
            ready=_utc(pre["ready_at"])
            if first_open<=ready or endclose>ready+timedelta(hours=24):
                raise ValueError("CANDLE_OUTSIDE_PRE_REGISTERED_24H_WINDOW")
            if status in ("SL_FIRST","TP1_FIRST"):
                hit=_utc(row["first_hit_candle_open_utc"])
                if not first_open<=hit<=endclose:
                    raise ValueError("FIRST_HIT_OUTSIDE_OBSERVED_WINDOW")
            if _dec(row["selected_sl"])>=_dec(row["entry_reference"]):
                raise ValueError("ECONOMIC_INVALIDATION_MODIFIED")
            risk=(_dec(row["entry_reference"])-_dec(row["selected_sl"]))/_dec(row["entry_reference"])*100
            if abs(float(risk)-float(row["original_risk_pct"]))>1e-4:
                raise ValueError("FROZEN_RISK_MATH_MISMATCH")
            if row.get("stress_roundtrip_cost_pct")!=0.30:
                raise ValueError("HYPOTHETICAL_COST_STRESS_ASSUMPTION_CHANGED")
        results.append(row)
    if frozen:
        raise ValueError("MISSING_PRE_SELECTED_OUTCOME")
    if dict(counts)!=outcomes.get("outcome_counts") or dict(reach)!=outcomes.get("reachability_counts"):
        raise ValueError("CANNOT_REWRITE_OUTCOME_COUNTS")
    by_mode={}
    by_macro={}
    for feature,group in (("entry_mode",by_mode),("macro_regime",by_macro)):
        for key in sorted(set(r[feature] for r in results)):
            group[key]=dict(Counter(r["status"] for r in results if r[feature]==key))
    stresses=[r["stress_cost_to_plan_risk_ratio"]
              for r in results if r["status"]!="DATA_UNAVAILABLE"]
    return {
        "model":MODEL,"decision_authority":"NONE","safety":dict(SAFETY),
        "source_cohort":30, "s8_four_case_excluded":True,
        "baseline_counts":dict(counts),"entry_reachability_counts":dict(reach),
        "by_entry_mode":by_mode,"by_original_macro_regime":by_macro,
        "median_illustrative_cost_as_fraction_of_frozen_risk":round(statistics.median(stresses),5) if stresses else None,
        "net_expectancy":"NOT_ESTIMABLE_REAL_FILLS_UNAVAILABLE",
        "challenger_effect":"NOT_ESTIMABLE_CHALLENGER_NOT_RUN",
        "ready_recall":"NOT_ESTIMABLE_ONLY_READY_COHORT",
        "missed_winners":"NOT_ESTIMABLE_NON_READY_UNIVERSE_MISSING",
        "validation_decision":"NO_GO_CANONICAL_PROMOTION",
    }


def audit_files(manifest_path, outcomes_path) -> dict:
    mp=manifest_path.read_bytes()
    return audit_holdout(
        json.loads(mp), json.loads(outcomes_path.read_bytes()),
        manifest_sha256=sha256(mp).hexdigest(),
    )
