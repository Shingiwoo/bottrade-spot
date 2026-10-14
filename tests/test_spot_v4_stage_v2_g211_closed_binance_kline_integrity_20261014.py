"""G2.11 Binance 12-field raw candle tests: content ONLY, never origin."""
from copy import deepcopy
from datetime import datetime, timezone
import os
import pytest

from screener_v33.client import klines_to_frame
from screener_v33.spot_v4.native_htf_structure_v1 import HTF_SPECS, build_native_htf_structure
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from scripts.ops.spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014 import (
    INTERVAL_MS, KlineIntegrityRejected, validate_closed_kline_frames,
    rebuild_from_raw_test_only,
)

ASOF = "2026-10-14T12:05:00Z"
ASOF_MS = int(datetime.fromisoformat(ASOF.replace("Z", "+00:00")).timestamp() * 1000)


@pytest.fixture
def raw_pages():
    data = {}
    for tf, spec in HTF_SPECS.items():
        step = INTERVAL_MS[tf]
        count = int(spec["limit"])
        last = (ASOF_MS // step - 1) * step
        first = last - (count - 1) * step
        page = []
        for i in range(count):
            opened = first + i * step
            pattern = (0.0, 1.4, 3.0, 1.2, -0.8, -2.0, -0.2, 0.8)[i % 8]
            closed_price = 100 + (i // 8) * 0.55 + pattern
            opened_price = closed_price - 0.10
            page.append([
                opened, f"{opened_price:.8f}",
                f"{closed_price + 0.45:.8f}",
                f"{closed_price - 0.45:.8f}",
                f"{closed_price:.8f}",
                f"{1000 + i:.8f}",
                opened + step - 1, f"{100_000 + i:.8f}",
                25 + i, "200.00000000", "20000.00000000", "0",
            ])
        data[tf] = page
    return data


def call(pages, **kwargs):
    return validate_closed_kline_frames(
        symbol=kwargs.get("symbol", "TESTUSDT"),
        market_data_as_of=kwargs.get("market_data_as_of", ASOF),
        raw_timeframes=pages,
    )


def test_valid_closed_rest_klines_content_never_authenticates_origin(raw_pages):
    result = call(raw_pages)
    assert result["status"] == "BINANCE_RAW_CLOSED_KLINES_CONTENT_VALIDATED_ONLY"
    assert result["market_issuer_authenticated"] is False
    assert result["root_writer_authorized"] is False
    assert result["runtime_acceptance_authorized"] is False
    assert result["decision_authority"] == "NONE"
    assert set(result["timeframes"]) == {"1h", "4h", "1d"}
    for tf in HTF_SPECS:
        assert result["timeframes"][tf]["bars"] == HTF_SPECS[tf]["limit"]
        assert result["timeframes"][tf]["latest_closed_boundary_ms"] == (
            result["timeframes"][tf]["latest_close_ms"] + 1
        )
    assert result["timeframes"]["1h"]["latest_closed_boundary_ms"] % 3_600_000 == 0


def test_raw_rest_packet_runs_existing_native_htf_without_market_authority(raw_pages):
    import pandas as pd

    class FixtureClient:
        def get_klines(self, symbol, interval, limit, as_of=None):
            assert symbol == "TESTUSDT"
            assert limit == HTF_SPECS[interval]["limit"]
            return klines_to_frame(raw_pages[interval], pd.Timestamp(as_of), limit)

    native = build_native_htf_structure(
        client=FixtureClient(), symbol="TESTUSDT", as_of=ASOF,
    )
    assert native["status"] == "PASS"
    response = rebuild_from_raw_test_only(
        symbol="TESTUSDT", market_data_as_of=ASOF,
        raw_timeframes=raw_pages, expected_native_sha256=_digest(native),
        synthetic_test_source=True,
    )
    assert response["status"] == "G211_TEST_ONLY_RAW_BINANCE_SHAPE_TO_NATIVE_HTF"
    assert response["market_issuer_authenticated"] is False
    assert response["root_commit_signed"] is False
    assert response["runtime_acceptance_authorized"] is False
    assert response["latest_1h_raw_close_ms"] + 1 == response["latest_1h_boundary_ms"]


@pytest.mark.parametrize("change,reason", [
    (lambda p: p["1h"].pop(), "PAGE_COUNT"),
    (lambda p: p["1h"][5].pop(), "ROW_SCHEMA"),
    (lambda p: p["1h"][5].__setitem__(0, True), "UTC_CONTINUITY"),
    (lambda p: p["1h"][5].__setitem__(0, p["1h"][4][0]), "UTC_CONTINUITY"),
    (lambda p: p["1h"][5].__setitem__(6, p["1h"][5][6] - 1), "UTC_CONTINUITY"),
    (lambda p: p["4h"].__setitem__(3, p["4h"][4]), "UTC_CONTINUITY"),
    (lambda p: p["1d"][3].__setitem__(4, "NaN"), "DECIMAL_FORMAT"),
    (lambda p: p["1h"][3].__setitem__(2, "0.00000001"), "OHLC_VOLUME"),
    (lambda p: p["1h"][3].__setitem__(5, "-2"), "DECIMAL_FORMAT"),
    (lambda p: p["1h"][3].__setitem__(9, "999999.00"), "OHLC_VOLUME"),
    (lambda p: p["1h"][3].__setitem__(8, True), "TRADE_OR_IGNORE"),
])
def test_malformed_missing_future_reordered_or_nonfinite_denied(raw_pages, change, reason):
    data = deepcopy(raw_pages)
    change(data)
    with pytest.raises(KlineIntegrityRejected, match=reason):
        call(data)


def test_future_or_partial_trailing_1h_denied(raw_pages):
    # Binance HTTP can return a currently forming final bar. Do not
    # silently accept it as a completed Stage source.
    altered = deepcopy(raw_pages)
    step = INTERVAL_MS["1h"]
    altered["1h"] = altered["1h"][1:]
    row = deepcopy(raw_pages["1h"][-1])
    row[0] += step
    row[6] += step
    altered["1h"].append(row)
    with pytest.raises(KlineIntegrityRejected, match="UTC_CONTINUITY"):
        call(altered)


def test_replayed_stale_frames_and_non_utc_asof_denied(raw_pages):
    with pytest.raises(KlineIntegrityRejected, match="KLINE_ASOF_NAIVE"):
        call(raw_pages, market_data_as_of="2026-10-14T12:05:00")
    with pytest.raises(KlineIntegrityRejected, match="UTC_CONTINUITY"):
        call(raw_pages, market_data_as_of="2026-10-14T16:05:00Z")
    with pytest.raises(KlineIntegrityRejected, match="KLINE_SYMBOL_INVALID"):
        call(raw_pages, symbol="TESTUSDT;DROP")


def test_missing_frame_and_different_market_native_sha_denied(raw_pages):
    changed = deepcopy(raw_pages)
    changed.pop("4h")
    with pytest.raises(KlineIntegrityRejected, match="FRAME_SET"):
        call(changed)
    with pytest.raises(KlineIntegrityRejected, match="NATIVE_SHA256_MISMATCH"):
        rebuild_from_raw_test_only(
            symbol="TESTUSDT", market_data_as_of=ASOF,
            raw_timeframes=raw_pages,
            expected_native_sha256="f" * 64,
            synthetic_test_source=True,
        )


def test_no_source_override_to_issue_root_authority(raw_pages):
    with pytest.raises(KlineIntegrityRejected, match="MARKET_ISSUER_NOT_AUTHENTICATED"):
        rebuild_from_raw_test_only(
            symbol="TESTUSDT", market_data_as_of=ASOF,
            raw_timeframes=raw_pages,
            expected_native_sha256="f" * 64,
            synthetic_test_source=False,
        )
    assert os.geteuid() != 0


def test_strict_raw_binance_candles_drive_existing_g28_consistency_gate(raw_pages):
    import pandas as pd
    from scripts.ops.spot_v4_s8_p1_g28_native_htf_rebuild_trial_20261014 import (
        rebuild_test_only,
    )

    class RawClient:
        def get_klines(self, symbol, interval, limit, as_of=None):
            assert symbol == "TESTUSDT"
            assert limit == HTF_SPECS[interval]["limit"]
            return klines_to_frame(raw_pages[interval], pd.Timestamp(as_of), limit)

    native = build_native_htf_structure(
        client=RawClient(), symbol="TESTUSDT", as_of=ASOF,
    )
    assert native["status"] == "PASS"
    first = validate_closed_kline_frames(
        symbol="TESTUSDT", market_data_as_of=ASOF, raw_timeframes=raw_pages,
    )
    close_expected = pd.Timestamp(
        first["timeframes"]["1h"]["latest_close_ms"], unit="ms", tz="UTC"
    ).isoformat()
    # Existing G2.8 must recompute the SAME native shape/digest from a
    # separately supplied raw-only test client. Never call live market.
    result = rebuild_test_only(
        test_market_client=RawClient(),
        canonical_market_as_of=ASOF,
        native_evaluated_at="2026-10-14T12:07:00Z",
        expected_symbol="TESTUSDT",
        expected_close_1h=close_expected,
        expected_native_sha256=_digest(native),
        synthetic_test_source=True,
    )
    assert result["frames"] == 3
    assert result["native_sha256"] == _digest(native)
    assert result["market_issuer_authenticated"] is False
    assert result["runtime_acceptance_authorized"] is False


def test_binance_inclusive_last_millisecond_parity_with_existing_stage_1h_boundary(raw_pages):
    from scripts.ops.spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014 import (
        verify_g28_g210_one_hour_boundary_test_only,
    )
    import pandas as pd
    verified = call(raw_pages)
    native_close = pd.Timestamp(
        verified["timeframes"]["1h"]["latest_close_ms"], unit="ms", tz="UTC"
    ).isoformat()
    stage_boundary = pd.Timestamp(
        verified["timeframes"]["1h"]["latest_closed_boundary_ms"], unit="ms", tz="UTC"
    ).isoformat()
    report = verify_g28_g210_one_hour_boundary_test_only(
        checked_raw=verified, g28_native_1h_closed_at=native_close,
        g210_current_closed_1h_at=stage_boundary,
    )
    assert report["binance_inclusive_close_ms"] + 1 == report["stage_exclusive_boundary_ms"]
    assert report["market_issuer_authenticated"] is False
    assert report["runtime_acceptance_authorized"] is False
    for wrong in (
        {"g28_native_1h_closed_at": stage_boundary},
        {"g210_current_closed_1h_at": native_close},
        {"g210_current_closed_1h_at": "2026-10-14T12:00:01Z"},
    ):
        with pytest.raises(KlineIntegrityRejected, match="CUTOFF_MISMATCH"):
            verify_g28_g210_one_hour_boundary_test_only(**{
                "checked_raw": verified,
                "g28_native_1h_closed_at": native_close,
                "g210_current_closed_1h_at": stage_boundary,
                **wrong,
            })


def test_binance_1h_bridge_forged_authority_rejected(raw_pages):
    from scripts.ops.spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014 import (
        verify_g28_g210_one_hour_boundary_test_only,
    )
    verified = call(raw_pages)
    forged = deepcopy(verified)
    forged["market_issuer_authenticated"] = True
    with pytest.raises(KlineIntegrityRejected, match="SOURCE_UNVERIFIED"):
        verify_g28_g210_one_hour_boundary_test_only(
            checked_raw=forged,
            g28_native_1h_closed_at="2026-10-14T11:59:59.999Z",
            g210_current_closed_1h_at="2026-10-14T12:00:00Z",
        )
