"""Bounded recovery beyond seven days; all fixtures are local and network-free."""
from __future__ import annotations

from datetime import UTC, date, datetime
import io
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from screener_v33.spot_v4 import capital_rotation_history_v1 as history

NOW = datetime(2026, 10, 22, 0, 15, tzinfo=UTC)
ORIGIN = date(2026, 10, 6)
OPEN_MS = int(datetime(2026, 10, 6, 23, 0, tzinfo=UTC).timestamp() * 1000)
CLI = Path(__file__).resolve().parents[1] / "scripts/spot_v4_capital_rotation_backfill_v1.py"


def _archive() -> bytes:
    row = ",".join([
        str(OPEN_MS), "1", "1.2", "0.9", "1.1", "100",
        str(OPEN_MS + 3_599_999), "110", "10", "60", "66", "0"
    ]) + "\n"
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as zf:
        zf.writestr("BTCUSDT-1h-2026-10-06.csv", row)
    return output.getvalue()


def test_old_seven_day_safety_default_still_skips(monkeypatch, tmp_path):
    archive = _archive()
    monkeypatch.setattr(history, "_http_bytes", lambda *a, **k: archive)
    monkeypatch.setattr(history, "fetch_rest_tail",
                        lambda *a, **k: pytest.fail("DEFAULT_MUST_NOT_FETCH_STALE"))
    result = history.backfill_symbol_interval(
        tmp_path, symbol="BTCUSDT", interval="1h",
        start=ORIGIN, archive_end=ORIGIN, now=NOW
    )
    assert result["rest_tail_state"] == "SKIPPED_HISTORICAL_INACTIVE"


def test_explicit_thirty_day_recovery_fetches_only_closed_tail(monkeypatch, tmp_path):
    archive = _archive()
    calls = []
    monkeypatch.setattr(history, "_http_bytes", lambda *a, **k: archive)

    def fake_rest(symbol, interval, *, start_ms, end_ms, **kwargs):
        calls.append((symbol, interval, start_ms, end_ms))
        return []

    monkeypatch.setattr(history, "fetch_rest_tail", fake_rest)
    result = history.backfill_symbol_interval(
        tmp_path, symbol="BTCUSDT", interval="1h", start=ORIGIN,
        archive_end=ORIGIN, now=NOW, rest_tail_max_days=30,
    )
    assert result["rest_tail_state"] == "FETCHED"
    assert len(calls) == 1
    assert calls[0][:3] == ("BTCUSDT", "1h", OPEN_MS + 3_600_000)
    assert calls[0][3] == history.latest_closed_open_ms("1h", NOW)


@pytest.mark.parametrize("limit", [0, -1, 31, 999, 1.5, "30"])
def test_unbounded_or_invalid_recovery_rejected_before_network(monkeypatch, tmp_path, limit):
    monkeypatch.setattr(history, "_http_bytes",
                        lambda *a, **k: pytest.fail("NO_NETWORK_ON_INVALID_LIMIT"))
    with pytest.raises(ValueError, match="REST_TAIL_MAX_DAYS"):
        history.backfill_symbol_interval(
            tmp_path, symbol="BTCUSDT", interval="1h",
            start=ORIGIN, archive_end=ORIGIN,
            now=NOW, rest_tail_max_days=limit,
        )
    assert not (tmp_path / "market").exists()


def _cli(tmp_path, *extras):
    root = tmp_path / "market"
    receipt = tmp_path / "receipt"
    cmd = [
        sys.executable, "-I", str(CLI),
        "--data-root", str(root), "--state-root", str(receipt),
        "--start", "2026-10-06", "--archive-end", "2026-10-06",
        *extras
    ]
    env = dict(os.environ)
    env["BINANCE_DELIST_READ_ONLY_API_KEY"] = ""
    completed = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=15, env=env)
    return completed, root, receipt


def test_opt_in_requires_serial_explicit_symbols_and_dry_run_remains_read_only(tmp_path):
    good, root, receipt = _cli(
        tmp_path, "--symbols", "BTCUSDT", "--workers", "1",
        "--rest-tail-max-days", "30", "--dry-run"
    )
    assert good.returncode == 0, good.stderr
    assert "DRY_RUN=YES" in good.stdout
    assert "REST_TAIL_MAX_DAYS=30" in good.stdout
    assert not root.exists() and not receipt.exists()


