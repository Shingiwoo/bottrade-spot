#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_R2_EXACT_LINEAGE_BRIDGE_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R1_EVENTS = APP_ROOT / "research/spot_v4_r1_origin_strategy_preservation_v1/origin_events.jsonl"
DEFAULT_OPPORTUNITY = APP_ROOT / "research/spot_v4_unified_opportunity_v1/latest.json"
DEFAULT_MARKET = APP_ROOT / "research/spot_v4_unified_market_context_v1/latest.json"
DEFAULT_GENERATION = APP_ROOT / "research/spot_v4_unified_generation_requalification_v1/latest.json"
DEFAULT_QUALIFICATION = APP_ROOT / "research/spot_v4_unified_final_qualification_v1/latest.json"
DEFAULT_READY = APP_ROOT / "research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_r2_exact_lineage_bridge_v1"

MUTATION_CONTRACT = {
    "production_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def sha(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def iso(value: Any) -> str | None:
    dt = parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(dict(value), indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def write_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(dict(row), sort_keys=True) + "\n" for row in rows))
    os.replace(tmp, path)


def load_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"schema_version": SCHEMA_VERSION, "bindings": {}}
    raw = load_json(path)
    raw.setdefault("bindings", {})
    return raw


def opportunity_exact_matches(
    origin: Mapping[str, Any],
    opportunities: list[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    symbol = str(origin.get("symbol") or "")
    observed = iso(origin.get("origin_strategy_first_seen_at"))
    if not symbol or not observed:
        return []
    matches: list[dict[str, Any]] = []
    for row in opportunities:
        if str(row.get("symbol") or "") != symbol:
            continue
        proof = []
        for src in row.get("source_provenance") or []:
            if not isinstance(src, Mapping):
                continue
            if str(src.get("source") or "") != "FRESH_ROTATION":
                continue
            if iso(src.get("observed_at")) == observed:
                proof.append({
                    "source": "FRESH_ROTATION",
                    "observed_at": observed,
                    "native_first_seen_at": iso(src.get("native_first_seen_at")),
                    "active": src.get("active"),
                })
        if proof:
            matches.append({
                "opportunity_id": row.get("opportunity_id"),
                "symbol": symbol,
                "source_class": row.get("source_class"),
                "proof": proof,
            })
    return matches


def generation_instance_id(opportunity_id: str, generation_id: str, started_at: str) -> str:
    raw = f"{opportunity_id}|{generation_id}|{started_at}"
    return "GI-" + hashlib.sha256(raw.encode()).hexdigest()[:24]


def eligible_generation(
    origin: Mapping[str, Any],
    generation_row: Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, str]:
    if not isinstance(generation_row, Mapping):
        return None, "WAIT_GENERATION_ROW"
    generation = generation_row.get("generation")
    if not isinstance(generation, Mapping):
        return None, "WAIT_POST_ORIGIN_GENERATION"
    gid = str(generation.get("generation_id") or "")
    started = iso(generation.get("started_at"))
    if not gid or not started:
        return None, "WAIT_GENERATION_IDENTITY"
    origin_first = parse_dt(origin.get("origin_strategy_first_seen_at"))
    origin_last = parse_dt(origin.get("origin_strategy_last_valid_at"))
    start_dt = parse_dt(started)
    if not origin_first or not origin_last or not start_dt:
        return None, "WAIT_TIME_IDENTITY"
    # Existing generations that started before the Strategy origin are never
    # attached retroactively. This also blocks reused generation_id values.
    if start_dt < origin_first:
        return None, "WAIT_POST_ORIGIN_GENERATION"
    if start_dt > origin_last:
        return None, "ORIGIN_EXPIRED_BEFORE_GENERATION"
    return {
        "generation_id": gid,
        "generation_seq": generation.get("generation_seq"),
        "generation_started_at": started,
        "generation_instance_id": generation_instance_id(
            str(generation_row.get("opportunity_id") or ""), gid, started
        ),
        "parent_generation_id": generation.get("parent_generation_id"),
        "status": generation.get("status"),
    }, "GENERATION_EXACT_INSTANCE_BOUND"


def current_phase_chain(
    *,
    opportunity_id: str,
    generation: Mapping[str, Any],
    market_rows: list[Mapping[str, Any]],
    qualification_rows: list[Mapping[str, Any]],
) -> dict[str, Any]:
    gid = str(generation.get("generation_id") or "")
    started = parse_dt(generation.get("generation_started_at"))
    markets = [r for r in market_rows if str(r.get("opportunity_id") or "") == opportunity_id]
    quals = [
        r for r in qualification_rows
        if str(r.get("opportunity_id") or "") == opportunity_id
        and str(r.get("generation_id") or "") == gid
    ]
    if len(markets) != 1:
        return {"status": "WAIT_EXACT_MARKET_CONTEXT", "market_context_id": None, "entry_plan_id": None}
    market = markets[0]
    if len(quals) != 1:
        return {"status": "WAIT_EXACT_ENTRY_PLAN", "market_context_id": market.get("market_context_id"), "entry_plan_id": None}
    qual = quals[0]
    market_id = str(market.get("market_context_id") or "")
    qual_market_id = str(qual.get("market_context_id") or "")
    if not market_id or market_id != qual_market_id:
        return {"status": "WAIT_MARKET_CONTEXT_ID_MATCH", "market_context_id": market_id or None, "entry_plan_id": None}
    market_at = parse_dt(market.get("observed_at") or market.get("market_data_as_of"))
    qual_at = parse_dt(qual.get("evaluated_at"))
    if started and ((market_at and market_at < started) or (qual_at and qual_at < started)):
        return {"status": "WAIT_POST_GENERATION_PHASE_CHAIN", "market_context_id": None, "entry_plan_id": None}
    entry_policy_id = str(qual.get("entry_policy_id") or "")
    if not entry_policy_id:
        return {"status": "WAIT_ENTRY_POLICY_ID", "market_context_id": market_id, "entry_plan_id": None}
    return {
        "status": "CURRENT_EXACT_PHASE_CHAIN",
        "market_context_id": market_id,
        "market_context_observed_at": iso(market.get("observed_at") or market.get("market_data_as_of")),
        # Current Unified BS canonical Entry adopts Phase-5 entry_policy_id.
        # R2 exposes it under the generic repair-plan name entry_plan_id while
        # retaining the native field name so the alias is explicit, not silent.
        "entry_plan_id": entry_policy_id,
        "entry_plan_native_field": "entry_policy_id",
        "entry_plan_identity_alias": True,
        "entry_plan_observed_at": iso(qual.get("evaluated_at")),
        "qualification_id": qual.get("qualification_id"),
        "qualification_status": qual.get("qualification_status"),
    }


def exact_ready_matches(
    *,
    origin: Mapping[str, Any],
    opportunity_id: str,
    generation: Mapping[str, Any],
    ready_signals: list[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    gid = str(generation.get("generation_id") or "")
    generation_started = parse_dt(generation.get("generation_started_at"))
    origin_first = parse_dt(origin.get("origin_strategy_first_seen_at"))
    origin_last = parse_dt(origin.get("origin_strategy_last_valid_at"))
    out: list[dict[str, Any]] = []
    for signal in ready_signals:
        plan = signal.get("plan") if isinstance(signal.get("plan"), Mapping) else {}
        if str(plan.get("opportunity_id") or "") != opportunity_id:
            continue
        if str(plan.get("generation_id") or "") != gid:
            continue
        decision = parse_dt(plan.get("decision_at") or signal.get("decision_at"))
        # generation_id can be reused after lifecycle reset. A READY preceding
        # the exact generation instance is categorically not this lineage.
        if not decision or not generation_started or decision < generation_started:
            continue
        if origin_first and decision < origin_first:
            continue
        if origin_last and decision > origin_last:
            continue
        entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
        market = plan.get("market_context") if isinstance(plan.get("market_context"), Mapping) else {}
        entry_id = str(entry_plan.get("entry_policy_id") or "")
        market_id = str(market.get("market_context_id") or "")
        signal_id = str(signal.get("signal_id") or plan.get("signal_id") or "")
        if not entry_id or not market_id or not signal_id:
            continue
        annotations = plan.get("research_annotations")
        annotations = annotations if isinstance(annotations, Mapping) else {}
        strategy_profile = annotations.get("strategy_profile")
        strategy_profile = strategy_profile if isinstance(strategy_profile, Mapping) else {}
        out.append({
            "signal_id": signal_id,
            "plan_hash": signal.get("plan_hash"),
            "decision_at": iso(decision),
            "market_context_id": market_id,
            "entry_plan_id": entry_id,
            "entry_plan_native_field": "entry_policy_id",
            "entry_plan_identity_alias": True,
            "entry_state_strategy": strategy_profile.get("strategy_id"),
            "entry_state_observed_at": iso(strategy_profile.get("evidence_as_of")),
        })
    return out


def annotation(origin: Mapping[str, Any], ready: Mapping[str, Any] | None) -> dict[str, Any]:
    return {
        "authority": "RESEARCH_ANNOTATION",
        "used_for_decision": False,
        "origin_event_id": origin.get("origin_event_id"),
        "origin_strategy_matches": list(origin.get("origin_strategy_matches") or []),
        "origin_primary_strategy": None,
        "origin_primary_strategy_status": "DEFERRED_TO_R3_STRATEGY_OWNER_V2",
        "origin_first_seen_at": iso(origin.get("origin_strategy_first_seen_at")),
        "entry_state_strategy": (ready or {}).get("entry_state_strategy"),
        "entry_state_observed_at": (ready or {}).get("entry_state_observed_at"),
    }


def build_bridge(
    *,
    origins: list[Mapping[str, Any]],
    opportunity_state: Mapping[str, Any],
    market_state: Mapping[str, Any],
    generation_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    ready_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    observed_at: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    now = parse_dt(observed_at) or datetime.now(UTC)
    prior = deepcopy(dict(prior_state or {"bindings": {}}))
    bindings = prior.setdefault("bindings", {})

    opportunities = [r for r in opportunity_state.get("opportunities") or [] if isinstance(r, Mapping)]
    market_rows = [r for r in market_state.get("contexts") or [] if isinstance(r, Mapping)]
    generation_rows = [r for r in generation_state.get("contexts") or [] if isinstance(r, Mapping)]
    qualification_rows = [r for r in qualification_state.get("contexts") or [] if isinstance(r, Mapping)]
    ready_signals = [r for r in ready_state.get("signals") or [] if isinstance(r, Mapping)]

    generation_by_opp = {str(r.get("opportunity_id") or ""): r for r in generation_rows}
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    for origin_raw in origins:
        origin = dict(origin_raw)
        event_id = str(origin.get("origin_event_id") or "")
        if not event_id:
            continue
        saved = deepcopy(dict(bindings.get(event_id) or {}))
        row: dict[str, Any] = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "origin_event_id": event_id,
            "symbol": origin.get("symbol"),
            "origin_strategy_matches": list(origin.get("origin_strategy_matches") or []),
            "origin_first_seen_at": iso(origin.get("origin_strategy_first_seen_at")),
            "origin_last_valid_at": iso(origin.get("origin_strategy_last_valid_at")),
            "source_snapshot_id": origin.get("source_snapshot_id"),
            "source_snapshot_sha256": origin.get("source_snapshot_sha256"),
            "opportunity_id": saved.get("opportunity_id"),
            "generation_id": saved.get("generation_id"),
            "generation_instance_id": saved.get("generation_instance_id"),
            "generation_started_at": saved.get("generation_started_at"),
            "market_context_id": saved.get("market_context_id"),
            "entry_plan_id": saved.get("entry_plan_id"),
            "signal_id": saved.get("signal_id"),
            "plan_hash": saved.get("plan_hash"),
            "symbol_only_join": False,
            "retrospective_nearest_event_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            **MUTATION_CONTRACT,
        }

        # Bind opportunity only from the exact Fresh Rotation source observation.
        if not row["opportunity_id"]:
            matches = opportunity_exact_matches(origin, opportunities)
            if len(matches) == 1:
                row["opportunity_id"] = str(matches[0]["opportunity_id"])
                row["opportunity_binding_proof"] = {
                    "method": "EXACT_FRESH_ROTATION_SOURCE_OBSERVATION",
                    "proof": matches[0]["proof"],
                }
            elif len(matches) > 1:
                row["status"] = "AMBIGUOUS_EXACT_OPPORTUNITY"
                counts[row["status"]] += 1
                rows.append(row)
                continue
            else:
                row["status"] = "WAIT_EXACT_OPPORTUNITY"
                counts[row["status"]] += 1
                rows.append(row)
                continue

        opportunity_id = str(row["opportunity_id"])
        if saved.get("opportunity_id") and saved.get("opportunity_id") != opportunity_id:
            raise ValueError("R2_OPPORTUNITY_BINDING_IMMUTABILITY_VIOLATION")

        if not row["generation_id"]:
            generation, generation_status = eligible_generation(
                origin, generation_by_opp.get(opportunity_id)
            )
            if generation is None:
                row["status"] = generation_status
                counts[row["status"]] += 1
                bindings[event_id] = {
                    **saved,
                    "opportunity_id": opportunity_id,
                    "opportunity_binding_proof": row.get("opportunity_binding_proof") or saved.get("opportunity_binding_proof"),
                }
                rows.append(row)
                continue
            row.update(generation)

        if saved.get("generation_instance_id") and saved.get("generation_instance_id") != row["generation_instance_id"]:
            raise ValueError("R2_GENERATION_BINDING_IMMUTABILITY_VIOLATION")

        phase_chain = current_phase_chain(
            opportunity_id=opportunity_id,
            generation=row,
            market_rows=market_rows,
            qualification_rows=qualification_rows,
        )
        row["current_phase_chain"] = phase_chain

        ready_matches = exact_ready_matches(
            origin=origin,
            opportunity_id=opportunity_id,
            generation=row,
            ready_signals=ready_signals,
        )
        if len(ready_matches) > 1:
            row["status"] = "AMBIGUOUS_EXACT_READY"
        elif len(ready_matches) == 1:
            ready = ready_matches[0]
            row.update({
                "market_context_id": ready["market_context_id"],
                "entry_plan_id": ready["entry_plan_id"],
                "entry_plan_native_field": ready["entry_plan_native_field"],
                "entry_plan_identity_alias": ready["entry_plan_identity_alias"],
                "signal_id": ready["signal_id"],
                "plan_hash": ready["plan_hash"],
                "decision_at": ready["decision_at"],
                "research_annotation": annotation(origin, ready),
                "status": "READY_EXACT_LINEAGE",
            })
        else:
            row["research_annotation"] = annotation(origin, None)
            row["status"] = "WAIT_EXACT_READY"

        counts[row["status"]] += 1
        bindings[event_id] = {
            "opportunity_id": opportunity_id,
            "opportunity_binding_proof": row.get("opportunity_binding_proof") or saved.get("opportunity_binding_proof"),
            "generation_id": row.get("generation_id"),
            "generation_instance_id": row.get("generation_instance_id"),
            "generation_started_at": row.get("generation_started_at"),
            "market_context_id": row.get("market_context_id"),
            "entry_plan_id": row.get("entry_plan_id"),
            "signal_id": row.get("signal_id"),
            "plan_hash": row.get("plan_hash"),
        }
        rows.append(row)

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS",
        "observed_at": iso(now),
        "origin_event_count": len(rows),
        "status_counts": dict(counts),
        "exact_opportunity_bound": sum(bool(r.get("opportunity_id")) for r in rows),
        "exact_generation_instance_bound": sum(bool(r.get("generation_instance_id")) for r in rows),
        "ready_exact_lineage_count": sum(r.get("status") == "READY_EXACT_LINEAGE" for r in rows),
        "generation_id_reuse_guard": "generation_id + generation_started_at instance proof",
        "entry_plan_identity_semantics": "entry_plan_id aliases native Unified BS entry_policy_id explicitly",
        "origin_primary_strategy": "DEFERRED_TO_R3_STRATEGY_OWNER_V2",
        "symbol_only_join": False,
        "retrospective_nearest_event_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    prior.update({
        "schema_version": SCHEMA_VERSION,
        "updated_at": iso(now),
        "bindings": bindings,
    })
    return {"summary": summary, "rows": rows}, prior


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--r1-events", type=Path, default=DEFAULT_R1_EVENTS)
    parser.add_argument("--opportunity", type=Path, default=DEFAULT_OPPORTUNITY)
    parser.add_argument("--market", type=Path, default=DEFAULT_MARKET)
    parser.add_argument("--generation", type=Path, default=DEFAULT_GENERATION)
    parser.add_argument("--qualification", type=Path, default=DEFAULT_QUALIFICATION)
    parser.add_argument("--ready", type=Path, default=DEFAULT_READY)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    args = parser.parse_args()

    roots = args.state_root
    state_path = roots / "state.json"
    prior = load_state(state_path)
    payload, state = build_bridge(
        origins=load_jsonl(args.r1_events),
        opportunity_state=load_json(args.opportunity),
        market_state=load_json(args.market),
        generation_state=load_json(args.generation),
        qualification_state=load_json(args.qualification),
        ready_state=load_json(args.ready),
        prior_state=prior,
    )
    roots.mkdir(parents=True, exist_ok=True)
    atomic_json(roots / "latest.json", payload["summary"])
    write_jsonl(roots / "lineage.jsonl", payload["rows"])
    ready_annotations = [
        {
            "signal_id": row["signal_id"],
            "origin_event_id": row["origin_event_id"],
            "research_annotation": row["research_annotation"],
            "opportunity_id": row["opportunity_id"],
            "generation_id": row["generation_id"],
            "generation_instance_id": row["generation_instance_id"],
            "market_context_id": row["market_context_id"],
            "entry_plan_id": row["entry_plan_id"],
            "plan_hash": row["plan_hash"],
        }
        for row in payload["rows"]
        if row.get("status") == "READY_EXACT_LINEAGE"
    ]
    write_jsonl(roots / "ready_research_annotations.jsonl", ready_annotations)
    atomic_json(state_path, state)
    print(json.dumps(payload["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
