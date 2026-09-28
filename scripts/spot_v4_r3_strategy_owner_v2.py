#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.strategy_matrix_shadow import CELL_RULES, MATRIX_CELLS

MODEL = "SPOT_V4_R3_STRATEGY_OWNER_V2"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R1_EVENTS = APP_ROOT / "research/spot_v4_r1_origin_strategy_preservation_v1/origin_events.jsonl"
DEFAULT_R2_LINEAGE = APP_ROOT / "research/spot_v4_r2_exact_lineage_bridge_v1/lineage.jsonl"
DEFAULT_READY = APP_ROOT / "research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_r3_strategy_owner_v2"
DEFAULT_PHASE_B_FULL = Path("/mnt/spot/ext/research/spot_v4_sgt2_phase_b_40_v1/full_matrix_origin_events.jsonl")
DEFAULT_PHASE_B_H6 = Path("/mnt/spot/ext/research/spot_v4_sgt2_phase_b_40_v1/h6_origin_lineage.jsonl")

MOMENTUM_STATUS = "UNDER_SPECIFIED_AFTER_RS_SPLIT"
PATTERN_COMPLETE = "MEANINGFUL_EXISTING_TECHNICAL_RULES"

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

MATRIX_ORDER = {cell: idx for idx, cell in enumerate(MATRIX_CELLS)}


def _dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if out.tzinfo is None:
        out = out.replace(tzinfo=UTC)
    return out.astimezone(UTC)


def _iso(value: Any) -> str | None:
    value = _dt(value)
    return value.isoformat().replace("+00:00", "Z") if value else None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def _write_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(dict(row), sort_keys=True) + "\n" for row in rows))
    os.replace(tmp, path)


def _split_cell(cell: str) -> tuple[str, str]:
    value = str(cell or "").upper()
    for lane in ("FAST", "MEDIUM", "SWING"):
        prefix = lane + "_"
        if value.startswith(prefix):
            return lane, value[len(prefix):]
    return "UNKNOWN", value


def _semantic_complete(strategy: str) -> bool:
    return str(strategy or "").upper() != "MOMENTUM"


def _pattern_rank(value: Any) -> int:
    return 1 if str(value or "") == PATTERN_COMPLETE else 0


def _rule_count(cell: str) -> int:
    return len(CELL_RULES.get(str(cell), ()))


def normalize_candidate(raw: Mapping[str, Any]) -> dict[str, Any]:
    cell = str(raw.get("cell") or "").upper()
    lane, family = _split_cell(cell)
    strategy = str(raw.get("strategy") or family).upper()
    first_seen = _iso(raw.get("origin_first_seen_at") or raw.get("snapshot_at"))
    return {
        "cell": cell,
        "lane": str(raw.get("lane") or lane).upper(),
        "strategy": strategy,
        "origin_first_seen_at": first_seen,
        "origin_valid_until": _iso(raw.get("origin_valid_until") or raw.get("lineage_valid_until")),
        "full_match": raw.get("full_match", True),
        "selection_overlay_pass": raw.get("selection_overlay_pass", True),
        "pattern_match": raw.get("pattern_match", True),
        "pattern_completeness": raw.get("pattern_completeness"),
        "technical_semantics_status": (
            MOMENTUM_STATUS if strategy == "MOMENTUM" else "COMPLETE_EXISTING_TECHNICAL_RULES"
        ),
        "rule_count": _rule_count(cell),
        "matrix_order": MATRIX_ORDER.get(cell, 999),
    }


