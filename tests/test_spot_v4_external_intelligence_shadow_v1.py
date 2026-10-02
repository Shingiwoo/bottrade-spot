from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "screener_v33/spot_v4/external_intelligence_shadow_v1.py"
SPEC = importlib.util.spec_from_file_location("external_intelligence_shadow_v1_test_module", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def source(key):
    return next(row for row in MODULE.SOURCE_DEFS if row["key"] == key)


def test_whalebot_pumps_derivatives_event_parses():
    row = MODULE.normalize_message(
        source("WHALEBOT_PUMPS"),
        {
            "post": "whalebotpumps/1",
            "observed_at": "2026-10-01T00:00:00+00:00",
            "text": (
                "🚀ARK/USDT is Pumping on Binance-Futures!📈\n"
                "💸Price: 0.2483 USDT (7.69%)\n"
                "📊24h Vol: 311.07M USDT\n"
                "💹Last Vol: 3.17M (263.37%)\n"
                "🧲OI: 25.08M (+1.08%)\n"
                "💰Funding: -0.4907%\n"
                "Bids: 1.04M USDT\n"
                "Asks: 811.14K USDT"
            ),
        },
        MODULE._parse_dt("2026-10-01T00:00:10Z"),
    )
    assert row["symbol"] == "ARKUSDT"
    assert row["event_type"] == "PUMP"
    assert row["market_type"] == "FUTURES"
    assert row["exchange"] == "BINANCE FUTURES"
    assert row["move_pct"] == 7.69
    assert row["oi_change_pct"] == 1.08
    assert row["funding_pct"] == -0.4907
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"


def test_usdc_liquidation_keeps_base_symbol_not_dollar_notional():
    row = MODULE.normalize_message(
        source("COINTRENDZ_MARGIN"),
        {
            "post": "cointrendz_marginsniper/1",
            "observed_at": "2026-10-01T00:00:00+00:00",
            "text": (
                "ETHUSDC [Binance]\n"
                "Big Long Liquidation 🔴\n"
                "Sell $160.03K @ $2,667 📉"
            ),
        },
        MODULE._parse_dt("2026-10-01T00:00:10Z"),
    )
    assert row["symbol"] == "ETHUSDT"
    assert row["event_type"] == "LONG_LIQUIDATION"
    assert row["notional_usdt"] == 160030.0


def test_nerdbot_promotional_copy_is_not_promoted_as_event():
    row = MODULE.normalize_message(
        source("NERDBOT"),
        {
            "post": "nerdbot_channel/1",
            "observed_at": "2026-10-01T00:00:00+00:00",
            "text": "$LINK is going up. Join our premium group.",
        },
        MODULE._parse_dt("2026-10-01T00:00:10Z"),
    )
    assert row is None


def test_coinsonar_v2_micro_acceleration_parses_with_persistence():
    row = MODULE.normalize_message(
        source("COINSONAR_V2"),
        {
            "post": "CoinSonarV2/2082726",
            "observed_at": "2026-10-01T04:47:02+00:00",
            "text": (
                "$ADA | #ADAUSDT | TradingView\n"
                "Price: 0.2528 (+3.1% in 24h)\n"
                "└1 min change: +0.6% 📈\n"
                "229.3K USDT traded in 1 min\n"
                "└Buys: 186.9K USDT [82%] 🟢\n"
                "24h Vol: 35.5M USDT (Binance)\n"
                "Alerts in this hour: 1"
            ),
        },
        MODULE._parse_dt("2026-10-01T04:47:10Z"),
    )
    assert row["symbol"] == "ADAUSDT"
    assert row["event_type"] == "MICRO_ACCELERATION"
    assert row["direction"] == "UP"
    assert row["exchange"] == "BINANCE"
    assert row["market_type"] == "SPOT"
    assert row["move_pct"] == 0.6
    assert row["change24h_pct"] == 3.1
    assert row["micro_window_seconds"] == 60
    assert row["micro_volume_usdt"] == 229300.0
    assert row["buy_volume_usdt"] == 186900.0
    assert row["dominant_side"] == "BUYS"
    assert row["dominant_pct"] == 82.0
    assert row["alerts_this_hour"] == 1
    assert row["observed_at_source"] == "TELEGRAM_PUBLISHED_AT"


def test_telegram_post_identity_is_stable_across_fetch_cycles():
    source_def = source("COINSONAR_V2")
    message = {
        "post": "CoinSonarV2/42",
        "observed_at": None,
        "text": (
            "$MOVE | #MOVEUSDT | TradingView\n"
            "Price: 0.0105 (+15.3% in 24h)\n"
            "└1 min change: +0.8% 📈\n"
            "35.3K USDT traded in 1 min\n"
            "└Buys: 18.7K USDT [53%] 🟢\n"
            "24h Vol: 1.7M USDT (Binance)\n"
            "Alerts in this hour: 6"
        ),
    }
    first = MODULE.normalize_message(
        source_def, message, MODULE._parse_dt("2026-10-01T04:00:00Z")
    )
    second = MODULE.normalize_message(
        source_def, message, MODULE._parse_dt("2026-10-01T04:05:00Z")
    )
    assert first["event_id"] == second["event_id"]
    assert first["symbol"] == "MOVEUSDT"


def test_telegram_html_timestamp_is_recovered_after_message_text():
    payload = """
    <div class="tgme_widget_message js-widget_message" data-post="CoinSonarV2/99">
      <div class="tgme_widget_message_text">$ADA | #ADAUSDT | TradingView<br/>Price: 0.25 (+1% in 24h)<br/>1 min change: +0.6%<br/>100K USDT traded in 1 min<br/>Buys: 60K USDT [60%]<br/>Alerts in this hour: 2</div>
      <time datetime="2026-10-01T04:47:02+00:00" class="time">04:47</time>
    </div>
    """
    rows = MODULE.parse_telegram_page(payload)
    assert len(rows) == 1
    assert rows[0]["observed_at"] == "2026-10-01T04:47:02+00:00"


def _whale_hunter_html():
    return """
    <div class="tgme_widget_message js-widget_message" data-post="cointrendz_whalehunter/999">
      <div class="tgme_widget_message_text">$BTC | #BTCUSDT<br/>Big Whales Buy Activity<br/>Order Size: 150K USDT<br/>Price: $65000</div>
      <time datetime="2026-10-01T16:45:00+00:00" class="time">16:45</time>
    </div>
    """


def test_external_source_fetch_retries_once_and_recovers_transient_timeout(tmp_path):
    calls = {}

    def flaky_fetcher(url, timeout):
        calls[url] = calls.get(url, 0) + 1
        assert timeout == 15
        if "cointrendz_whalehunter" in url:
            if calls[url] == 1:
                raise TimeoutError("timed out")
            return _whale_hunter_html()
        return "<html></html>"

    snapshot, _, _ = MODULE.build_snapshot(
        research_root=tmp_path,
        fetcher=flaky_fetcher,
        now=MODULE._parse_dt("2026-10-01T16:46:00Z"),
    )
    row = next(
        item for item in snapshot["source_health"]
        if item["source_key"] == "COINTRENDZ_WHALE"
    )
    assert row["status"] == "FRESH"
    assert row["fetch_attempts"] == 2
    assert row["recovered_after_retry"] is True
    assert row["last_fetch_error"] == "TimeoutError:timed out"
    assert row["error"] is None
    assert row["parsed_event_count"] == 1
    assert snapshot["counts"]["sources_error"] == 0


def test_external_source_fetch_reports_error_only_after_bounded_retry(tmp_path):
    calls = {}

    def failing_fetcher(url, timeout):
        calls[url] = calls.get(url, 0) + 1
        if "cointrendz_whalehunter" in url:
            raise TimeoutError("timed out")
        return "<html></html>"

    snapshot, _, _ = MODULE.build_snapshot(
        research_root=tmp_path,
        fetcher=failing_fetcher,
        now=MODULE._parse_dt("2026-10-01T16:46:00Z"),
    )
    row = next(
        item for item in snapshot["source_health"]
        if item["source_key"] == "COINTRENDZ_WHALE"
    )
    assert row["status"] == "ERROR"
    assert row["fetch_attempts"] == MODULE.DEFAULT_FETCH_ATTEMPTS == 2
    assert row["recovered_after_retry"] is False
    assert row["last_fetch_error"] == "TimeoutError:timed out"
    assert row["error"] == "TimeoutError:timed out"
    assert snapshot["counts"]["sources_error"] == 1
