from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
import json

import pandas as pd
import pytest

from scripts import (
    spot_v4_never_ready_forward_outcome_tracker_v1
    as M
)


def pqr(
    *,
    candidate_key,
    symbol="TESTUSDT",
    generation_id="GEN-1",
    accepted_at="2026-08-26T12:00:00+00:00",
    state="V4_ARMED",
    entry=100.0,
    invalid=95.0,
    tp1=110.0,
):
    return {
        "model": M.PQR_MODEL,

        "candidate_key":
            candidate_key,

        "symbol": symbol,

        "generation_id":
            generation_id,

        "state": state,

        "accepted_at":
            accepted_at,

        "trigger_at":
            accepted_at,

        "quality_features": {
            "entry_reference": entry,
            "invalid_below": invalid,
            "tp1": tp1,
        },
    }


def write_pqr(
    root: Path,
    row,
):
    root.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        root
        / (
            row["candidate_key"]
            + ".json"
        )
    ).write_text(
        json.dumps(row),
        encoding="utf-8",
    )


def frame(rows):
    return pd.DataFrame(rows)


def fake_cache_module(
    frame5,
    end_at,
):
    return SimpleNamespace(
        _load_cache=lambda *_args, **_kwargs:
            (
                {
                    "symbol":
                        "TESTUSDT",

                    "end_at":
                        end_at,
                },
                {
                    "5m":
                        frame5,
                },
            )
    )


def test_opportunity_identity_aggregates_snapshots():
    rows = [
        pqr(
            candidate_key="PQR-A",
            accepted_at=
                "2026-08-26T12:00:00+00:00",
        ),
        pqr(
            candidate_key="PQR-B",
            state=
                "V4_BLOCKED_CURRENT_GENERATION",
            accepted_at=
                "2026-08-26T12:05:00+00:00",
            entry=101.0,
            invalid=96.0,
            tp1=111.0,
        ),
    ]

    grouped = M.group_opportunities(
        rows
    )

    assert len(grouped) == 1

    key = next(iter(grouped))

    reg = M.registration_payload(
        grouped[key],
        cutover_at=datetime(
            2026,
            8,
            26,
            11,
            tzinfo=UTC,
        ),
    )

    anchor = M.anchor_payload(
        grouped[key],
        reg,
    )

    assert (
        anchor[
            "anchor_candidate_key"
        ]
        == "PQR-A"
    )

    assert (
        anchor[
            "entry_reference"
        ]
        == 100.0
    )


def test_bootstrap_forward_split():
    before = pqr(
        candidate_key="PQR-A",
        accepted_at=
            "2026-08-26T11:59:00+00:00",
    )

    after = pqr(
        candidate_key="PQR-B",
        generation_id="GEN-2",
        accepted_at=
            "2026-08-26T12:01:00+00:00",
    )

    cutover = datetime(
        2026,
        8,
        26,
        12,
        tzinfo=UTC,
    )

    assert (
        M.registration_payload(
            [before],
            cutover_at=cutover,
        )[
            "forward_eligible"
        ]
        is False
    )

    assert (
        M.registration_payload(
            [after],
            cutover_at=cutover,
        )[
            "forward_eligible"
        ]
        is True
    )


def test_immutable_registration_has_no_observer_time():
    reg = M.registration_payload(
        [
            pqr(
                candidate_key="PQR-A"
            )
        ],
        cutover_at=datetime(
            2026,
            8,
            26,
            11,
            tzinfo=UTC,
        ),
    )

    assert "observed_at" not in reg
    assert "registered_at" not in reg


def test_incomplete_geometry_is_retained():
    row = pqr(
        candidate_key="PQR-X",
        invalid=None,
        tp1=None,
    )

    grouped = M.group_opportunities(
        [row]
    )

    key = next(iter(grouped))

    reg = M.registration_payload(
        grouped[key],
        cutover_at=datetime(
            2026,
            8,
            26,
            12,
            tzinfo=UTC,
        ),
    )

    assert reg[
        "opportunity_id"
    ].startswith("OPP-")

    assert (
        M.anchor_payload(
            grouped[key],
            reg,
        )
        is None
    )


