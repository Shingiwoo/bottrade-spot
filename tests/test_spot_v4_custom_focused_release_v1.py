from __future__ import annotations

from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def test_root_release_helper_has_explicit_guard_and_valid_bash():
    script = ROOT / "ops/spot_v4_custom_focused_web_release_v1.sh"
    data = script.read_text(encoding="utf-8")
    assert subprocess.run(["bash", "-n", str(script)], capture_output=True).returncode == 0
    for gate in [
        "set -Eeuo pipefail",
        '[[ "$EUID" -ne 0 ]]',
        "refs/remotes/origin/main",
        'hash-object "$0"',
        'BASE_APP="a989b5e07bfe32fd81a8b1c50014bf7acb7ab1d5"',
        'BASE_JS="ca9dbad9c15df2d0dd7d49dbfd64bdc944b03f83"',
        "PREFLIGHT_PASS",
        "ROLLBACK_PASS",
        "AUTO_ROLLBACK_HEALTH=PASS",
        "DEPLOY_PASS",
        "manual_signal_links_v1.json",
    ]:
        if gate == "manual_signal_links_v1.json":
            # Link ledger is web-owned, untouched by presentation deploy script.
            assert gate not in data
        else:
            assert gate in data
    assert "archive --format=tar" in data
    assert 'git -c safe.directory="$REPO" -C "$REPO"' in data
    assert 'build_release "$local_stage/candidate"' in data
    assert 'build_release "$local_stage"' not in data
    assert "unrelated live/source drift" in data
    assert "cp -a" not in data
    assert "crontab" not in data
    assert "bottrade-execute" not in data
    assert "LIVE_ORDER" not in data or "LIVE_ORDER_MUTATION=false" not in data


def test_no_unprivileged_automatic_deploy_possible():
    script = ROOT / "ops/spot_v4_custom_focused_web_release_v1.sh"
    result = subprocess.run(
        ["bash", str(script), "deploy", "0" * 40],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode != 0
    assert "root required" in result.stderr or "commit unavailable" in result.stderr


def test_pre_buy_ui_does_not_call_exchange_or_claim_actual_tracker_fill():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert "Cek BTC Gate (sebelum entry)" in js
    assert "Tracker Fill (SIM, bukan Binance)" in js
    assert "COIN_REVALIDATION_REQUIRED" in (
        ROOT / "spot_v4_web/app.py"
    ).read_text(encoding="utf-8")
    assert "manual_buy_only" in (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
