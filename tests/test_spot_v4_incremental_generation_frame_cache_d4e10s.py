from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from screener_v33.spot_v4 import incremental_generation_frame_cache_v1 as CACHE


_INTERVAL = {
    "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15),
    "1h": timedelta(hours=1),
    "4h": timedelta(hours=4),
}


def _market(
    timeframe: str,
    start: str,
    periods: int,
):
    delta = _INTERVAL[timeframe]

    opens = pd.date_range(
        start,
        periods=periods,
        freq=delta,
        tz="UTC",
    )

    base = pd.Series(
        range(periods),
        dtype="float64",
    )

    return pd.DataFrame(
        {
            "open_time": opens,
            "open": 10.0 + base * 0.01,
            "high": 10.2 + base * 0.01,
            "low": 9.8 + base * 0.01,
            "close": 10.1 + base * 0.01,
            "volume": 1000.0 + base,
            "close_time":
                opens
                + delta
                - timedelta(milliseconds=1),
        }
    )


class FakeClient:

    def __init__(self, market):
        self.market = market
        self.paginated_calls = 0
        self.get_calls = 0

    def get_klines_between_paginated(
        self,
        symbol,
        timeframe,
        start,
        end,
        max_rows,
    ):
        del symbol, max_rows

        self.paginated_calls += 1

        frame = self.market[
            timeframe
        ]

        start = pd.Timestamp(start)
        end = pd.Timestamp(end)

        return frame[
            (frame["open_time"] >= start)
            &
            (frame["open_time"] <= end)
        ].reset_index(drop=True)

    def get_klines(
        self,
        symbol,
        timeframe,
        limit,
        as_of,
    ):
        del symbol

        self.get_calls += 1

        frame = self.market[
            timeframe
        ]

        end = pd.Timestamp(
            as_of
        )

        return (
            frame[
                frame[
                    "open_time"
                ]
                <= end
            ]
            .tail(
                int(limit)
            )
            .reset_index(
                drop=True
            )
        )


def _canonical_fetch(
    client,
    symbol,
    start_at,
    end_at,
):
    start = (
        pd.Timestamp(
            start_at
        )
        - timedelta(hours=120)
    )

    end = pd.Timestamp(
        end_at
    )

    frames = {}

    errors = []

    for timeframe, max_rows in (
        ("5m", 5000),
        ("15m", 2500),
        ("1h", 1000),
    ):
        try:
            frames[
                timeframe
            ] = (
                client
                .get_klines_between_paginated(
                    symbol,
                    timeframe,
                    start,
                    end,
                    max_rows=max_rows,
                )
            )
        except Exception as exc:
            errors.append(
                {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "error": str(exc),
                }
            )

    frame4 = client.get_klines(
        symbol,
        "4h",
        600,
        as_of=end,
    )

    frames[
        "4h"
    ] = (
        frame4[
            frame4[
                "open_time"
            ]
            >= start
        ]
        .reset_index(
            drop=True
        )
    )

    return frames, errors


def _live():
    return SimpleNamespace(
        REPLAY=SimpleNamespace(
            v6=SimpleNamespace(
                _fetch_frames=_canonical_fetch
            )
        )
    )


def _all_market():
    return {
        "5m":
            _market(
                "5m",
                "2026-08-18T00:00:00Z",
                2600,
            ),
        "15m":
            _market(
                "15m",
                "2026-08-18T00:00:00Z",
                900,
            ),
        "1h":
            _market(
                "1h",
                "2026-08-18T00:00:00Z",
                230,
            ),
        "4h":
            _market(
                "4h",
                "2026-08-18T00:00:00Z",
                70,
            ),
    }


def _assert_frames_equal(
    left,
    right,
):
    for timeframe in CACHE.TIMEFRAMES:

        pd.testing.assert_frame_equal(
            left[
                timeframe
            ].reset_index(
                drop=True
            ),
            right[
                timeframe
            ].reset_index(
                drop=True
            ),
            check_dtype=False,
            check_exact=False,
            rtol=0.0,
            atol=0.0,
            check_freq=False,
        )