def select_owner(candidates: list[Mapping[str, Any]], *, canonical_lane: str) -> dict[str, Any]:
    lane = str(canonical_lane or "").upper()
    if lane not in {"FAST", "MEDIUM", "SWING"}:
        return {
            "status": "WAIT_CANONICAL_LANE",
            "owner_cell": None,
            "origin_primary_strategy": None,
            "owner_lane": None,
            "promotion_semantics_eligible": False,
        }

    normalized = [normalize_candidate(x) for x in candidates]
    exact_lane = [x for x in normalized if x["lane"] == lane]
    if not exact_lane:
        return {
            "status": "WAIT_EXACT_LANE_ORIGIN",
            "owner_cell": None,
            "origin_primary_strategy": None,
            "owner_lane": lane,
            "promotion_semantics_eligible": False,
            "candidate_count": len(normalized),
            "exact_lane_candidate_count": 0,
        }

    viable = [
        x for x in exact_lane
        if x["full_match"] is True
        and x["selection_overlay_pass"] is True
        and x["pattern_match"] is True
    ]
    if not viable:
        return {
            "status": "WAIT_COMPLETE_ORIGIN_EVIDENCE",
            "owner_cell": None,
            "origin_primary_strategy": None,
            "owner_lane": lane,
            "promotion_semantics_eligible": False,
            "candidate_count": len(normalized),
            "exact_lane_candidate_count": len(exact_lane),
        }

    complete = [x for x in viable if _semantic_complete(x["strategy"])]
    pool = complete or viable

    # No outcome information enters this order. Semantic completeness is
    # evaluated first so RS-derived Momentum never suppresses a complete
    # technical family. Then preserve the earliest causal origin. Rule-count
    # specificity and matrix order are deterministic tie-breakers only.
    pool.sort(
        key=lambda x: (
            -_pattern_rank(x["pattern_completeness"]),
            _dt(x["origin_first_seen_at"]) or datetime.max.replace(tzinfo=UTC),
            -int(x["rule_count"]),
            int(x["matrix_order"]),
            x["cell"],
        )
    )
    owner = pool[0]
    families = sorted({x["strategy"] for x in viable})
    return {
        "status": (
            "OWNER_RESOLVED_RESEARCH_ONLY"
            if _semantic_complete(owner["strategy"])
            else "OWNER_RESOLVED_MOMENTUM_SEMANTICS_BLOCKED"
        ),
        "owner_cell": owner["cell"],
        "owner_lane": owner["lane"],
        "origin_primary_strategy": owner["strategy"],
        "owner_first_seen_at": owner["origin_first_seen_at"],
        "owner_valid_until": owner["origin_valid_until"],
        "promotion_semantics_eligible": _semantic_complete(owner["strategy"]),
        "momentum_semantics_status": (
            None if owner["strategy"] != "MOMENTUM" else MOMENTUM_STATUS
        ),
        "candidate_count": len(normalized),
        "exact_lane_candidate_count": len(exact_lane),
        "viable_candidate_count": len(viable),
        "family_set": families,
        "family_conflict_observed": len(families) > 1,
        "selection_trace": {
            "canonical_lane_required": lane,
            "semantic_completeness_first": True,
            "first_seen_chronology": "EARLIEST",
            "pattern_completeness": "PREFER_MEANINGFUL_EXISTING_TECHNICAL_RULES",
            "selection_overlay_pass_required": True,
            "rule_specificity_tiebreak": "DESC_RULE_COUNT",
            "final_tiebreak": "STABLE_MATRIX_ORDER",
            "outcome_used": False,
            "future_mfe_used": False,
        },
    }


def phase_b_replay(full_events: list[Mapping[str, Any]], anchors: list[Mapping[str, Any]]) -> dict[str, Any]:
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in full_events:
        row = dict(raw)
        symbol = str(row.get("symbol") or "")
        if symbol:
            by_symbol[symbol].append(row)

    rows: list[dict[str, Any]] = []
    for anchor_raw in anchors:
        anchor = dict(anchor_raw)
        ready = _dt(anchor.get("ready_at"))
        lane = str(anchor.get("entry_state_lane") or "").upper()
        symbol = str(anchor.get("symbol") or "")
        candidates: list[dict[str, Any]] = []
        if ready is not None:
            for event in by_symbol.get(symbol, []):
                start = _dt(event.get("snapshot_at"))
                end = _dt(event.get("lineage_valid_until"))
                if not start or not end or not (start <= ready <= end):
                    continue
                if str(event.get("lane") or "").upper() != lane:
                    continue
                candidates.append({
                    "cell": event.get("cell"),
                    "lane": event.get("lane"),
                    "strategy": event.get("strategy"),
                    "origin_first_seen_at": event.get("snapshot_at"),
                    "origin_valid_until": event.get("lineage_valid_until"),
                    "pattern_completeness": event.get("pattern_completeness"),
                    "full_match": True,
                    "pattern_match": True,
                    "selection_overlay_pass": True,
                })

        owner = select_owner(candidates, canonical_lane=lane)
        rows.append({
            "signal_id": anchor.get("signal_id"),
            "symbol": symbol,
            "ready_at": anchor.get("ready_at"),
            "canonical_lane": lane,
            "entry_state_strategy": anchor.get("entry_state_strategy"),
            "origin_strategy_matches": list(anchor.get("origin_strategy_matches") or []),
            **owner,
            "owner_differs_from_entry_state": bool(
                owner.get("origin_primary_strategy")
                and owner.get("origin_primary_strategy") != anchor.get("entry_state_strategy")
            ),
            "outcome_used_for_owner": False,
            "future_mfe_used_for_owner": False,
        })

    counts = Counter(str(x.get("owner_cell") or x.get("status")) for x in rows)
    families = Counter(
        str(x["origin_primary_strategy"]) for x in rows if x.get("origin_primary_strategy")
    )
    years: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if row.get("origin_primary_strategy"):
            years[str(row.get("ready_at") or "")[:4]][str(row["origin_primary_strategy"])] += 1

    return {
        "summary": {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "PASS_R3_PHASE_B_OWNER_REPLAY",
            "anchor_count": len(rows),
            "resolved_owner_count": sum(bool(x.get("origin_primary_strategy")) for x in rows),
            "unresolved_owner_count": sum(not bool(x.get("origin_primary_strategy")) for x in rows),
            "owner_differs_from_entry_state_count": sum(bool(x.get("owner_differs_from_entry_state")) for x in rows),
            "multi_candidate_count": sum(int(x.get("viable_candidate_count") or 0) > 1 for x in rows),
            "owner_cell_counts": dict(counts),
            "owner_family_counts": dict(families),
            "owner_family_counts_by_year": {year: dict(counter) for year, counter in sorted(years.items())},
            "momentum_owner_count": sum(x.get("origin_primary_strategy") == "MOMENTUM" for x in rows),
            "promotion_semantics_blocked_count": sum(
                x.get("origin_primary_strategy") is not None
                and x.get("promotion_semantics_eligible") is not True
                for x in rows
            ),
            "future_mfe_used": False,
            "outcome_used": False,
            "historical_rows_count_as_forward_promotion_evidence": False,
            "target_distribution_imposed": False,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            **MUTATION_CONTRACT,
        },
        "rows": rows,
    }