def test_pre_anchor_partial_candle_is_not_used():
    anchor = {
        "anchor_at":
            "2026-08-26T12:02:00+00:00",

        "entry_reference": 100.0,
        "invalid_below": 95.0,
        "tp1": 110.0,
    }

    result = M.evaluate_window(
        frame(
            [
                {
                    "open_time":
                        "2026-08-26T12:00:00+00:00",
                    "close_time":
                        "2026-08-26T12:04:59+00:00",
                    "high": 120.0,
                    "low": 90.0,
                },
                {
                    "open_time":
                        "2026-08-26T12:05:00+00:00",
                    "close_time":
                        "2026-08-26T12:09:59+00:00",
                    "high": 101.0,
                    "low": 99.0,
                },
            ]
        ),
        anchor=anchor,
        cache_end=
            "2026-08-26T12:10:00+00:00",
        horizon_hours=1,
    )

    assert (
        result["entry_candle"]
        ==
        "2026-08-26T12:05:00+00:00"
    )

    assert (
        result["terminal_event"]
        is None
    )


def test_same_candle_tp1_invalid_is_ambiguous():
    anchor = {
        "anchor_at":
            "2026-08-26T12:00:00+00:00",

        "entry_reference": 100.0,
        "invalid_below": 95.0,
        "tp1": 110.0,
    }

    result = M.evaluate_window(
        frame(
            [
                {
                    "open_time":
                        "2026-08-26T12:00:00+00:00",
                    "close_time":
                        "2026-08-26T12:04:59+00:00",
                    "high": 101.0,
                    "low": 99.0,
                },
                {
                    "open_time":
                        "2026-08-26T12:05:00+00:00",
                    "close_time":
                        "2026-08-26T12:09:59+00:00",
                    "high": 111.0,
                    "low": 94.0,
                },
            ]
        ),
        anchor=anchor,
        cache_end=
            "2026-08-26T12:10:00+00:00",
        horizon_hours=1,
    )

    assert (
        result[
            "terminal_event"
        ][
            "state"
        ]
        ==
        "AMBIGUOUS_TP1_INVALID_SAME_CANDLE"
    )


def test_terminal_and_finalization_are_rerun_stable(
    tmp_path,
    monkeypatch,
):
    pqr_root = tmp_path / "pqr"
    cache_root = tmp_path / "cache"
    state = tmp_path / "state"
    cqmi = tmp_path / "cqmi"

    source = (
        tmp_path
        / "frame_cache.py"
    )

    source.write_text(
        "# fixture\n",
        encoding="utf-8",
    )

    cache_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        cache_root
        / "TESTUSDT.bin"
    ).write_bytes(
        b"fixture"
    )

    write_pqr(
        pqr_root,
        pqr(
            candidate_key="PQR-A"
        ),
    )

    first = frame(
        [
            {
                "open_time":
                    "2026-08-26T12:00:00+00:00",
                "close_time":
                    "2026-08-26T12:04:59+00:00",
                "high": 101.0,
                "low": 99.0,
            },
            {
                "open_time":
                    "2026-08-26T12:05:00+00:00",
                "close_time":
                    "2026-08-26T12:09:59+00:00",
                "high": 102.0,
                "low": 94.0,
            },
        ]
    )

    second = frame(
        [
            *first.to_dict(
                orient="records"
            ),
            {
                "open_time":
                    "2026-08-26T12:10:00+00:00",
                "close_time":
                    "2026-08-26T12:14:59+00:00",
                "high": 155.0,
                "low": 96.0,
            },
        ]
    )

    third = frame(
        [
            *second.to_dict(
                orient="records"
            ),
            {
                "open_time":
                    "2026-08-26T12:15:00+00:00",
                "close_time":
                    "2026-08-26T12:19:59+00:00",
                "high": 180.0,
                "low": 98.0,
            },
        ]
    )

    current = {
        "frame": first,
        "end":
            "2026-08-26T12:10:00+00:00",
    }

    monkeypatch.setattr(
        M,
        "load_cache_module",
        lambda _source:
            fake_cache_module(
                current["frame"],
                current["end"],
            ),
    )

    cutover = datetime(
        2026,
        8,
        26,
        11,
        tzinfo=UTC,
    )

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            11,
            tzinfo=UTC,
        ),
        horizon_hours=0.25,
    )

    terminal = next(
        (
            state
            / "terminal_events"
        ).glob("*.json")
    )

    terminal_before = (
        terminal.read_bytes()
    )

    current["frame"] = second
    current["end"] = (
        "2026-08-26T12:15:00+00:00"
    )

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            16,
            tzinfo=UTC,
        ),
        horizon_hours=0.25,
    )

    final = next(
        (
            state
            / "finalized"
        ).glob("*.json")
    )

    final_before = (
        final.read_bytes()
    )

    payload = json.loads(
        final.read_text(
            encoding="utf-8"
        )
    )

    assert (
        payload[
            "outcome"
        ][
            "hit_50pct"
        ]
        is True
    )

    current["frame"] = third
    current["end"] = (
        "2026-08-26T12:20:00+00:00"
    )

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            21,
            tzinfo=UTC,
        ),
        horizon_hours=0.25,
    )

    assert (
        terminal.read_bytes()
        == terminal_before
    )

    assert (
        final.read_bytes()
        == final_before
    )


