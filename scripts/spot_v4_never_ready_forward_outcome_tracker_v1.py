#!/usr/bin/env python3

from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping


MODEL = "SPOT_V4_NEVER_READY_FORWARD_OUTCOME_TRACKER_V1"
SCHEMA_VERSION = "1.0.0"

PQR_MODEL = "SPOT_V4_PRE_READY_QUALITY_EXPORT_V1"

MARKET_FETCH = "NO"
FRAME_DELTA_FETCH = "NO"

PRODUCTION_MUTATION = False
READY_MUTATION = "NO"
RANKING_MUTATION = "NO"
TELEGRAM_EFFECT = "NONE"
MI_MUTATION = "NO"

CANDIDATE_FREEZE_MUTATION = "FORBIDDEN"
OUTCOME_SELECTION_FEEDBACK = "FORBIDDEN"

OPPORTUNITY_IDENTITY = "SYMBOL_PLUS_GENERATION_ID"
SNAPSHOT_IDENTITY = "CANDIDATE_KEY"

FIRST_TOUCH_RESOLUTION = "5M"
SAME_CANDLE_POLICY = "AMBIGUOUS"

CANONICAL_SETTLEMENT_REUSE = "NO"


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


def opportunity_id(
    symbol: str,
    generation_id: str,
) -> str:
    return (
        "OPP-"
        + digest(
            {
                "symbol": symbol.upper(),
                "generation_id": generation_id,
            }
        )[:24]
    )


def parse_time(value: Any):
    import pandas as pd

    if value in (None, ""):
        return None

    ts = pd.Timestamp(value)

    if ts.tzinfo is None:
        return ts.tz_localize("UTC")

    return ts.tz_convert("UTC")


