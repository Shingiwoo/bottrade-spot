from __future__ import annotations

"""Forward-only Entry Planner + Persistent Setup Episode shadow runner.

The runner is deliberately isolated from READY, Telegram, paper execution and
live orders.  It consumes Strategy Matrix point-in-time inputs directly rather
than Matrix outcome-ranked summaries.  The first invocation creates an
activation watermark and performs no historical backfill.
"""

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4.entry_planner_outcome import (
    apply_observation,
    attach_detection_outcome,
    new_outcome,
    outcome_contract,
)
from screener_v33.spot_v4.entry_planner_shadow import (
    bind_episode,
    build_entry_plan,
    planner_contract,
)
from screener_v33.spot_v4.persistent_setup_episode import (
    bind_entry_plan,
    episode_contract,
    find_compatible_episode,
    matrix_cell_parts,
    normalized_setup_family,
    open_episode,
    strategy_id_for_cell,
    terminalize_episode,
    update_episode,
)
from screener_v33.spot_v4.strategy_matrix_shadow import (
    evaluate_matrix,
    extract_facts,
    matrix_contract,
)

MODEL = "SPOT_V4_ENTRY_PLANNER_PERSISTENT_EPISODE_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"


def _now() -> datetime:
    return datetime.now(UTC)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _records(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return result
    for item in sorted(path.glob("*.json")):
        row = _load(item)
        if not row:
            continue
        key = str(row.get("detection_id") or item.stem)
        result[key] = row
    return result


def _cell_geometry(record: Mapping[str, Any] | None, matrix_cell: str) -> dict[str, Any]:
    if not isinstance(record, Mapping) or record.get("immutable_snapshot") is not True:
        return {}
    by_cell = record.get("by_matrix_cell")
    if not isinstance(by_cell, Mapping):
        return {}
    payload = by_cell.get(str(matrix_cell).upper())
    if not isinstance(payload, Mapping):
        return {}
    if payload.get("status") != "READY_FOR_PLANNER":
        return {}
    result = dict(payload)
    result["immutable_snapshot"] = True
    result.setdefault("observed_at", record.get("observed_at"))
    result.setdefault("snapshot_as_of", record.get("observed_at"))
    return result


def _episodes(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return result
    for item in sorted(path.glob("EP-*.json")):
        row = _load(item)
        episode_id = str(row.get("episode_id") or item.stem)
        if row:
            result[episode_id] = row
    return result


def _latest_member_observation(
    episode: Mapping[str, Any], current: Mapping[str, Mapping[str, Any]]
) -> tuple[str | None, dict[str, Any]]:
    selected_id: str | None = None
    selected: dict[str, Any] = {}
    selected_at: datetime | None = None
    for detection_id in episode.get("member_detection_ids") or []:
        row = current.get(str(detection_id))
        if not isinstance(row, Mapping):
            continue
        at = _ts(row.get("last_settled_at") or row.get("registered_at"))
        price = _float(row.get("current_price"))
        if at is None or price is None or price <= 0:
            continue
        if selected_at is None or at > selected_at:
            selected_id = str(detection_id)
            selected = dict(row)
            selected_at = at
    return selected_id, selected


def _activation_summary(*, observed_at: str, watermark: str, output_root: Path) -> dict[str, Any]:
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": observed_at,
        "status": "ACTIVATED_NO_BACKFILL",
        "activation_watermark_at": watermark,
        "historical_backfill": False,
        "forward_only": True,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "market_fetch": False,
        "selection_uses_outcome": False,
        "output_root": str(output_root),
        "matrix_contract": matrix_contract(),
        "episode_contract": episode_contract(),
        "planner_contract": planner_contract(),
        "outcome_contract": outcome_contract(),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def _candidate_after_watermark(registration: Mapping[str, Any], watermark: datetime) -> bool:
    at = _ts(
        registration.get("detection_executable_fill_at")
        or registration.get("observer_registered_at")
        or registration.get("first_discovered_at")
    )
    return bool(at is not None and at > watermark)


def _plan_path(output_root: Path, entry_plan_id: str) -> Path:
    return output_root / "plans" / f"{entry_plan_id}.json"


def _outcome_path(output_root: Path, entry_plan_id: str) -> Path:
    return output_root / "outcomes" / f"{entry_plan_id}.json"


def _episode_path(output_root: Path, episode_id: str) -> Path:
    return output_root / "episodes" / f"{episode_id}.json"


def _attempt_path(output_root: Path, detection_id: str, matrix_cell: str) -> Path:
    safe = f"{detection_id}__{matrix_cell}".replace("/", "_")
    return output_root / "plan_attempts" / f"{safe}.json"


def run(
    *,
    early_root: Path,
    macro_root: Path,
    output_root: Path,
    geometry_root: Path | None = None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = observed_at or _now()
    now_iso = _iso(now)
    output_root.mkdir(parents=True, exist_ok=True)
    activation_path = output_root / "activation.json"

    if not activation_path.exists():
        activation = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activation_watermark_at": now_iso,
            "historical_backfill": False,
            "selection_uses_outcome": False,
            "execution_effect": EXECUTION_EFFECT,
        }
        _atomic_json(activation_path, activation)
        return _activation_summary(
            observed_at=now_iso,
            watermark=now_iso,
            output_root=output_root,
        )

    activation = _load(activation_path)
    watermark = _ts(activation.get("activation_watermark_at"))
    if watermark is None:
        raise RuntimeError("ACTIVATION_WATERMARK_INVALID")

    early = _records(early_root / "registrations")
    current = _records(early_root / "current")
    macro = _records(macro_root / "registrations")
    geometry = _records(geometry_root) if geometry_root is not None else {}
    episodes = _episodes(output_root / "episodes")

    source_after_watermark = 0
    matched_candidate_count = 0
    new_episode_count = 0
    reused_episode_count = 0
    complete_plan_count = 0
    evidence_missing_count = 0
    replacement_plan_count = 0
    exact_macro_join_count = 0
    candidate_samples: list[dict[str, Any]] = []

    registrations = sorted(
        early.values(),
        key=lambda row: str(row.get("detection_executable_fill_at") or ""),
    )
    for registration in registrations:
        if not _candidate_after_watermark(registration, watermark):
            continue
        source_after_watermark += 1
        detection_id = str(registration.get("detection_id") or "")
        macro_row = macro.get(detection_id)
        if macro_row:
            exact_macro_join_count += 1
        facts = extract_facts(registration, macro_row)
        matrix = evaluate_matrix(facts)
        matched_cells = [cell for cell, result in matrix.items() if result.get("matched")]
        for cell in matched_cells:
            matched_candidate_count += 1
            lane, family = matrix_cell_parts(cell)
            family = normalized_setup_family(family)
            strategy_id = strategy_id_for_cell(cell)
            compatible = find_compatible_episode(
                episodes.values(),
                strategy_id=strategy_id,
                symbol=str(registration.get("symbol") or ""),
                side="LONG",
                family=family,
                lane=lane,
                detected_at=registration.get("detection_executable_fill_at"),
            )
            if compatible is None:
                episode = open_episode(
                    strategy_id=strategy_id,
                    symbol=str(registration.get("symbol") or ""),
                    side="LONG",
                    family=family,
                    lane=lane,
                    detection_id=detection_id,
                    detected_at=registration.get("detection_executable_fill_at"),
                )
                new_episode_count += 1
            else:
                episode = update_episode(
                    compatible,
                    detection_id=detection_id,
                    detected_at=registration.get("detection_executable_fill_at"),
                    family=family,
                    lane=lane,
                )
                reused_episode_count += 1

            replace = False
            existing_plan_id = episode.get("entry_plan_id")
            if existing_plan_id:
                old_outcome = _load(_outcome_path(output_root, str(existing_plan_id)))
                if str(old_outcome.get("fill_state") or "").upper() == "INVALID_BEFORE_FILL":
                    replace = True

            should_attempt = not existing_plan_id or replace
            if should_attempt:
                geometry_row = _cell_geometry(geometry.get(detection_id), cell)
                plan = build_entry_plan(
                    early_registration=registration,
                    macro_registration=macro_row,
                    matrix_cell=cell,
                    decision_at=now,
                    causal_geometry=geometry_row,
                )
                plan = bind_episode(plan, episode)
                _atomic_json(_attempt_path(output_root, detection_id, cell), plan)
                if plan.get("entry_plan_state") == "WAITING_FOR_FILL":
                    if replace:
                        replacement_plan_count += 1
                    episode = bind_entry_plan(
                        episode,
                        entry_plan_id=str(plan["entry_plan_id"]),
                        created_at=now,
                        replace=replace,
                    )
                    plan = bind_episode(plan, episode)
                    _atomic_json(_plan_path(output_root, str(plan["entry_plan_id"])), plan)
                    if not _outcome_path(output_root, str(plan["entry_plan_id"])).exists():
                        _atomic_json(
                            _outcome_path(output_root, str(plan["entry_plan_id"])),
                            new_outcome(plan),
                        )
                    complete_plan_count += 1
                else:
                    evidence_missing_count += 1

            episodes[str(episode["episode_id"])] = episode
            _atomic_json(_episode_path(output_root, str(episode["episode_id"])), episode)
            if len(candidate_samples) < 20:
                candidate_samples.append(
                    {
                        "detection_id": detection_id,
                        "symbol": registration.get("symbol"),
                        "matrix_cell": cell,
                        "episode_id": episode.get("episode_id"),
                        "entry_plan_id": episode.get("entry_plan_id"),
                        "generation_count": episode.get("generation_count"),
                        "replacement_count": episode.get("replacement_count"),
                        "selection_uses_outcome": False,
                    }
                )

    filled_count = 0
    invalid_before_fill_count = 0
    terminal_count = 0
    outcome_updated_count = 0
    for episode_id, episode in list(episodes.items()):
        plan_id = episode.get("entry_plan_id")
        if not plan_id or str(episode.get("episode_state") or "").upper() == "TERMINAL":
            continue
        plan = _load(_plan_path(output_root, str(plan_id)))
        outcome = _load(_outcome_path(output_root, str(plan_id)))
        if not plan or not outcome:
            continue
        observation_detection_id, observation = _latest_member_observation(episode, current)
        if observation:
            before = json.dumps(outcome, sort_keys=True, default=str)
            outcome = apply_observation(
                plan,
                outcome,
                observed_at=observation.get("last_settled_at") or observation.get("registered_at"),
                current_price=observation.get("current_price"),
            )
            detection_id = str(outcome.get("detection_id") or "")
            if detection_id and detection_id in current:
                outcome = attach_detection_outcome(
                    outcome,
                    detection_current=current[detection_id],
                )
            after = json.dumps(outcome, sort_keys=True, default=str)
            if before != after:
                outcome_updated_count += 1
                _atomic_json(_outcome_path(output_root, str(plan_id)), outcome)

            latest_price = _float(observation.get("current_price"))
            thesis_invalid = _float(plan.get("thesis_invalid"))
            if (
                latest_price is not None
                and thesis_invalid is not None
                and latest_price <= thesis_invalid
            ):
                episode = terminalize_episode(
                    episode,
                    reason="THESIS_INVALIDATED",
                    terminal_at=observation.get("last_settled_at") or now,
                )
            elif str(outcome.get("fill_state") or "").upper() == "INVALID_BEFORE_FILL":
                episode["episode_state"] = "ENTRY_MISSED_WAIT_RETEST"
            elif str(outcome.get("fill_state") or "").upper() == "FILLED":
                episode["episode_state"] = "FILLED"
                targets = outcome.get("targets") or []
                if targets and int(outcome.get("highest_tp_hit") or 0) >= len(targets):
                    episode = terminalize_episode(
                        episode,
                        reason="TARGET_TERMINAL",
                        terminal_at=observation.get("last_settled_at") or now,
                    )
            episode["last_observation_detection_id"] = observation_detection_id
            _atomic_json(_episode_path(output_root, episode_id), episode)
            episodes[episode_id] = episode

        state = str(outcome.get("fill_state") or "").upper()
        if state == "FILLED":
            filled_count += 1
        elif state == "INVALID_BEFORE_FILL":
            invalid_before_fill_count += 1
        if str(episode.get("episode_state") or "").upper() == "TERMINAL":
            terminal_count += 1

    episode_state_counts: dict[str, int] = {}
    for episode in episodes.values():
        state = str(episode.get("episode_state") or "UNKNOWN").upper()
        episode_state_counts[state] = episode_state_counts.get(state, 0) + 1

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": now_iso,
        "status": "PASS_SHADOW_CYCLE",
        "activation_watermark_at": _iso(watermark),
        "forward_only": True,
        "historical_backfill": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "market_fetch": False,
        "selection_uses_outcome": False,
        "outcome_selection_feedback": "FORBIDDEN",
        "source_contract": {
            "early_entry": "POINT_IN_TIME_REGISTRATION_AFTER_ACTIVATION_ONLY",
            "macro_context": "EXACT_DETECTION_ID_JOIN",
            "matrix": "DIRECT_CAUSAL_EVALUATION_NOT_OUTCOME_RANKED_SUMMARY",
            "causal_geometry": "OPTIONAL_EXISTING_PROVIDER_OR_EVIDENCE_MISSING",
            "forward_price": "CURRENT_PRICE_PLUS_LAST_SETTLED_AT_ONLY",
            "detection_outcome": "POST_SELECTION_PAIRED_REPORTING_ONLY",
        },
        "counts": {
            "early_registration_total": len(early),
            "source_after_watermark": source_after_watermark,
            "exact_macro_join_count": exact_macro_join_count,
            "matched_candidate_count": matched_candidate_count,
            "episode_total": len(episodes),
            "new_episode_count": new_episode_count,
            "reused_episode_count": reused_episode_count,
            "complete_plan_count": complete_plan_count,
            "evidence_missing_plan_attempt_count": evidence_missing_count,
            "replacement_plan_count": replacement_plan_count,
            "outcome_updated_count": outcome_updated_count,
            "filled_count": filled_count,
            "invalid_before_fill_count": invalid_before_fill_count,
            "terminal_count": terminal_count,
        },
        "episode_state_counts": episode_state_counts,
        "candidate_samples": candidate_samples,
        "matrix_contract": matrix_contract(),
        "episode_contract": episode_contract(),
        "planner_contract": planner_contract(),
        "outcome_contract": outcome_contract(),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--geometry-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    research = args.app_root / "research"
    early_root = args.early_root or research / "spot_v4_early_entry_shadow_v1"
    macro_root = args.macro_root or research / "spot_v4_macro_context_v1"
    geometry_root = args.geometry_root or research / "spot_v4_causal_geometry_freezer_adapter_v1" / "snapshots"
    output_root = args.output_root or research / "spot_v4_entry_planner_persistent_episode_shadow_v1"
    summary = run(
        early_root=early_root,
        macro_root=macro_root,
        geometry_root=geometry_root,
        output_root=output_root,
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
