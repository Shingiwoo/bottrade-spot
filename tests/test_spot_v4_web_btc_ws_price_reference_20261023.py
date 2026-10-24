"""No-network BTC/USDT last-price UI source; does not alter trading authority."""
import time
from spot_v4_web.market_stream import BinanceSpotMoverStream, STALE_AFTER_MS


def _event(price="67210.50", *, when=None, name="!ticker_1h@arr"):
    ms = int(time.time() * 1000) if when is None else when
    return {"stream":name,"data":[{"s":"BTCUSDT","E":ms,"P":"0.1","c":price,"q":"1"}]}


def test_btc_last_price_from_existing_stream_without_rank_admission():
    stream=BinanceSpotMoverStream()
    stream._eligible_symbols={"ETHUSDT"}
    stream._exchange_symbols={"ETHUSDT"}
    stream._connected=True
    changed=stream.feed_combined_message(_event())
    assert changed==0  # BTC is never admitted to coin mover shortlist.
    quote=stream.fresh_btc_usdt_price()
    assert quote is not None
    assert quote["btc_usdt_price"]==67210.5
    assert quote["btc_price_source"]=="BINANCE_SPOT_ROLLING_WS"
    assert quote["btc_price_presentation_only"] is True
    assert "symbol" not in quote


def test_stale_wall_time_and_receive_time_fail_closed():
    stream=BinanceSpotMoverStream()
    stream._connected=True
    stream.feed_combined_message(_event())
    assert stream.fresh_btc_usdt_price(now_mono=time.monotonic()+6) is None
    assert stream.fresh_btc_usdt_price(now_ms=time.time()*1000+16000) is None


def test_disconnected_and_unseen_return_none():
    stream=BinanceSpotMoverStream()
    assert stream.fresh_btc_usdt_price() is None
    stream.feed_combined_message(_event())
    assert stream.fresh_btc_usdt_price() is None


def test_stale_exchange_event_rejected_even_when_recently_received():
    stream=BinanceSpotMoverStream()
    stream._connected=True
    stream.feed_combined_message(_event(when=int(time.time()*1000)-40000))
    assert stream.fresh_btc_usdt_price() is None


def test_invalid_and_out_of_order_quotes_do_not_replace_valid():
    stream=BinanceSpotMoverStream()
    stream._connected=True
    base=int(time.time()*1000)
    stream.feed_combined_message(_event("67890.12",when=base))
    stream.feed_combined_message(_event("0",when=base+1))
    stream.feed_combined_message(_event("90000.00",when=base-1))
    quote=stream.fresh_btc_usdt_price()
    assert quote["btc_usdt_price"]==67890.12


def test_other_streams_do_not_provide_btc_ui_last_price():
    stream=BinanceSpotMoverStream()
    stream._connected=True
    stream.feed_combined_message(_event(name="!ticker_4h@arr"))
    assert stream.fresh_btc_usdt_price() is None


def test_projection_adds_fresh_quote_without_mutating_snapshot(monkeypatch):
    from spot_v4_web import app as web

    source = {"market_reference": {"btc_context": {"btc_ret_1h_pct": 1.25}}}
    quote = {
        "btc_usdt_price": 80521.02,
        "btc_price_source": "BINANCE_SPOT_ROLLING_WS",
        "btc_price_age_ms": 424,
        "btc_price_presentation_only": True,
    }
    monkeypatch.setattr(web.MARKET_MOVER_STREAM, "fresh_btc_usdt_price", lambda: quote)

    projected = web._project_fresh_btc_usdt_price(source)

    assert projected is not source
    assert "btc_usdt_price" not in source["market_reference"]
    assert projected["market_reference"]["btc_usdt_price"] == 80521.02
    assert projected["market_reference"]["btc_price_source"] == "BINANCE_SPOT_ROLLING_WS"
    assert projected["market_reference"]["btc_context"]["btc_ret_1h_pct"] == 1.25


def test_projection_never_overwrites_existing_canonical_price(monkeypatch):
    from spot_v4_web import app as web

    source = {
        "market_reference": {
            "btc_usdt_price": 79999.0,
            "btc_price_source": "CANONICAL_EXISTING",
        }
    }
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "fresh_btc_usdt_price",
        lambda: {
            "btc_usdt_price": 80521.02,
            "btc_price_source": "BINANCE_SPOT_ROLLING_WS",
        },
    )

    projected = web._project_fresh_btc_usdt_price(source)

    assert projected is source
    assert projected["market_reference"]["btc_usdt_price"] == 79999.0
    assert projected["market_reference"]["btc_price_source"] == "CANONICAL_EXISTING"


