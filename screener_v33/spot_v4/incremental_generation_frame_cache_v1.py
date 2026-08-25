from __future__ import annotations

"""Persistent rolling market-frame cache for SPOT V4 incremental owner.

This module changes market-data acquisition only.

Cold path:
    Existing canonical _fetch_frames() remains authoritative.

Steady path:
    A previously validated canonical frame set is loaded, only the delta since
    the last cached candle is requested, the frames are merged and trimmed to
    the exact canonical start_at - 120h boundary, and the existing detector
    receives the reconstructed full frame.

The generation detector, generation checkpoint schema, strategy qualification,
risk, room, SMC, anti-chase, freshness, FAIR, Telegram and live-order policies
are not changed.

Any cache uncertainty fails closed to the original canonical full fetch.
"""

import gzip
import hashlib
import json
import math
import os
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Mapping

MODEL = "SPOT_V4_INCREMENTAL_ROLLING_FRAME_CACHE_V1"
SCHEMA_VERSION = "2.0.0"

CACHE_BINARY_MAGIC = b"SPOT_V4_FRAME_CACHE_V2\n"
CACHE_BINARY_EXTENSION = ".bin"

ENV_ENABLED = "SPOT_V4_INCREMENTAL_OWNER_FRAME_CACHE_ENABLED"
ENV_VERIFY_PARITY = "SPOT_V4_INCREMENTAL_OWNER_FRAME_CACHE_VERIFY_PARITY"

CACHE_SUBDIR = (
    "research/"
    "spot_v4_incremental_generation_frame_cache_v1/"
    "frames"
)

TIMEFRAMES = {
    "5m": {
        "minutes": 5,
        "max_rows": 5000,
        "mode": "paginated",
    },
    "15m": {
        "minutes": 15,
        "max_rows": 2500,
        "mode": "paginated",
    },
    "1h": {
        "minutes": 60,
        "max_rows": 1000,
        "mode": "paginated",
    },
    "4h": {
        "minutes": 240,
        "max_rows": 600,
        "mode": "asof",
    },
}

_STATUS: dict[str, Any] = {}


def _truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def enabled_from_environment() -> bool:
    return _truthy(
        os.environ.get(
            ENV_ENABLED
        )
    )


def parity_verify_from_environment() -> bool:
    return _truthy(
        os.environ.get(
            ENV_VERIFY_PARITY
        )
    )


def _reset_status(
    *,
    enabled: bool,
    cache_root: Path | None,
) -> None:

    _STATUS.clear()

    _STATUS.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "enabled": bool(enabled),
            "parity_verify_enabled":
                parity_verify_from_environment(),
            "cache_root":
                (
                    str(cache_root)
                    if cache_root is not None
                    else None
                ),
            "fetch_calls": 0,
            "cache_hit_count": 0,
            "cache_miss_count": 0,
            "cache_write_count": 0,
            "delta_fetch_call_count": 0,
            "canonical_fallback_count": 0,
            "parity_verify_count": 0,
            "parity_pass_count": 0,
            "parity_fail_count": 0,
            "cache_error_count": 0,
            "rows": [],
            "detector_changed": False,
            "generation_checkpoint_schema_changed": False,
            "strategy_changed": False,
        }
    )


def status_payload() -> dict[str, Any]:
    return json.loads(
        json.dumps(
            _STATUS,
            ensure_ascii=False,
            default=str,
        )
    )


def _record(
    *,
    symbol: str,
    mode: str,
    reason: str | None = None,
) -> None:

    rows = _STATUS.setdefault(
        "rows",
        [],
    )

    if len(rows) >= 200:
        return

    rows.append(
        {
            "symbol":
                str(symbol).upper(),
            "mode":
                str(mode),
            "reason":
                reason,
        }
    )


def _utc_ts(value: Any):
    import pandas as pd

    ts = pd.Timestamp(value)

    if ts.tzinfo is None:
        return ts.tz_localize("UTC")

    return ts.tz_convert("UTC")


