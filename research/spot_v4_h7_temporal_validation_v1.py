#!/usr/bin/env python3
from __future__ import annotations

"""H7 Temporal Validation V1.

Creates non-random, horizon-aware temporal partitions from H6 Historical A2
and attaches a frozen current Forward A2 snapshot as natural-forward evidence.

This module validates partition integrity and maturity/leakage boundaries. It
does not calibrate Expected Move and has no trading authority.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_H7_TEMPORAL_VALIDATION_V1"
SCHEMA_VERSION = "1.1.0"
PHASE_A = "PHASE_A_TOP10"
PHASE_B = "PHASE_B_TOTAL40"
SUPPORTED_PHASES = {PHASE_A, PHASE_B}
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_H6_DATASET = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_h6_historical_a2_v1"
    / "dataset.jsonl"
)
DEFAULT_FORWARD_DATASET = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_multi_horizon_outcome_dataset_v1"
    / "dataset.jsonl"
)
DEFAULT_OUTPUT = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_h7_temporal_validation_v1"
)

HORIZON_ORDER = ("1h","3h","6h","12h","24h","48h","72h","5d","7d")
THRESHOLD_KEYS = (
    "plus_4pct","plus_10pct","plus_20pct","plus_30pct","plus_50pct",
    "plus_80pct","plus_100pct","plus_150pct","plus_300pct","plus_500pct",
)

# 2026 early/recent boundary is explicit and deterministic.
EARLY_2026_END = datetime(2026, 7, 1, tzinfo=UTC)

MUTATION_CONTRACT = {
    "decision_authority": DECISION_AUTHORITY,
    "execution_effect": EXECUTION_EFFECT,
    "automatic_promotion": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",",":"), default=str)


def _sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha(value: Any) -> str:
    return _sha_bytes(_canonical(value).encode("utf-8"))


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def _parse_dt(value: Any) -> datetime:
    result = datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00","Z")


def _sha_file(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _load_h6_contract(
    *,
    phase: str,
    h6_dataset_path: Path,
    h6_manifest_path: Path | None,
) -> dict[str, Any]:
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"H7_PHASE_UNSUPPORTED:{phase}")
    result = {
        "phase": phase,
        "h6_manifest_path": str(h6_manifest_path) if h6_manifest_path else None,
        "h6_manifest_sha256": None,
    }
    if phase == PHASE_A:
        return result
    if h6_manifest_path is None or not h6_manifest_path.is_file():
        raise FileNotFoundError("H7_PHASE_B_H6_MANIFEST_REQUIRED")
    m = json.loads(h6_manifest_path.read_text(encoding="utf-8"))
    if (
        m.get("status") != "PASS"
        or m.get("phase") != PHASE_B
        or int(m.get("dataset_row_count") or 0) != 2140
        or m.get("h7_gate") != "READY_TO_START"
        or int(m.get("provider_boundary_violations") or 0) != 0
        or int(m.get("fetch_error_anchor_count") or 0) != 0
        or m.get("dataset_file_sha256") != _sha_file(h6_dataset_path)
    ):
        raise ValueError("H7_PHASE_B_H6_CONTRACT_INVALID")
    result["h6_manifest_sha256"] = _sha_file(h6_manifest_path)
    result["h6_dataset_file_sha256"] = _sha_file(h6_dataset_path)
    return result


def _read_snapshot(path: Path) -> tuple[list[dict[str, Any]], str, bytes]:
    raw = path.read_bytes()
    rows = [
        json.loads(line)
        for line in raw.decode("utf-8").splitlines()
        if line.strip()
    ]
    return rows, _sha_bytes(raw), raw


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 8)
    pos = (len(ordered) - 1) * p
    low = int(math.floor(pos))
    high = int(math.ceil(pos))
    if low == high:
        value = ordered[low]
    else:
        weight = pos - low
        value = ordered[low] * (1.0-weight) + ordered[high] * weight
    return round(value, 8)


def _decision_at(row: Mapping[str, Any]) -> datetime:
    return _parse_dt((row.get("decision") or {}).get("ready_at"))


def _forward_first(rows: list[Mapping[str, Any]]) -> datetime:
    if not rows:
        raise RuntimeError("H7_FORWARD_A2_EMPTY")
    return min(_decision_at(row) for row in rows)


def _split_contract(forward_start: datetime) -> list[dict[str, Any]]:
    # OOS stops one microsecond before natural-forward begins.
    return [
        {
            "id":"DEVELOPMENT_2024",
            "role":"DEVELOPMENT",
            "start":datetime(2024,1,1,tzinfo=UTC),
            "end":datetime(2025,1,1,tzinfo=UTC),
        },
        {
            "id":"VALIDATION_2025",
            "role":"VALIDATION",
            "start":datetime(2025,1,1,tzinfo=UTC),
            "end":datetime(2026,1,1,tzinfo=UTC),
        },
        {
            "id":"HOLDOUT_EARLY_2026",
            "role":"HOLDOUT",
            "start":datetime(2026,1,1,tzinfo=UTC),
            "end":EARLY_2026_END,
        },
        {
            "id":"OOS_RECENT_2026",
            "role":"OUT_OF_SAMPLE",
            "start":EARLY_2026_END,
            "end":forward_start,
        },
    ]


def _assign_split(decision_at: datetime, splits: list[dict[str, Any]]) -> str | None:
    for split in splits:
        if split["start"] <= decision_at < split["end"]:
            return str(split["id"])
    return None


def _horizon_end(row: Mapping[str, Any], horizon: str) -> datetime:
    return _parse_dt(((row.get("horizons") or {}).get(horizon) or {}).get("end_at"))


def _usable_for_horizon(
    row: Mapping[str, Any],
    *,
    horizon: str,
    split_end: datetime,
) -> tuple[bool, str]:
    h = ((row.get("horizons") or {}).get(horizon) or {})
    if h.get("data_complete") is not True:
        return False, "NOT_MATURE_COMPLETE"
    if _horizon_end(row,horizon) > split_end:
        return False, "PURGED_CROSSES_SPLIT_END"
    return True, "USABLE"


def _summarize_rows(rows: list[dict[str, Any]], split_end: datetime) -> dict[str, Any]:
    horizon_summary: dict[str, Any] = {}
    for horizon in HORIZON_ORDER:
        usable=[]
        exclusion=Counter()
        for row in rows:
            ok,reason=_usable_for_horizon(row,horizon=horizon,split_end=split_end)
            if ok:
                usable.append(row)
            else:
                exclusion[reason]+=1
        mfes=[
            float(row["horizons"][horizon]["mfe_pct"])
            for row in usable
            if row["horizons"][horizon].get("mfe_pct") is not None
        ]
        maes=[
            float(row["horizons"][horizon]["mae_pct"])
            for row in usable
            if row["horizons"][horizon].get("mae_pct") is not None
        ]
        closes=[
            float(row["horizons"][horizon]["close_return_pct"])
            for row in usable
            if row["horizons"][horizon].get("close_return_pct") is not None
        ]
        horizon_summary[horizon]={
            "assigned_rows":len(rows),
            "usable_rows":len(usable),
            "excluded_rows":len(rows)-len(usable),
            "exclusions":dict(sorted(exclusion.items())),
            "mfe_pct":{
                "p50":_percentile(mfes,0.50),
                "p75":_percentile(mfes,0.75),
                "p90":_percentile(mfes,0.90),
            },
            "mae_pct":{
                "p50":_percentile(maes,0.50),
                "p75":_percentile(maes,0.75),
                "p90":_percentile(maes,0.90),
            },
            "close_return_pct":{
                "p50":_percentile(closes,0.50),
                "p75":_percentile(closes,0.75),
                "p90":_percentile(closes,0.90),
            },
        }

    threshold_summary: dict[str, Any] = {}
    # Threshold outcomes are finalized at 7d, so use only 7d-usable rows.
    seven_usable=[
        row for row in rows
        if _usable_for_horizon(row,horizon="7d",split_end=split_end)[0]
    ]
    for key in THRESHOLD_KEYS:
        states=Counter(str((row["thresholds"][key]).get("status")) for row in seven_usable)
        times=[
            float(row["thresholds"][key]["time_to_hit_bar_close_min"])
            for row in seven_usable
            if row["thresholds"][key].get("time_to_hit_bar_close_min") is not None
        ]
        threshold_summary[key]={
            "denominator_7d_complete_and_purged":len(seven_usable),
            "hit":states["HIT"],
            "not_hit_7d":states["NOT_HIT_7D"],
            "hit_rate_pct":round(states["HIT"]/len(seven_usable)*100,8) if seven_usable else None,
            "time_to_hit_min":{
                "p50":_percentile(times,0.50),
                "p75":_percentile(times,0.75),
                "p90":_percentile(times,0.90),
            },
        }

    combos=Counter(
        (
            str(row["decision"].get("lane")),
            str(row["decision"].get("strategy")),
            str(row["decision"].get("profile")),
        )
        for row in rows
    )
    return {
        "row_count":len(rows),
        "lane_counts":dict(sorted(Counter(str(row["decision"].get("lane")) for row in rows).items())),
        "strategy_counts":dict(sorted(Counter(str(row["decision"].get("strategy")) for row in rows).items())),
        "profile_counts":dict(sorted(Counter(str(row["decision"].get("profile")) for row in rows).items())),
        "combo_counts":{"|".join(k):v for k,v in sorted(combos.items())},
        "horizons":horizon_summary,
        "thresholds":threshold_summary,
    }


def _summarize_forward(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result={
        "row_count":len(rows),
        "first_decision_at":_iso(min(_decision_at(r) for r in rows)) if rows else None,
        "last_decision_at":_iso(max(_decision_at(r) for r in rows)) if rows else None,
        "lane_counts":dict(sorted(Counter(str(r["decision"].get("lane")) for r in rows).items())),
        "horizons":{},
    }
    for h in HORIZON_ORDER:
        complete=[r for r in rows if r["horizons"][h].get("data_complete") is True]
        partial=[r for r in rows if r["horizons"][h].get("state")=="PARTIAL"]
        mfes=[float(r["horizons"][h]["mfe_pct"]) for r in complete if r["horizons"][h].get("mfe_pct") is not None]
        maes=[float(r["horizons"][h]["mae_pct"]) for r in complete if r["horizons"][h].get("mae_pct") is not None]
        result["horizons"][h]={
            "mature_complete":len(complete),
            "partial":len(partial),
            "mfe_p50":_percentile(mfes,0.50),
            "mae_p50":_percentile(maes,0.50),
        }
    return result


def _combo_support_by_split(
    assigned: list[dict[str, Any]],
    split_ids: list[str],
) -> dict[str, Any]:
    combos=sorted({
        (
            str(r["decision"].get("lane")),
            str(r["decision"].get("strategy")),
            str(r["decision"].get("profile")),
        )
        for r in assigned
    })
    out={}
    for combo in combos:
        key="|".join(combo)
        by_split={}
        for split_id in split_ids:
            by_split[split_id]=sum(
                r["_h7_split"]==split_id
                and (
                    str(r["decision"].get("lane")),
                    str(r["decision"].get("strategy")),
                    str(r["decision"].get("profile")),
                )==combo
                for r in assigned
            )
        represented_non_dev=sum(by_split[s]>0 for s in split_ids if s!="DEVELOPMENT_2024")
        out[key]={
            "counts":by_split,
            "represented_in_non_development_splits":represented_non_dev,
            "temporal_validation_support":(
                "MULTI_SPLIT"
                if represented_non_dev>=2
                else "LIMITED"
                if represented_non_dev==1
                else "DEVELOPMENT_ONLY"
            ),
        }
    return out


def build(
    *,
    h6_dataset_path: Path,
    forward_dataset_path: Path,
    output_root: Path,
    phase: str = PHASE_A,
    h6_manifest_path: Path | None = None,
) -> dict[str, Any]:
    h6_contract=_load_h6_contract(
        phase=phase,
        h6_dataset_path=h6_dataset_path,
        h6_manifest_path=h6_manifest_path,
    )
    historical,h6_sha,_h6_raw=_read_snapshot(h6_dataset_path)
    forward,forward_sha,forward_raw=_read_snapshot(forward_dataset_path)

    if not historical:
        raise RuntimeError("H7_H6_EMPTY")
    if not forward:
        raise RuntimeError("H7_FORWARD_EMPTY")

    forward_start=_forward_first(forward)
    splits=_split_contract(forward_start)
    split_by_id={s["id"]:s for s in splits}

    assigned=[]
    unassigned=[]
    duplicate_keys=[]
    seen=set()
    for row in historical:
        key=(
            str(row["identity"].get("opportunity_id")),
            str(row["identity"].get("generation_id")),
        )
        if key in seen:
            duplicate_keys.append(key)
        seen.add(key)
        decision_at=_decision_at(row)
        split_id=_assign_split(decision_at,splits)
        if split_id is None:
            unassigned.append({
                "key":list(key),
                "decision_at":_iso(decision_at),
            })
            continue
        item=dict(row)
        item["_h7_split"]=split_id
        assigned.append(item)

    historical_last=max(_decision_at(r) for r in historical)
    overlap_with_forward=sum(_decision_at(r)>=forward_start for r in historical)

    split_summaries={}
    assignment_rows=[]
    leakage_violations=0
    maturity_violations=0
    for split in splits:
        rows=[r for r in assigned if r["_h7_split"]==split["id"]]
        split_summaries[split["id"]]={
            "role":split["role"],
            "start_at":_iso(split["start"]),
            "end_exclusive":_iso(split["end"]),
            **_summarize_rows(rows,split["end"]),
        }
        for row in rows:
            per_horizon={}
            for h in HORIZON_ORDER:
                ok,reason=_usable_for_horizon(row,horizon=h,split_end=split["end"])
                per_horizon[h]={"usable":ok,"reason":reason}
                if ok and _horizon_end(row,h)>split["end"]:
                    leakage_violations += 1
                if ok and row["horizons"][h].get("data_complete") is not True:
                    maturity_violations += 1
            assignment_rows.append({
                "historical_causal_anchor_id":row["identity"].get("historical_causal_anchor_id"),
                "opportunity_id":row["identity"].get("opportunity_id"),
                "generation_id":row["identity"].get("generation_id"),
                "symbol":row["identity"].get("symbol"),
                "decision_at":row["decision"].get("ready_at"),
                "split":split["id"],
                "role":split["role"],
                "lane":row["decision"].get("lane"),
                "strategy":row["decision"].get("strategy"),
                "profile":row["decision"].get("profile"),
                "horizon_eligibility":per_horizon,
            })

    split_ids=[s["id"] for s in splits]
    combo_support=_combo_support_by_split(assigned,split_ids)

    chronological=True
    for left,right in zip(splits,splits[1:]):
        chronological &= left["end"] <= right["start"]

    partition_counts={sid:sum(r["_h7_split"]==sid for r in assigned) for sid in split_ids}
    partition_sum=sum(partition_counts.values())

    pass_conditions={
        "random_split_used":False,
        "chronological_non_overlapping":bool(chronological),
        "historical_rows_assigned_exactly_once":partition_sum==len(historical) and not unassigned,
        "duplicate_exact_generation_rows":len(duplicate_keys),
        "historical_forward_decision_overlap_rows":overlap_with_forward,
        "horizon_leakage_violations":leakage_violations,
        "maturity_rule_violations":maturity_violations,
        "forward_snapshot_nonempty":len(forward)>0,
    }
    status="PASS_H7_TEMPORAL_VALIDATION" if (
        pass_conditions["chronological_non_overlapping"]
        and pass_conditions["historical_rows_assigned_exactly_once"]
        and pass_conditions["duplicate_exact_generation_rows"]==0
        and pass_conditions["historical_forward_decision_overlap_rows"]==0
        and pass_conditions["horizon_leakage_violations"]==0
        and pass_conditions["maturity_rule_violations"]==0
        and pass_conditions["forward_snapshot_nonempty"]
    ) else "FAIL_H7_TEMPORAL_VALIDATION"

    output_root.mkdir(parents=True,exist_ok=True)
    forward_snapshot_path=output_root/"forward_a2_snapshot.jsonl"
    forward_snapshot_path.write_bytes(forward_raw)
    if _sha_bytes(forward_snapshot_path.read_bytes()) != forward_sha:
        raise RuntimeError("H7_FORWARD_SNAPSHOT_HASH_MISMATCH")
    assignment_path=output_root/"assignment.jsonl"
    _write_jsonl(assignment_path,assignment_rows)

    summary={
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "status":status,
        "phase":phase,
        "h6_manifest_path":h6_contract.get("h6_manifest_path"),
        "h6_manifest_sha256":h6_contract.get("h6_manifest_sha256"),
        "generated_at":_iso(datetime.now(UTC)),
        "split_policy":{
            "random_split_used":False,
            "early_2026_boundary":"2026-07-01T00:00:00Z",
            "oos_end_policy":"EARLIEST_CURRENT_FORWARD_A2_DECISION",
            "horizon_purge_policy":"HORIZON_END_MUST_BE_WITHIN_SPLIT_AND_DATA_COMPLETE",
            "threshold_policy":"ONLY_7D_COMPLETE_AND_SPLIT_PURGED",
        },
        "source":{
            "h6_dataset_path":str(h6_dataset_path),
            "h6_dataset_sha256":h6_sha,
            "h6_row_count":len(historical),
            "forward_dataset_path":str(forward_dataset_path),
            "forward_dataset_sha256":forward_sha,
            "forward_snapshot_path":str(forward_snapshot_path),
            "forward_snapshot_sha256":_sha_bytes(forward_snapshot_path.read_bytes()),
            "forward_row_count":len(forward),
            "forward_first_decision_at":_iso(forward_start),
            "historical_last_decision_at":_iso(historical_last),
        },
        "partition_counts":partition_counts,
        "split_summaries":split_summaries,
        "combo_support":combo_support,
        "natural_forward_validation":_summarize_forward(forward),
        "integrity":pass_conditions,
        "unassigned_rows":unassigned,
        "duplicate_keys":[list(x) for x in duplicate_keys],
        "assignment_sha256":_sha(assignment_rows),
        "a3_2_gate":"READY_WITH_SUPPORT_AWARE_CELL_POLICY" if status.startswith("PASS") else "BLOCKED",
        "a3_2_started":False,
        "calibration_performed":False,
        "research_only":True,
        **MUTATION_CONTRACT,
    }
    _atomic_json(output_root/"summary.json",summary)
    _atomic_json(output_root/"manifest.json",{
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "status":status,
        "phase":phase,
        "h6_manifest_sha256":h6_contract.get("h6_manifest_sha256"),
        "h6_dataset_sha256":h6_sha,
        "forward_dataset_sha256":forward_sha,
        "forward_snapshot_path":str(forward_snapshot_path),
        "forward_snapshot_sha256":_sha_bytes(forward_snapshot_path.read_bytes()),
        "historical_row_count":len(historical),
        "forward_row_count":len(forward),
        "partition_counts":partition_counts,
        "assignment_file":str(assignment_path),
        "assignment_sha256":summary["assignment_sha256"],
        "a3_2_gate":summary["a3_2_gate"],
        "calibration_performed":False,
        **MUTATION_CONTRACT,
    })
    return summary


def main()->int:
    p=argparse.ArgumentParser(description="H7 temporal validation")
    p.add_argument("--h6-dataset",type=Path,default=DEFAULT_H6_DATASET)
    p.add_argument("--forward-dataset",type=Path,default=DEFAULT_FORWARD_DATASET)
    p.add_argument("--output-root",type=Path,default=DEFAULT_OUTPUT)
    p.add_argument("--phase",choices=sorted(SUPPORTED_PHASES),default=PHASE_A)
    p.add_argument("--h6-manifest",type=Path)
    args=p.parse_args()
    result=build(
        h6_dataset_path=args.h6_dataset,
        forward_dataset_path=args.forward_dataset,
        output_root=args.output_root,
        phase=args.phase,
        h6_manifest_path=args.h6_manifest,
    )
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0 if result["status"]=="PASS_H7_TEMPORAL_VALIDATION" else 2


if __name__=="__main__":
    raise SystemExit(main())