def test_disabled_is_exact_original(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )

    monkeypatch.delenv(
        CACHE.ENV_ENABLED,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(
        market
    )

    live = _live()

    original = (
        live.REPLAY.v6._fetch_frames
    )

    status = CACHE.install(
        live
    )

    assert status[
        "enabled"
    ] is False

    assert (
        live.REPLAY.v6._fetch_frames
        is original
    )


def test_cold_then_delta_matches_canonical(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )

    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )

    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(
        market
    )

    live = _live()

    start_at = datetime(
        2026,
        8,
        23,
        0,
        0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026,
        8,
        24,
        6,
        0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026,
        8,
        24,
        8,
        0,
        tzinfo=UTC,
    )

    CACHE.install(
        live
    )

    cold_frames, cold_errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end1,
        )
    )

    assert cold_errors == []

    status1 = (
        CACHE.status_payload()
    )

    assert status1[
        "cache_miss_count"
    ] == 1

    assert status1[
        "cache_write_count"
    ] == 1

    warm_frames, warm_errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert warm_errors == []

    canonical_frames, canonical_errors = (
        _canonical_fetch(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert canonical_errors == []

    _assert_frames_equal(
        warm_frames,
        canonical_frames,
    )

    status2 = (
        CACHE.status_payload()
    )

    assert status2[
        "cache_hit_count"
    ] == 1

    assert status2[
        "canonical_fallback_count"
    ] == 0

    assert status2[
        "delta_fetch_call_count"
    ] == 4


def test_parity_verify_passes(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )

    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )

    market = _all_market()
    client = FakeClient(
        market
    )

    live = _live()

    start_at = datetime(
        2026,
        8,
        23,
        0,
        0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026,
        8,
        24,
        6,
        0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026,
        8,
        24,
        8,
        0,
        tzinfo=UTC,
    )

    CACHE.install(
        live
    )

    live.REPLAY.v6._fetch_frames(
        client,
        "TESTUSDT",
        start_at,
        end1,
    )

    monkeypatch.setenv(
        CACHE.ENV_VERIFY_PARITY,
        "1",
    )

    frames, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert errors == []

    canonical, canonical_errors = (
        _canonical_fetch(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert canonical_errors == []

    _assert_frames_equal(
        frames,
        canonical,
    )

    status = CACHE.status_payload()

    assert status[
        "parity_verify_count"
    ] == 1

    assert status[
        "parity_pass_count"
    ] == 1

    assert status[
        "parity_fail_count"
    ] == 0


def test_corrupt_cache_fails_closed_to_full_fetch(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )

    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )

    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(
        market
    )

    live = _live()

    start_at = datetime(
        2026,
        8,
        23,
        0,
        0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026,
        8,
        24,
        6,
        0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026,
        8,
        24,
        8,
        0,
        tzinfo=UTC,
    )

    CACHE.install(
        live
    )

    live.REPLAY.v6._fetch_frames(
        client,
        "TESTUSDT",
        start_at,
        end1,
    )

    cache_file = CACHE._cache_path(
        Path(tmp_path) / CACHE.CACHE_SUBDIR,
        "TESTUSDT",
    )

    cache_file.write_bytes(
        b"corrupt-cache"
    )

    frames, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    canonical, canonical_errors = (
        _canonical_fetch(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert errors == []
    assert canonical_errors == []

    _assert_frames_equal(
        frames,
        canonical,
    )

    status = CACHE.status_payload()

    assert status[
        "canonical_fallback_count"
    ] == 1

    assert status[
        "cache_error_count"
    ] >= 1


def test_closed_overlap_conflict_fails_closed(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )
    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )
    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(market)
    live = _live()

    start_at = datetime(
        2026, 8, 23,
        0, 0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026, 8, 24,
        6, 0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026, 8, 24,
        8, 0,
        tzinfo=UTC,
    )

    CACHE.install(live)

    _, errors = live.REPLAY.v6._fetch_frames(
        client,
        "TESTUSDT",
        start_at,
        end1,
    )

    assert errors == []

    frame5 = market["5m"]

    closed = frame5[
        frame5["close_time"]
        <= pd.Timestamp(end1)
    ]

    assert not closed.empty

    overlap_index = closed.index[-1]

    market["5m"].loc[
        overlap_index,
        "close",
    ] = (
        float(
            market["5m"].loc[
                overlap_index,
                "close",
            ]
        )
        + 1.0
    )

    _, errors = live.REPLAY.v6._fetch_frames(
        client,
        "TESTUSDT",
        start_at,
        end2,
    )

    assert errors == []

    status = CACHE.status_payload()

    assert status[
        "canonical_fallback_count"
    ] == 1

    assert status[
        "cache_error_count"
    ] >= 1


def test_interval_gap_fails_closed(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )
    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )
    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(market)
    live = _live()

    start_at = datetime(
        2026, 8, 23,
        0, 0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026, 8, 24,
        6, 0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026, 8, 24,
        8, 0,
        tzinfo=UTC,
    )

    CACHE.install(live)

    _, errors = live.REPLAY.v6._fetch_frames(
        client,
        "TESTUSDT",
        start_at,
        end1,
    )

    assert errors == []

    frame5 = market["5m"]

    new_rows = frame5[
        frame5["open_time"]
        > pd.Timestamp(end1)
    ]

    assert len(new_rows) >= 3

    drop_index = new_rows.index[1]

    market["5m"] = (
        frame5.drop(
            index=drop_index
        )
        .reset_index(
            drop=True
        )
    )

    _, errors = live.REPLAY.v6._fetch_frames(
        client,
        "TESTUSDT",
        start_at,
        end2,
    )

    assert errors == []

    status = CACHE.status_payload()

    assert status[
        "canonical_fallback_count"
    ] == 1

    assert status[
        "cache_error_count"
    ] >= 1



def test_binary_cache_envelope_roundtrip(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )
    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )
    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(market)
    live = _live()

    start_at = datetime(
        2026, 8, 23,
        0, 0,
        tzinfo=UTC,
    )

    end_at = datetime(
        2026, 8, 24,
        6, 0,
        tzinfo=UTC,
    )

    CACHE.install(live)

    frames, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end_at,
        )
    )

    assert errors == []

    cache_file = CACHE._cache_path(
        Path(tmp_path)
        / CACHE.CACHE_SUBDIR,
        "TESTUSDT",
    )

    assert cache_file.exists()
    assert cache_file.suffix == ".bin"

    raw = cache_file.read_bytes()

    assert raw.startswith(
        CACHE.CACHE_BINARY_MAGIC
    )

    metadata, loaded = CACHE._load_cache(
        cache_file,
        symbol="TESTUSDT",
    )

    assert metadata[
        "schema_version"
    ] == CACHE.SCHEMA_VERSION

    _assert_frames_equal(
        frames,
        loaded,
    )


