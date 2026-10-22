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
