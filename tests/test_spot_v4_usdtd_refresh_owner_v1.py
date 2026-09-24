from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

from screener_v33.spot_v4 import usdt_d_provider_v1 as provider
from screener_v33.spot_v4.causal_market_context_v1 import (
    load_usdt_history,
    usdt_context_at,
)
from screener_v33.spot_v4.unified_market_context_v1 import _usdt_shadow_quality


NOW = datetime(2026, 9, 23, 12, 0, tzinfo=UTC)


def _write_history(path: Path, *, hours: int = 30) -> None:
    start = NOW - timedelta(hours=hours)
    rows = []
    points = int(hours * 12) + 1
    for index in range(points):
        at = start + timedelta(minutes=index * 5)
        value = 6.0 + index * 0.0005
        rows.append(
            {
                "observed_at": at.isoformat().replace("+00:00", "Z"),
                "usdt_d_pct": value,
                "usdt_d_pct_ema": value - 0.001,
                "source": "TEST",
                "provider": "TEST",
                "refresh_owner": "UNIFIED_MARKET_CONTEXT",
            }
        )
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_provider_primary_append_and_reuse(tmp_path, monkeypatch):
    history = tmp_path / "usdt.jsonl"

    monkeypatch.setattr(
        provider,
        "_coinpaprika_snapshot",
        lambda: (
            {
                "usdt_d_pct": 6.2,
                "usdt_market_cap_usd": 100.0,
                "total_market_cap_usd": 1600.0,
                "source": "coinpaprika_global+tether_market_cap",
                "provider": "COINPAPRIKA",
                "credential_mode": "PUBLIC_NO_KEY",
            },
            None,
        ),
    )
    monkeypatch.setattr(provider, "_coingecko_snapshot", lambda: (None, "SHOULD_NOT_RUN"))

    first = provider.refresh_usdt_d_history(history, observed_at=NOW)
    assert first["status"] == "APPENDED"
    assert first["refresh_owner"] == "UNIFIED_MARKET_CONTEXT"
    assert first["provider"] == "COINPAPRIKA"
    assert len(history.read_text().splitlines()) == 1

    second = provider.refresh_usdt_d_history(
        history,
        observed_at=NOW + timedelta(minutes=1),
    )
    assert second["status"] == "REUSE_FRESH_LOCAL_SAMPLE"
    assert second["appended"] is False
    assert len(history.read_text().splitlines()) == 1


def test_provider_fallback_and_last_known_good(tmp_path, monkeypatch):
    history = tmp_path / "usdt.jsonl"
    monkeypatch.setattr(provider, "_coinpaprika_snapshot", lambda: (None, "HTTP_403"))
    monkeypatch.setattr(
        provider,
        "_coingecko_snapshot",
        lambda: (
            {
                "usdt_d_pct": 6.25,
                "usdt_market_cap_usd": 100.0,
                "total_market_cap_usd": 1600.0,
                "source": "coingecko_global_market_cap_percentage_usdt",
                "provider": "COINGECKO",
                "credential_mode": "KEYLESS_COMPAT",
                "coingecko_key_configured": False,
            },
            None,
        ),
    )
    result = provider.refresh_usdt_d_history(history, observed_at=NOW)
    assert result["status"] == "APPENDED"
    assert result["provider"] == "COINGECKO"
    assert result["primary_source_error"] == "HTTP_403"

    monkeypatch.setattr(provider, "_coingecko_snapshot", lambda: (None, "HTTP_429"))
    failed = provider.refresh_usdt_d_history(
        history,
        observed_at=NOW + timedelta(minutes=10),
    )
    assert failed["status"] == "FETCH_FAILED_USING_LAST_KNOWN_GOOD"
    assert failed["appended"] is False
    assert len(history.read_text().splitlines()) == 1


