"""ETF ingestor diagnostics; fail-closed and no raw source leaks."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pytest

PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_etf_flow_radar_v1.py"
spec = importlib.util.spec_from_file_location("macro_etf_ingestor_cli", PATH)
ingestor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ingestor)


@pytest.mark.parametrize("reason", [
    "LATEST_FIFTEEN_INCOMPLETE",
    "SOURCE_TOTAL_MISMATCH",
    "EXPECTED_SINGLE_FARSIDE_TABLE",
])
def test_source_codes_preserved_for_diagnostics(reason):
    result = ingestor._source_code(ingestor.SourceUnavailable(reason))
    assert result == reason


def test_untrusted_exception_message_not_leaked():
    exc = ingestor.SourceUnavailable("https://private.invalid/secret?token=abc")
    assert ingestor._source_code(exc) == "UNCLASSIFIED_SOURCE_ERROR"
    assert ingestor._source_code(OSError("Authorization: Bearer secret")) == "NON_SOURCE_TRANSIENT_ERROR"


def test_cli_fail_closed_nonzero_and_preserves_later_retry(monkeypatch, capsys, tmp_path):
    def boom(*args, **kwargs):
        raise ingestor.SourceUnavailable("LATEST_FIFTEEN_INCOMPLETE")
    monkeypatch.setattr(ingestor, "publish", boom)
    monkeypatch.setattr(ingestor, "RETRY_DELAY_SECONDS", 0)
    monkeypatch.setattr(sys, "argv", ["etf_cli", "--research-root", str(tmp_path)])
    assert ingestor.main() == 1
    d = json.loads(capsys.readouterr().out)
    assert d["status"] == "SOURCE_UNAVAILABLE"
    assert d["source_error_code"] == "LATEST_FIFTEEN_INCOMPLETE"
    assert d["retry"] == "NEXT_ETF_TIMER"
    assert d["decision_authority"] == d["ready_effect"] == d["execution_effect"] == "NONE"
    health = json.loads((tmp_path/"spot_v4_institutional_flow_radar_v1/last_poll.json").read_text())
    assert health["status"] == "SOURCE_UNAVAILABLE"
    assert health["error_code"] == "LATEST_FIFTEEN_INCOMPLETE"
    assert not (tmp_path/"spot_v4_institutional_flow_radar_v1/latest.json").exists()


def test_cli_success_no_changes_to_model(monkeypatch, capsys, tmp_path):
    def good(*args, **kwargs):
        return {"status": "ALREADY_PUBLISHED", "as_of_trade_date": "2026-10-20"}
    monkeypatch.setattr(ingestor, "publish", good)
    monkeypatch.setattr(sys, "argv", ["etf_cli", "--research-root", str(tmp_path)])
    assert ingestor.main() == 0
    d = json.loads(capsys.readouterr().out)
    assert d["status"] == "ALREADY_PUBLISHED"
    assert json.loads((tmp_path/"spot_v4_institutional_flow_radar_v1/last_poll.json").read_text())["status"] == "SUCCESS"


def test_timer_has_midday_retry_not_hourly_scrape():
    p = Path(__file__).resolve().parents[1] / "deploy/spot-v4-etf-institutional-flow-v1.timer"
    s = p.read_text()
    assert s.count("OnCalendar=") == 4
    for wib in ("07:40:00", "12:40:00", "19:40:00", "21:40:00"):
        assert ("OnCalendar=*-*-* " + wib + " Asia/Jakarta") in s
    assert "Unit=spot-v4-etf-institutional-flow-v1.service" in s
    assert "Persistent=true" in s
