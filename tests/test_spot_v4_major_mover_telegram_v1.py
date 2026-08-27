from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_major_mover_telegram_v1.py"

SPEC = importlib.util.spec_from_file_location(
    "spot_v4_major_mover_telegram_v1_test_module",
    SCRIPT,
)
assert SPEC is not None
assert SPEC.loader is not None
M = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = M
SPEC.loader.exec_module(M)

OBSERVED = datetime(2026, 8, 26, 15, 0, tzinfo=UTC)


def tech(
    *,
    volume_accel: float = 1.8,
    rsi15: float = 64.0,
    atr15: float = 2.0,
):
    return {
        "15m": {
            "close": 1.0,
            "ema13": 0.98,
            "ema34": 0.95,
            "above_ema13": True,
            "above_ema34": True,
            "ema13_rising": True,
            "ema34_rising": True,
            "rsi14": rsi15,
            "volume_accel_ratio": volume_accel,
            "atr_pct": atr15,
        },
        "1h": {
            "close": 1.0,
            "ema13": 0.97,
            "ema34": 0.93,
            "above_ema13": True,
            "above_ema34": True,
            "ema13_rising": True,
            "ema34_rising": True,
            "rsi14": 61.0,
            "volume_accel_ratio": 1.4,
            "atr_pct": 3.0,
        },
    }


def candidate(
    *,
    symbol: str = "TESTUSDT",
    state: str = "V4_ARMED",
    age_min: float = 8.0,
    change24: float = 4.0,
):
    return {
        "symbol": symbol,
        "state": state,
        "when": OBSERVED - timedelta(minutes=age_min),
        "generation_id": "GEN-1",
        "age_min": age_min,
        "last_price": 1.0,
        "quote_volume_24h": 25_000_000.0,
        "change_24h_pct": change24,
        "high_24h": 1.05,
        "low_24h": 0.80,
    }


def test_source_contract_has_no_per_symbol_kline_or_delta_fetch():
    source = SCRIPT.read_text(encoding="utf-8")

    assert "/api/v3/klines" not in source
    assert "_delta_frames(" not in source
    assert "BinanceClient" not in source
    assert "requests.get(" not in source
    assert source.count("/api/v3/ticker/24hr") == 1
    assert "_load_cache" in source
    assert M.KLINE_MARKET_FETCH == "NO"
    assert M.PUBLIC_MARKET_FETCH == "ONE_24H_TICKER_PER_CYCLE"
    assert M.PRODUCTION_MUTATION is False
    assert M.READY_MUTATION == "NO"
    assert M.RANKING_MUTATION == "NO"
    assert M.MI_MUTATION == "NO"
    assert M.CANONICAL_TELEGRAM_MUTATION == "NO"


def test_p100_is_harder_than_p50_and_shortlist_excludes_blocked_stale_and_chase():
    strong = M.evaluate(candidate(), tech())
    assert strong["p100_score"] <= strong["p50_score"]
    assert strong["state"] == "V4_ARMED"

    blocked = M.evaluate(
        candidate(symbol="BLOCKUSDT", state="V4_BLOCKED_CURRENT_GENERATION"),
        tech(),
    )
    stale = M.evaluate(
        candidate(symbol="STALEUSDT", state="V4_ARMED", age_min=200.0),
        tech(),
    )
    chased = M.evaluate(
        candidate(symbol="CHASEUSDT", state="V4_ARMED", change24=68.0),
        tech(volume_accel=0.6, rsi15=88.0),
    )

    selected = M.shortlist([strong, blocked, stale, chased], top_n=5)
    symbols = {row["symbol"] for row in selected}

    assert "BLOCKUSDT" not in symbols
    assert "STALEUSDT" not in symbols
    assert "CHASEUSDT" not in symbols
    assert all(row["state"] in M.ACTIVE_STATES for row in selected)
    assert all(row["freshness"] in {"SEGAR", "MASIH_LAYAK"} for row in selected)
    assert all(row["chase"] not in {"TINGGI", "SANGAT_TINGGI"} for row in selected)