def forward_owner_rows(
    *,
    origins: list[Mapping[str, Any]],
    r2_lineage: list[Mapping[str, Any]],
    ready_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    origin_by_id = {str(x.get("origin_event_id") or ""): dict(x) for x in origins if x.get("origin_event_id")}
    ready_by_signal = {
        str(x.get("signal_id") or ""): dict(x)
        for x in ready_state.get("signals") or []
        if isinstance(x, Mapping) and x.get("signal_id")
    }
    rows: list[dict[str, Any]] = []
    for link_raw in r2_lineage:
        link = dict(link_raw)
        if link.get("status") != "READY_EXACT_LINEAGE":
            continue
        event_id = str(link.get("origin_event_id") or "")
        signal_id = str(link.get("signal_id") or "")
        origin = origin_by_id.get(event_id)
        ready = ready_by_signal.get(signal_id)
        if not origin or not ready:
            continue
        plan = ready.get("plan") if isinstance(ready.get("plan"), Mapping) else {}
        lane = str(plan.get("lane") or ready.get("lane") or "").upper()
        owner = select_owner(
            [x for x in origin.get("origin_strategy_evidence") or [] if isinstance(x, Mapping)],
            canonical_lane=lane,
        )
        rows.append({
            "origin_event_id": event_id,
            "signal_id": signal_id,
            "opportunity_id": link.get("opportunity_id"),
            "generation_id": link.get("generation_id"),
            "generation_instance_id": link.get("generation_instance_id"),
            "market_context_id": link.get("market_context_id"),
            "entry_plan_id": link.get("entry_plan_id"),
            "canonical_lane": lane,
            "origin_strategy_matches": list(origin.get("origin_strategy_matches") or []),
            **owner,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "future_source_read": False,
            "outcome_source_read": False,
            **MUTATION_CONTRACT,
        })
    return rows


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--r1-events", type=Path, default=DEFAULT_R1_EVENTS)
    p.add_argument("--r2-lineage", type=Path, default=DEFAULT_R2_LINEAGE)
    p.add_argument("--ready", type=Path, default=DEFAULT_READY)
    p.add_argument("--phase-b-full", type=Path, default=DEFAULT_PHASE_B_FULL)
    p.add_argument("--phase-b-h6", type=Path, default=DEFAULT_PHASE_B_H6)
    p.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    p.add_argument("--forward-only", action="store_true")
    args = p.parse_args()

    args.state_root.mkdir(parents=True, exist_ok=True)
    if args.forward_only:
        latest_path = args.state_root / "latest.json"
        if not latest_path.is_file():
            raise RuntimeError("R3_FORWARD_ONLY_REQUIRES_FROZEN_REPLAY_BASELINE")
        summary = _load_json(latest_path)
        replay = None
    else:
        replay = phase_b_replay(_load_jsonl(args.phase_b_full), _load_jsonl(args.phase_b_h6))
        summary = dict(replay["summary"])

    forward = forward_owner_rows(
        origins=_load_jsonl(args.r1_events),
        r2_lineage=_load_jsonl(args.r2_lineage),
        ready_state=_load_json(args.ready),
    )
    summary.update({
        "observed_at": _iso(datetime.now(UTC)),
        "forward_exact_lineage_owner_count": len(forward),
        "forward_status": (
            "ACTIVE_FORWARD_SHADOW"
            if forward
            else "WAIT_R2_POST_ORIGIN_EXACT_READY"
        ),
        "scheduler_mode": "FORWARD_ONLY_NO_PHASE_B_REPLAY" if args.forward_only else "FULL_REPLAY_AND_FORWARD",
        "owner_policy_sha256": _sha({
            "matrix_order": list(MATRIX_CELLS),
            "momentum_status": MOMENTUM_STATUS,
            "lane_required": True,
            "selection": "semantic completeness -> pattern completeness -> chronology -> rule specificity -> matrix order",
        }),
    })

    _atomic_json(args.state_root / "latest.json", summary)
    if replay is not None:
        _write_jsonl(args.state_root / "phase_b_owner_replay.jsonl", replay["rows"])
    _write_jsonl(args.state_root / "forward_owners.jsonl", forward)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