def test_registration_anchor_rerun_idempotence(
    tmp_path,
    monkeypatch,
):
    pqr_root = tmp_path / "pqr"
    cache_root = tmp_path / "cache"
    state = tmp_path / "state"
    cqmi = tmp_path / "cqmi"

    source = (
        tmp_path
        / "frame_cache.py"
    )

    source.write_text(
        "# fixture\n",
        encoding="utf-8",
    )

    cache_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        cache_root
        / "TESTUSDT.bin"
    ).write_bytes(
        b"fixture"
    )

    write_pqr(
        pqr_root,
        pqr(
            candidate_key="PQR-A"
        ),
    )

    data = frame(
        [
            {
                "open_time":
                    "2026-08-26T12:00:00+00:00",
                "close_time":
                    "2026-08-26T12:04:59+00:00",
                "high": 101.0,
                "low": 99.0,
            },
        ]
    )

    monkeypatch.setattr(
        M,
        "load_cache_module",
        lambda _source:
            fake_cache_module(
                data,
                "2026-08-26T12:05:00+00:00",
            ),
    )

    cutover = datetime(
        2026,
        8,
        26,
        11,
        tzinfo=UTC,
    )

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            6,
            tzinfo=UTC,
        ),
        horizon_hours=1,
    )

    reg = next(
        (
            state
            / "registrations"
        ).glob("*.json")
    )

    anchor = next(
        (
            state
            / "anchors"
        ).glob("*.json")
    )

    reg_before = reg.read_bytes()
    anchor_before = anchor.read_bytes()

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            7,
            tzinfo=UTC,
        ),
        horizon_hours=1,
    )

    assert (
        reg.read_bytes()
        == reg_before
    )

    assert (
        anchor.read_bytes()
        == anchor_before
    )


def test_ready_link_exact_identity():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as raw:
        root = Path(raw)

        ready = (
            root
            / "ready_links"
        )

        ready.mkdir(
            parents=True
        )

        for name in (
            "A",
            "B",
        ):
            (
                ready
                / f"{name}.json"
            ).write_text(
                json.dumps(
                    {
                        "candidate_key":
                            name,

                        "symbol":
                            "TESTUSDT",

                        "generation_id":
                            "GEN-1",

                        "ready_signal_id":
                            "SIG-1",
                    }
                ),
                encoding="utf-8",
            )

        assert (
            M.ready_index(root)[
                (
                    "TESTUSDT",
                    "GEN-1",
                )
            ]
            == "SIG-1"
        )

        (
            ready
            / "C.json"
        ).write_text(
            json.dumps(
                {
                    "candidate_key":
                        "C",

                    "symbol":
                        "TESTUSDT",

                    "generation_id":
                        "GEN-1",

                    "ready_signal_id":
                        "SIG-OTHER",
                }
            ),
            encoding="utf-8",
        )

        with pytest.raises(
            RuntimeError,
            match=
                "AMBIGUOUS_READY_SIGNAL",
        ):
            M.ready_index(root)