def _canonical_start(start_at: Any):
    import pandas as pd

    return (
        _utc_ts(start_at)
        - timedelta(hours=120)
    )


def _jsonable(value: Any) -> Any:

    try:
        import pandas as pd

        if isinstance(
            value,
            pd.Timestamp,
        ):
            if value.tzinfo is None:
                value = value.tz_localize(
                    "UTC"
                )
            else:
                value = value.tz_convert(
                    "UTC"
                )

            return value.isoformat()
    except Exception:
        pass

    if isinstance(
        value,
        datetime,
    ):
        return value.isoformat()

    if hasattr(
        value,
        "item",
    ):
        try:
            return _jsonable(
                value.item()
            )
        except Exception:
            pass

    if isinstance(
        value,
        float,
    ) and (
        math.isnan(value)
        or
        math.isinf(value)
    ):
        return None

    if isinstance(
        value,
        Mapping,
    ):
        return {
            str(key):
                _jsonable(child)
            for key, child
            in value.items()
        }

    if isinstance(
        value,
        (list, tuple),
    ):
        return [
            _jsonable(child)
            for child in value
        ]

    return value


def _frame_to_payload(frame: Any) -> dict[str, Any]:

    columns = [
        str(column)
        for column in list(
            getattr(
                frame,
                "columns",
                [],
            )
        )
    ]

    records = []

    for raw in frame.to_dict(
        orient="records"
    ):
        records.append(
            {
                str(key):
                    _jsonable(value)
                for key, value
                in raw.items()
            }
        )

    return {
        "columns": columns,
        "records": records,
    }






def _payload_to_frame(
    payload: Mapping[str, Any],
):
    import pandas as pd

    columns = list(
        payload.get(
            "columns"
        )
        or []
    )

    records = list(
        payload.get(
            "records"
        )
        or []
    )

    frame = pd.DataFrame(
        records,
        columns=columns,
    )

    for name in (
        "open_time",
        "close_time",
    ):
        if name in frame.columns:
            frame[name] = pd.to_datetime(
                frame[name],
                utc=True,
                errors="coerce",
            )

    return frame


def _digest_payload(
    payload: Mapping[str, Any],
) -> str:

    base = dict(
        payload
    )

    base.pop(
        "digest",
        None,
    )

    raw = json.dumps(
        base,
        ensure_ascii=False,
        sort_keys=True,
        separators=(
            ",",
            ":",
        ),
        default=str,
    ).encode(
        "utf-8"
    )

    return hashlib.sha256(
        raw
    ).hexdigest()


def _expected_interval(timeframe: str):
    import pandas as pd

    config = TIMEFRAMES.get(
        timeframe
    )

    if not isinstance(
        config,
        Mapping,
    ):
        raise RuntimeError(
            "UNKNOWN_TIMEFRAME:"
            + str(timeframe)
        )

    return timedelta(minutes=int(config["minutes"]))


def _validate_frame_contract(
    frame: Any,
    *,
    timeframe: str,
    end_at: Any | None = None,
) -> None:
    import pandas as pd

    if (
        frame is None
        or getattr(
            frame,
            "empty",
            True,
        )
    ):
        raise RuntimeError(
            "FRAME_EMPTY:"
            + timeframe
        )

    if "open_time" not in frame.columns:
        raise RuntimeError(
            "FRAME_OPEN_TIME_MISSING:"
            + timeframe
        )

    opens = pd.to_datetime(
        frame["open_time"],
        utc=True,
        errors="coerce",
    )

    if opens.isna().any():
        raise RuntimeError(
            "FRAME_OPEN_TIME_INVALID:"
            + timeframe
        )

    if not opens.is_monotonic_increasing:
        raise RuntimeError(
            "NON_MONOTONIC_CANDLE_TIMES:"
            + timeframe
        )

    if opens.duplicated().any():
        raise RuntimeError(
            "DUPLICATE_CANDLE_IDENTITY:"
            + timeframe
        )

    if len(opens) > 1:

        expected = _expected_interval(
            timeframe
        )

        gaps = opens.diff().iloc[1:]

        if not bool(
            (gaps == expected).all()
        ):
            raise RuntimeError(
                "EXPECTED_INTERVAL_GAP:"
                + timeframe
            )

    if end_at is not None:

        end = _utc_ts(
            end_at
        )

        if opens.iloc[-1] > end:
            raise RuntimeError(
                "CACHE_END_AFTER_REQUEST_END:"
                + timeframe
            )


