"""G2.11 canonical +2 REST response adaptation: strict closed-only evidence, no issuer."""
from copy import deepcopy
import pytest
import pandas as pd

from screener_v33.client import klines_to_frame
from screener_v33.spot_v4.native_htf_structure_v1 import (
    HTF_SPECS, build_native_htf_structure,
)
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from scripts.ops.spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014 import (
    INTERVAL_MS, KlineIntegrityRejected,
    select_closed_from_canonical_binance_response,
    rebuild_from_raw_test_only,
)
from test_spot_v4_stage_v2_g211_closed_binance_kline_integrity_20261014 import raw_pages, ASOF


def exchange_responses(closed_pages, *, forming=True):
    result = {}
    for tf, closed in closed_pages.items():
        step = INTERVAL_MS[tf]
        first = deepcopy(closed[0])
        first[0] -= step
        first[6] -= step
        page = [first] + deepcopy(closed)
        if forming:
            last = deepcopy(closed[-1])
            last[0] += step
            last[6] += step
            page.append(last)
        else:
            before_first = deepcopy(first)
            before_first[0] -= step
            before_first[6] -= step
            page.insert(0, before_first)
        assert len(page) == HTF_SPECS[tf]["limit"] + 2
        result[tf] = page
    return result


def select(response):
    return select_closed_from_canonical_binance_response(
        symbol="TESTUSDT", market_data_as_of=ASOF, raw_responses=response,
    )


def test_canonical_plus_two_response_excludes_exactly_one_open_bar(raw_pages):
    raw = exchange_responses(raw_pages)
    result = select(raw)
    assert result["status"] == "G211_CONTENT_ONLY_CANONICAL_REQUEST_PLUS_TWO_PARITY"
    assert result["validated_closed_pages"] == raw_pages
    assert result["market_issuer_authenticated"] is False
    assert result["root_signer_authorized"] is False
    assert result["runtime_acceptance_authorized"] is False
    for tf in HTF_SPECS:
        descriptor = result["raw_response_descriptors"][tf]
        assert descriptor["raw_response_count"] == HTF_SPECS[tf]["limit"] + 2
        assert descriptor["requested_limit"] == HTF_SPECS[tf]["limit"] + 2
        assert descriptor["excluded_partial_count"] == 1
        assert descriptor["excluded_older_count"] == 1
        assert descriptor["raw_response_sha256"] != result["closed_integrity"]["timeframes"][tf]["raw_sha256"]


def test_canonical_plus_two_without_partial_excludes_two_old_bars(raw_pages):
    got = select(exchange_responses(raw_pages, forming=False))
    assert got["validated_closed_pages"] == raw_pages
    assert all(got["raw_response_descriptors"][tf]["excluded_partial_count"] == 0
               and got["raw_response_descriptors"][tf]["excluded_older_count"] == 2
               for tf in HTF_SPECS)


def test_canonical_exact_limit_still_works(raw_pages):
    got=select(deepcopy(raw_pages))
    assert got["validated_closed_pages"] == raw_pages
    assert all(got["raw_response_descriptors"][tf]["excluded_older_count"] == 0
               for tf in HTF_SPECS)


