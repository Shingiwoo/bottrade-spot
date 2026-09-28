from pathlib import Path

from screener_v33.config import is_excluded_spot_symbol
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (
    TelegramSignalLifecycleStore,
    dispatch_signal_lifecycle,
)


def _signal(symbol: str) -> dict:
    return {
        "signal_id": f"TEST-{symbol}",
        "symbol": symbol,
        "state": "PAPER_READY",
        "strategy_id": "MACRO_SCALP_V1",
        "entry": 1.0,
        "invalid_below": 0.9,
        "targets": [{"level": 1, "price": 1.04}],
        "highest_tp_hit": 0,
    }


def test_ready_transport_blocks_non_crypto_assets(tmp_path: Path):
    store = TelegramSignalLifecycleStore(tmp_path / "telegram_messages.json")
    calls = []

    def forbidden_post(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("excluded asset reached Telegram transport")

    for symbol in ("CRWVBUSDT", "WDCBUSDT", "PAXGUSDT", "XAUTUSDT", "RLUSDUSDT"):
        assert is_excluded_spot_symbol(symbol)
        result = dispatch_signal_lifecycle(
            signal=_signal(symbol),
            previous_signal=None,
            mapping_store=store,
            token="fake",
            chat_id="fake",
            thread_id=1,
            post=forbidden_post,
            rendered_at="2026-09-16T09:30:00Z",
        )
        assert result["action"] == "NOOP_EXCLUDED_ASSET"

    assert calls == []


def test_ready_transport_keeps_crypto_false_positive_controls():
    assert not is_excluded_spot_symbol("ARBUSDT")
    assert not is_excluded_spot_symbol("MUBARAKUSDT")
    assert not is_excluded_spot_symbol("BTCUSDT")