def test_multitimeframe_context_5m_through_1d(tmp_path):
    history_path = tmp_path / "history.jsonl"
    _write_history(history_path)
    history = load_usdt_history(history_path)
    ctx = usdt_context_at(history, NOW)

    assert ctx["usdt_d_available"] is True
    assert set(ctx["usdt_d_frames"]) == {"5m", "15m", "1h", "4h", "1d"}
    assert ctx["usdt_d_ready_timeframes"] == ["5m", "15m", "1h", "4h", "1d"]
    assert ctx["usdt_d_maturity"] == "FULL"
    assert ctx["usdt_d_transition_state"] in {
        "CONFIRMED_UP",
        "CONFIRMED_DOWN",
        "MIXED_TRANSITION",
    }
    assert ctx["usdt_d_context_complete"] is True


def test_multitimeframe_context_never_uses_future_sample(tmp_path):
    history_path = tmp_path / "history.jsonl"
    _write_history(history_path)
    with history_path.open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "observed_at": (NOW + timedelta(minutes=5)).isoformat(),
                    "usdt_d_pct": 99.0,
                    "usdt_d_pct_ema": 99.0,
                    "source": "FUTURE_FORBIDDEN",
                }
            )
            + "\n"
        )
    ctx = usdt_context_at(load_usdt_history(history_path), NOW)
    assert ctx["usdt_d_pct"] < 10
    assert ctx["usdt_d_source"] == "TEST"


def test_shadow_quality_strong_opposition_long():
    result = _usdt_shadow_quality(
        side="LONG",
        btc={"btc_stress_state": "WEAK"},
        usdt={
            "usdt_d_available": True,
            "usdt_d_transition_state": "CONFIRMED_UP",
            "usdt_d_frames": {
                "15m": {"ready": True, "trend": "UP"},
                "1h": {"ready": True, "trend": "UP"},
            },
        },
        strength={"relative_strength_1h_state": "UNDERPERFORMING"},
    )
    assert result["label"] == "STRONG_OPPOSITION"
    assert result["would_block_if_promoted"] is False
    assert result["promotion_retired"] is True
    assert result["replaced_by"] == "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2"
    assert result["decision_authority"] == "NONE"
    assert result["ready_mutation"] is False


def test_shadow_quality_does_not_block_on_5m_noise():
    result = _usdt_shadow_quality(
        side="LONG",
        btc={"btc_stress_state": "NEUTRAL"},
        usdt={
            "usdt_d_available": True,
            "usdt_d_transition_state": "MIXED_TRANSITION",
            "usdt_d_frames": {
                "5m": {"ready": True, "trend": "UP"},
                "15m": {"ready": True, "trend": "FLAT"},
                "1h": {"ready": True, "trend": "DOWN"},
            },
        },
        strength={"relative_strength_1h_state": "OUTPERFORMING"},
    )
    assert result["label"] in {"MIXED", "NEUTRAL"}
    assert result["would_block_if_promoted"] is False


def test_runner_owns_refresh_before_context_build():
    root = Path(__file__).resolve().parents[1]
    runner = (root / "scripts" / "spot_v4_unified_market_context_v1.py").read_text()
    assert "refresh_usdt_d_history(args.usdt_d_history)" in runner
    assert runner.index("refresh_usdt_d_history(args.usdt_d_history)") < runner.index(
        "build_market_context_registry("
    )


def test_long_gap_does_not_fake_multitimeframe_maturity(tmp_path):
    history_path = tmp_path / "history.jsonl"
    old_at = NOW - timedelta(hours=29)
    history_path.write_text(
        json.dumps({
            "observed_at": old_at.isoformat().replace("+00:00", "Z"),
            "usdt_d_pct": 6.1,
            "usdt_d_pct_ema": 6.1,
            "source": "OLD",
        }) + "\n" +
        json.dumps({
            "observed_at": NOW.isoformat().replace("+00:00", "Z"),
            "usdt_d_pct": 6.2,
            "usdt_d_pct_ema": 6.2,
            "source": "NEW",
        }) + "\n"
    )
    ctx = usdt_context_at(load_usdt_history(history_path), NOW)
    assert ctx["usdt_d_available"] is True
    assert ctx["usdt_d_ready_timeframes"] == []
    assert ctx["usdt_d_maturity"] == "IMMATURE"
    assert all(not row["continuity_ok"] for row in ctx["usdt_d_frames"].values())