def test_projection_stays_fail_closed_when_stream_quote_unavailable(monkeypatch):
    from spot_v4_web import app as web

    source = {"market_reference": {"btc_context": {"btc_ret_1h_pct": -0.2}}}
    monkeypatch.setattr(web.MARKET_MOVER_STREAM, "fresh_btc_usdt_price", lambda: None)

    assert web._project_fresh_btc_usdt_price(source) is source
    assert "btc_usdt_price" not in source["market_reference"]


def test_live_root_projects_existing_fresh_btc_quote(monkeypatch):
    from spot_v4_web import app as web

    source = {
        "metadata": {},
        "ui": {"status": "FRESH"},
        "market_reference": {"btc_context": {"btc_ret_1h_pct": 0.1}},
        "market_pressure": {},
        "current_macro_context": {},
        "candidate_reconciliation": {},
        "unified_counts": {},
        "rotation_candidates": [],
        "early_evidence_candidates": [],
        "ready_pending_positions": [],
        "open_positions": [],
        "market_movers": {},
    }
    calls = []
    monkeypatch.setattr(web, "_snapshot_cached", lambda: source)
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "ensure_started",
        lambda seed: calls.append(seed),
    )
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "fresh_btc_usdt_price",
        lambda: {
            "btc_usdt_price": 80521.02,
            "btc_price_source": "BINANCE_SPOT_ROLLING_WS",
            "btc_price_age_ms": 424,
            "btc_price_presentation_only": True,
        },
    )

    payload = web.live_root()

    assert payload["market_reference"]["btc_usdt_price"] == 80521.02
    assert payload["market_reference"]["btc_price_source"] == "BINANCE_SPOT_ROLLING_WS"
    assert payload["ui"]["decision_authority"] == "NONE"
    assert calls == [{}]


def test_latest_starts_existing_singleton_stream_and_projects(monkeypatch):
    from spot_v4_web import app as web

    source = {
        "market_reference": {},
        "market_movers": {"captured_at_utc": "2026-10-24T22:30:49Z"},
    }
    calls = []
    monkeypatch.setattr(web, "_snapshot_cached", lambda: source)
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "ensure_started",
        lambda seed: calls.append(seed),
    )
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "fresh_btc_usdt_price",
        lambda: {
            "btc_usdt_price": 80521.02,
            "btc_price_source": "BINANCE_SPOT_ROLLING_WS",
            "btc_price_age_ms": 424,
            "btc_price_presentation_only": True,
        },
    )

    payload = web.latest()

    assert calls == [source["market_movers"]]
    assert payload["market_reference"]["btc_usdt_price"] == 80521.02
    assert payload["market_reference"]["btc_price_source"] == "BINANCE_SPOT_ROLLING_WS"


def test_candidate_workspace_projects_existing_fresh_btc_quote(monkeypatch):
    from spot_v4_web import app as web

    source = {
        "metadata": {},
        "ui": {
            "status": "FRESH",
            "source_evaluated_at": "2026-10-24T22:30:49Z",
        },
        "market_reference": {"btc_context": {"btc_ret_1h_pct": 0.1}},
        "market_movers": {},
        "candidate_reconciliation": {"evaluated_at": "2026-10-24T22:30:49Z"},
        "open_positions": [],
    }
    monkeypatch.setattr(web, "_snapshot_cached", lambda: source)
    monkeypatch.setattr(web.MARKET_MOVER_STREAM, "ensure_started", lambda seed: None)
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "symbol_status",
        lambda symbol, refresh_if_empty=False: {
            "symbol": symbol,
            "universe_ready": True,
            "supported": True,
        },
    )
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "fresh_btc_usdt_price",
        lambda: {
            "btc_usdt_price": 80521.02,
            "btc_price_source": "BINANCE_SPOT_ROLLING_WS",
            "btc_price_age_ms": 424,
            "btc_price_presentation_only": True,
        },
    )
    monkeypatch.setattr(
        web.MARKET_MOVER_STREAM,
        "snapshot",
        lambda top_n=1: {"freshness": {"ready": True, "stale": False}},
    )
    monkeypatch.setattr(
        web,
        "_candidate_deep_detail_payload",
        lambda symbol: {
            "symbol": symbol,
            "source_evaluated_at": "2026-10-24T22:30:49Z",
            "detection_evidence": {},
            "extended_targets": {},
            "identity": {},
        },
    )
    monkeypatch.setattr(
        web,
        "_p1_workspace_detection_from_reconciliation",
        lambda payload, detail, normalized: {},
    )
    monkeypatch.setattr(
        web,
        "_p4_reconciliation_current_membership",
        lambda payload, normalized: True,
    )

    payload = web.candidate_workspace_context("GMXUSDT")

    assert payload["market_reference"]["btc_usdt_price"] == 80521.02
    assert payload["market_reference"]["btc_price_source"] == "BINANCE_SPOT_ROLLING_WS"
    assert payload["ui"]["decision_authority"] == "NONE"
