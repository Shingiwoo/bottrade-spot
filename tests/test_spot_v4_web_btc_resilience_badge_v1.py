from datetime import UTC, datetime
import json
from pathlib import Path

from spot_v4_web.adapter import _optional_resilience_context, _resilience_badge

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
    # New glossary describes bounded evidence TTL; it cannot promise a fixed
    # 20/120-minute policy that the present canonical producer does not expose.
    assert '["ACTIVE (BTC Resilience)"' in js
    assert "Tes risk-off sedang aktif" in js
    assert '["RECENT (BTC Resilience)"' in js
    assert "TTL bounded; gugur jika tes baru gagal" in js


def test_market_mover_badge_is_visibly_fitted_in_coin_column():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html
    assert ".mover-table td:nth-child(2) { width:30%;" in css
    assert ".mover-table td:nth-child(7) { width:20%;" in css
    assert ".mover-table td.coin .btc-resilience-badge" in css
    assert "font-size: 6.75px;" in css
    assert "overflow: visible;" in css


def test_rotation_candidates_explains_source_candidate_scope():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "Full-width detailed source candidate view." in html
    assert "Broader current BS/Fresh Rotation pool" in html
    assert "bukan Trade Decision Board" in html
    assert "bukan READY authority" in html


def test_rotation_candidate_resilience_badge_matches_market_mover_font_size():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html
    assert ".rotation-table td.coin .btc-resilience-badge" in css
    assert "font-size: 6.75px;" in css


def test_adapter_merges_market_mover_fallback_for_non_unified_symbols(tmp_path):
    now = datetime.now(UTC)
    iso = now.isoformat()
    primary_root = tmp_path / "spot_v4_unified_market_context_v1"
    fallback_root = tmp_path / "spot_v4_market_mover_resilience_context_v1"
    primary_root.mkdir(parents=True)
    fallback_root.mkdir(parents=True)
    primary = {
        "observed_at": iso,
        "contexts": [{
            "symbol": "AUDIOUSDT",
            "observed_at": iso,
            "btc": {"btc_ret_1h_pct": -0.2},
            "usdt_d": {
                "usdt_d_pct": 6.4,
                "usdt_d_frames": {"1h": {"change_pct": 0.3, "trend": "UP"}},
            },
            "market_pressure_resilience": {
                "resilience_class": "COUNTER_MARKET_LEADER",
                "resilience_score": 100.0,
                "risk_off_frames": ["1h"],
            },
        }],
    }
    fallback = {
        "observed_at": iso,
        "contexts": [{
            "symbol": "MARSCOINUSDT",
            "observed_at": iso,
            "market_pressure_resilience": {
                "resilience_class": "COUNTER_MARKET_LEADER",
                "resilience_score": 100.0,
                "confirmation_state": "CONFIRMED_WITH_1H",
                "risk_off_frames": ["1h"],
                "timeframes": {},
            },
            "market_pressure_resilience_memory": {
                "state": "ACTIVE",
                "resilience_class": "COUNTER_MARKET_LEADER",
                "resilience_score": 100.0,
                "confirmation_state": "CONFIRMED_WITH_1H",
                "risk_off_frames": ["1h"],
                "timeframes": {},
                "ttl_minutes": 120.0,
            },
        }],
    }
    (primary_root / "latest.json").write_text(json.dumps(primary), encoding="utf-8")
    (fallback_root / "latest.json").write_text(json.dumps(fallback), encoding="utf-8")

    index, reference, error = _optional_resilience_context(tmp_path, now)
    assert error is None
    assert "AUDIOUSDT" in index
    assert "MARSCOINUSDT" in index
    assert reference["market_mover_resilience_fallback_error"] is None


def test_top_gainers_copy_all_and_individual_are_icon_only():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    helper = (
        ROOT / "deploy/spot-v4-btc-resilience-ui-context-cutover-v1.py"
    ).read_text(encoding="utf-8")

    assert 'id="gainerCopyAll"' in html
    assert 'aria-label="Copy semua nama Top Gainers"' in html
    assert ">⧉</button>" in html
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html

    assert "function copyCoinSymbol(symbol)" in js
    assert 'replace(/USDT$/i, "")' not in js
    assert 'class="btn mini icon-only mover-copy-one"' in js
    assert 'copyText(copyCoinSymbol(row.symbol))' in js
    # Current per-window Copy All routes to strict clipboard helper: visible
    # selected horizon only, <=10 symbols, manual fallback on denial.
    assert 'void copyMoverSymbols(symbols, label + " " + windowName.toUpperCase());' in js
    helper_block = js.split("async function copyMoverSymbols(symbols, label) {", 1)[1].split("function renderMarketMovers(payload)", 1)[0]
    assert '.map(copyCoinSymbol).filter(Boolean).slice(0, 10).join("\\n")' in helper_block
    assert 'if (!navigator.clipboard?.writeText)' in helper_block
    assert 'window.prompt("Salin manual " + label' in helper_block
    assert 'return false;' in helper_block
    assert ".slice(0, 10)" in js

    assert ".mover-copy-all.btn.icon-only" in css
    assert ".mover-copy-one.btn.icon-only" in css
    assert '"app.js?v=10a21"' in helper
    assert '"app.css?v=10a20"' in helper
    assert '"TOP_GAINERS_COPY_ALL=PASS"' in helper
    assert '"TOP_GAINERS_COPY_INDIVIDUAL=PASS"' in helper