def _reject_closed_overlap_conflicts(
    cached: Any,
    delta: Any,
    *,
    timeframe: str,
    cached_end_at: Any,
) -> None:
    import pandas as pd

    if (
        delta is None
        or getattr(
            delta,
            "empty",
            True,
        )
    ):
        return

    cached_local = cached.copy()
    delta_local = delta.copy()

    cached_local["open_time"] = pd.to_datetime(
        cached_local["open_time"],
        utc=True,
        errors="coerce",
    )

    delta_local["open_time"] = pd.to_datetime(
        delta_local["open_time"],
        utc=True,
        errors="coerce",
    )

    overlap = sorted(
        set(
            cached_local["open_time"]
        )
        &
        set(
            delta_local["open_time"]
        )
    )

    if not overlap:
        return

    old_end = _utc_ts(
        cached_end_at
    )

    common = [
        column
        for column in cached_local.columns
        if (
            column in delta_local.columns
            and
            column != "open_time"
        )
    ]

    for open_at in overlap:

        old_row = (
            cached_local[
                cached_local["open_time"]
                == open_at
            ]
            .iloc[-1]
        )

        new_row = (
            delta_local[
                delta_local["open_time"]
                == open_at
            ]
            .iloc[-1]
        )

        closed_when_cached = True

        if "close_time" in cached_local.columns:

            close_at = pd.Timestamp(
                old_row["close_time"]
            )

            if close_at.tzinfo is None:
                close_at = close_at.tz_localize(
                    "UTC"
                )
            else:
                close_at = close_at.tz_convert(
                    "UTC"
                )

            closed_when_cached = (
                close_at <= old_end
            )

        if not closed_when_cached:
            continue

        for column in common:

            old_value = _jsonable(
                old_row[column]
            )

            new_value = _jsonable(
                new_row[column]
            )

            if old_value != new_value:

                raise RuntimeError(
                    "DUPLICATE_CANDLE_CONFLICT:"
                    + timeframe
                    + ":"
                    + str(open_at)
                    + ":"
                    + str(column)
                )



def _cache_path(
    cache_root: Path,
    symbol: str,
) -> Path:

    return (
        cache_root
        / (
            str(symbol).upper()
            + CACHE_BINARY_EXTENSION
        )
    )


