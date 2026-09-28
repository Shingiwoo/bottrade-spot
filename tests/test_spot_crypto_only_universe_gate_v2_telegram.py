from screener_v33.config import (
    STABLECOINS,
    TOKENIZED_EQUITY_ASSETS,
    is_excluded_spot_symbol,
)
from screener_v33.high_mover_telegram import canonical_observations


RECENT_BSTOCKS = {
    "BNCB", "CRMB", "HIMSB", "CRWDB", "MRNAB", "SQQQB", "STXB",
    "GOOGLB", "GPROB", "RDDTB", "QCOMB", "MSTRB", "METAB", "SPYB", "SOXLB",
}


def _row(symbol: str) -> dict:
    return {
        "symbol": symbol,
        "checkpoint_at": "2026-09-16T00:00:00+00:00",
        "first_discovered_at": "2026-09-16T00:00:00+00:00",
        "last_observed_at": "2026-09-16T00:01:00+00:00",
        "last_price": 1.0,
    }


def test_current_bstocks_catalog_contains_recent_spot_additions():
    assert RECENT_BSTOCKS <= TOKENIZED_EQUITY_ASSETS
    assert len(TOKENIZED_EQUITY_ASSETS) >= 77


def test_exact_membership_avoids_suffix_and_prefix_false_positives():
    assert not is_excluded_spot_symbol("ARBUSDT")
    assert not is_excluded_spot_symbol("MUBARAKUSDT")
    assert is_excluded_spot_symbol("BNCBUSDT")
    assert is_excluded_spot_symbol("GOOGLBUSDT")
    assert is_excluded_spot_symbol("GPROBUSDT")
    assert is_excluded_spot_symbol("RDDTBUSDT")


def test_telegram_canonical_observations_drop_non_crypto_tracker_rows():
    observations = canonical_observations([
        _row("BTCUSDT"),
        _row("ARBUSDT"),
        _row("MUBARAKUSDT"),
        _row("BNCBUSDT"),
        _row("GOOGLBUSDT"),
        _row("SQQQBUSDT"),
        _row("PAXGUSDT"),
    ])
    assert set(observations) == {"BTCUSDT", "ARBUSDT", "MUBARAKUSDT"}


def test_rlusd_is_canonical_stablecoin_exclusion():
    assert "RLUSD" in STABLECOINS
    assert is_excluded_spot_symbol("RLUSDUSDT")
    assert not is_excluded_spot_symbol("RLUSDXUSDT")
