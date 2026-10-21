"""D1 canonical backfill --dry-run must never touch original market or receipts."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/spot_v4_capital_rotation_backfill_v1.py"


def _invoke(root: Path, state: Path):
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT),
         "--data-root", str(root), "--state-root", str(state),
         "--start", "2026-10-06", "--archive-end", "2026-10-09",
         "--symbols", "BTCUSDT", "ETHUSDT", "--intervals", "1d",
         "--no-rest-tail", "--workers", "1", "--dry-run"],
        capture_output=True, text=True, timeout=18, check=True,
    )


def test_dry_run_creates_no_state_or_market_dirs(tmp_path):
    market = tmp_path / "market-root"
    receipts = tmp_path / "operator/state"
    result = _invoke(market, receipts)
    assert "DRY_RUN=YES" in result.stdout
    assert "UNIVERSE_MANIFEST=NOT_WRITTEN_DRY_RUN" in result.stdout
    assert "UNIVERSE_MANIFEST_WOULD_BE=" in result.stdout
    assert "START=2026-10-06" in result.stdout
    assert "ARCHIVE_END=2026-10-09" in result.stdout
    assert not market.exists()
    assert not receipts.exists()
    assert not list(tmp_path.rglob("*.tmp"))
    assert not list(tmp_path.rglob("universe.json"))


def test_dry_run_never_overwrites_existing_receipt(tmp_path):
    market = tmp_path / "market-root"
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    prior = receipts / "universe.json"
    prior.write_bytes(b'{"existing":"audit-chain-do-not-overwrite"}\n')
    untouched = receipts / "latest_summary.json"
    untouched.write_bytes(b'{"other":"immutable"}\n')
    before = {x.name: x.read_bytes() for x in receipts.iterdir()}
    result = _invoke(market, receipts)
    assert result.returncode == 0
    after = {x.name: x.read_bytes() for x in receipts.iterdir()}
    assert after == before
    assert not market.exists()
