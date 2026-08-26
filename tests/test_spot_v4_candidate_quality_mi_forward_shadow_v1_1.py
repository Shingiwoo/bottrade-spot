from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys

import pytest


ROOT = Path(
    __file__
).resolve().parents[1]

SCRIPT = (
    ROOT
    / "scripts"
    / "spot_v4_candidate_quality_mi_forward_shadow_v1_1.py"
)

SPEC = importlib.util.spec_from_file_location(
    "cqmi_v11_test_module",
    SCRIPT,
)

assert SPEC is not None
assert SPEC.loader is not None

M = importlib.util.module_from_spec(
    SPEC
)

sys.modules[
    SPEC.name
] = M

SPEC.loader.exec_module(
    M
)


OBSERVED = datetime(
    2026,
    8,
    26,
    12,
    0,
    tzinfo=UTC,
)


def pqr(
    *,
    candidate_key: str = "PQR-A",
    symbol: str = "TESTUSDT",
    generation_id: str = "GEN-1",
    state: str = "V4_ARMED",
):
    return {
        "model":
            "SPOT_V4_PRE_READY_QUALITY_EXPORT_V1",

        "schema_version":
            "1.0.0",

        "candidate_key":
            candidate_key,

        "symbol":
            symbol,

        "generation_id":
            generation_id,

        "state":
            state,

        "trigger_at":
            "2026-08-26T11:50:00+00:00",

        "accepted_at":
            "2026-08-26T11:55:00+00:00",

        "rearm_state":
            "ARMED_SHADOW",

        "blockers":
            ["WAIT_CONFIRMATION"],

        "quality_features": {
            "risk_pct": 2.0,
            "reward_pct": 6.0,
            "rr_tp1": 3.0,
            "ema13_hold_max": 5,
            "volume_accel_ratio": 1.3,
        },

        "source":
            "EXISTING_OWNER_ALREADY_COMPUTED_EVIDENCE",

        "outcome_used_for_selection":
            False,

        "outcome_payload_persisted":
            False,

        "market_fetch":
            "NO",

        "indicator_recomputation":
            "NO",

        "production_mutation":
            False,

        "ready_mutation":
            "NO",

        "ranking_mutation":
            "NO",

        "execution_effect":
            "NONE",

        "telegram_effect":
            "NONE",
    }


def write_json(
    path: Path,
    payload,
):
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )


def write_pqr(
    root: Path,
    row: dict,
):
    write_json(
        root
        / (
            str(
                row["candidate_key"]
            )
            + ".json"
        ),
        row,
    )


def run(
    tmp_path: Path,
    *,
    pqr_root: Path,
    cqmi_v1: Path,
    mi: Path,
    state: Path,
):
    runtime = (
        tmp_path
        / "runtime"
    )

    (
        runtime
        / "paper"
        / "frozen"
    ).mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        runtime
        / "paper"
        / "settlements"
    ).mkdir(
        parents=True,
        exist_ok=True,
    )

    return M.run_once(
        runtime_root=runtime,
        pqr_records=pqr_root,
        cqmi_v1_state=cqmi_v1,
        mi_annotations=mi,
        state_dir=state,
        observed_at=OBSERVED,
    )


