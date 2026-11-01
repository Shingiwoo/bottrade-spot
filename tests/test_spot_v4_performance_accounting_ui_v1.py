"""Contract test: /performance must expose M22 read-only accounting without trading claims."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
JS = (ROOT / "spot_v4_web/static/performance.accounting.js").read_text(encoding="utf-8")


def test_accounting_ui_is_wired_and_visible():
    assert 'id="paperAccounting"' in HTML
    assert 'performance.accounting.js?v=performance-accounting-ui-20261101-r1' in HTML
    for key in (
        "accountingDate", "accountingPeriod", "accountingLane",
        "accountingStatus", "accountingPolicyRows", "accountingPositionRows",
        "accountingNet", "accountingCoverage", "accountingLedgerQuality",
        "accountingPrev", "accountingNext",
    ):
        assert f'id="{key}"' in HTML


def test_accounting_ui_only_consumes_persisted_private_paper_api():
    assert '/api/v2/performance/accounting?' in JS
    assert 'credentials: "same-origin"' in JS
    assert 'cache: "no-store"' in JS
    assert "SPOT_V4_WEB_PERFORMANCE_ACCOUNTING_COHORT_V1" in JS
    assert 'data.summary.by_exit_policy' in JS
    assert 'current_m22_supported_policies' in JS
    assert 'reporting_only_future_policies' in JS
    assert 'new URLSearchParams(' in JS
    assert '"day"' in HTML and '"week"' in HTML and '"month"' in HTML
    assert '"FAST"' in HTML and '"MEDIUM"' in HTML and '"SWING"' in HTML
    assert "performance:refreshed" in JS


def test_no_fake_mode_results_or_client_side_pnl():
    for policy in (
        "FULL_TP1_V1", "TP1_TP2_50_50_V1",
        "TP1_TP2_60_40_V1", "STANDARD_60_20_20_REFERENCE_V1",
    ):
        assert policy in JS
    assert "M22 belum aktif" in JS
    assert "Bukan PnL akun Binance" in JS
    assert "Tanpa rekonstruksi transaksi lama" in JS
    assert "new Date(pos.fill_at)" in JS
    assert "realized_net_return_pct_on_initial_notional" in JS
    assert "average_closed_net_return_pct" in JS
    assert "Tidak tersedia return portofolio" in JS
    assert "hasilnya ditampilkan sebagai tidak tersedia" in HTML


def test_accounting_panel_has_scoped_design_system_and_mobile_layout():
    css_file = ROOT / "spot_v4_web/static/performance.accounting.css"
    css = css_file.read_text(encoding="utf-8")
    assert '/static/performance.accounting.css?v=20261101-ui-r2' in HTML
    assert '<section class="panel performance-daily performance-accounting" id="paperAccounting"' in HTML
    assert 'class="accounting-filter-bar"' in HTML
    assert 'class="accounting-filter-field"' in HTML
    assert 'class="table-wrap accounting-table-wrap accounting-policy-wrap"' in HTML
    assert 'class="table-wrap accounting-table-wrap accounting-ledger-wrap"' in HTML
    assert 'class="performance-table accounting-table accounting-policy-table"' in HTML
    assert 'class="performance-table accounting-table accounting-ledger-table"' in HTML
    assert 'aria-live="polite"' in HTML
    assert '#paperAccounting .accounting-table {' in css
    assert 'min-width: 0;' in css
    assert 'overscroll-behavior-x: contain;' in css
    assert '@media (max-width: 720px)' in css
    assert '@media (max-width: 380px)' in css
    assert 'grid-template-columns: repeat(2, minmax(0, 1fr))' in css
    assert 'clip-path: inset(50%);' in css
    assert 'content: "Win / Loss selesai";' in css
    assert 'content: "NET terealisasi";' in css
    # Styling must not leak into the legacy daily report, global tables, or trading UI.
    for line in css.splitlines():
        stripped = line.strip()
        if stripped.startswith((".performance-page", ".table-wrap", ".performance-table", "table ", "body ")):
            raise AssertionError(f"Unscoped accounting style: {stripped}")
    assert HTML.count('id="accountingDate"') == 1
    assert HTML.count('id="accountingPolicyRows"') == 1
    assert HTML.count('id="accountingPositionRows"') == 1