def test_late_ready_after_finalization_does_not_mutate_immutable_final(
    tmp_path,
    monkeypatch,
):
    pqr_root = tmp_path / "pqr"
    cache_root = tmp_path / "cache"
    state = tmp_path / "state"
    cqmi = tmp_path / "cqmi"

    source = (
        tmp_path
        / "frame_cache.py"
    )

    source.write_text(
        "# fixture\n",
        encoding="utf-8",
    )

    cache_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        cache_root
        / "TESTUSDT.bin"
    ).write_bytes(
        b"fixture"
    )

    write_pqr(
        pqr_root,
        pqr(
            candidate_key="PQR-A",
            accepted_at=
                "2026-08-26T12:00:00+00:00",
        ),
    )

    data = frame(
        [
            {
                "open_time":
                    "2026-08-26T12:00:00+00:00",

                "close_time":
                    "2026-08-26T12:04:59+00:00",

                "high":
                    101.0,

                "low":
                    99.0,
            },
            {
                "open_time":
                    "2026-08-26T12:05:00+00:00",

                "close_time":
                    "2026-08-26T12:09:59+00:00",

                "high":
                    102.0,

                "low":
                    94.0,
            },
            {
                "open_time":
                    "2026-08-26T12:10:00+00:00",

                "close_time":
                    "2026-08-26T12:14:59+00:00",

                "high":
                    120.0,

                "low":
                    96.0,
            },
        ]
    )

    monkeypatch.setattr(
        M,
        "load_cache_module",
        lambda _source:
            fake_cache_module(
                data,
                "2026-08-26T12:15:00+00:00",
            ),
    )

    cutover = datetime(
        2026,
        8,
        26,
        11,
        tzinfo=UTC,
    )

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            16,
            tzinfo=UTC,
        ),
        horizon_hours=0.25,
    )

    final_path = next(
        (
            state
            / "finalized"
        ).glob(
            "*.json"
        )
    )

    final_before = (
        final_path.read_bytes()
    )

    final_payload = json.loads(
        final_path.read_text(
            encoding="utf-8"
        )
    )

    assert (
        "ready_transition"
        not in final_payload
    )

    assert (
        "ready_signal_id"
        not in final_payload
    )

    assert (
        final_payload[
            "ready_annotation_policy"
        ]
        ==
        "DYNAMIC_READY_LINK_EXCLUDED_FROM_IMMUTABLE_FINAL"
    )

    ready_root = (
        cqmi
        / "ready_links"
    )

    ready_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        ready_root
        / "PQR-A.json"
    ).write_text(
        json.dumps(
            {
                "candidate_key":
                    "PQR-A",

                "symbol":
                    "TESTUSDT",

                "generation_id":
                    "GEN-1",

                "ready_signal_id":
                    "SIG-LATE",
            }
        ),
        encoding="utf-8",
    )

    M.run_once(
        pqr_records=pqr_root,
        cqmi_v11_state=cqmi,
        frame_cache_source=source,
        frame_cache_root=cache_root,
        state_dir=state,
        cutover_at=cutover,
        observed_at=datetime(
            2026,
            8,
            26,
            12,
            20,
            tzinfo=UTC,
        ),
        horizon_hours=0.25,
    )

    assert (
        final_path.read_bytes()
        == final_before
    )

    current_path = next(
        (
            state
            / "current"
        ).glob(
            "*.json"
        )
    )

    current = json.loads(
        current_path.read_text(
            encoding="utf-8"
        )
    )

    assert (
        current[
            "ready_transition"
        ]
        is True
    )

    assert (
        current[
            "ready_signal_id"
        ]
        == "SIG-LATE"
    )