def test_checkpoint_newer_than_event_becomes_current_candidate(tmp_path: Path):
    runtime = tmp_path / "runtime"
    events = runtime / "paper" / "events.jsonl"
    events.parent.mkdir(parents=True, exist_ok=True)
    events.write_text(
        json.dumps(
            {
                "symbol": "TESTUSDT",
                "state": "V4_WATCH",
                "observed_at": "2026-08-26T14:40:00+00:00",
                "generation_id": "GEN-OLD",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    checkpoint = (
        runtime
        / "research"
        / "spot_v4_incremental_generation_paper_owner_canary_v1"
        / "checkpoints"
        / "TESTUSDT.json"
    )
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    checkpoint.write_text(
        json.dumps(
            {
                "latest_stage": {
                    "symbol": "TESTUSDT",
                    "state": "ARMED",
                    "observed_at": "2026-08-26T14:55:00+00:00",
                    "generation_id": "GEN-NEW",
                }
            }
        )
        + "\n",
        encoding="utf-8",
    )

    rows = M.read_current_candidates(runtime, OBSERVED)
    assert len(rows) == 1
    row = rows[0]
    assert row["symbol"] == "TESTUSDT"
    assert row["state"] == "V4_ARMED"
    assert row["generation_id"] == "GEN-NEW"
    assert row["source"] == "checkpoint"
    assert row["age_min"] == 5.0


def test_message_is_indonesian_research_only_and_ready_points_to_canonical_signal():
    armed = M.evaluate(candidate(symbol="ARMEDUSDT"), tech())
    ready = M.evaluate(
        candidate(symbol="READYUSDT", state="V4_SHADOW_READY"),
        tech(volume_accel=2.1),
    )
    message = M.build_message([ready, armed], OBSERVED)

    assert "🟣 POTENSI KENAIKAN BESAR" in message
    assert "BUKAN sinyal beli" in message
    assert "bukan probabilitas terkalibrasi" in message
    assert "Potensi +50%:" in message
    assert "Potensi +100%+:" in message
    assert "Skor Major Mover:" in message
    assert "Sisa ruang kenaikan:" in message
    assert "LIHAT TOPIK SIAP ENTRY — IKUTI SIGNAL CANONICAL" in message
    assert "PANTAU — MENUNGGU TRIGGER FINAL" in message
    assert "READY tetap hanya berasal dari engine Spot V4 canonical" in message
    assert len(message) <= 4000


def test_run_once_uses_one_ticker_snapshot_cached_technical_data_and_separate_telegram_state(
    tmp_path: Path,
    monkeypatch,
):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True, exist_ok=True)
    (runtime / "paper" / "events.jsonl").write_text(
        json.dumps(
            {
                "symbol": "TESTUSDT",
                "state": "V4_ARMED",
                "observed_at": datetime.now(UTC).isoformat(),
                "generation_id": "GEN-1",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    cache_root = (
        runtime
        / "research"
        / "spot_v4_incremental_generation_frame_cache_v1"
        / "frames"
    )

    cache_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        cache_root
        / "TESTUSDT.bin"
    ).write_bytes(
        b"fixture-cache-presence-only"
    )

    ticker_calls = []
    technical_calls = []

    def fake_ticker():
        ticker_calls.append("ticker")
        return {
            "TESTUSDT": {
                "symbol": "TESTUSDT",
                "lastPrice": "1.0",
                "quoteVolume": "25000000",
                "priceChangePercent": "3.0",
                "highPrice": "1.05",
                "lowPrice": "0.80",
            }
        }

    def fake_technical(_runtime_root, symbol, _observed_at):
        technical_calls.append(symbol)
        return tech()

    monkeypatch.setattr(M, "fetch_24h_tickers", fake_ticker)
    monkeypatch.setattr(M, "cached_technical_features", fake_technical)

    summary = M.run_once(
        runtime,
        top_n=5,
        max_market_scan=60,
        dry_run=True,
        telegram_enabled=False,
    )

    assert ticker_calls == ["ticker"]
    assert technical_calls == ["TESTUSDT"]
    assert summary["public_market_fetch"] == "ONE_24H_TICKER_PER_CYCLE"
    assert summary["kline_market_fetch"] == "NO"
    assert summary["production_mutation"] is False
    assert summary["ready_mutation"] == "NO"
    assert summary["ranking_mutation"] == "NO"
    assert summary["mi_mutation"] == "NO"
    assert summary["canonical_telegram_mutation"] == "NO"
    assert summary["p100_le_p50"] is True
    assert summary["blocked_in_shortlist"] is False
    assert summary["stale_in_shortlist"] is False
    assert summary["shortlist_count"] <= 5

    research_root = runtime / "research" / "spot_v4_major_mover_telegram_v1"
    assert (research_root / "latest_summary.json").is_file()
    assert not (research_root / "telegram_state.json").exists()
    assert not (runtime / "paper" / "telegram_delivery_v4.json").exists()


def test_telegram_dry_run_requires_no_credentials_and_writes_no_state(tmp_path: Path):
    state = tmp_path / "telegram_state.json"
    result = M.telegram_upsert("test message", state, dry_run=True)

    assert result["action"] == "DRY_RUN"
    assert not state.exists()



def test_cache_eligibility_precedes_market_scan_truncation(
    tmp_path: Path,
    monkeypatch,
):
    runtime = tmp_path / "runtime"

    cache_root = (
        runtime
        / "research"
        / "spot_v4_incremental_generation_frame_cache_v1"
        / "frames"
    )

    cache_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    cached_symbol = "CACHEDUSDT"

    (
        cache_root
        / f"{cached_symbol}.bin"
    ).write_bytes(
        b"fixture-cache-presence-only"
    )

    rows = []

    for index in range(60):
        rows.append(
            candidate(
                symbol=f"U{index:02d}USDT",
                state="V4_SHADOW_READY",
                age_min=1.0,
                change24=2.0,
            )
        )

    rows.append(
        candidate(
            symbol=cached_symbol,
            state="V4_WATCH",
            age_min=20.0,
            change24=15.0,
        )
    )

    monkeypatch.setattr(
        M,
        "read_current_candidates",
        lambda *_args, **_kwargs: rows,
    )

    ticker = {}

    for row in rows:
        symbol = row["symbol"]

        ticker[symbol] = {
            "symbol": symbol,
            "lastPrice": "1.0",
            "quoteVolume": "25000000",
            "priceChangePercent": str(
                row["change_24h_pct"]
            ),
            "highPrice": "1.05",
            "lowPrice": "0.80",
        }

    monkeypatch.setattr(
        M,
        "fetch_24h_tickers",
        lambda: ticker,
    )

    technical_calls = []

    def fake_technical(
        _runtime_root,
        symbol,
        _observed_at,
    ):
        technical_calls.append(symbol)
        return tech()

    monkeypatch.setattr(
        M,
        "cached_technical_features",
        fake_technical,
    )

    summary = M.run_once(
        runtime,
        top_n=5,
        max_market_scan=1,
        dry_run=True,
        telegram_enabled=False,
    )

    assert summary[
        "current_candidate_count"
    ] == 61

    assert summary[
        "cache_eligible_candidate_count"
    ] == 1

    assert summary[
        "cache_missing_candidate_count"
    ] == 60

    assert summary[
        "market_prefilter_count"
    ] == 1

    assert summary[
        "analyzed_count"
    ] == 1

    assert summary[
        "cache_error_count"
    ] == 0

    assert technical_calls == [
        cached_symbol
    ]

def test_major_mover_drop_reason_generation_and_blocked():
    previous = {
        "symbol": "ONTUSDT",
        "generation_id": "GEN-OLD",
    }

    current = {
        "symbol": "ONTUSDT",
        "generation_id": "GEN-NEW",
        "state": "V4_BLOCKED_CURRENT_GENERATION",
    }

    reason, secondary = M.classify_drop_reason(
        previous,
        current,
        cache_eligible_symbols=set(),
        pre_symbols=set(),
        results_by_symbol={},
        cache_error_by_symbol={},
    )

    assert reason == "GENERATION_REPLACED"

    assert (
        "STATE_BLOCKED"
        in secondary
    )


def test_major_mover_drop_reason_chase_and_rank():
    previous = {
        "symbol": "KITEUSDT",
        "generation_id": "GEN-1",
    }

    current = {
        "symbol": "KITEUSDT",
        "generation_id": "GEN-1",
        "state": "V4_ARMED",
    }

    chased = {
        **current,
        "freshness": "SEGAR",
        "chase": "TINGGI",
        "p50_label": "TINGGI",
        "p100_label": "RENDAH",
        "flow_score": 80.0,
    }

    reason, _ = M.classify_drop_reason(
        previous,
        current,
        cache_eligible_symbols={"KITEUSDT"},
        pre_symbols={"KITEUSDT"},
        results_by_symbol={
            "KITEUSDT": chased
        },
        cache_error_by_symbol={},
    )

    assert reason == "CHASE_HIGH"

    qualified = {
        **current,
        "freshness": "SEGAR",
        "chase": "RENDAH",
        "p50_label": "TINGGI",
        "p100_label": "RENDAH",
        "flow_score": 80.0,
    }

    reason, _ = M.classify_drop_reason(
        previous,
        current,
        cache_eligible_symbols={"KITEUSDT"},
        pre_symbols={"KITEUSDT"},
        results_by_symbol={
            "KITEUSDT": qualified
        },
        cache_error_by_symbol={},
    )

    assert (
        reason
        == "RANK_DISPLACED_TOP_N"
    )


def test_major_mover_append_jsonl_is_append_only(
    tmp_path: Path,
):
    path = (
        tmp_path
        / "history.jsonl"
    )

    M.append_jsonl(
        path,
        {
            "cycle": 1,
        },
    )

    M.append_jsonl(
        path,
        {
            "cycle": 2,
        },
    )

    rows = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert rows == [
        {
            "cycle": 1,
        },
        {
            "cycle": 2,
        },
    ]


def test_major_mover_drop_reason_visible_when_shortlist_empty():
    message = M.build_message(
        [],
        OBSERVED,
        [
            {
                "symbol": "KITEUSDT",
                "reason": "STATE_BLOCKED",
                "action": "JANGAN KEJAR",
                "previous": {
                    "p50_label":
                        "SEDANG-TINGGI",

                    "p50_score":
                        68.0,

                    "change_24h_pct":
                        19.0,
                },
            }
        ],
    )

    assert (
        "Belum ada kandidat aktif"
        in message
    )

    assert (
        "BARU KELUAR DARI SHORTLIST"
        in message
    )

    assert "KITE/USDT" in message

    assert (
        "state berubah BLOCKED"
        in message
    )

    assert "JANGAN KEJAR" in message

    assert len(message) <= 4000

def test_major_mover_prefilter_drop_reason_distinguishes_market_exclusion_from_rank():
    previous = {
        "symbol": "TESTUSDT",
        "generation_id": "GEN-1",
    }

    current = {
        "symbol": "TESTUSDT",
        "generation_id": "GEN-1",
        "state": "V4_ARMED",
    }

    common = {
        "previous": previous,
        "current_candidate": current,
        "cache_eligible_symbols": {
            "TESTUSDT"
        },
        "pre_symbols": set(),
        "results_by_symbol": {},
        "cache_error_by_symbol": {},
    }

    reason, _ = M.classify_drop_reason(
        **common,
        ticker={},
    )

    assert (
        reason
        == "MARKET_TICKER_MISSING"
    )

    reason, _ = M.classify_drop_reason(
        **common,
        ticker={
            "TESTUSDT": {
                "lastPrice": "0",
                "quoteVolume": "10000000",
            }
        },
    )

    assert (
        reason
        == "MARKET_PRICE_INVALID"
    )

    reason, _ = M.classify_drop_reason(
        **common,
        ticker={
            "TESTUSDT": {
                "lastPrice": "1",
                "quoteVolume": "249999",
            }
        },
    )

    assert (
        reason
        == "MARKET_LIQUIDITY_BELOW_MIN"
    )

    reason, _ = M.classify_drop_reason(
        **common,
        ticker={
            "TESTUSDT": {
                "lastPrice": "1",
                "quoteVolume": "250000",
            }
        },
    )

    assert (
        reason
        == "RANK_DISPLACED_PREFILTER"
    )

    assert (
        M.drop_reason_text(
            "MARKET_TICKER_MISSING"
        )
        == "ticker market tidak tersedia"
    )

    assert (
        M.drop_reason_text(
            "MARKET_PRICE_INVALID"
        )
        == "harga market tidak valid"
    )

    assert (
        M.drop_reason_text(
            "MARKET_LIQUIDITY_BELOW_MIN"
        )
        == "likuiditas turun di bawah minimum"
    )
