"""Explicitly block legacy research-timer Binance REST outside the shared IP ledger.

Only the Binance caller invokes this guard: Yahoo, Farside, FRED, etc. retain
their own previously approved transport. This is not a quota governor.
"""
from __future__ import annotations

import os

ALLOWED_OWNERS = frozenset({"ETF_REACTION", "MACRO_DAILY", "BTC_WALLSTREET"})
MODE_ENV = "SPOT_V4_G1B_RESEARCH_BINANCE_REST"


class ResearchBinanceRestHold(RuntimeError):
    pass


def require_binance_rest_admission(owner: str) -> None:
    if owner not in ALLOWED_OWNERS:
        raise ResearchBinanceRestHold("UNREVIEWED_RESEARCH_OWNER")
    mode = os.environ.get(MODE_ENV, "direct")
    if mode == "direct":
        return
    if mode == "hold":
        raise ResearchBinanceRestHold("G1B_RESEARCH_BINANCE_DIRECT_HOLD")
    raise ResearchBinanceRestHold("UNREVIEWED_RESEARCH_BINANCE_MODE")