def fnum(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None

    if not math.isfinite(result):
        return None

    return result


def atomic_json(
    path: Path,
    payload: Mapping[str, Any],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temp = path.with_name(
        "."
        + path.name
        + "."
        + str(os.getpid())
        + ".tmp"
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


def read_json(
    path: Path,
) -> dict[str, Any] | None:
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

    return dict(row)


def source_time(
    row: Mapping[str, Any],
):
    return parse_time(
        row.get("accepted_at")
        or row.get("trigger_at")
    )


def pqr_geometry(
    row: Mapping[str, Any],
) -> dict[str, float] | None:
    quality = (
        row.get("quality_features")
        or {}
    )

    if not isinstance(
        quality,
        Mapping,
    ):
        return None

    entry = fnum(
        quality.get("entry_reference")
    )

    invalid = fnum(
        quality.get("invalid_below")
    )

    tp1 = fnum(
        quality.get("tp1")
    )

    if (
        entry is None
        or invalid is None
        or tp1 is None
    ):
        return None

    if not (
        0 < invalid < entry < tp1
    ):
        return None

    return {
        "entry_reference": entry,
        "invalid_below": invalid,
        "tp1": tp1,
    }


def read_pqr_rows(
    root: Path,
) -> list[dict[str, Any]]:
    rows: list[
        dict[str, Any]
    ] = []

    if not root.is_dir():
        return rows

    for path in sorted(
        root.glob("PQR-*.json")
    ):
        row = read_json(path)

        if row is None:
            continue

        if (
            str(
                row.get("model")
                or ""
            )
            != PQR_MODEL
        ):
            continue

        symbol = str(
            row.get("symbol")
            or ""
        ).upper()

        generation_id = str(
            row.get("generation_id")
            or ""
        )

        candidate_key = str(
            row.get("candidate_key")
            or ""
        )

        if not (
            symbol
            and generation_id
            and candidate_key
        ):
            continue

        rows.append(
            dict(row)
        )

    return rows


def group_opportunities(
    rows: Iterable[
        Mapping[str, Any]
    ],
) -> dict[
    tuple[str, str],
    list[dict[str, Any]],
]:
    grouped: dict[
        tuple[str, str],
        list[dict[str, Any]],
    ] = {}

    for raw in rows:
        row = dict(raw)

        key = (
            str(
                row.get("symbol")
                or ""
            ).upper(),
            str(
                row.get("generation_id")
                or ""
            ),
        )

        if not all(key):
            continue

        grouped.setdefault(
            key,
            [],
        ).append(row)

    return grouped


def sort_key(
    row: Mapping[str, Any],
):
    when = source_time(row)

    return (
        (
            when.value
            if when is not None
            else 2**63 - 1
        ),
        str(
            row.get("candidate_key")
            or ""
        ),
    )


def registration_payload(
    rows: list[dict[str, Any]],
    *,
    cutover_at: datetime,
) -> dict[str, Any]:
    ordered = sorted(
        rows,
        key=sort_key,
    )

    source = ordered[0]

    symbol = str(
        source["symbol"]
    ).upper()

    generation_id = str(
        source["generation_id"]
    )

    first_source_at = source_time(
        source
    )

    cutover_ts = parse_time(
        cutover_at
    )

    forward_eligible = bool(
        first_source_at is not None
        and cutover_ts is not None
        and first_source_at
        >= cutover_ts
    )

    return {
        "model": MODEL,
        "schema_version":
            SCHEMA_VERSION,

        "opportunity_id":
            opportunity_id(
                symbol,
                generation_id,
            ),

        "symbol": symbol,
        "generation_id":
            generation_id,

        "opportunity_identity": {
            "symbol": symbol,
            "generation_id":
                generation_id,
        },

        "snapshot_identity":
            SNAPSHOT_IDENTITY,

        "first_source_candidate_key":
            source.get(
                "candidate_key"
            ),

        "first_source_state":
            source.get("state"),

        "first_source_at":
            (
                first_source_at.isoformat()
                if first_source_at
                is not None
                else None
            ),

        "cutover_at":
            cutover_ts.isoformat(),

        "forward_eligible":
            forward_eligible,

        "eligibility_class":
            (
                "FORWARD_ELIGIBLE"
                if forward_eligible
                else
                "BOOTSTRAP_PRE_CUTOVER"
            ),

        "market_fetch":
            MARKET_FETCH,

        "frame_delta_fetch":
            FRAME_DELTA_FETCH,

        "production_mutation":
            PRODUCTION_MUTATION,

        "ready_mutation":
            READY_MUTATION,

        "ranking_mutation":
            RANKING_MUTATION,

        "telegram_effect":
            TELEGRAM_EFFECT,

        "mi_mutation":
            MI_MUTATION,
    }


def anchor_payload(
    rows: list[dict[str, Any]],
    registration: Mapping[str, Any],
) -> dict[str, Any] | None:
    candidates = []

    for row in rows:
        geometry = pqr_geometry(
            row
        )

        anchor_at = source_time(
            row
        )

        if (
            geometry is None
            or anchor_at is None
        ):
            continue

        candidates.append(
            (
                row,
                geometry,
                anchor_at,
            )
        )

    if not candidates:
        return None

    candidates.sort(
        key=lambda item:
            sort_key(item[0])
    )

    row, geometry, anchor_at = (
        candidates[0]
    )

    return {
        "model": MODEL,
        "schema_version":
            SCHEMA_VERSION,

        "opportunity_id":
            registration[
                "opportunity_id"
            ],

        "symbol":
            registration["symbol"],

        "generation_id":
            registration[
                "generation_id"
            ],

        "anchor_candidate_key":
            row.get(
                "candidate_key"
            ),

        "anchor_state":
            row.get("state"),

        "anchor_at":
            anchor_at.isoformat(),

        "anchor_policy":
            "EARLIEST_COMPLETE_GEOMETRY_OBSERVED",

        "entry_reference":
            geometry[
                "entry_reference"
            ],

        "invalid_below":
            geometry[
                "invalid_below"
            ],

        "tp1":
            geometry["tp1"],

        "forward_eligible":
            registration[
                "forward_eligible"
            ],

        "eligibility_class":
            registration[
                "eligibility_class"
            ],

        "candidate_freeze_mutation":
            CANDIDATE_FREEZE_MUTATION,

        "outcome_selection_feedback":
            OUTCOME_SELECTION_FEEDBACK,

        "market_fetch":
            MARKET_FETCH,

        "frame_delta_fetch":
            FRAME_DELTA_FETCH,
    }


def load_cache_module(
    source: Path,
):
    spec = (
        importlib.util
        .spec_from_file_location(
            "spot_v4_frame_cache_never_ready",
            source,
        )
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            "FRAME_CACHE_IMPORT_SPEC_INVALID"
        )

    module = (
        importlib.util
        .module_from_spec(spec)
    )

    sys.modules[
        spec.name
    ] = module

    spec.loader.exec_module(
        module
    )

    if not hasattr(
        module,
        "_load_cache",
    ):
        raise RuntimeError(
            "LOCAL_LOAD_CACHE_REQUIRED"
        )

    return module


def extract_frames(
    loaded: Any,
):
    values = (
        list(loaded)
        if isinstance(
            loaded,
            tuple,
        )
        else [loaded]
    )

    metadata = {}
    frames = None

    for item in values:
        if not isinstance(
            item,
            Mapping,
        ):
            continue

        if (
            "5m" in item
            and hasattr(
                item.get("5m"),
                "columns",
            )
        ):
            frames = item

        nested = item.get(
            "frames"
        )

        if isinstance(
            nested,
            Mapping,
        ):
            if (
                "5m" in nested
                and hasattr(
                    nested.get("5m"),
                    "columns",
                )
            ):
                frames = nested

        if (
            "symbol" in item
            or "end_at" in item
            or "canonical_start_at"
            in item
        ):
            metadata = dict(item)

    if frames is None:
        raise RuntimeError(
            "FRAME_MAP_NOT_FOUND"
        )

    return metadata, frames


def ready_index(
    cqmi_v11_state: Path,
) -> dict[
    tuple[str, str],
    str,
]:
    grouped: dict[
        tuple[str, str],
        set[str],
    ] = {}

    root = (
        cqmi_v11_state
        / "ready_links"
    )

    if not root.is_dir():
        return {}

    for path in sorted(
        root.glob("*.json")
    ):
        row = read_json(path)

        if row is None:
            continue

        symbol = str(
            row.get("symbol")
            or ""
        ).upper()

        generation_id = str(
            row.get("generation_id")
            or ""
        )

        signal_id = str(
            row.get(
                "ready_signal_id"
            )
            or ""
        )

        if not (
            symbol
            and generation_id
            and signal_id
        ):
            continue

        grouped.setdefault(
            (
                symbol,
                generation_id,
            ),
            set(),
        ).add(
            signal_id
        )

    result = {}

    for key, signal_ids in grouped.items():
        if len(signal_ids) != 1:
            raise RuntimeError(
                "AMBIGUOUS_READY_SIGNAL_FOR_OPPORTUNITY:"
                + key[0]
                + ":"
                + key[1]
            )

        result[key] = next(
            iter(signal_ids)
        )

    return result


def ceil_full_5m(
    value: Any,
):
    ts = parse_time(value)

    if ts is None:
        return None

    current = ts.to_pydatetime()

    base = current.replace(
        second=0,
        microsecond=0,
    )

    remainder = (
        base.minute % 5
    )

    partial = bool(
        current.second
        or current.microsecond
    )

    if remainder:
        add_minutes = (
            5 - remainder
        )
    elif partial:
        add_minutes = 5
    else:
        add_minutes = 0

    return (
        base
        + timedelta(
            minutes=add_minutes
        )
    )


def evaluate_window(
    frame: Any,
    *,
    anchor: Mapping[str, Any],
    cache_end: Any,
    horizon_hours: float,
) -> dict[str, Any]:
    import pandas as pd

    entry = float(
        anchor["entry_reference"]
    )

    invalid = float(
        anchor["invalid_below"]
    )

    tp1 = float(
        anchor["tp1"]
    )

    start = ceil_full_5m(
        anchor["anchor_at"]
    )

    if start is None:
        raise RuntimeError(
            "ANCHOR_TIME_REQUIRED"
        )

    horizon_seconds = int(
        round(
            float(horizon_hours)
            * 3600.0
        )
    )

    if horizon_seconds <= 0:
        raise ValueError(
            "HORIZON_HOURS_INVALID"
        )

    horizon_end = (
        start
        + timedelta(
            seconds=horizon_seconds
        )
    )

    cache_end_ts = parse_time(
        cache_end
    )

    if cache_end_ts is None:
        raise RuntimeError(
            "CACHE_END_REQUIRED"
        )

    cache_end_dt = (
        cache_end_ts.to_pydatetime()
    )

    effective_end = min(
        cache_end_dt,
        horizon_end,
    )

    local = frame.copy()

    local["open_time"] = (
        pd.to_datetime(
            local["open_time"],
            utc=True,
            errors="coerce",
        )
    )

    if "close_time" in local.columns:
        local["close_time"] = (
            pd.to_datetime(
                local["close_time"],
                utc=True,
                errors="coerce",
            )
        )

    local["high"] = pd.to_numeric(
        local["high"],
        errors="coerce",
    )

    local["low"] = pd.to_numeric(
        local["low"],
        errors="coerce",
    )

    local = (
        local.dropna(
            subset=[
                "open_time",
                "high",
                "low",
            ]
        )
        .sort_values(
            "open_time"
        )
        .reset_index(
            drop=True
        )
    )

    if "close_time" in local.columns:
        closed = local[
            local["close_time"]
            <= effective_end
        ].copy()
    else:
        closed = local[
            (
                local["open_time"]
                + timedelta(
                    minutes=5
                )
            )
            <= effective_end
        ].copy()

    post = closed[
        closed["open_time"]
        >= start
    ].copy()

    horizon_complete = bool(
        cache_end_dt
        >= horizon_end
    )

    result = {
        "start_boundary":
            start.isoformat(),

        "horizon_hours":
            float(horizon_hours),

        "horizon_end":
            horizon_end.isoformat(),

        "cache_end":
            cache_end_dt.isoformat(),

        "effective_end":
            effective_end.isoformat(),

        "horizon_complete":
            horizon_complete,

        "eligible_full_candle_count":
            int(len(post)),

        "entry_touched": False,
        "entry_candle": None,

        "terminal_event": None,

        "mfe_pct": None,
        "mae_pct": None,

        "hit_20pct": False,
        "hit_50pct": False,
        "hit_100pct": False,
    }

    if post.empty:
        result[
            "lifecycle_state"
        ] = (
            "HORIZON_EXPIRED_NO_CANDLES"
            if horizon_complete
            else
            "WAITING_FOR_POST_ANCHOR_CANDLES"
        )

        return result

    entry_index = None

    for idx, row in post.iterrows():
        lo = float(row["low"])
        hi = float(row["high"])

        entry_hit = (
            lo <= entry <= hi
        )

        invalid_hit = (
            lo <= invalid
        )

        tp_hit = (
            hi >= tp1
        )

        candle_at = (
            row["open_time"]
            .isoformat()
        )

        if (
            entry_index is None
            and invalid_hit
            and not entry_hit
        ):
            result[
                "terminal_event"
            ] = {
                "state":
                    "INVALID_BEFORE_ENTRY",

                "event_candle":
                    candle_at,
            }

            break

        if entry_hit:
            entry_index = idx

            result[
                "entry_touched"
            ] = True

            result[
                "entry_candle"
            ] = candle_at

            if (
                tp_hit
                and invalid_hit
            ):
                state = (
                    "AMBIGUOUS_ENTRY_TP1_INVALID_SAME_CANDLE"
                )
            elif tp_hit:
                state = (
                    "AMBIGUOUS_ENTRY_TP1_SAME_CANDLE"
                )
            elif invalid_hit:
                state = (
                    "AMBIGUOUS_ENTRY_INVALID_SAME_CANDLE"
                )
            else:
                state = None

            if state:
                result[
                    "terminal_event"
                ] = {
                    "state": state,
                    "event_candle":
                        candle_at,
                }

            break

    if entry_index is None:
        result[
            "lifecycle_state"
        ] = (
            "HORIZON_EXPIRED_ENTRY_NOT_TOUCHED"
            if horizon_complete
            else
            "ENTRY_NOT_TOUCHED_YET"
        )

        return result

    after = post[
        post.index
        > entry_index
    ].copy()

    if (
        result["terminal_event"]
        is None
    ):
        for _, row in after.iterrows():
            lo = float(row["low"])
            hi = float(row["high"])

            tp_hit = (
                hi >= tp1
            )

            invalid_hit = (
                lo <= invalid
            )

            candle_at = (
                row["open_time"]
                .isoformat()
            )

            if (
                tp_hit
                and invalid_hit
            ):
                state = (
                    "AMBIGUOUS_TP1_INVALID_SAME_CANDLE"
                )
            elif tp_hit:
                state = "TP1_FIRST"
            elif invalid_hit:
                state = "INVALID_FIRST"
            else:
                state = None

            if state:
                result[
                    "terminal_event"
                ] = {
                    "state": state,
                    "event_candle":
                        candle_at,
                }

                break

    if after.empty:
        max_high = entry
        min_low = entry
    else:
        max_high = max(
            entry,
            float(
                after["high"].max()
            ),
        )

        min_low = min(
            entry,
            float(
                after["low"].min()
            ),
        )

    result["mfe_pct"] = round(
        (
            max_high / entry
            - 1.0
        )
        * 100.0,
        8,
    )

    result["mae_pct"] = round(
        (
            min_low / entry
            - 1.0
        )
        * 100.0,
        8,
    )

    result["hit_20pct"] = bool(
        max_high
        >= entry * 1.20
    )

    result["hit_50pct"] = bool(
        max_high
        >= entry * 1.50
    )

    result["hit_100pct"] = bool(
        max_high
        >= entry * 2.00
    )

    result[
        "lifecycle_state"
    ] = (
        "HORIZON_COMPLETE"
        if horizon_complete
        else
        "COLLECTING_AFTER_ENTRY"
    )

    return result


def stable_final_outcome(
    outcome: Mapping[str, Any],
) -> dict[str, Any]:
    if not bool(
        outcome.get(
            "horizon_complete"
        )
    ):
        raise ValueError(
            "HORIZON_NOT_COMPLETE"
        )

    stable = dict(outcome)

    horizon_end = str(
        stable["horizon_end"]
    )

    # Raw cache head moves on future runs.
    # Immutable final evidence must end exactly at the preregistered horizon.
    stable["cache_end"] = horizon_end
    stable["effective_end"] = (
        horizon_end
    )

    return stable


def contract_payload(
    *,
    cutover_at: datetime,
    horizon_hours: float,
) -> dict[str, Any]:
    cutover_ts = parse_time(
        cutover_at
    )

    return {
        "model": MODEL,
        "schema_version":
            SCHEMA_VERSION,

        "cutover_at":
            cutover_ts.isoformat(),

        "horizon_hours":
            float(horizon_hours),

        "opportunity_identity":
            OPPORTUNITY_IDENTITY,

        "snapshot_identity":
            SNAPSHOT_IDENTITY,

        "first_touch_resolution":
            FIRST_TOUCH_RESOLUTION,

        "same_candle_policy":
            SAME_CANDLE_POLICY,

        "market_fetch":
            MARKET_FETCH,

        "frame_delta_fetch":
            FRAME_DELTA_FETCH,

        "candidate_freeze_mutation":
            CANDIDATE_FREEZE_MUTATION,

        "outcome_selection_feedback":
            OUTCOME_SELECTION_FEEDBACK,

        "canonical_settlement_reuse":
            CANONICAL_SETTLEMENT_REUSE,
    }


def run_once(
    *,
    pqr_records: Path,
    cqmi_v11_state: Path,
    frame_cache_source: Path,
    frame_cache_root: Path,
    state_dir: Path,
    cutover_at: datetime,
    observed_at: datetime,
    horizon_hours: float,
) -> dict[str, Any]:
    immutable_json(
        state_dir
        / "tracker_contract.json",
        contract_payload(
            cutover_at=cutover_at,
            horizon_hours=
                horizon_hours,
        ),
    )

    registrations_dir = (
        state_dir / "registrations"
    )

    anchors_dir = (
        state_dir / "anchors"
    )

    terminal_dir = (
        state_dir / "terminal_events"
    )

    current_dir = (
        state_dir / "current"
    )

    finalized_dir = (
        state_dir / "finalized"
    )

    rows = read_pqr_rows(
        pqr_records
    )

    grouped = group_opportunities(
        rows
    )

    ready = ready_index(
        cqmi_v11_state
    )

    cache_module = load_cache_module(
        frame_cache_source
    )

    registration_created = 0
    anchor_created = 0
    terminal_created = 0
    finalized_created = 0

    geometry_pending_count = 0
    cache_missing_count = 0
    cache_error_count = 0

    forward_count = 0
    bootstrap_count = 0
    ready_count = 0

    lifecycle_counts = Counter()

    for (
        symbol,
        generation_id,
    ), snapshots in sorted(
        grouped.items()
    ):
        opp_id = opportunity_id(
            symbol,
            generation_id,
        )

        registration_path = (
            registrations_dir
            / f"{opp_id}.json"
        )

        registration = read_json(
            registration_path
        )

        if registration is None:
            registration = (
                registration_payload(
                    snapshots,
                    cutover_at=
                        cutover_at,
                )
            )

            if immutable_json(
                registration_path,
                registration,
            ):
                registration_created += 1

        if registration[
            "forward_eligible"
        ]:
            forward_count += 1
        else:
            bootstrap_count += 1

        anchor_path = (
            anchors_dir
            / f"{opp_id}.json"
        )

        anchor = read_json(
            anchor_path
        )

        if anchor is None:
            proposed = anchor_payload(
                snapshots,
                registration,
            )

            if proposed is not None:
                if immutable_json(
                    anchor_path,
                    proposed,
                ):
                    anchor_created += 1

                anchor = proposed

        signal_id = ready.get(
            (
                symbol,
                generation_id,
            )
        )

        if signal_id:
            ready_count += 1

        if anchor is None:
            geometry_pending_count += 1

            lifecycle_counts[
                "INCOMPLETE_GEOMETRY"
            ] += 1

            atomic_json(
                current_dir
                / f"{opp_id}.json",
                {
                    "model": MODEL,
                    "schema_version":
                        SCHEMA_VERSION,

                    "observed_at":
                        observed_at
                        .astimezone(UTC)
                        .isoformat(),

                    "opportunity_id":
                        opp_id,

                    "symbol": symbol,

                    "generation_id":
                        generation_id,

                    "forward_eligible":
                        registration[
                            "forward_eligible"
                        ],

                    "lifecycle_state":
                        "INCOMPLETE_GEOMETRY",

                    "ready_transition":
                        bool(signal_id),

                    "ready_signal_id":
                        signal_id,
                },
            )

            continue

        cache_path = (
            frame_cache_root
            / f"{symbol}.bin"
        )

        if not cache_path.is_file():
            cache_missing_count += 1

            lifecycle_counts[
                "CACHE_MISSING"
            ] += 1

            atomic_json(
                current_dir
                / f"{opp_id}.json",
                {
                    "model": MODEL,
                    "schema_version":
                        SCHEMA_VERSION,

                    "observed_at":
                        observed_at
                        .astimezone(UTC)
                        .isoformat(),

                    "opportunity_id":
                        opp_id,

                    "symbol": symbol,

                    "generation_id":
                        generation_id,

                    "forward_eligible":
                        registration[
                            "forward_eligible"
                        ],

                    "lifecycle_state":
                        "CACHE_MISSING",

                    "ready_transition":
                        bool(signal_id),

                    "ready_signal_id":
                        signal_id,
                },
            )

            continue

        try:
            loaded = (
                cache_module
                ._load_cache(
                    cache_path,
                    symbol=symbol,
                )
            )

            metadata, frames = (
                extract_frames(
                    loaded
                )
            )

            frame5 = frames.get(
                "5m"
            )

            if (
                frame5 is None
                or getattr(
                    frame5,
                    "empty",
                    True,
                )
            ):
                raise RuntimeError(
                    "5M_FRAME_REQUIRED"
                )

            cache_end = parse_time(
                metadata.get(
                    "end_at"
                )
            )

            if cache_end is None:
                import pandas as pd

                if (
                    "close_time"
                    in frame5.columns
                ):
                    cache_end = (
                        pd.to_datetime(
                            frame5[
                                "close_time"
                            ],
                            utc=True,
                            errors="coerce",
                        ).max()
                    )
                else:
                    cache_end = (
                        pd.to_datetime(
                            frame5[
                                "open_time"
                            ],
                            utc=True,
                            errors="coerce",
                        ).max()
                        + timedelta(
                            minutes=5
                        )
                    )

            outcome = evaluate_window(
                frame5,
                anchor=anchor,
                cache_end=cache_end,
                horizon_hours=
                    horizon_hours,
            )

        except Exception as exc:
            cache_error_count += 1

            lifecycle_counts[
                "CACHE_READ_ERROR"
            ] += 1

            atomic_json(
                current_dir
                / f"{opp_id}.json",
                {
                    "model": MODEL,
                    "schema_version":
                        SCHEMA_VERSION,

                    "observed_at":
                        observed_at
                        .astimezone(UTC)
                        .isoformat(),

                    "opportunity_id":
                        opp_id,

                    "symbol": symbol,

                    "generation_id":
                        generation_id,

                    "forward_eligible":
                        registration[
                            "forward_eligible"
                        ],

                    "lifecycle_state":
                        "CACHE_READ_ERROR",

                    "cache_error":
                        type(exc).__name__
                        + ":"
                        + str(exc),

                    "ready_transition":
                        bool(signal_id),

                    "ready_signal_id":
                        signal_id,
                },
            )

            continue

        terminal = outcome.get(
            "terminal_event"
        )

        if isinstance(
            terminal,
            Mapping,
        ):
            terminal_payload = {
                "model": MODEL,
                "schema_version":
                    SCHEMA_VERSION,

                "opportunity_id":
                    opp_id,

                "symbol": symbol,

                "generation_id":
                    generation_id,

                "anchor_candidate_key":
                    anchor[
                        "anchor_candidate_key"
                    ],

                "state":
                    terminal["state"],

                "event_candle":
                    terminal[
                        "event_candle"
                    ],

                "resolution":
                    FIRST_TOUCH_RESOLUTION,

                "same_candle_policy":
                    SAME_CANDLE_POLICY,
            }

            if immutable_json(
                terminal_dir
                / f"{opp_id}.json",
                terminal_payload,
            ):
                terminal_created += 1

        lifecycle = str(
            outcome[
                "lifecycle_state"
            ]
        )

        lifecycle_counts[
            lifecycle
        ] += 1

        atomic_json(
            current_dir
            / f"{opp_id}.json",
            {
                "model": MODEL,
                "schema_version":
                    SCHEMA_VERSION,

                "observed_at":
                    observed_at
                    .astimezone(UTC)
                    .isoformat(),

                "opportunity_id":
                    opp_id,

                "symbol": symbol,

                "generation_id":
                    generation_id,

                "forward_eligible":
                    registration[
                        "forward_eligible"
                    ],

                "eligibility_class":
                    registration[
                        "eligibility_class"
                    ],

                "geometry_eligible":
                    True,

                "anchor_candidate_key":
                    anchor[
                        "anchor_candidate_key"
                    ],

                "ready_transition":
                    bool(signal_id),

                "ready_signal_id":
                    signal_id,

                "outcome": outcome,

                "market_fetch":
                    MARKET_FETCH,

                "frame_delta_fetch":
                    FRAME_DELTA_FETCH,
            },
        )

        if outcome[
            "horizon_complete"
        ]:
            final_payload = {
                "model": MODEL,
                "schema_version":
                    SCHEMA_VERSION,

                "opportunity_id":
                    opp_id,

                "symbol": symbol,

                "generation_id":
                    generation_id,

                "forward_eligible":
                    registration[
                        "forward_eligible"
                    ],

                "eligibility_class":
                    registration[
                        "eligibility_class"
                    ],

                "anchor_candidate_key":
                    anchor[
                        "anchor_candidate_key"
                    ],

                "anchor_at":
                    anchor[
                        "anchor_at"
                    ],

                "entry_reference":
                    anchor[
                        "entry_reference"
                    ],

                "invalid_below":
                    anchor[
                        "invalid_below"
                    ],

                "tp1":
                    anchor["tp1"],

                "ready_transition":
                    bool(signal_id),

                "ready_signal_id":
                    signal_id,

                "outcome":
                    stable_final_outcome(
                        outcome
                    ),

                "candidate_freeze_mutation":
                    CANDIDATE_FREEZE_MUTATION,

                "outcome_selection_feedback":
                    OUTCOME_SELECTION_FEEDBACK,

                "market_fetch":
                    MARKET_FETCH,

                "frame_delta_fetch":
                    FRAME_DELTA_FETCH,
            }

            if immutable_json(
                finalized_dir
                / f"{opp_id}.json",
                final_payload,
            ):
                finalized_created += 1

    registrations = list(
        registrations_dir.glob(
            "OPP-*.json"
        )
    )

    anchors = list(
        anchors_dir.glob(
            "OPP-*.json"
        )
    )

    terminals = list(
        terminal_dir.glob(
            "OPP-*.json"
        )
    )

    finals = list(
        finalized_dir.glob(
            "OPP-*.json"
        )
    )

    terminal_states = Counter()

    for path in terminals:
        row = read_json(path)

        if row:
            terminal_states[
                str(row.get("state"))
            ] += 1

    summary = {
        "model": MODEL,
        "schema_version":
            SCHEMA_VERSION,

        "observed_at":
            observed_at
            .astimezone(UTC)
            .isoformat(),

        "cutover_at":
            parse_time(
                cutover_at
            ).isoformat(),

        "horizon_hours":
            float(horizon_hours),

        "pqr_snapshot_count":
            len(rows),

        "opportunity_count":
            len(grouped),

        "registration_count":
            len(registrations),

        "registration_created":
            registration_created,

        "anchor_count":
            len(anchors),

        "anchor_created":
            anchor_created,

        "geometry_pending_count":
            geometry_pending_count,

        "forward_eligible_count":
            forward_count,

        "bootstrap_count":
            bootstrap_count,

        "ready_transition_count":
            ready_count,

        "terminal_event_count":
            len(terminals),

        "terminal_created":
            terminal_created,

        "terminal_state_counts":
            dict(
                terminal_states
            ),

        "finalized_count":
            len(finals),

        "finalized_created":
            finalized_created,

        "cache_missing_count":
            cache_missing_count,

        "cache_error_count":
            cache_error_count,

        "lifecycle_state_counts":
            dict(
                lifecycle_counts
            ),

        "opportunity_identity":
            OPPORTUNITY_IDENTITY,

        "snapshot_identity":
            SNAPSHOT_IDENTITY,

        "market_fetch":
            MARKET_FETCH,

        "frame_delta_fetch":
            FRAME_DELTA_FETCH,

        "candidate_freeze_mutation":
            CANDIDATE_FREEZE_MUTATION,

        "outcome_selection_feedback":
            OUTCOME_SELECTION_FEEDBACK,

        "canonical_settlement_reuse":
            CANONICAL_SETTLEMENT_REUSE,

        "production_mutation":
            PRODUCTION_MUTATION,

        "ready_mutation":
            READY_MUTATION,

        "ranking_mutation":
            RANKING_MUTATION,

        "telegram_effect":
            TELEGRAM_EFFECT,

        "mi_mutation":
            MI_MUTATION,
    }

    atomic_json(
        state_dir
        / "latest_summary.json",
        summary,
    )

    return summary


def cli() -> int:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--pqr-records",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--cqmi-v1-1-state",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--frame-cache-source",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--frame-cache-root",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--state-dir",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--cutover-at",
        required=True,
    )

    parser.add_argument(
        "--observed-at",
        default=None,
    )

    parser.add_argument(
        "--horizon-hours",
        type=float,
        default=24.0,
    )

    args = parser.parse_args()

    cutover = parse_time(
        args.cutover_at
    )

    if cutover is None:
        raise SystemExit(
            "CUTOVER_AT_REQUIRED"
        )

    observed = (
        parse_time(
            args.observed_at
        )
        if args.observed_at
        else
        parse_time(
            datetime.now(UTC)
        )
    )

    if observed is None:
        raise SystemExit(
            "OBSERVED_AT_INVALID"
        )

    if args.horizon_hours <= 0:
        raise SystemExit(
            "HORIZON_HOURS_INVALID"
        )

    summary = run_once(
        pqr_records=
            args.pqr_records,

        cqmi_v11_state=
            args.cqmi_v1_1_state,

        frame_cache_source=
            args.frame_cache_source,

        frame_cache_root=
            args.frame_cache_root,

        state_dir=
            args.state_dir,

        cutover_at=
            cutover.to_pydatetime(),

        observed_at=
            observed.to_pydatetime(),

        horizon_hours=
            args.horizon_hours,
    )

    print(
        "MODEL="
        + summary["model"]
    )

    for key in (
        "pqr_snapshot_count",
        "opportunity_count",
        "registration_count",
        "anchor_count",
        "geometry_pending_count",
        "forward_eligible_count",
        "bootstrap_count",
        "ready_transition_count",
        "terminal_event_count",
        "finalized_count",
        "cache_missing_count",
        "cache_error_count",
    ):
        print(
            key.upper()
            + "="
            + str(
                summary[key]
            )
        )

    print(
        "MARKET_FETCH="
        + MARKET_FETCH
    )

    print(
        "FRAME_DELTA_FETCH="
        + FRAME_DELTA_FETCH
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        cli()
    )
