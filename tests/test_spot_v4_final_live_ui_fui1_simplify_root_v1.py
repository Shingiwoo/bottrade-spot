from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def test_fui1_root_has_exactly_four_primary_panels_in_operator_order():
    html, _, _ = _assets()
    assert html.count('<section class="panel') == 4
    movers = html.index("Market Movers · Gainer / Loser")
    rotation = html.index("<h2>Rotation Candidates</h2>")
    paper = html.index("<h2>Open PAPER Positions</h2>")
    detail = html.index('id="candidateDetailTitle"')
    assert movers < rotation < paper < detail


def test_fui1_removes_standalone_diagnostic_surfaces_from_root_only():
    html, js, _ = _assets()
    for text in (
        "Sonar · Current Pulse Top 8",
        "Sonar · Recent Strong Detections",
        "Decision Horizons",
        "FAST · NEXT 15–60 MIN",
        "MEDIUM · NEXT 2–8 HOURS",
        "HOLD / FRESH TODAY · 8–24H",
        "Rotation / Replacement Review",
    ):
        assert text not in html

    for preserved in (
        "function renderLiveSonar(payload)",
        "function renderRecentStrongSonar(payload)",
        "function renderHorizonDecisionModel(payload)",
        "function renderRotationReview(payload)",
    ):
        assert preserved in js


def test_fui1_compact_header_contains_only_operator_context_metrics():
    html, js, _ = _assets()
    assert 'class="live-compact-summary"' in html
    for metric_id in (
        "btcRefPrice", "usdtRef", "marketFreshnessCompact",
        "bsFreshnessCompact", "activeCount",
    ):
        assert f'id="{metric_id}"' in html

    for removed_id in (
        "captured", "universe", "stage1", "stage2", "flowpool", "topn", "observationCount"
    ):
        assert f'id="{removed_id}"' not in html

    assert 'setText("bsFreshnessCompact"' in js
    assert 'compact.textContent = liveActive' in js


def test_fui1_navigation_and_four_surface_selection_capability_are_preserved():
    html, js, _ = _assets()
    for href in ("/", "/observation", "/performance", "/sonar", "/research"):
        assert f'href="{href}"' in html
    assert 'selectExternalCandidate(row, side === "gainer" ? "MARKET_GAINER" : "MARKET_LOSER")' in js
    assert "selectCandidate(c, rank)" in js
    assert 'selectExternalCandidate(s, "OPEN_PAPER_POSITION")' in js
    assert 'id="candidateDetailTitle"' in html


def test_fui1_does_not_change_backend_or_trading_authority():
    _, js, _ = _assets()
    assert 'fetch("/api/latest"' in js
    assert 'fetch("/api/v2/market-movers/live?top_n=10"' in js
    assert '"/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true"' in js
    assert '"/api/v2/sonar/recent-strong?limit=12&min_peak_score=44&exclude_current_top=true"' in js
    assert "buyOrder" not in js
    assert "sellOrder" not in js
    assert "stream.binance.com" not in js


def test_fui1_assets_are_versioned_after_root_contract_change():
    html, _, _ = _assets()
    assert "/static/app.js?v=10a29" in html
    assert "/static/app.css?v=10a28" in html