def test_binary_cache_digest_corruption_fails_before_unpickle(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )
    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )
    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )

    market = _all_market()
    client = FakeClient(market)
    live = _live()

    start_at = datetime(
        2026, 8, 23,
        0, 0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026, 8, 24,
        6, 0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026, 8, 24,
        8, 0,
        tzinfo=UTC,
    )

    CACHE.install(live)

    _, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end1,
        )
    )

    assert errors == []

    cache_file = CACHE._cache_path(
        Path(tmp_path)
        / CACHE.CACHE_SUBDIR,
        "TESTUSDT",
    )

    raw = bytearray(
        cache_file.read_bytes()
    )

    assert len(raw) > 100

    raw[-10] ^= 0x01

    cache_file.write_bytes(
        bytes(raw)
    )

    _, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert errors == []

    status = CACHE.status_payload()

    assert status[
        "canonical_fallback_count"
    ] == 1

    assert status[
        "cache_error_count"
    ] >= 1


def test_warm_delta_uses_direct_bounded_fetch(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )

    monkeypatch.setenv(
        CACHE.ENV_ENABLED,
        "1",
    )

    monkeypatch.delenv(
        CACHE.ENV_VERIFY_PARITY,
        raising=False,
    )


    class CountingClient(
        FakeClient
    ):

        def __init__(
            self,
            market,
        ):
            super().__init__(
                market
            )

            self.direct_calls = 0
            self.paginated_calls = 0


        def get_klines(
            self,
            *args,
            **kwargs,
        ):

            self.direct_calls += 1

            return super().get_klines(
                *args,
                **kwargs,
            )


        def get_klines_between_paginated(
            self,
            *args,
            **kwargs,
        ):

            self.paginated_calls += 1

            return (
                super()
                .get_klines_between_paginated(
                    *args,
                    **kwargs,
                )
            )


    market = _all_market()

    client = CountingClient(
        market
    )

    live = _live()


    # Capture canonical implementation BEFORE cache install.
    canonical_fetch = (
        live.REPLAY.v6._fetch_frames
    )


    start_at = datetime(
        2026, 8, 23,
        0, 0,
        tzinfo=UTC,
    )

    end1 = datetime(
        2026, 8, 24,
        6, 0,
        tzinfo=UTC,
    )

    end2 = datetime(
        2026, 8, 24,
        8, 0,
        tzinfo=UTC,
    )


    CACHE.install(
        live
    )


    _, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end1,
        )
    )

    assert errors == []


    client.direct_calls = 0
    client.paginated_calls = 0


    frames, errors = (
        live.REPLAY.v6._fetch_frames(
            client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )

    assert errors == []


    # Warm path:
    # 5m + 15m + 1h direct bounded,
    # plus existing unchanged direct 4h.
    assert client.direct_calls == 4
    assert client.paginated_calls == 0


    canonical_client = FakeClient(
        market
    )


    canonical, canonical_errors = (
        canonical_fetch(
            canonical_client,
            "TESTUSDT",
            start_at,
            end2,
        )
    )


    assert canonical_errors == []


    _assert_frames_equal(
        frames,
        canonical,
    )



def test_large_direct_delta_uses_paginated_fallback():

    market = _all_market()


    class FallbackOnlyClient:

        def __init__(
            self,
        ):
            self.paginated_calls = 0
            self.direct_calls = 0


        def get_klines_between_paginated(
            self,
            symbol,
            timeframe,
            start,
            end,
            max_rows,
        ):

            self.paginated_calls += 1

            frame = market[
                timeframe
            ].copy()

            opens = pd.to_datetime(
                frame[
                    "open_time"
                ],
                utc=True,
                errors="raise",
            )

            start_ts = pd.Timestamp(
                start
            )

            end_ts = pd.Timestamp(
                end
            )

            if start_ts.tzinfo is None:
                start_ts = start_ts.tz_localize(
                    "UTC"
                )

            if end_ts.tzinfo is None:
                end_ts = end_ts.tz_localize(
                    "UTC"
                )


            return (
                frame[
                    (
                        opens >= start_ts
                    )
                    &
                    (
                        opens <= end_ts
                    )
                ]
                .reset_index(
                    drop=True
                )
            )


        def get_klines(
            self,
            *args,
            **kwargs,
        ):

            self.direct_calls += 1

            raise AssertionError(
                "direct fetch must not run "
                "when bounded limit exceeds cap"
            )


    client = FallbackOnlyClient()


    start = datetime(
        2026, 8, 15,
        0, 0,
        tzinfo=UTC,
    )

    end = datetime(
        2026, 8, 24,
        0, 0,
        tzinfo=UTC,
    )


    result = CACHE._fetch_delta_bounded(
        client,
        symbol="TESTUSDT",
        timeframe="5m",
        start=start,
        end=end,
        max_rows=5000,
        interval_minutes=5,
    )


    assert client.paginated_calls == 1
    assert client.direct_calls == 0
    assert result is not None