def _write_cache(
    path: Path,
    *,
    symbol: str,
    canonical_start: Any,
    end_at: Any,
    frames: Mapping[str, Any],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:
        os.chmod(
            path.parent,
            0o700,
        )
    except OSError:
        pass

    frame_payload = {}

    for timeframe in TIMEFRAMES:

        if timeframe not in frames:
            raise RuntimeError(
                "CACHE_WRITE_TIMEFRAME_MISSING:"
                + timeframe
            )

        frame = frames[
            timeframe
        ]

        _validate_frame_contract(
            frame,
            timeframe=timeframe,
            end_at=end_at,
        )

        frame_payload[
            timeframe
        ] = frame.reset_index(
            drop=True
        ).copy()


    payload = {
        "model":
            MODEL,

        "schema_version":
            SCHEMA_VERSION,

        "symbol":
            str(symbol).upper(),

        "canonical_start_at":
            _utc_ts(
                canonical_start
            ).isoformat(),

        "end_at":
            _utc_ts(
                end_at
            ).isoformat(),

        "frames":
            frame_payload,
    }


    raw = pickle.dumps(
        payload,
        protocol=5,
    )

    digest = hashlib.sha256(
        raw
    ).hexdigest().encode(
        "ascii"
    )


    blob = (
        CACHE_BINARY_MAGIC
        + digest
        + b"\n"
        + raw
    )


    temp = path.with_name(
        path.name
        + f".tmp.{os.getpid()}"
    )


    try:

        with open(
            temp,
            "wb",
        ) as handle:

            handle.write(
                blob
            )

            handle.flush()

            os.fsync(
                handle.fileno()
            )


        os.chmod(
            temp,
            0o600,
        )


        os.replace(
            temp,
            path,
        )


    finally:

        try:
            if temp.exists():
                temp.unlink()
        except OSError:
            pass



def _load_cache(
    path: Path,
    *,
    symbol: str,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
]:

    raw_file = path.read_bytes()


    if not raw_file.startswith(
        CACHE_BINARY_MAGIC
    ):
        raise RuntimeError(
            "CACHE_MAGIC_MISMATCH"
        )


    remainder = raw_file[
        len(
            CACHE_BINARY_MAGIC
        ):
    ]


    try:
        digest_raw, payload_raw = remainder.split(
            b"\n",
            1,
        )
    except ValueError as exc:
        raise RuntimeError(
            "CACHE_ENVELOPE_INVALID"
        ) from exc


    if len(
        digest_raw
    ) != 64:
        raise RuntimeError(
            "CACHE_DIGEST_LENGTH_INVALID"
        )


    actual_digest = hashlib.sha256(
        payload_raw
    ).hexdigest().encode(
        "ascii"
    )


    if digest_raw != actual_digest:
        raise RuntimeError(
            "CACHE_DIGEST_MISMATCH"
        )


    try:
        payload = pickle.loads(
            payload_raw
        )
    except Exception as exc:
        raise RuntimeError(
            "CACHE_DESERIALIZATION_FAILED:"
            + type(exc).__name__
        ) from exc


    if not isinstance(
        payload,
        Mapping,
    ):
        raise RuntimeError(
            "CACHE_PAYLOAD_INVALID"
        )


    if payload.get(
        "model"
    ) != MODEL:
        raise RuntimeError(
            "CACHE_MODEL_MISMATCH"
        )


    if payload.get(
        "schema_version"
    ) != SCHEMA_VERSION:
        raise RuntimeError(
            "CACHE_SCHEMA_MISMATCH"
        )


    if str(
        payload.get(
            "symbol"
        )
        or ""
    ).upper() != str(
        symbol
    ).upper():
        raise RuntimeError(
            "CACHE_SYMBOL_MISMATCH"
        )


    raw_frames = payload.get(
        "frames"
    )


    if not isinstance(
        raw_frames,
        Mapping,
    ):
        raise RuntimeError(
            "CACHE_FRAMES_MISSING"
        )


    frames = {}


    for timeframe in TIMEFRAMES:

        frame = raw_frames.get(
            timeframe
        )


        if (
            frame is None
            or getattr(
                frame,
                "empty",
                True,
            )
        ):
            raise RuntimeError(
                "CACHE_FRAME_INVALID:"
                + timeframe
            )


        frame = frame.copy().reset_index(
            drop=True
        )


        _validate_frame_contract(
            frame,
            timeframe=timeframe,
        )


        frames[
            timeframe
        ] = frame


    metadata = {
        "model":
            payload.get(
                "model"
            ),

        "schema_version":
            payload.get(
                "schema_version"
            ),

        "symbol":
            payload.get(
                "symbol"
            ),

        "canonical_start_at":
            payload.get(
                "canonical_start_at"
            ),

        "end_at":
            payload.get(
                "end_at"
            ),
    }


    return (
        metadata,
        frames,
    )



def _merge_frame(
    cached: Any,
    delta: Any,
    *,
    timeframe: str,
    canonical_start: Any,
    cached_end_at: Any,
    end_at: Any,
):
    import pandas as pd

    if (
        cached is None
        or getattr(
            cached,
            "empty",
            True,
        )
    ):
        raise RuntimeError(
            "CACHE_EMPTY"
        )

    if "open_time" not in cached.columns:
        raise RuntimeError(
            "CACHE_OPEN_TIME_MISSING"
        )

    _validate_frame_contract(
        cached,
        timeframe=timeframe,
        end_at=end_at,
    )

    pieces = [
        cached.copy()
    ]

    if (
        delta is not None
        and
        not getattr(
            delta,
            "empty",
            True,
        )
    ):
        _validate_frame_contract(
            delta,
            timeframe=timeframe,
            end_at=end_at,
        )

        _reject_closed_overlap_conflicts(
            cached,
            delta,
            timeframe=timeframe,
            cached_end_at=cached_end_at,
        )

        pieces.append(
            delta.copy()
        )

    frame = pd.concat(
        pieces,
        ignore_index=True,
        sort=False,
    )

    frame[
        "open_time"
    ] = pd.to_datetime(
        frame[
            "open_time"
        ],
        utc=True,
        errors="coerce",
    )

    if frame[
        "open_time"
    ].isna().any():
        raise RuntimeError(
            "MERGED_OPEN_TIME_INVALID"
        )

    frame = (
        frame
        .sort_values(
            "open_time"
        )
        .drop_duplicates(
            subset=[
                "open_time"
            ],
            keep="last",
        )
        .reset_index(
            drop=True
        )
    )

    start = _utc_ts(
        canonical_start
    )

    frame = (
        frame[
            frame[
                "open_time"
            ]
            >= start
        ]
        .reset_index(
            drop=True
        )
    )

    if frame.empty:
        raise RuntimeError(
            "MERGED_FRAME_EMPTY"
        )

    if not frame[
        "open_time"
    ].is_monotonic_increasing:
        raise RuntimeError(
            "MERGED_NON_MONOTONIC"
        )

    if frame[
        "open_time"
    ].duplicated().any():
        raise RuntimeError(
            "MERGED_DUPLICATE"
        )

    _validate_frame_contract(
        frame,
        timeframe=timeframe,
        end_at=end_at,
    )

    return frame



def _fetch_delta_bounded(
    client: Any,
    *,
    symbol: str,
    timeframe: str,
    start: Any,
    end: Any,
    max_rows: int,
    interval_minutes: int,
):

    import pandas as pd

    start_ts = _utc_ts(
        start
    )

    end_ts = _utc_ts(
        end
    )


    if end_ts < start_ts:
        raise RuntimeError(
            "DELTA_END_BEFORE_START:"
            + timeframe
        )


    minutes = int(
        interval_minutes
    )

    if minutes <= 0:
        raise RuntimeError(
            "DELTA_INTERVAL_INVALID:"
            + timeframe
        )


    configured_max = int(
        max_rows
    )

    if configured_max <= 0:
        raise RuntimeError(
            "DELTA_MAX_ROWS_INVALID:"
            + timeframe
        )


    interval_seconds = (
        minutes * 60
    )


    gap_seconds = max(
        0.0,
        (
            end_ts
            - start_ts
        ).total_seconds(),
    )


    required = max(
        3,
        int(
            math.ceil(
                gap_seconds
                / interval_seconds
            )
        )
        + 3,
    )


    direct_limit = min(
        1000,
        configured_max,
    )


    if required > direct_limit:

        return (
            client
            .get_klines_between_paginated(
                symbol,
                timeframe,
                start_ts,
                end_ts,
                max_rows=configured_max,
            )
        )


    delta = client.get_klines(
        symbol,
        timeframe,
        required,
        as_of=end_ts,
    )


    if (
        delta is None
        or getattr(
            delta,
            "empty",
            True,
        )
    ):
        return delta


    if "open_time" not in delta.columns:
        raise RuntimeError(
            "DIRECT_DELTA_OPEN_TIME_MISSING:"
            + timeframe
        )


    delta = delta.copy()


    open_times = pd.to_datetime(
        delta[
            "open_time"
        ],
        utc=True,
        errors="raise",
    )


    delta = delta[
        (
            open_times
            >= start_ts
        )
        &
        (
            open_times
            <= end_ts
        )
    ].reset_index(
        drop=True
    )


    if not delta.empty:

        _validate_frame_contract(
            delta,
            timeframe=timeframe,
            end_at=end_ts,
        )


    return delta


def _delta_frames(
    client: Any,
    *,
    symbol: str,
    cached_frames: Mapping[str, Any],
    canonical_start: Any,
    cached_end_at: Any,
    end_at: Any,
) -> dict[str, Any]:

    import pandas as pd

    result = {}

    end = _utc_ts(
        end_at
    )

    start_boundary = _utc_ts(
        canonical_start
    )

    for timeframe, config in TIMEFRAMES.items():

        cached = cached_frames.get(
            timeframe
        )

        if (
            cached is None
            or getattr(
                cached,
                "empty",
                True,
            )
            or "open_time"
            not in cached.columns
        ):
            raise RuntimeError(
                "DELTA_CACHE_FRAME_INVALID:"
                + timeframe
            )

        last_open = _utc_ts(
            cached[
                "open_time"
            ].iloc[-1]
        )

        interval = timedelta(minutes=int(config["minutes"]))

        delta_start = max(
            start_boundary,
            last_open
            - interval,
        )

        if config[
            "mode"
        ] == "paginated":

            _STATUS[
                "delta_fetch_call_count"
            ] += 1

            delta = (
                _fetch_delta_bounded(
                    client,
                    symbol=symbol,
                    timeframe=timeframe,
                    start=delta_start,
                    end=end,
                    max_rows=int(config["max_rows"]),
                    interval_minutes=int(config["minutes"]),
                )
            )

        else:

            gap_seconds = max(
                0.0,
                (
                    end
                    - delta_start
                ).total_seconds(),
            )

            interval_seconds = (
                int(
                    config[
                        "minutes"
                    ]
                )
                * 60
            )

            required = int(
                math.ceil(
                    gap_seconds
                    / interval_seconds
                )
            ) + 3

            if required > int(
                config[
                    "max_rows"
                ]
            ):
                raise RuntimeError(
                    "DELTA_4H_LIMIT_EXCEEDED"
                )

            limit = max(
                3,
                required,
            )

            _STATUS[
                "delta_fetch_call_count"
            ] += 1

            delta = client.get_klines(
                symbol,
                timeframe,
                limit,
                as_of=end,
            )

            if (
                delta is not None
                and
                not getattr(
                    delta,
                    "empty",
                    True,
                )
                and
                "open_time"
                in delta.columns
            ):

                delta = delta[
                    pd.to_datetime(
                        delta[
                            "open_time"
                        ],
                        utc=True,
                        errors="coerce",
                    )
                    >= delta_start
                ].reset_index(
                    drop=True
                )

        result[
            timeframe
        ] = _merge_frame(
            cached,
            delta,
            timeframe=timeframe,
            canonical_start=start_boundary,
            cached_end_at=cached_end_at,
            end_at=end,
        )

    return result


def _frames_equal(
    left: Mapping[str, Any],
    right: Mapping[str, Any],
) -> tuple[
    bool,
    str,
]:
    import pandas as pd

    try:

        for timeframe in TIMEFRAMES:

            a = left.get(
                timeframe
            )

            b = right.get(
                timeframe
            )

            if (
                a is None
                or
                b is None
            ):
                return (
                    False,
                    "FRAME_MISSING:"
                    + timeframe,
                )

            pd.testing.assert_frame_equal(
                a.reset_index(
                    drop=True
                ),
                b.reset_index(
                    drop=True
                ),
                check_dtype=False,
                check_exact=False,
                rtol=0.0,
                atol=0.0,
                check_freq=False,
            )

        return True, "PASS"

    except Exception as exc:

        return (
            False,
            type(exc).__name__
            + ":"
            + str(exc),
        )


def install(
    live: Any,
    *,
    selection: Any = None,
) -> dict[str, Any]:

    enabled = enabled_from_environment()

    runtime_root_raw = os.environ.get(
        "SPOT_V4_RUNTIME_ROOT"
    )

    cache_root = (
        Path(
            runtime_root_raw
        ).resolve()
        / CACHE_SUBDIR
        if runtime_root_raw
        else None
    )

    _reset_status(
        enabled=enabled,
        cache_root=cache_root,
    )

    if not enabled:
        return status_payload()

    if cache_root is None:
        _STATUS[
            "enabled"
        ] = False

        _STATUS[
            "cache_error_count"
        ] += 1

        _STATUS[
            "install_error"
        ] = (
            "SPOT_V4_RUNTIME_ROOT_MISSING"
        )

        return status_payload()

    if (
        selection is not None
        and
        not callable(
            getattr(
                selection,
                "contains",
                None,
            )
        )
    ):
        _STATUS[
            "enabled"
        ] = False

        _STATUS[
            "cache_error_count"
        ] += 1

        _STATUS[
            "install_error"
        ] = (
            "CACHE_SCOPE_SELECTION_CONTAINS_REQUIRED"
        )

        return status_payload()

    marker = (
        "_spot_v4_incremental_frame_cache_v1_installed"
    )

    if getattr(
        live,
        marker,
        False,
    ):
        return status_payload()

    original_fetch = (
        live.REPLAY.v6._fetch_frames
    )

    def fetch(
        client: Any,
        symbol: str,
        start_at: Any,
        end_at: Any,
    ):

        symbol_u = str(
            symbol
        ).upper()

        if selection is not None:

            try:

                cache_scope_allowed = bool(
                    selection.contains(
                        symbol_u
                    )
                )

            except Exception as exc:

                _STATUS[
                    "cache_error_count"
                ] += 1

                _record(
                    symbol=symbol_u,
                    mode="SCOPE_GUARD_ERROR_CANONICAL",
                    reason=(
                        type(exc).__name__
                        + ":"
                        + str(exc)
                    ),
                )

                return original_fetch(
                    client,
                    symbol,
                    start_at,
                    end_at,
                )

            if not cache_scope_allowed:

                return original_fetch(
                    client,
                    symbol,
                    start_at,
                    end_at,
                )

        _STATUS[
            "fetch_calls"
        ] += 1

        canonical_start = (
            _canonical_start(
                start_at
            )
        )

        path = _cache_path(
            cache_root,
            symbol_u,
        )

        if not path.exists():

            _STATUS[
                "cache_miss_count"
            ] += 1

            frames, errors = (
                original_fetch(
                    client,
                    symbol,
                    start_at,
                    end_at,
                )
            )

            if (
                not errors
                and
                all(
                    timeframe
                    in frames
                    and
                    frames[
                        timeframe
                    ]
                    is not None
                    and
                    not getattr(
                        frames[
                            timeframe
                        ],
                        "empty",
                        True,
                    )
                    for timeframe
                    in TIMEFRAMES
                )
            ):

                try:
                    _write_cache(
                        path,
                        symbol=symbol_u,
                        canonical_start=canonical_start,
                        end_at=end_at,
                        frames=frames,
                    )

                    _STATUS[
                        "cache_write_count"
                    ] += 1

                except Exception as exc:

                    _STATUS[
                        "cache_error_count"
                    ] += 1

                    _record(
                        symbol=symbol_u,
                        mode="COLD_FULL_FETCH",
                        reason=(
                            "CACHE_WRITE_ERROR:"
                            + type(exc).__name__
                        ),
                    )

                    return (
                        frames,
                        errors,
                    )

            _record(
                symbol=symbol_u,
                mode="COLD_FULL_FETCH",
            )

            return (
                frames,
                errors,
            )

        try:

            cache_payload, cached_frames = (
                _load_cache(
                    path,
                    symbol=symbol_u,
                )
            )

            old_start = _utc_ts(
                cache_payload[
                    "canonical_start_at"
                ]
            )

            old_end = _utc_ts(
                cache_payload[
                    "end_at"
                ]
            )

            new_start = _utc_ts(
                canonical_start
            )

            new_end = _utc_ts(
                end_at
            )

            if new_start < old_start:
                raise RuntimeError(
                    "CACHE_START_REGRESSION"
                )

            if new_end < old_end:
                raise RuntimeError(
                    "CACHE_END_REGRESSION"
                )

            _STATUS[
                "cache_hit_count"
            ] += 1

            candidate_frames = (
                _delta_frames(
                    client,
                    symbol=symbol,
                    cached_frames=cached_frames,
                    canonical_start=new_start,
                    cached_end_at=old_end,
                    end_at=new_end,
                )
            )

            if parity_verify_from_environment():

                _STATUS[
                    "parity_verify_count"
                ] += 1

                canonical_frames, canonical_errors = (
                    original_fetch(
                        client,
                        symbol,
                        start_at,
                        end_at,
                    )
                )

                if canonical_errors:

                    raise RuntimeError(
                        "PARITY_CANONICAL_FETCH_ERRORS:"
                        + repr(
                            canonical_errors
                        )
                    )

                parity_ok, parity_reason = (
                    _frames_equal(
                        candidate_frames,
                        canonical_frames,
                    )
                )

                if not parity_ok:

                    _STATUS[
                        "parity_fail_count"
                    ] += 1

                    _STATUS[
                        "canonical_fallback_count"
                    ] += 1

                    try:
                        _write_cache(
                            path,
                            symbol=symbol_u,
                            canonical_start=new_start,
                            end_at=new_end,
                            frames=canonical_frames,
                        )

                        _STATUS[
                            "cache_write_count"
                        ] += 1

                    except Exception:
                        _STATUS[
                            "cache_error_count"
                        ] += 1

                    _record(
                        symbol=symbol_u,
                        mode="PARITY_FAIL_FULL_FETCH",
                        reason=parity_reason,
                    )

                    return (
                        canonical_frames,
                        canonical_errors,
                    )

                _STATUS[
                    "parity_pass_count"
                ] += 1

                _record(
                    symbol=symbol_u,
                    mode="CACHE_PARITY_PASS",
                )

            else:

                _record(
                    symbol=symbol_u,
                    mode="CACHE_DELTA",
                )

            _write_cache(
                path,
                symbol=symbol_u,
                canonical_start=new_start,
                end_at=new_end,
                frames=candidate_frames,
            )

            _STATUS[
                "cache_write_count"
            ] += 1

            return (
                candidate_frames,
                [],
            )

        except Exception as exc:

            _STATUS[
                "cache_error_count"
            ] += 1

            _STATUS[
                "canonical_fallback_count"
            ] += 1

            frames, errors = (
                original_fetch(
                    client,
                    symbol,
                    start_at,
                    end_at,
                )
            )

            if (
                not errors
                and
                all(
                    timeframe
                    in frames
                    and
                    frames[
                        timeframe
                    ]
                    is not None
                    and
                    not getattr(
                        frames[
                            timeframe
                        ],
                        "empty",
                        True,
                    )
                    for timeframe
                    in TIMEFRAMES
                )
            ):

                try:

                    _write_cache(
                        path,
                        symbol=symbol_u,
                        canonical_start=canonical_start,
                        end_at=end_at,
                        frames=frames,
                    )

                    _STATUS[
                        "cache_write_count"
                    ] += 1

                except Exception:

                    _STATUS[
                        "cache_error_count"
                    ] += 1

            _record(
                symbol=symbol_u,
                mode="FALLBACK_FULL_FETCH",
                reason=(
                    type(exc).__name__
                    + ":"
                    + str(exc)
                ),
            )

            return (
                frames,
                errors,
            )

    live.REPLAY.v6._fetch_frames = (
        fetch
    )

    setattr(
        live,
        marker,
        True,
    )

    _STATUS[
        "installed"
    ] = True

    return status_payload()
