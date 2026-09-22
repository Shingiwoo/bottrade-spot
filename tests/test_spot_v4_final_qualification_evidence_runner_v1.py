from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd


def _load_runner():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_final_qualification_evidence_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_final_qualification_evidence_v1_runner", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeClient:
    def get_klines(self, symbol, interval, limit, as_of=None):
        count = 100 if interval == "5m" else 60
        step = timedelta(minutes=5 if interval == "5m" else 15)
        boundary = pd.Timestamp(as_of).to_pydatetime() if as_of is not None else datetime.now(UTC)
        end = boundary - step
        start = end - step * (count - 1)
        times = [start + step * i for i in range(count)]
        closes = [70.0 + i * (30.0 / max(count - 1, 1)) for i in range(count)]
        return pd.DataFrame({
            "close": closes,
            "high": [v * 1.01 for v in closes],
            "low": [v * 0.995 for v in closes],
            "close_time": pd.to_datetime(times, utc=True),
        })


def _write(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_runner_writes_exact_identity_evidence(tmp_path, monkeypatch):
    runner = _load_runner()
    monkeypatch.setattr(runner, "BinancePublicClient", lambda: FakeClient())

    now = datetime.now(UTC)
    entry_at = (now - timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
    market_at = (now - timedelta(seconds=5)).isoformat().replace("+00:00", "Z")
    generation_at = (now - timedelta(minutes=30)).isoformat().replace("+00:00", "Z")

    entry = {
        "model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": entry_at,
        "contexts": [{
            "entry_policy_id": "EP-X",
            "opportunity_id": "UO-X",
            "generation_id": "UG-X",
            "generation_seq": 1,
            "generation_started_at": generation_at,
            "market_context_id": "MC-X",
            "symbol": "BTCUSDT",
            "side": "LONG",
            "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
            "entry_drift_pct_from_origin": 0.2,
        }],
    }
    market = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "observed_at": market_at,
        "contexts": [{
            "opportunity_id": "UO-X",
            "market_context_id": "MC-X",
            "symbol": "BTCUSDT",
            "side": "LONG",
            "observed_at": market_at,
            "market_data_as_of": market_at,
            "context_complete": True,
            "causal_boundary_verified": True,
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "btc": {"btc_stress_state": "NEUTRAL"},
            "usdt_d": {
                "usdt_d_delta_1h_pct_points": -0.02,
                "usdt_d_delta_4h_pct_points": -0.05,
            },
            "coin_context": {"from_4h_high_pct": -8.0},
            "relative_strength": {
                "coin_ret_15m_pct": 0.5,
                "coin_ret_1h_pct": 1.0,
                "coin_ret_4h_pct": 2.0,
                "coin_vs_btc_15m_pct_points": 1.0,
                "coin_vs_btc_1h_pct_points": 4.0,
                "coin_vs_btc_4h_pct_points": 3.5,
            },
        }],
    }

    args = SimpleNamespace(
        entry_state=_write(tmp_path / "entry.json", entry),
        market_state=_write(tmp_path / "market.json", market),
        state_root=tmp_path / "state",
        upstream_max_age_min=15.0,
    )

    assert runner._run_once(args) == 0
    latest = json.loads((args.state_root / "latest.json").read_text())
    summary = json.loads((args.state_root / "latest_summary.json").read_text())

    assert latest["model"] == "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"
    assert latest["contexts"][0]["opportunity_id"] == "UO-X"
    assert latest["contexts"][0]["generation_id"] == "UG-X"
    assert latest["contexts"][0]["causal_identity_verified"] is True
    assert summary["counts"]["identity_evidence_verified"] == 1
    assert summary["ready_mutation"] is False
    assert summary["paper_mutation"] is False
    assert summary["telegram_mutation"] is False
    assert summary["be_mutation"] is False
    assert summary["live_order_change"] is False


def test_scheduler_hook_runs_evidence_before_phase6():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py"
    text = path.read_text(encoding="utf-8")
    assert "def _run_final_qualification_evidence_sidecar(" in text
    assert "spot_v4_final_qualification_evidence_v1.py" in text
    assert "spot_v4_final_qualification_inputs_v1" in text
    assert "FINAL_QUALIFICATION_EVIDENCE_SIDECAR=" in text

    evidence_pos = text.index("qualification_evidence_sidecar = _run_final_qualification_evidence_sidecar(")
    phase6_pos = text.index("qualification_sidecar = _run_final_qualification_sidecar(")
    assert evidence_pos < phase6_pos
    assert 'upstream_status=str(qualification_evidence_sidecar.get("status") or "")' in text
