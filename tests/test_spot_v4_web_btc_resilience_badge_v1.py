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


def test_recent_proven_memory_keeps_badge_visible_after_neutral_refresh():
    current = {
        "resilience_class": "NOT_TESTED_RISK_OFF",
        "resilience_score": None,
        "confirmation_state": "NO_RISK_OFF_PRESSURE",
        "risk_off_frames": [],
    }
    memory = {
        "state": "RECENT_PROVEN",
        "resilience_class": "DEFENSIVE_OUTPERFORMER",
        "resilience_score": 82.0,
        "confirmation_state": "TACTICAL_5M_15M",
        "risk_off_frames": ["5m", "15m"],
        "timeframes": {},
        "age_minutes": 12.0,
        "ttl_minutes": 45.0,
    }
    badge = _resilience_badge(current, memory)
    assert badge["label"] == "BTC↓ STRONG"
    assert badge["evidence_state"] == "RECENT_PROVEN"
    assert badge["age_minutes"] == 12.0


def test_invalidated_memory_does_not_keep_badge_visible():
    current = {
        "resilience_class": "UNDERPERFORMER",
        "resilience_score": 20.0,
        "confirmation_state": "EARLY_5M_ONLY",
        "risk_off_frames": ["5m"],
    }
    memory = {
        "state": "INVALIDATED_BY_NEW_PRESSURE",
        "resilience_class": "COUNTER_MARKET_LEADER",
        "resilience_score": 100.0,
        "risk_off_frames": ["1h"],
    }
    assert _resilience_badge(current, memory) is None


def test_glossary_explains_badge_classes_and_recent_hysteresis():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert '["BTC↓ LEADER"' in js
    assert '["BTC↓ STRONG"' in js
    assert '["BTC↓ RS+"' in js
    assert '["ACTIVE (BTC Resilience)"' in js
    assert '["RECENT (BTC Resilience)"' in js
    assert "5M-only 20 menit" in js
    assert "confirmed 1H 120 menit" in js


def test_market_mover_badge_is_visibly_fitted_in_coin_column():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert "/static/app.css?v=10a19" in html
    assert ".mover-table td:nth-child(2) { width:30%;" in css
    assert ".mover-table td:nth-child(7) { width:20%;" in css
    assert ".mover-table td.coin .btc-resilience-badge" in css
    assert "font-size: 6.75px;" in css
    assert "overflow: visible;" in css


def test_rotation_candidates_explains_presignal_only_scope():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "PRE-SIGNAL only." in html
    assert "PROMOTED / CANONICAL READY" in html
    assert "sudah SIGNAL DEV tidak ditampilkan" in html
    assert "jumlah RC dapat lebih kecil dari Top Rotation" in html


def test_rotation_candidate_resilience_badge_matches_market_mover_font_size():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert "/static/app.css?v=10a19" in html
    assert ".rotation-table td.coin .btc-resilience-badge" in css
    assert "font-size: 6.75px;" in css
