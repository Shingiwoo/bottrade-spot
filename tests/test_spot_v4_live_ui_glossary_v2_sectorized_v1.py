from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_glossary_v2_is_sectorized_by_canonical_owners():
    js = _read("spot_v4_web/static/app.js")
    assert "const GLOSSARY_SECTORS = [" in js
    for key in (
        "MARKET_CONTEXT",
        "DISCOVERY",
        "OPPORTUNITY",
        "LANE_STRATEGY",
        "PROFILE",
        "ENTRY",
        "QUALIFICATION",
        "TARGET_EXIT",
        "READY_PLAN",
        "TELEGRAM",
        "BE_HANDOFF",
        "OBSERVABILITY",
    ):
        assert f'key: "{key}"' in js
    assert "const GLOSSARY = GLOSSARY_SECTORS.flatMap(sector => sector.terms);" in js


def test_glossary_v2_has_weekly_macro_m1_to_m9_terms():
    js = _read("spot_v4_web/static/app.js")
    for term in (
        "Weekly Macro Baseline (M1)",
        "Event State (M2)",
        "Reaction Snapshot (M3)",
        "Current Macro Context (M4)",
        "Macro Presentation (M5)",
        "Macro Alert Context (M6)",
        "Revision / Reforecast (M7)",
        "Accuracy Audit (M8)",
        "Macro Automation (M9)",
        "WAIT_OFFICIAL",
        "REFORECAST_REQUIRED",
        "Authority NONE",
    ):
        assert f'["{term}"' in js


def test_glossary_v2_preserves_existing_operator_terms():
    js = _read("spot_v4_web/static/app.js")
    for term in (
        "Rotation",
        "Decision Horizons",
        "Market Movers",
        "Sonar Current Pulse",
        "BTC↓ LEADER",
        "Canonical READY",
        "Signal Dev",
        "Lane",
        "Trigger xN",
        "MFE",
        "MAE",
        "Invalid / SL",
        "TP",
        "[P3]",
        "[P4]",
        "[P5]",
        "[P6]",
        "[P7]",
        "[P8]",
        "Root Blocker",
        "Blocker Chain",
        "General fallback",
    ):
        assert f'["{term}"' in js


def test_glossary_v2_explains_unpromoted_strategy_and_profile():
    js = _read("spot_v4_web/static/app.js")
    assert '["Strategy", "Strategy family. Pada contract canonical saat ini value dapat tetap null/unpromoted' in js
    assert '["Profile", "Movement/profile annotation. Active canonical authority saat ini NONE' in js


def test_glossary_v2_has_search_sector_nav_and_safe_rendering():
    js = _read("spot_v4_web/static/app.js")
    html = _read("spot_v4_web/static/index.html")
    assert 'id="glossarySearch"' in html
    assert 'id="glossarySectorNav"' in html
    assert 'id="glossaryResultCount"' in html
    assert 'id="glossaryEmpty"' in html
    assert 'data-glossary-sector="' in js
    assert "safeText(sector.label)" in js
    assert "safeText(term)" in js
    assert "safeText(meaning)" in js
    assert 'addEventListener("input", (ev) => renderGlossary' in js


def test_glossary_v2_css_is_grouped_and_mobile_safe():
    css = _read("spot_v4_web/static/app.css")
    for token in (
        ".glossary-tools",
        ".glossary-sector-nav",
        ".glossary-sector-chip",
        ".glossary-sector",
        ".glossary-sector-head",
        ".glossary-sector-grid",
        ".glossary-empty",
    ):
        assert token in css
    assert "@media (max-width: 620px)" in css


def test_glossary_v2_assets_are_cache_busted_together():
    html = _read("spot_v4_web/static/index.html")
    # The current V4 release owns the asset version. Require paired JS/CSS
    # cache keys instead of pinning a superseded glossary release token.
    import re

    js = re.search(r'/static/app\.js\?v=([A-Za-z0-9_-]+)', html)
    css = re.search(r'/static/app\.css\?v=([A-Za-z0-9_-]+)', html)
    assert js is not None and css is not None
    assert js.group(1) == css.group(1), 'JS/CSS must roll forward together'
    assert js.group(1).startswith('spot-p23-trading-lane-board-six-col-')
    assert 'uiwib1a1' not in html
    assert 'app.css?v=macro5a1' not in html


def test_glossary_v2_remains_presentation_only():
    js = _read("spot_v4_web/static/app.js")
    block = js.split("const GLOSSARY_SECTORS = [", 1)[1].split("function blockerText", 1)[0]
    for forbidden in (
        "fetch(",
        "canonical_ready =",
        "ready_effect =",
        "decision_authority =",
        "execution_effect =",
    ):
        assert forbidden not in block
