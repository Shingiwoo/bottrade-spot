"""Fail-closed exact Spot pair delisting preflight; no production writes."""
from datetime import UTC, datetime
import importlib
import os
from pathlib import Path
import subprocess
import sys

import pytest

from screener_v33.spot_v4.capital_rotation_delist_preflight_v1 import (
    DelistingPreflightError,
    classify_symbols,
    fetch_and_classify,
    parse_delist_schedule,
    parse_exchange_info,
)

NOW = datetime(2026, 10, 22, 2, tzinfo=UTC)
SCHEDULE = [
    {"delistTime": 1793188800000, "symbols": ["EPICUSDT", "QUICKUSDT"]},
    {"delistTime": 1792743600000, "symbols": ["BONKFDUSD", "LDOFDUSD"]},
]
MARKET = {
    "symbols": [
        {"symbol": "BTCUSDT", "status": "TRADING", "quoteAsset": "USDT", "isSpotTradingAllowed": True},
        {"symbol": "ETHUSDT", "status": "TRADING", "quoteAsset": "USDT"},
        {"symbol": "EPICUSDT", "status": "TRADING", "quoteAsset": "USDT"},
        {"symbol": "QUICKUSDT", "status": "TRADING", "quoteAsset": "USDT"},
        {"symbol": "BONKUSDT", "status": "TRADING", "quoteAsset": "USDT"},
        {"symbol": "ICXUSDT", "status": "BREAK", "quoteAsset": "USDT"},
        {"symbol": "USDTUSDC", "status": "TRADING", "quoteAsset": "USDC"},
    ]
}


def test_scheduled_future_delisting_excluded_before_live_status_changes():
    output = classify_symbols(
        ["BTCUSDT", "EPICUSDT", "QUICKUSDT", "ETHUSDT"], MARKET, SCHEDULE, now=NOW
    )
    assert output["accepted"] == ["BTCUSDT", "ETHUSDT"]
    assert {x["symbol"]: x["status"] for x in output["skipped"]} == {
        "EPICUSDT": "SKIP_SCHEDULED_DELIST",
        "QUICKUSDT": "SKIP_SCHEDULED_DELIST",
    }
    assert output["history_deletion"] == "NONE"


def test_pair_specific_announcement_not_overblocking_coin():
    # Binance announced BONK/FDUSD removal, but not BONK/USDT.
    out = classify_symbols(["BONKUSDT"], MARKET, SCHEDULE, now=NOW)
    assert out["accepted"] == ["BONKUSDT"] and not out["skipped"]


def test_absent_and_nontrading_spot_skipped():
    out = classify_symbols(["DEADUSDT", "ICXUSDT", "BTCUSDT"], MARKET, [], now=NOW)
    assert out["accepted"] == ["BTCUSDT"]
    assert [x["status"] for x in out["skipped"]] == [
        "SKIP_NOT_LISTED_SPOT", "SKIP_NOT_TRADING_SPOT"
    ]


@pytest.mark.parametrize("bad", [None, {}, [{"delistTime": "tomorrow", "symbols": ["BTCUSDT"]}], [{"delistTime": 1793188800000, "symbols": "BTCUSDT"}]])
def test_malformed_schedule_fails_closed(bad):
    with pytest.raises(DelistingPreflightError):
        parse_delist_schedule(bad, now_ms=1792620000000)


def test_malformed_exchange_info_fails_closed():
    with pytest.raises(DelistingPreflightError):
        parse_exchange_info({"symbols": []})
    with pytest.raises(DelistingPreflightError):
        parse_exchange_info({"symbols": [{"symbol": "BTCUSDT"}, {"symbol": "BTCUSDT"}]})


def test_missing_read_only_delist_key_blocks_before_any_fetch(monkeypatch):
    module = importlib.import_module("screener_v33.spot_v4.capital_rotation_delist_preflight_v1")
    monkeypatch.delenv("BINANCE_DELIST_READ_ONLY_API_KEY", raising=False)
    monkeypatch.setattr(module, "_download_json", lambda *a, **k: pytest.fail("NETWORK_SHOULD_NOT_RUN"))
    with pytest.raises(DelistingPreflightError, match="HOLD_DELIST_SCHEDULE_READONLY_KEY_MISSING"):
        fetch_and_classify(["BTCUSDT"], now=NOW)


def test_valid_sources_pass_no_header_exposure(monkeypatch):
    module = importlib.import_module("screener_v33.spot_v4.capital_rotation_delist_preflight_v1")
    fetches = []

    def fake(url, *, api_key=None, timeout=12):
        fetches.append((url, api_key))
        return MARKET if url.endswith("/exchangeInfo") else SCHEDULE

    monkeypatch.setattr(module, "_download_json", fake)
    result = fetch_and_classify(["BTCUSDT", "EPICUSDT"], api_key="private_fake_fixture", now=NOW)
    assert result["accepted"] == ["BTCUSDT"]
    assert result["skipped"][0]["symbol"] == "EPICUSDT"
    assert fetches[0][1] is None
    assert fetches[1][1] == "private_fake_fixture"
    assert "private_fake_fixture" not in repr(result)


def test_existing_cli_dry_run_remains_network_and_write_free(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "scripts/spot_v4_capital_rotation_backfill_v1.py"
    env = dict(os.environ)
    env["BINANCE_DELIST_READ_ONLY_API_KEY"] = ""
    root = tmp_path / "market"
    receipt = tmp_path / "receipts"
    cmd = [sys.executable, "-I", str(script), "--data-root", str(root), "--state-root",
           str(receipt), "--start", "2026-10-06", "--archive-end", "2026-10-09",
           "--symbols", "BTCUSDT", "--intervals", "1d", "--dry-run"]
    result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=15)
    assert result.returncode == 0 and "DRY_RUN=YES" in result.stdout
    assert not root.exists() and not receipt.exists()


def test_existing_cli_without_key_does_not_create_market_or_receipt(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts/spot_v4_capital_rotation_backfill_v1.py"
    env = dict(os.environ)
    env["BINANCE_DELIST_READ_ONLY_API_KEY"] = ""
    root = tmp_path / "market"
    receipt = tmp_path / "receipts"
    cmd = [sys.executable, "-I", str(script), "--data-root", str(root), "--state-root",
           str(receipt), "--start", "2026-10-06", "--archive-end", "2026-10-09",
           "--symbols", "BTCUSDT", "--intervals", "1d", "--no-rest-tail"]
    result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=15)
    assert result.returncode != 0
    assert "HOLD_DELIST_SCHEDULE_READONLY_KEY_MISSING" in result.stderr
    assert not root.exists() and not receipt.exists()