def test_native_htf_same_as_current_binancepublicclient_filter(raw_pages):
    responses = exchange_responses(raw_pages)
    result = select(responses)

    class RawResponseClient:
        def get_klines(self, symbol, timeframe, limit, as_of=None):
            assert symbol == "TESTUSDT"
            assert limit == HTF_SPECS[timeframe]["limit"]
            return klines_to_frame(responses[timeframe], pd.Timestamp(as_of), limit)

    class OnlyValidatedClosedClient:
        def get_klines(self, symbol, timeframe, limit, as_of=None):
            assert symbol == "TESTUSDT"
            assert limit == HTF_SPECS[timeframe]["limit"]
            return klines_to_frame(result["validated_closed_pages"][timeframe],
                                   pd.Timestamp(as_of), limit)

    native_from_client = build_native_htf_structure(
        client=RawResponseClient(), symbol="TESTUSDT", as_of=ASOF,
    )
    native_from_checked = build_native_htf_structure(
        client=OnlyValidatedClosedClient(), symbol="TESTUSDT", as_of=ASOF,
    )
    assert native_from_client["status"] == "PASS"
    assert _digest(native_from_client) == _digest(native_from_checked)
    out = rebuild_from_raw_test_only(
        symbol="TESTUSDT", market_data_as_of=ASOF,
        raw_timeframes=result["validated_closed_pages"],
        expected_native_sha256=_digest(native_from_client),
        synthetic_test_source=True,
    )
    assert out["market_issuer_authenticated"] is False
    assert out["native_sha256"] == _digest(native_from_client)


@pytest.mark.parametrize("modify,reason", [
    (lambda p: p["1h"].append(deepcopy(p["1h"][-1])), "RAW_RESPONSE_SIZE_INVALID"),
    (lambda p: p["4h"][0].__setitem__(1, "NaN"), "DECIMAL_FORMAT_INVALID"),
    (lambda p: p["1d"][0].__setitem__(6, p["1d"][0][6]-1), "RAW_CONTINUITY_INVALID"),
    (lambda p: p["1h"][0].__setitem__(0, p["1h"][1][0]), "RAW_CONTINUITY_INVALID"),
    (lambda p: p["1h"][0].__setitem__(2, "0.000001"), "RAW_OHLC_VOLUME_INVALID"),
    (lambda p: p["1h"][0].__setitem__(8, True), "RAW_TRADE_SCHEMA_INVALID"),
    (lambda p: p["1h"][0].__setitem__(9, "999999.00"), "RAW_OHLC_VOLUME_INVALID"),
])
def test_invalid_even_if_extra_older_excluded(raw_pages, modify, reason):
    payload = exchange_responses(raw_pages)
    modify(payload)
    with pytest.raises(KlineIntegrityRejected, match=reason):
        select(payload)


def test_two_partial_bars_denied_even_when_last_is_current(raw_pages):
    responses = deepcopy(raw_pages)
    step = INTERVAL_MS["1h"]
    forming_1=deepcopy(responses["1h"][-1])
    forming_1[0] += step
    forming_1[6] += step
    forming_2=deepcopy(forming_1)
    forming_2[0] += step
    forming_2[6] += step
    responses["1h"].extend([forming_1,forming_2])
    with pytest.raises(KlineIntegrityRejected, match="RAW_PARTIAL_NOT_TRAILING"):
        select(responses)


def test_missing_latest_closed_bar_denied(raw_pages):
    payload = exchange_responses(raw_pages)
    payload["4h"].pop(-2)
    with pytest.raises(KlineIntegrityRejected, match="RAW_CONTINUITY_INVALID"):
        select(payload)


def test_not_enough_closed_after_partial_denied(raw_pages):
    payload = deepcopy(raw_pages)
    step=INTERVAL_MS["1d"]
    forming=deepcopy(payload["1d"][-1])
    forming[0] += step
    forming[6] += step
    payload["1d"] = payload["1d"][1:]+[forming]
    with pytest.raises(KlineIntegrityRejected, match="RAW_CLOSED_BARS_INSUFFICIENT"):
        select(payload)


def test_missing_timeframe_or_wrong_asof_refused(raw_pages):
    payload=exchange_responses(raw_pages)
    payload.pop("4h")
    with pytest.raises(KlineIntegrityRejected, match="RAW_RESPONSE_FRAME_SET_INVALID"):
        select(payload)
    with pytest.raises(KlineIntegrityRejected, match="RAW_LATEST_CLOSED_BAR_MISSING"):
        select_closed_from_canonical_binance_response(
            symbol="TESTUSDT", market_data_as_of="2026-10-14T14:05:00Z",
            raw_responses=exchange_responses(raw_pages),
        )