def test_pre_ready_stays_pending_without_ready(
    tmp_path: Path,
):
    pqr_root = (
        tmp_path
        / "pqr"
    )

    cqmi_v1 = (
        tmp_path
        / "cqmi-v1"
    )

    mi = (
        tmp_path
        / "mi.jsonl"
    )

    state = (
        tmp_path
        / "v11"
    )

    write_pqr(
        pqr_root,
        pqr(),
    )

    summary = run(
        tmp_path,
        pqr_root=pqr_root,
        cqmi_v1=cqmi_v1,
        mi=mi,
        state=state,
    )

    assert (
        summary[
            "pre_ready_snapshot_count"
        ]
        == 1
    )

    assert (
        summary[
            "pre_ready_unique_generation_count"
        ]
        == 1
    )

    assert (
        summary[
            "ready_link_count"
        ]
        == 0
    )

    assert (
        summary[
            "mi_overlay_count"
        ]
        == 0
    )

    assert (
        summary[
            "outcome_overlay_count"
        ]
        == 0
    )

    assert (
        summary[
            "outcome_unavailable_pre_ready_snapshot_count"
        ]
        == 1
    )

    frozen = json.loads(
        (
            state
            / "pre_ready_candidates"
            / "PQR-A.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    assert (
        frozen[
            "mi_join_before_ready"
        ]
        == "PENDING"
    )

    assert (
        frozen[
            "outcome_available_before_ready"
        ]
        is False
    )

    assert (
        frozen[
            "aggregation_identity"
        ]
        == {
            "symbol":
                "TESTUSDT",

            "generation_id":
                "GEN-1",
        }
    )


def test_exact_ready_transition_enables_exact_mi_and_settlement(
    tmp_path: Path,
):
    pqr_root = (
        tmp_path
        / "pqr"
    )

    cqmi_v1 = (
        tmp_path
        / "cqmi-v1"
    )

    mi = (
        tmp_path
        / "mi.jsonl"
    )

    state = (
        tmp_path
        / "v11"
    )

    write_pqr(
        pqr_root,
        pqr(),
    )

    ready_candidate = {
        "model":
            "SPOT_V4_CANDIDATE_QUALITY_MI_FORWARD_SHADOW_V1",

        "signal_id":
            "SIG-EXACT",

        "snapshot_id":
            "CQMI-READY-1",

        "symbol":
            "TESTUSDT",

        "generation_id":
            "GEN-1",

        "trigger_at":
            "2026-08-26T11:55:00+00:00",
    }

    write_json(
        cqmi_v1
        / "candidates"
        / "ready.json",
        ready_candidate,
    )

    mi.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    mi.write_text(
        json.dumps(
            {
                "consumer":
                    "SPOT",

                "canonical_record_id":
                    "SIG-WRONG",

                "annotation_id":
                    "MI-FUZZY-WRONG",

                "mi_available":
                    True,
            }
        )
        + "\n"
        + json.dumps(
            {
                "consumer":
                    "SPOT",

                "canonical_record_id":
                    "SIG-EXACT",

                "annotation_id":
                    "MI-EXACT",

                "mi_available":
                    True,

                "mi_flow_state":
                    "FLOW_WATCH",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    runtime = (
        tmp_path
        / "runtime"
    )

    frozen = (
        runtime
        / "paper"
        / "frozen"
        / "P4F-TEST.json"
    )

    settlement = (
        runtime
        / "paper"
        / "settlements"
        / "P4F-TEST.json"
    )

    write_json(
        frozen,
        {
            "signal_id":
                "SIG-EXACT",

            "snapshot_id":
                "P4F-TEST",
        },
    )

    write_json(
        settlement,
        {
            "snapshot_id":
                "P4F-TEST",

            "finalized":
                True,

            "outcome":
                "TP1_FIRST",
        },
    )

    summary = M.run_once(
        runtime_root=runtime,
        pqr_records=pqr_root,
        cqmi_v1_state=cqmi_v1,
        mi_annotations=mi,
        state_dir=state,
        observed_at=OBSERVED,
    )

    assert (
        summary[
            "ready_link_count"
        ]
        == 1
    )

    assert (
        summary[
            "mi_overlay_count"
        ]
        == 1
    )

    assert (
        summary[
            "outcome_overlay_count"
        ]
        == 1
    )

    link = json.loads(
        (
            state
            / "ready_links"
            / "PQR-A.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    assert (
        link[
            "ready_signal_id"
        ]
        == "SIG-EXACT"
    )

    assert (
        link[
            "join_method"
        ]
        == "EXACT_SYMBOL_GENERATION_ID"
    )

    assert (
        link[
            "fuzzy_join"
        ]
        is False
    )

    mi_overlay = json.loads(
        (
            state
            / "mi"
            / "PQR-A.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    assert (
        mi_overlay[
            "ready_signal_id"
        ]
        == "SIG-EXACT"
    )

    assert (
        mi_overlay[
            "mi"
        ][
            "annotation_id"
        ]
        == "MI-EXACT"
    )

    assert (
        mi_overlay[
            "fuzzy_join"
        ]
        is False
    )

    outcome = json.loads(
        (
            state
            / "outcomes"
            / "PQR-A.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    assert (
        outcome[
            "ready_signal_id"
        ]
        == "SIG-EXACT"
    )

    assert (
        outcome[
            "settlement"
        ][
            "finalized"
        ]
        is True
    )


def test_symbol_or_time_similarity_never_creates_mi_join(
    tmp_path: Path,
):
    pqr_root = (
        tmp_path
        / "pqr"
    )

    cqmi_v1 = (
        tmp_path
        / "cqmi-v1"
    )

    mi = (
        tmp_path
        / "mi.jsonl"
    )

    state = (
        tmp_path
        / "v11"
    )

    write_pqr(
        pqr_root,
        pqr(),
    )

    write_json(
        cqmi_v1
        / "candidates"
        / "ready.json",
        {
            "signal_id":
                "SIG-EXACT",

            "snapshot_id":
                "CQMI-READY-1",

            "symbol":
                "TESTUSDT",

            "generation_id":
                "GEN-1",

            "trigger_at":
                "2026-08-26T11:55:00+00:00",
        },
    )

    mi.write_text(
        json.dumps(
            {
                "consumer":
                    "SPOT",

                "canonical_record_id":
                    "SIG-DIFFERENT",

                "annotation_id":
                    "MI-SAME-SYMBOL-TIME",

                "symbol":
                    "TESTUSDT",

                "canonical_event_at_ms":
                    1787745300000,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    summary = run(
        tmp_path,
        pqr_root=pqr_root,
        cqmi_v1=cqmi_v1,
        mi=mi,
        state=state,
    )

    assert (
        summary[
            "ready_link_count"
        ]
        == 1
    )

    assert (
        summary[
            "mi_overlay_count"
        ]
        == 0
    )

    assert (
        summary[
            "mi_pending_linked_snapshot_count"
        ]
        == 1
    )


def test_ambiguous_ready_generation_fails_closed(
    tmp_path: Path,
):
    pqr_root = (
        tmp_path
        / "pqr"
    )

    cqmi_v1 = (
        tmp_path
        / "cqmi-v1"
    )

    mi = (
        tmp_path
        / "mi.jsonl"
    )

    state = (
        tmp_path
        / "v11"
    )

    write_pqr(
        pqr_root,
        pqr(),
    )

    for index in (1, 2):
        write_json(
            cqmi_v1
            / "candidates"
            / f"ready-{index}.json",
            {
                "signal_id":
                    f"SIG-{index}",

                "snapshot_id":
                    f"CQMI-{index}",

                "symbol":
                    "TESTUSDT",

                "generation_id":
                    "GEN-1",

                "trigger_at":
                    "2026-08-26T11:55:00+00:00",
            },
        )

    with pytest.raises(
        RuntimeError,
        match=(
            "AMBIGUOUS_READY_GENERATION_LINK"
        ),
    ):
        run(
            tmp_path,
            pqr_root=pqr_root,
            cqmi_v1=cqmi_v1,
            mi=mi,
            state=state,
        )


def test_retrospective_payload_is_rejected_and_state_snapshots_group_by_generation(
    tmp_path: Path,
):
    pqr_root = (
        tmp_path
        / "pqr"
    )

    cqmi_v1 = (
        tmp_path
        / "cqmi-v1"
    )

    mi = (
        tmp_path
        / "mi.jsonl"
    )

    state = (
        tmp_path
        / "v11"
    )

    first = pqr(
        candidate_key="PQR-A",
        state="V4_ARMED",
    )

    second = pqr(
        candidate_key="PQR-B",
        state="V4_BLOCKED_CURRENT_GENERATION",
    )

    bad = pqr(
        candidate_key="PQR-BAD",
        symbol="BADUSDT",
        generation_id="GEN-BAD",
    )

    bad[
        "quality_features"
    ][
        "ordered_tp1_replay"
    ] = {
        "outcome":
            "TP1_FIRST",
    }

    write_pqr(
        pqr_root,
        first,
    )

    write_pqr(
        pqr_root,
        second,
    )

    write_pqr(
        pqr_root,
        bad,
    )

    summary = run(
        tmp_path,
        pqr_root=pqr_root,
        cqmi_v1=cqmi_v1,
        mi=mi,
        state=state,
    )

    assert (
        summary[
            "pqr_rows_seen"
        ]
        == 3
    )

    assert (
        summary[
            "pre_ready_rejected"
        ]
        == 1
    )

    assert (
        summary[
            "pre_ready_snapshot_count"
        ]
        == 2
    )

    assert (
        summary[
            "pre_ready_unique_generation_count"
        ]
        == 1
    )

    assert (
        summary[
            "aggregation_contract"
        ]
        == "GROUP_BY_SYMBOL_GENERATION_ID"
    )

    assert (
        summary[
            "independent_never_ready_outcome_tracker_required"
        ]
        is True
    )



def test_pre_ready_snapshot_is_rerun_stable_across_observer_times(
    tmp_path: Path,
):
    pqr_root = (
        tmp_path
        / "pqr"
    )

    cqmi_v1 = (
        tmp_path
        / "cqmi-v1"
    )

    mi = (
        tmp_path
        / "mi.jsonl"
    )

    state = (
        tmp_path
        / "v11"
    )

    runtime = (
        tmp_path
        / "runtime"
    )

    (
        runtime
        / "paper"
        / "frozen"
    ).mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        runtime
        / "paper"
        / "settlements"
    ).mkdir(
        parents=True,
        exist_ok=True,
    )

    write_pqr(
        pqr_root,
        pqr(),
    )

    first_observed = datetime(
        2026,
        8,
        26,
        12,
        0,
        tzinfo=UTC,
    )

    second_observed = datetime(
        2026,
        8,
        26,
        12,
        1,
        tzinfo=UTC,
    )

    first = M.run_once(
        runtime_root=runtime,
        pqr_records=pqr_root,
        cqmi_v1_state=cqmi_v1,
        mi_annotations=mi,
        state_dir=state,
        observed_at=first_observed,
    )

    frozen_path = (
        state
        / "pre_ready_candidates"
        / "PQR-A.json"
    )

    frozen_first = json.loads(
        frozen_path.read_text(
            encoding="utf-8"
        )
    )

    second = M.run_once(
        runtime_root=runtime,
        pqr_records=pqr_root,
        cqmi_v1_state=cqmi_v1,
        mi_annotations=mi,
        state_dir=state,
        observed_at=second_observed,
    )

    frozen_second = json.loads(
        frozen_path.read_text(
            encoding="utf-8"
        )
    )

    assert (
        first[
            "pre_ready_created"
        ]
        == 1
    )

    assert (
        first[
            "pre_ready_duplicate"
        ]
        == 0
    )

    assert (
        second[
            "pre_ready_created"
        ]
        == 0
    )

    assert (
        second[
            "pre_ready_duplicate"
        ]
        == 1
    )

    assert (
        frozen_first
        ==
        frozen_second
    )

    assert (
        "observer_frozen_at"
        not in frozen_second
    )

    assert (
        first[
            "observed_at"
        ]
        ==
        first_observed.isoformat()
    )

    assert (
        second[
            "observed_at"
        ]
        ==
        second_observed.isoformat()
    )

    assert (
        second[
            "pre_ready_snapshot_count"
        ]
        == 1
    )

    assert (
        second[
            "pre_ready_unique_generation_count"
        ]
        == 1
    )
