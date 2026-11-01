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
