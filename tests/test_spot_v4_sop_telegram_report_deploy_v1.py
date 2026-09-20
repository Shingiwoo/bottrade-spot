from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_deploy_creates_report_state_before_systemd_activation():
    text = (ROOT / "scripts/deploy_spot_v4_sop_telegram_report_v1.sh").read_text()
    assert 'REPORT_STATE="$RUNTIME/research/spot_v4_signal_performance_report_v1"' in text
    assert 'install -d -m 0775 "$REPORT_STATE"' in text
    assert text.index('install -d -m 0775 "$REPORT_STATE"') < text.index(
        'systemctl enable --now spot-v4-signal-performance-report-v1.timer'
    )


def test_deploy_preserves_exact_sha_and_timer_swap_guards():
    text = (ROOT / "scripts/deploy_spot_v4_sop_telegram_report_v1.sh").read_text()
    assert 'DEPLOY_FATAL=EXACT_SHA_MISMATCH' in text
    assert 'systemctl disable --now spot-v4-major-mover-telegram-v1.timer' in text
    assert 'systemctl enable --now spot-v4-signal-performance-report-v1.timer' in text
    assert 'SPOT_TIMER_COUNT' in text
