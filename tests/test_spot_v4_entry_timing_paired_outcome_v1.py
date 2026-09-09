from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_entry_timing_paired_outcome_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_entry_timing_paired_outcome_v1", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def pair_payload(at: datetime) -> dict:
    return {
        "model": "SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1",
        "selection_uses_outcome": False,
        "source_signal_state_is_read_only": True,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "identity": {"signal_id": "MSP-1", "symbol": "TESTUSDT"},
        "lane": "FAST",
        "alternative": {
            "candidate_entry_at": at.isoformat().replace("+00:00", "Z"),
            "candidate_entry_price": 100.0,
        },
        "factual": {
            "fill_at": (at + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
            "fill_price": 102.0,
        },
        "comparison": {
            "alternative_is_earlier": True,
            "timing_lead_seconds": 3600.0,
            "entry_improvement_pct_long": 1.960784,
        },
    }


def bars(start: datetime, highs: list[float], lows: list[float]) -> list[dict]:
    return [
        {
            "close_at": start + timedelta(minutes=i + 1),
            "high": high,
            "low": low,
        }
        for i, (high, low) in enumerate(zip(highs, lows))
    ]


def test_both_target4(monkeypatch) -> None:
    at = datetime(2026, 9, 9, 0, 0, tzinfo=UTC)
    pair = pair_payload(at)

    def fake_fetch(symbol, start_at, end_at):
        entry = 100.0 if start_at == at else 102.0
        return bars(start_at, [entry * 1.01, entry * 1.041], [entry * 0.995, entry * 0.99])

    monkeypatch.setattr(module, "_fetch_1m", fake_fetch)
    result = module.evaluate_pair(pair, now=at + timedelta(hours=3))
    assert result["state"] == "BOTH_TARGET4"
    assert result["alternative"]["outcome"]["state"] == "TARGET4_REACHED"
    assert result["factual"]["outcome"]["state"] == "TARGET4_REACHED"


def test_alternative_only_target4(monkeypatch) -> None:
    at = datetime(2026, 9, 9, 0, 0, tzinfo=UTC)
    pair = pair_payload(at)

    def fake_fetch(symbol, start_at, end_at):
        if start_at == at:
            return bars(start_at, [104.2], [99.0])
        return bars(start_at, [103.0], [100.0])

    monkeypatch.setattr(module, "_fetch_1m", fake_fetch)
    result = module.evaluate_pair(pair, now=at + timedelta(hours=26))
    assert result["state"] == "ALTERNATIVE_ONLY_TARGET4"
    assert result["risk_note"] == "NO_ALTERNATIVE_STOP_BORROWED_FROM_LATER_FACTUAL_SIGNAL"


def test_pending_until_both_sides_terminal(monkeypatch) -> None:
    at = datetime(2026, 9, 9, 0, 0, tzinfo=UTC)
    pair = pair_payload(at)
    monkeypatch.setattr(module, "_fetch_1m", lambda *args, **kwargs: [])
    result = module.evaluate_pair(pair, now=at + timedelta(hours=2))
    assert result["state"] == "PENDING"
    assert result["alternative"]["outcome"]["state"] == "OPEN"


def test_integrity_rejects_mutation(monkeypatch) -> None:
    at = datetime(2026, 9, 9, 0, 0, tzinfo=UTC)
    pair = pair_payload(at)
    pair["ready_mutation"] = True
    result = module.evaluate_pair(pair, now=at + timedelta(hours=2))
    assert result["state"] == "INTEGRITY_FAIL"
    assert "READY_MUTATION_CONTRACT_VIOLATION" in result["errors"]


def test_summary_is_wait_sample_for_small_pair_set(tmp_path: Path, monkeypatch) -> None:
    at = datetime(2026, 9, 9, 0, 0, tzinfo=UTC)
    root = tmp_path / "input"
    out = tmp_path / "output"
    (root / "pairs").mkdir(parents=True)
    payload = pair_payload(at)
    (root / "pairs" / "MSP-1.json").write_text(json.dumps(payload), encoding="utf-8")

    def fake_fetch(symbol, start_at, end_at):
        entry = 100.0 if start_at == at else 102.0
        return bars(start_at, [entry * 1.041], [entry * 0.99])

    monkeypatch.setattr(module, "_fetch_1m", fake_fetch)
    summary = module.run(root, out, now=at + timedelta(hours=26))
    assert summary["status"] == "WAIT_SAMPLE"
    assert summary["counts"]["pair_complete"] == 1
    assert summary["quality"]["alternative_target4_rate_complete"] == 1.0
    assert summary["contract"]["promotion_gate"] is False
