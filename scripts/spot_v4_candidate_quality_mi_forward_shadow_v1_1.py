#!/usr/bin/env python3
from __future__ import annotations

"""
CQMI V1.1 read-only pre-READY consumer.

This consumer adds a separate pre-READY lane beside CQMI V1.

Identity contract:

PRE_READY:
    candidate_key
    symbol
    generation_id

READY transition:
    exact (symbol, generation_id)
    -> canonical CQMI V1 signal_id

MI:
    never joined by symbol or time window
    exact canonical_record_id == READY signal_id only

Outcome:
    unavailable before READY
    canonical Spot settlement allowed only after exact READY transition

The consumer performs no market fetch and mutates no production decision
surface.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping


MODEL = "SPOT_V4_CANDIDATE_QUALITY_MI_FORWARD_SHADOW_V1_1"
SCHEMA_VERSION = "1.1.0"

PQR_MODEL = "SPOT_V4_PRE_READY_QUALITY_EXPORT_V1"

EXECUTION_EFFECT = "NONE"
READY_MUTATION = "NO"
RANKING_MUTATION = "NO"
TELEGRAM_EFFECT = "NONE"
MI_MUTATION = "NO"
MARKET_FETCH = "NO"

PRE_READY_STATES = frozenset(
    {
        "V4_ARMED",
        "V4_BLOCKED_CURRENT_GENERATION",
        "V4_READY_STALE_NOT_FROZEN",
    }
)

FORBIDDEN_OUTCOME_KEYS = frozenset(
    {
        "ordered_tp1_replay",
        "mfe_pct",
        "mae_pct",
        "tp1_first",
        "stop_first",
        "settlement",
        "outcome_label",
        "outcome_class",
    }
)

FORBIDDEN_OUTCOME_VALUES = frozenset(
    {
        "TP1_FIRST",
        "STOP_FIRST",
    }
)


def canonical(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def digest(value: Any) -> str:
    return hashlib.sha256(
        canonical(value).encode("utf-8")
    ).hexdigest()


def atomic_json(
    path: Path,
    payload: Mapping[str, Any],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temp = path.with_name(
        f".{path.name}.{os.getpid()}.tmp"
    )

    temp.write_text(
        json.dumps(
            dict(payload),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    os.replace(
        temp,
        path,
    )


def immutable_json(
    path: Path,
    payload: Mapping[str, Any],
) -> bool:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    encoded = (
        json.dumps(
            dict(payload),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            default=str,
        )
        + "\n"
    )

    try:
        fd = os.open(
            path,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL,
            0o644,
        )

    except FileExistsError:
        existing = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

        if digest(existing) != digest(
            dict(payload)
        ):
            raise RuntimeError(
                "IMMUTABLE_COLLISION:"
                + str(path)
            )

        return False

    with os.fdopen(
        fd,
        "w",
        encoding="utf-8",
    ) as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(
            handle.fileno()
        )

    return True


def iter_jsonl(
    path: Path,
) -> Iterable[dict[str, Any]]:
    try:
        handle = path.open(
            "r",
            encoding="utf-8",
            errors="replace",
        )
    except OSError:
        return []

    rows: list[dict[str, Any]] = []

    with handle:
        for raw in handle:
            try:
                row = json.loads(raw)
            except json.JSONDecodeError:
                continue

            if isinstance(
                row,
                Mapping,
            ):
                rows.append(
                    dict(row)
                )

    return rows


def json_files(
    root: Path,
) -> Iterable[tuple[Path, dict[str, Any]]]:
    if not root.is_dir():
        return []

    rows: list[
        tuple[
            Path,
            dict[str, Any],
        ]
    ] = []

    for path in sorted(
        root.glob("*.json")
    ):
        try:
            row = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )
        except (
            OSError,
            json.JSONDecodeError,
        ):
            continue

        if isinstance(
            row,
            Mapping,
        ):
            rows.append(
                (
                    path,
                    dict(row),
                )
            )

    return rows


def forbidden_outcome_paths(
    value: Any,
    *,
    prefix: str = "$",
) -> list[str]:
    found: list[str] = []

    if isinstance(
        value,
        Mapping,
    ):
        for key, child in value.items():
            text = str(key)

            path = (
                prefix
                + "."
                + text
            )

            if text.lower() in FORBIDDEN_OUTCOME_KEYS:
                found.append(path)

            found.extend(
                forbidden_outcome_paths(
                    child,
                    prefix=path,
                )
            )

    elif isinstance(
        value,
        (list, tuple),
    ):
        for index, child in enumerate(
            value
        ):
            found.extend(
                forbidden_outcome_paths(
                    child,
                    prefix=(
                        prefix
                        + "["
                        + str(index)
                        + "]"
                    ),
                )
            )

    elif isinstance(
        value,
        str,
    ):
        if (
            value.strip().upper()
            in FORBIDDEN_OUTCOME_VALUES
        ):
            found.append(prefix)

    return found


def build_pre_ready_snapshot(
    row: Mapping[str, Any],
    *,
    observed_at: datetime,
) -> dict[str, Any]:
    if (
        str(
            row.get("model")
            or ""
        )
        != PQR_MODEL
    ):
        raise ValueError(
            "PQR_MODEL_REQUIRED"
        )

    state = str(
        row.get("state")
        or ""
    )

    if state not in PRE_READY_STATES:
        raise ValueError(
            "PRE_READY_STATE_REQUIRED"
        )

    candidate_key = str(
        row.get("candidate_key")
        or ""
    ).strip()

    symbol = str(
        row.get("symbol")
        or ""
    ).strip().upper()

    generation_id = str(
        row.get("generation_id")
        or ""
    ).strip()

    if (
        not candidate_key
        or not symbol
        or not generation_id
    ):
        raise ValueError(
            "PRE_READY_IDENTITY_INCOMPLETE"
        )

    if (
        row.get(
            "outcome_used_for_selection"
        )
        is not False
    ):
        raise ValueError(
            "OUTCOME_SELECTION_FLAG_INVALID"
        )

    if (
        row.get(
            "outcome_payload_persisted"
        )
        is not False
    ):
        raise ValueError(
            "OUTCOME_PAYLOAD_FLAG_INVALID"
        )

    if (
        str(
            row.get("market_fetch")
            or ""
        )
        != "NO"
    ):
        raise ValueError(
            "MARKET_FETCH_CONTRACT_INVALID"
        )

    if (
        str(
            row.get(
                "indicator_recomputation"
            )
            or ""
        )
        != "NO"
    ):
        raise ValueError(
            "INDICATOR_RECOMPUTATION_CONTRACT_INVALID"
        )

    if (
        row.get(
            "production_mutation"
        )
        is not False
    ):
        raise ValueError(
            "PRODUCTION_MUTATION_CONTRACT_INVALID"
        )

    if (
        str(
            row.get("ready_mutation")
            or ""
        )
        != "NO"
    ):
        raise ValueError(
            "READY_MUTATION_CONTRACT_INVALID"
        )

    if (
        str(
            row.get("ranking_mutation")
            or ""
        )
        != "NO"
    ):
        raise ValueError(
            "RANKING_MUTATION_CONTRACT_INVALID"
        )

    if (
        str(
            row.get(
                "execution_effect"
            )
            or ""
        )
        != "NONE"
    ):
        raise ValueError(
            "EXECUTION_EFFECT_CONTRACT_INVALID"
        )

    forbidden = (
        forbidden_outcome_paths(
            row
        )
    )

    if forbidden:
        raise ValueError(
            "RETROSPECTIVE_EVIDENCE_PRESENT:"
            + ",".join(
                forbidden
            )
        )

    features = row.get(
        "quality_features"
    )

    if not isinstance(
        features,
        Mapping,
    ):
        raise ValueError(
            "QUALITY_FEATURES_REQUIRED"
        )

    return {
        "model":
            MODEL,

        "schema_version":
            SCHEMA_VERSION,

        "lane":
            "PRE_READY",

        "execution_effect":
            EXECUTION_EFFECT,

        "ready_mutation":
            READY_MUTATION,

        "ranking_mutation":
            RANKING_MUTATION,

        "telegram_effect":
            TELEGRAM_EFFECT,

        "mi_mutation":
            MI_MUTATION,

        "market_fetch":
            MARKET_FETCH,

        "candidate_key":
            candidate_key,

        "symbol":
            symbol,

        "generation_id":
            generation_id,

        "state":
            state,

        "trigger_at":
            row.get(
                "trigger_at"
            ),

        "accepted_at":
            row.get(
                "accepted_at"
            ),

        "rearm_state":
            row.get(
                "rearm_state"
            ),

        "blockers":
            [
                str(item)
                for item
                in (
                    row.get("blockers")
                    or []
                )
            ],

        "quality_features":
            dict(features),

        "observer_frozen_at":
            observed_at
            .astimezone(UTC)
            .isoformat(),

        "source_model":
            PQR_MODEL,

        "outcome_used_for_selection":
            False,

        "outcome_available_before_ready":
            False,

        "mi_join_before_ready":
            "PENDING",

        "aggregation_identity": {
            "symbol":
                symbol,

            "generation_id":
                generation_id,
        },
    }


def ready_index(
    cqmi_v1_candidates: Path,
) -> dict[
    tuple[str, str],
    list[dict[str, Any]],
]:
    out: dict[
        tuple[str, str],
        list[dict[str, Any]],
    ] = {}

    for _path, row in json_files(
        cqmi_v1_candidates
    ):
        symbol = str(
            row.get("symbol")
            or ""
        ).upper()

        generation_id = str(
            row.get("generation_id")
            or ""
        )

        signal_id = str(
            row.get("signal_id")
            or ""
        )

        if (
            not symbol
            or not generation_id
            or not signal_id
        ):
            continue

        key = (
            symbol,
            generation_id,
        )

        out.setdefault(
            key,
            [],
        ).append(
            row
        )

    return out


def compact_mi(
    row: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "annotation_id":
            row.get(
                "annotation_id"
            ),

        "canonical_record_id":
            row.get(
                "canonical_record_id"
            ),

        "canonical_event_at_ms":
            row.get(
                "canonical_event_at_ms"
            ),

        "annotation_observed_at_ms":
            row.get(
                "annotation_observed_at_ms"
            ),

        "annotation_delay_ms":
            row.get(
                "annotation_delay_ms"
            ),

        "event_time_eligible":
            row.get(
                "event_time_eligible"
            ),

        "mi_available":
            row.get(
                "mi_available"
            ),

        "mi_stale":
            row.get(
                "mi_stale"
            ),

        "mi_profile":
            row.get(
                "mi_profile"
            ),

        "mi_flow_state":
            row.get(
                "mi_flow_state"
            ),

        "mi_flow_watch":
            row.get(
                "mi_flow_watch"
            ),

        "mi_age_ms":
            row.get(
                "mi_age_ms"
            ),

        "mi_coverage_pct":
            row.get(
                "mi_coverage_pct"
            ),

        "mi_early_pump_score":
            row.get(
                "mi_early_pump_score"
            ),

        "mi_continuation_score":
            row.get(
                "mi_continuation_score"
            ),

        "mi_exhaustion_score":
            row.get(
                "mi_exhaustion_score"
            ),

        "mi_direction_hint":
            row.get(
                "mi_direction_hint"
            ),

        "primary_ab_eligible":
            row.get(
                "primary_ab_eligible"
            ),

        "primary_ab_group":
            row.get(
                "primary_ab_group"
            ),
    }


def mi_by_signal(
    path: Path,
    wanted: set[str],
) -> dict[str, dict[str, Any]]:
    found: dict[
        str,
        dict[str, Any],
    ] = {}

    if not wanted:
        return found

    for row in iter_jsonl(path):
        if (
            str(
                row.get("consumer")
                or ""
            ).upper()
            != "SPOT"
        ):
            continue

        signal_id = str(
            row.get(
                "canonical_record_id"
            )
            or ""
        )

        if signal_id not in wanted:
            continue

        found[
            signal_id
        ] = row

    return found


def frozen_signal_map(
    paper_dir: Path,
) -> dict[str, str]:
    result: dict[str, str] = {}

    frozen = (
        paper_dir
        / "frozen"
    )

    if not frozen.is_dir():
        return result

    for path in sorted(
        frozen.glob(
            "P4F-*.json"
        )
    ):
        try:
            row = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )
        except (
            OSError,
            json.JSONDecodeError,
        ):
            continue

        if not isinstance(
            row,
            Mapping,
        ):
            continue

        signal_id = str(
            row.get("signal_id")
            or ""
        )

        snapshot_id = str(
            row.get("snapshot_id")
            or ""
        )

        if signal_id and snapshot_id:
            result[
                signal_id
            ] = snapshot_id

    return result


def finalized_settlement(
    paper_dir: Path,
    snapshot_id: str,
) -> dict[str, Any] | None:
    path = (
        paper_dir
        / "settlements"
        / f"{snapshot_id}.json"
    )

    try:
        row = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )
    except (
        OSError,
        json.JSONDecodeError,
    ):
        return None

    if not isinstance(
        row,
        Mapping,
    ):
        return None

    if not bool(
        row.get("finalized")
    ):
        return None

    return dict(row)


def run_once(
    *,
    runtime_root: Path,
    pqr_records: Path,
    cqmi_v1_state: Path,
    mi_annotations: Path,
    state_dir: Path,
    observed_at: datetime,
) -> dict[str, Any]:

    paper_dir = (
        runtime_root
        / "paper"
    )

    pre_dir = (
        state_dir
        / "pre_ready_candidates"
    )

    links_dir = (
        state_dir
        / "ready_links"
    )

    mi_dir = (
        state_dir
        / "mi"
    )

    outcomes_dir = (
        state_dir
        / "outcomes"
    )

    created = 0
    duplicate = 0
    rejected = 0

    if pqr_records.is_dir():
        pqr_files = sorted(
            pqr_records.glob(
                "PQR-*.json"
            )
        )
    else:
        pqr_files = []

    for path in pqr_files:
        try:
            row = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )
        except (
            OSError,
            json.JSONDecodeError,
        ):
            rejected += 1
            continue

        if not isinstance(
            row,
            Mapping,
        ):
            rejected += 1
            continue

        try:
            snapshot = (
                build_pre_ready_snapshot(
                    row,
                    observed_at=observed_at,
                )
            )
        except ValueError:
            rejected += 1
            continue

        candidate_key = str(
            snapshot[
                "candidate_key"
            ]
        )

        target = (
            pre_dir
            / f"{candidate_key}.json"
        )

        if immutable_json(
            target,
            snapshot,
        ):
            created += 1
        else:
            duplicate += 1

    all_candidates: dict[
        str,
        dict[str, Any],
    ] = {}

    for _path, row in json_files(
        pre_dir
    ):
        candidate_key = str(
            row.get(
                "candidate_key"
            )
            or ""
        )

        if candidate_key:
            all_candidates[
                candidate_key
            ] = row

    index = ready_index(
        cqmi_v1_state
        / "candidates"
    )

    link_created = 0

    for (
        candidate_key,
        candidate,
    ) in all_candidates.items():

        identity = (
            str(
                candidate.get("symbol")
                or ""
            ).upper(),

            str(
                candidate.get(
                    "generation_id"
                )
                or ""
            ),
        )

        matches = index.get(
            identity,
            [],
        )

        if len(matches) > 1:
            raise RuntimeError(
                "AMBIGUOUS_READY_GENERATION_LINK:"
                + identity[0]
                + ":"
                + identity[1]
            )

        if not matches:
            continue

        ready = matches[0]

        signal_id = str(
            ready.get("signal_id")
            or ""
        )

        if not signal_id:
            raise RuntimeError(
                "READY_SIGNAL_ID_REQUIRED"
            )

        overlay = {
            "model":
                MODEL,

            "schema_version":
                SCHEMA_VERSION,

            "execution_effect":
                EXECUTION_EFFECT,

            "candidate_key":
                candidate_key,

            "symbol":
                identity[0],

            "generation_id":
                identity[1],

            "ready_signal_id":
                signal_id,

            "ready_snapshot_id":
                ready.get(
                    "snapshot_id"
                ),

            "pre_ready_state":
                candidate.get(
                    "state"
                ),

            "pre_ready_trigger_at":
                candidate.get(
                    "trigger_at"
                ),

            "ready_trigger_at":
                ready.get(
                    "trigger_at"
                ),

            "join_method":
                "EXACT_SYMBOL_GENERATION_ID",

            "fuzzy_join":
                False,
        }

        if immutable_json(
            links_dir
            / f"{candidate_key}.json",
            overlay,
        ):
            link_created += 1

    all_links: dict[
        str,
        dict[str, Any],
    ] = {}

    for _path, row in json_files(
        links_dir
    ):
        candidate_key = str(
            row.get(
                "candidate_key"
            )
            or ""
        )

        if candidate_key:
            all_links[
                candidate_key
            ] = row

    pending_mi = {
        candidate_key:
            str(
                link.get(
                    "ready_signal_id"
                )
                or ""
            )
        for (
            candidate_key,
            link,
        ) in all_links.items()
        if not (
            mi_dir
            / f"{candidate_key}.json"
        ).exists()
    }

    wanted = {
        signal_id
        for signal_id
        in pending_mi.values()
        if signal_id
    }

    mi_matches = mi_by_signal(
        mi_annotations,
        wanted,
    )

    mi_created = 0

    for (
        candidate_key,
        signal_id,
    ) in pending_mi.items():

        annotation = (
            mi_matches.get(
                signal_id
            )
        )

        if not isinstance(
            annotation,
            Mapping,
        ):
            continue

        overlay = {
            "model":
                MODEL,

            "schema_version":
                SCHEMA_VERSION,

            "execution_effect":
                EXECUTION_EFFECT,

            "candidate_key":
                candidate_key,

            "ready_signal_id":
                signal_id,

            "join_method":
                "EXACT_READY_SIGNAL_ID",

            "fuzzy_join":
                False,

            "mi":
                compact_mi(
                    annotation
                ),
        }

        if immutable_json(
            mi_dir
            / f"{candidate_key}.json",
            overlay,
        ):
            mi_created += 1

    frozen = frozen_signal_map(
        paper_dir
    )

    outcome_created = 0

    for (
        candidate_key,
        link,
    ) in all_links.items():

        target = (
            outcomes_dir
            / f"{candidate_key}.json"
        )

        if target.exists():
            continue

        signal_id = str(
            link.get(
                "ready_signal_id"
            )
            or ""
        )

        snapshot_id = (
            frozen.get(
                signal_id
            )
        )

        if not snapshot_id:
            continue

        settlement = finalized_settlement(
            paper_dir,
            snapshot_id,
        )

        if settlement is None:
            continue

        overlay = {
            "model":
                MODEL,

            "schema_version":
                SCHEMA_VERSION,

            "execution_effect":
                EXECUTION_EFFECT,

            "candidate_key":
                candidate_key,

            "ready_signal_id":
                signal_id,

            "spot_snapshot_id":
                snapshot_id,

            "join_method":
                "READY_SIGNAL_ID_TO_CANONICAL_SETTLEMENT",

            "settlement":
                settlement,
        }

        if immutable_json(
            target,
            overlay,
        ):
            outcome_created += 1

    candidate_count = len(
        all_candidates
    )

    link_count = len(
        list(
            links_dir.glob(
                "*.json"
            )
        )
    ) if links_dir.is_dir() else 0

    mi_count = len(
        list(
            mi_dir.glob(
                "*.json"
            )
        )
    ) if mi_dir.is_dir() else 0

    outcome_count = len(
        list(
            outcomes_dir.glob(
                "*.json"
            )
        )
    ) if outcomes_dir.is_dir() else 0

    generation_identities = {
        (
            str(
                row.get("symbol")
                or ""
            ).upper(),

            str(
                row.get(
                    "generation_id"
                )
                or ""
            ),
        )
        for row
        in all_candidates.values()
    }

    linked_generation_identities = {
        (
            str(
                row.get("symbol")
                or ""
            ).upper(),

            str(
                row.get(
                    "generation_id"
                )
                or ""
            ),
        )
        for row
        in all_links.values()
    }

    state_counts: dict[
        str,
        int,
    ] = {}

    for row in all_candidates.values():
        state = str(
            row.get("state")
            or ""
        )

        state_counts[state] = (
            state_counts.get(
                state,
                0,
            )
            + 1
        )

    summary = {
        "model":
            MODEL,

        "schema_version":
            SCHEMA_VERSION,

        "execution_effect":
            EXECUTION_EFFECT,

        "ready_mutation":
            READY_MUTATION,

        "ranking_mutation":
            RANKING_MUTATION,

        "telegram_effect":
            TELEGRAM_EFFECT,

        "mi_mutation":
            MI_MUTATION,

        "market_fetch":
            MARKET_FETCH,

        "observed_at":
            observed_at
            .astimezone(UTC)
            .isoformat(),

        "pqr_rows_seen":
            len(pqr_files),

        "pre_ready_created":
            created,

        "pre_ready_duplicate":
            duplicate,

        "pre_ready_rejected":
            rejected,

        "pre_ready_snapshot_count":
            candidate_count,

        "pre_ready_unique_generation_count":
            len(
                generation_identities
            ),

        "pre_ready_state_counts":
            dict(
                sorted(
                    state_counts.items()
                )
            ),

        "ready_link_created":
            link_created,

        "ready_link_count":
            link_count,

        "ready_link_unique_generation_count":
            len(
                linked_generation_identities
            ),

        "pre_ready_without_ready_snapshot_count":
            max(
                0,
                candidate_count
                - link_count,
            ),

        "mi_overlay_created":
            mi_created,

        "mi_overlay_count":
            mi_count,

        "mi_pending_linked_snapshot_count":
            max(
                0,
                link_count
                - mi_count,
            ),

        "outcome_overlay_created":
            outcome_created,

        "outcome_overlay_count":
            outcome_count,

        "outcome_unavailable_pre_ready_snapshot_count":
            max(
                0,
                candidate_count
                - link_count,
            ),

        "outcome_pending_after_ready_snapshot_count":
            max(
                0,
                link_count
                - outcome_count,
            ),

        "mi_join_by_symbol_only":
            "FORBIDDEN",

        "mi_join_by_time_window_only":
            "FORBIDDEN",

        "mi_exact_join_contract":
            "READY_SIGNAL_ID_ONLY",

        "aggregation_contract":
            "GROUP_BY_SYMBOL_GENERATION_ID",

        "canonical_outcome_contract":
            "UNAVAILABLE_UNTIL_EXACT_READY_TRANSITION",

        "independent_never_ready_outcome_tracker_required":
            True,

        "production_mutation":
            False,
    }

    atomic_json(
        state_dir
        / "latest_summary.json",
        summary,
    )

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description=MODEL
    )

    parser.add_argument(
        "--runtime-root",
        default=(
            "/home/"
            "coin_screener_v4_0_0_rc1_1"
        ),
    )

    parser.add_argument(
        "--pqr-records",
        default=(
            "/home/"
            "coin_screener_v4_0_0_rc1_1/"
            "research/"
            "spot_v4_pre_ready_quality_export_v1/"
            "records"
        ),
    )

    parser.add_argument(
        "--cqmi-v1-state",
        default=(
            "/home/"
            "coin_screener_v4_0_0_rc1_1/"
            "research/"
            "spot_v4_candidate_quality_mi_forward_shadow_v1"
        ),
    )

    parser.add_argument(
        "--mi-annotations",
        default=(
            "/home/"
            "market-intelligence-research/"
            "phase1/"
            "downstream_event_annotations_v1.jsonl"
        ),
    )

    parser.add_argument(
        "--state-dir",
        default=(
            "/home/"
            "coin_screener_v4_0_0_rc1_1/"
            "research/"
            "spot_v4_candidate_quality_mi_forward_shadow_v1_1"
        ),
    )

    args = parser.parse_args()

    summary = run_once(
        runtime_root=Path(
            args.runtime_root
        ),

        pqr_records=Path(
            args.pqr_records
        ),

        cqmi_v1_state=Path(
            args.cqmi_v1_state
        ),

        mi_annotations=Path(
            args.mi_annotations
        ),

        state_dir=Path(
            args.state_dir
        ),

        observed_at=datetime.now(
            UTC
        ),
    )

    print(MODEL)

    for key in sorted(
        summary
    ):
        print(
            str(key).upper()
            + "="
            + str(
                summary[key]
            )
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
