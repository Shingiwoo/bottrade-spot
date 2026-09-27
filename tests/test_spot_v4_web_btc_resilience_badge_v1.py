from pathlib import Path

from spot_v4_web.adapter import _resilience_badge

ROOT = Path(__file__).resolve().parents[1]


def test_counter_market_leader_badge_requires_actual_risk_off_frame():
    row = {
        "resilience_class": "COUNTER_MARKET_LEADER",
        "resilience_score": 100.0,
        "confirmation_state": "CONFIRMED_WITH_1H",
        "risk_off_frames": ["1h"],
        "timeframes": {
            "1h": {
                "btc_return_pct": -0.8,
                "coin_return_pct": 0.4,
                "coin_vs_btc_pp": 1.2,
            }
        },
    }
    badge = _resilience_badge(row)
    assert badge["label"] == "BTC↓ LEADER"
    assert badge["ranking_hint_only"] is True
    assert badge["hard_gate"] is False


def test_no_badge_without_actual_risk_off_test():
    row = {
        "resilience_class": "COUNTER_MARKET_LEADER",
        "resilience_score": 100.0,
        "confirmation_state": "NO_RISK_OFF_PRESSURE",
        "risk_off_frames": [],
    }
    assert _resilience_badge(row) is None


def test_live_monitor_contains_compact_reference_and_badge_ui():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert 'id="btcRefPrice"' in html
    assert 'id="usdtRef"' in html
    assert "capturedMarkup" in js
    assert "resilienceBadge" in js
    assert "BTC↓ LEADER" in js
    assert ".btc-resilience-badge" in css
