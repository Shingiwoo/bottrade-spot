"""G2.11 source-only strict Binance 12-field CLOSED kline integrity boundary.

This validates *shape and causal content*, NOT the authenticity of the party
that supplied it. No HTTP request, socket, signer, root admission, ledger
write, trading action, market issuer identity, or production acceptance.
A separately reviewed authenticated market issuer must supply real bytes.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
import re
from typing import Any, Mapping

from screener_v33.spot_v4.native_htf_structure_v1 import HTF_SPECS, MODEL as NATIVE_MODEL
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest

MODEL = "SPOT_V4_P1_G211_BINANCE_CLOSED_KLINE_INTEGRITY_V1"
INTERVAL_MS = {"1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
PRICE = re.compile(r"(?:0|[0-9]+)(?:\.[0-9]{1,18})?\Z")
SYMBOL = re.compile(r"[A-Z0-9]{3,20}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class KlineIntegrityRejected(ValueError):
    """No permission to use the supplied raw klines as a closed candle set."""


def _asof(stamp: str) -> datetime:
    if not isinstance(stamp, str) or len(stamp) > 40:
        raise KlineIntegrityRejected("KLINE_ASOF_INVALID")
    try:
        t = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise KlineIntegrityRejected("KLINE_ASOF_INVALID") from exc
    if t.tzinfo is None or t.utcoffset() is None:
        raise KlineIntegrityRejected("KLINE_ASOF_NAIVE")
    return t.astimezone(timezone.utc)


def _number(raw: Any, *, strictly_positive: bool) -> Decimal:
    # Binance REST documents decimal values as JSON strings. Reject all
    # float/Nan/Inf/coerced numbers instead of silently normalizing.
    if not isinstance(raw, str) or not PRICE.fullmatch(raw) or len(raw) > 64:
        raise KlineIntegrityRejected("KLINE_DECIMAL_FORMAT_INVALID")
    try:
        num = Decimal(raw)
    except InvalidOperation as exc:
        raise KlineIntegrityRejected("KLINE_DECIMAL_FORMAT_INVALID") from exc
    if not num.is_finite() or num < 0 or (strictly_positive and num <= 0):
        raise KlineIntegrityRejected("KLINE_DECIMAL_VALUE_INVALID")
    return num


def validate_closed_kline_frames(
    *, symbol: str, market_data_as_of: str,
    raw_timeframes: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate exact UTC-completed 1h/4h/1d Binance REST kline pages.

    Root or caller ownership is NOT inferred from successful content checks.
    The last candle must be the MOST RECENT fully closed UTC bar at as_of.
    A missing/reordered/duplicate/open/replayed 12-field bar fails closed.
    """
    if not isinstance(symbol, str) or not SYMBOL.fullmatch(symbol):
        raise KlineIntegrityRejected("KLINE_SYMBOL_INVALID")
    if not isinstance(raw_timeframes, dict) or set(raw_timeframes) != set(HTF_SPECS):
        raise KlineIntegrityRejected("KLINE_FRAME_SET_INVALID")
    asof = _asof(market_data_as_of)
    asof_ms = int(asof.timestamp() * 1000)
    if asof_ms < 1_600_000_000_000 or asof_ms >= 4_102_444_800_000:
        raise KlineIntegrityRejected("KLINE_ASOF_OUT_OF_POLICY")
    output = {}
    for tf, spec in HTF_SPECS.items():
        step = INTERVAL_MS[tf]
        page = raw_timeframes[tf]
        limit = int(spec["limit"])
        if not isinstance(page, list) or len(page) != limit:
            raise KlineIntegrityRejected("KLINE_PAGE_COUNT_INVALID")
        expected_last_open = (asof_ms // step - 1) * step
        expected_first_open = expected_last_open - (limit - 1) * step
        for idx, row in enumerate(page):
            if not isinstance(row, (tuple, list)) or len(row) != 12:
                raise KlineIntegrityRejected("KLINE_ROW_SCHEMA_INVALID")
            opened, closed = row[0], row[6]
            expected_open = expected_first_open + idx * step
            if (type(opened) is not int or type(closed) is not int
                    or opened != expected_open
                    or closed != opened + step - 1):
                raise KlineIntegrityRejected("KLINE_UTC_CONTINUITY_OR_CLOSE_INVALID")
            if closed > asof_ms:
                raise KlineIntegrityRejected("KLINE_FUTURE_OR_PARTIAL_BAR")
            o, h, l, c = (_number(row[j], strictly_positive=True) for j in (1, 2, 3, 4))
            v = _number(row[5], strictly_positive=False)
            q = _number(row[7], strictly_positive=False)
            taker_v = _number(row[9], strictly_positive=False)
            taker_q = _number(row[10], strictly_positive=False)
            if (h < max(o, c) or l > min(o, c) or h < l
                    or taker_v > v or taker_q > q):
                raise KlineIntegrityRejected("KLINE_OHLC_VOLUME_INVALID")
            if (type(row[8]) is not int or row[8] < 0
                    or not isinstance(row[11], str) or len(row[11]) > 64):
                raise KlineIntegrityRejected("KLINE_TRADE_OR_IGNORE_INVALID")
        raw_blob = json.dumps(page, separators=(",", ":"), ensure_ascii=True,
                              allow_nan=False).encode("ascii")
        output[tf] = {
            "bars": limit,
            "raw_sha256": hashlib.sha256(raw_blob).hexdigest(),
            "latest_open_ms": expected_last_open,
            "latest_close_ms": expected_last_open + step - 1,
            "latest_closed_boundary_ms": expected_last_open + step,
            "time_zone": "UTC",
        }
    return {
        "model": MODEL,
        "status": "BINANCE_RAW_CLOSED_KLINES_CONTENT_VALIDATED_ONLY",
        "symbol": symbol,
        "market_data_as_of": asof.isoformat(),
        "timeframes": output,
        "market_issuer_authenticated": False,
        "root_writer_authorized": False,
        "root_signer_authorized": False,
        "runtime_acceptance_authorized": False,
        "ready_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def rebuild_from_raw_test_only(
    *, symbol: str, market_data_as_of: str,
    raw_timeframes: Mapping[str, Any],
    expected_native_sha256: str,
    synthetic_test_source: bool = False,
) -> dict[str, Any]:
    """Use the EXISTING canonical HTF engine on separately validated raw rows.

    Test fixture only. Do not use the returned hash as a root-approved receipt.
    """
    if synthetic_test_source is not True or os.geteuid() == 0:
        raise KlineIntegrityRejected("KLINE_MARKET_ISSUER_NOT_AUTHENTICATED")
    if (not isinstance(expected_native_sha256, str)
            or not HEX64.fullmatch(expected_native_sha256)):
        raise KlineIntegrityRejected("KLINE_NATIVE_EXPECTATION_INVALID")
    verified = validate_closed_kline_frames(
        symbol=symbol, market_data_as_of=market_data_as_of,
        raw_timeframes=raw_timeframes,
    )
    from screener_v33.client import klines_to_frame
    from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure
    import pandas as pd

    class RawClosedFixtureClient:
        def get_klines(self, received_symbol: str, tf: str, limit: int, as_of=None):
            if (received_symbol != symbol or tf not in HTF_SPECS
                    or limit != int(HTF_SPECS[tf]["limit"])
                    or pd.Timestamp(as_of).to_pydatetime() != _asof(market_data_as_of)):
                raise KlineIntegrityRejected("KLINE_REBUILD_REQUEST_DRIFT")
            page = raw_timeframes[tf]
            frame = klines_to_frame(page, pd.Timestamp(_asof(market_data_as_of)), limit)
            if len(frame) != limit:
                raise KlineIntegrityRejected("KLINE_REBUILD_DROPPED_ROWS")
            return frame

    native = build_native_htf_structure(
        client=RawClosedFixtureClient(), symbol=symbol, as_of=market_data_as_of,
    )
    if (native.get("model") != NATIVE_MODEL
            or native.get("status") != "PASS"
            or native.get("complete") is not True
            or native.get("causal_boundary_verified") is not True
            or native.get("decision_authority") != "NONE"
            or native.get("execution_effect") != "NONE"):
        raise KlineIntegrityRejected("KLINE_NATIVE_REBUILD_NOT_CAUSAL")
    if _digest(native) != expected_native_sha256:
        raise KlineIntegrityRejected("KLINE_NATIVE_SHA256_MISMATCH")
    return {
        "status": "G211_TEST_ONLY_RAW_BINANCE_SHAPE_TO_NATIVE_HTF",
        "verified_raw": verified,
        "native_sha256": expected_native_sha256,
        "latest_1h_raw_close_ms": verified["timeframes"]["1h"]["latest_close_ms"],
        "latest_1h_boundary_ms": verified["timeframes"]["1h"]["latest_closed_boundary_ms"],
        "market_issuer_authenticated": False,
        "root_commit_signed": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def verify_g28_g210_one_hour_boundary_test_only(
    *, checked_raw: Mapping[str, Any],
    g28_native_1h_closed_at: str,
    g210_current_closed_1h_at: str,
) -> dict[str, Any]:
    """Check real Binance REST close millisecond vs Stage 1H bar boundary.

    Native HTF cutoff is Binance's last INCLUSIVE millisecond, e.g. 11:59:59.999.
    Stage bar boundary used by G2.10 is EXCLUSIVE, e.g. 12:00:00.000.
    The exact +1ms relationship prevents accidental drift while it grants no
    market issuer or root ledger authority.
    """
    if (not isinstance(checked_raw, Mapping)
            or checked_raw.get("model") != MODEL
            or checked_raw.get("status") != "BINANCE_RAW_CLOSED_KLINES_CONTENT_VALIDATED_ONLY"
            or checked_raw.get("market_issuer_authenticated") is not False
            or checked_raw.get("runtime_acceptance_authorized") is not False):
        raise KlineIntegrityRejected("KLINE_BRIDGE_SOURCE_UNVERIFIED")
    frames = checked_raw.get("timeframes")
    if not isinstance(frames, dict) or set(frames) != set(HTF_SPECS):
        raise KlineIntegrityRejected("KLINE_BRIDGE_FRAME_SET_INVALID")
    one_h = frames["1h"]
    if not isinstance(one_h, Mapping):
        raise KlineIntegrityRejected("KLINE_BRIDGE_FRAME_INVALID")
    raw_close = one_h.get("latest_close_ms")
    bar_boundary = one_h.get("latest_closed_boundary_ms")
    if (type(raw_close) is not int or type(bar_boundary) is not int
            or bar_boundary != raw_close + 1
            or bar_boundary % INTERVAL_MS["1h"] != 0):
        raise KlineIntegrityRejected("KLINE_BRIDGE_RAW_BOUNDARY_INVALID")
    native_cutoff = _asof(g28_native_1h_closed_at)
    stage_boundary = _asof(g210_current_closed_1h_at)
    native_ms = round(native_cutoff.timestamp() * 1000)
    stage_ms = round(stage_boundary.timestamp() * 1000)
    if native_ms != raw_close or stage_ms != bar_boundary:
        raise KlineIntegrityRejected("KLINE_BRIDGE_NATIVE_STAGE_CUTOFF_MISMATCH")
    return {
        "status": "G211_TEST_ONLY_1H_BOUNDARY_PARITY",
        "binance_inclusive_close_ms": raw_close,
        "stage_exclusive_boundary_ms": bar_boundary,
        "market_issuer_authenticated": False,
        "root_commit_signed": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def select_closed_from_canonical_binance_response(
    *, symbol: str, market_data_as_of: str,
    raw_responses: Mapping[str, Any],
) -> dict[str, Any]:
    """Content-only adaptation of existing BinancePublicClient.get_klines.

    The canonical client requests HTF_SPECS[tf]["limit"] + 2 raw klines
    (and then filters unclosed bars before taking the last limit). The
    previous strict G2.11 validator accepts only exact closed pages, so
    passing a legitimate real REST response directly into it would HOLD.
    This helper validates EVERY raw row, then selects only the last limit
    contiguous fully closed bars for the unchanged strict validator.

    A single currently-forming bar is permitted ONLY as an excluded trailing
    response row. It never enters the Native HTF/Stage source. Earlier extra
    rows are also excluded only after being validated for shape/continuity.
    There is no network transport or authenticated market issuer here.
    """
    if not isinstance(symbol, str) or not SYMBOL.fullmatch(symbol):
        raise KlineIntegrityRejected("KLINE_SYMBOL_INVALID")
    if not isinstance(raw_responses, dict) or set(raw_responses) != set(HTF_SPECS):
        raise KlineIntegrityRejected("KLINE_RAW_RESPONSE_FRAME_SET_INVALID")
    asof = _asof(market_data_as_of)
    asof_ms = int(asof.timestamp() * 1000)
    if not 1_600_000_000_000 <= asof_ms < 4_102_444_800_000:
        raise KlineIntegrityRejected("KLINE_ASOF_OUT_OF_POLICY")

    selected = {}
    descriptors = {}
    for tf, spec in HTF_SPECS.items():
        limit = int(spec["limit"])
        request_limit = min(max(limit + 2, 10), 1000)
        step = INTERVAL_MS[tf]
        response = raw_responses[tf]
        if (not isinstance(response, list) or
                not limit <= len(response) <= request_limit):
            raise KlineIntegrityRejected("KLINE_RAW_RESPONSE_SIZE_INVALID")
        closed_rows = []
        excluded_partial = 0
        last_open = None
        for idx, row in enumerate(response):
            if not isinstance(row, (tuple, list)) or len(row) != 12:
                raise KlineIntegrityRejected("KLINE_RAW_ROW_SCHEMA_INVALID")
            opened, closed = row[0], row[6]
            if (type(opened) is not int or type(closed) is not int
                    or opened % step != 0 or closed != opened + step - 1
                    or (last_open is not None and opened != last_open + step)):
                raise KlineIntegrityRejected("KLINE_RAW_CONTINUITY_INVALID")
            last_open = opened
            o, high, low, close = (
                _number(row[j], strictly_positive=True) for j in (1, 2, 3, 4)
            )
            volume = _number(row[5], strictly_positive=False)
            quote = _number(row[7], strictly_positive=False)
            taker_v = _number(row[9], strictly_positive=False)
            taker_q = _number(row[10], strictly_positive=False)
            if (high < max(o, close) or low > min(o, close) or high < low
                    or taker_v > volume or taker_q > quote):
                raise KlineIntegrityRejected("KLINE_RAW_OHLC_VOLUME_INVALID")
            if (type(row[8]) is not int or row[8] < 0
                    or not isinstance(row[11], str) or len(row[11]) > 64):
                raise KlineIntegrityRejected("KLINE_RAW_TRADE_SCHEMA_INVALID")
            if opened > asof_ms:
                raise KlineIntegrityRejected("KLINE_RAW_FUTURE_OPEN_INVALID")
            if closed > asof_ms:
                if idx != len(response) - 1 or excluded_partial:
                    raise KlineIntegrityRejected("KLINE_RAW_PARTIAL_NOT_TRAILING")
                excluded_partial += 1
            else:
                closed_rows.append(row)

        if len(closed_rows) < limit:
            raise KlineIntegrityRejected("KLINE_RAW_CLOSED_BARS_INSUFFICIENT")
        expected_last_close = (asof_ms // step) * step - 1
        if closed_rows[-1][6] != expected_last_close:
            raise KlineIntegrityRejected("KLINE_RAW_LATEST_CLOSED_BAR_MISSING")
        chosen = closed_rows[-limit:]
        selected[tf] = chosen
        blob = json.dumps(response, separators=(",", ":"), allow_nan=False,
                          ensure_ascii=True).encode("ascii")
        descriptors[tf] = {
            "requested_limit": request_limit,
            "raw_response_count": len(response),
            "raw_response_sha256": hashlib.sha256(blob).hexdigest(),
            "selected_closed_count": len(chosen),
            "excluded_partial_count": excluded_partial,
            "excluded_older_count": len(closed_rows) - limit,
        }

    checked = validate_closed_kline_frames(
        symbol=symbol, market_data_as_of=market_data_as_of,
        raw_timeframes=selected,
    )
    return {
        "status": "G211_CONTENT_ONLY_CANONICAL_REQUEST_PLUS_TWO_PARITY",
        "validated_closed_pages": selected,
        "closed_integrity": checked,
        "raw_response_descriptors": descriptors,
        "market_issuer_authenticated": False,
        "root_writer_authorized": False,
        "root_signer_authorized": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
