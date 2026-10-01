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