@pytest.mark.parametrize("extras", [
    ("--workers", "1"),
    ("--symbols", "BTCUSDT", "--workers", "2"),
    ("--symbols", "BTCUSDT", "--workers", "1", "--force"),
    ("--symbols", "BTCUSDT", "--workers", "1", "--no-rest-tail"),
])
def test_extended_tail_cli_fails_closed_on_unsafe_modes(tmp_path, extras):
    result, root, receipt = _cli(
        tmp_path, *extras, "--rest-tail-max-days", "30", "--dry-run"
    )
    assert result.returncode != 0
    assert "EXTENDED_TAIL_REQUIRES_EXPLICIT_SYMBOLS_ONE_WORKER_NO_FORCE" in result.stderr
    assert not root.exists() and not receipt.exists()


def test_writer_still_requires_delisting_preflight_when_not_dry_run(tmp_path):
    result, root, receipt = _cli(
        tmp_path, "--symbols", "BTCUSDT", "--workers", "1",
        "--rest-tail-max-days", "30"
    )
    assert result.returncode != 0
    assert "HOLD_DELIST_SCHEDULE_READONLY_KEY_MISSING" in result.stderr
    assert not root.exists() and not receipt.exists()


def _rest_row(open_ms: int, *, step: int = 3_600_000, close_ms: int | None = None):
    return [open_ms, "1", "1.2", "0.9", "1.1", "100",
            open_ms + step - 1 if close_ms is None else close_ms,
            "110", 10, "60", "66", "0"]


def test_valid_rest_page_uses_exact_closed_bar_window(monkeypatch):
    start = OPEN_MS
    bars = [_rest_row(start), _rest_row(start + 3_600_000)]
    monkeypatch.setattr(history, "_fetch_rest_json", lambda *a, **k: bars)
    rows = history.fetch_rest_tail(
        "BTCUSDT", "1h", start_ms=start,
        end_ms=start + 3_600_000
    )
    assert [row["open_time_ms"] for row in rows] == [
        start, start + 3_600_000
    ]


@pytest.mark.parametrize("bad_page,error", [
    (lambda t: [_rest_row(t + 7_200_000)], "OUTSIDE_REQUESTED_WINDOW"),
    (lambda t: [_rest_row(t, close_ms=t + 3_600_000)], "NONCANONICAL_CLOSED_CANDLE"),
    (lambda t: [_rest_row(t + 3_600_000), _rest_row(t)], "NONMONOTONIC_PAGE"),
])
def test_rest_tail_rejects_invalid_source_bar_without_normalizing_away_error(
    monkeypatch, bad_page, error
):
    start = OPEN_MS
    monkeypatch.setattr(history, "_fetch_rest_json",
                        lambda *a, **k: bad_page(start))
    with pytest.raises(ValueError, match=error):
        history.fetch_rest_tail(
            "BTCUSDT", "1h", start_ms=start,
            end_ms=start + 3_600_000,
        )


def test_extended_tail_rejects_batch_over_ten_or_duplicate_symbols(tmp_path):
    too_many = [f"TEST{i:02d}USDT" for i in range(11)]
    for symbols in (too_many, ["BTCUSDT", "BTCUSDT"]):
        result, root, receipt = _cli(
            tmp_path, "--symbols", *symbols, "--workers", "1",
            "--rest-tail-max-days", "30", "--dry-run"
        )
        assert result.returncode != 0
        assert "EXTENDED_TAIL_REQUIRES_EXPLICIT" in result.stderr
        assert not root.exists() and not receipt.exists()


def test_extended_tail_rejects_max_symbols_truncation(tmp_path):
    result, root, receipt = _cli(
        tmp_path, "--symbols", "BTCUSDT", "--workers", "1",
        "--max-symbols", "1", "--rest-tail-max-days", "30", "--dry-run"
    )
    assert result.returncode != 0
    assert "EXTENDED_TAIL_REQUIRES_EXPLICIT" in result.stderr
    assert not root.exists() and not receipt.exists()
