"""Deterministic source-only overlay for three known legacy macro Binance senders.

Keep original app pristine; emit no network traffic and modify no runtime state.
"""
from __future__ import annotations

from pathlib import Path

HELPER_IMPORT = (
    "from .g1b_research_binance_rest_hold_v1 import require_binance_rest_admission\n"
)
PATCHES = {
    "etf_btc_reaction_v1.py": (
        "    with urlopen(req,timeout=9) as r:",
        '    require_binance_rest_admission("ETF_REACTION")\n'
        "    with urlopen(req,timeout=9) as r:",
    ),
    "macro_daily.py": (
        "    with urlopen(req, timeout=timeout) as response:",
        '    require_binance_rest_admission("MACRO_DAILY")\n'
        "    with urlopen(req, timeout=timeout) as response:",
    ),
    "btc_wallstreet_session_v1.py": (
        '    with urlopen(Request(uri,headers={"User-Agent":"Mozilla/5.0 BTCMacroResearch/1.0"}),timeout=10) as resp:',
        '    if source == "BINANCE":\n'
        '        require_binance_rest_admission("BTC_WALLSTREET")\n'
        '    with urlopen(Request(uri,headers={"User-Agent":"Mozilla/5.0 BTCMacroResearch/1.0"}),timeout=10) as resp:',
    ),
}


def patched_text(name: str, text: str) -> str:
    if name not in PATCHES or not isinstance(text, str):
        raise ValueError("unreviewed macro timer source")
    old, new = PATCHES[name]
    if text.count(old) != 1 or text.count(HELPER_IMPORT):
        raise ValueError("original source drift or already patched")
    future = "from __future__ import annotations\n"
    if text.count(future) != 1:
        raise ValueError("original future import missing")
    value = text.replace(future, future + HELPER_IMPORT, 1).replace(old, new, 1)
    compile(value, name, "exec")
    return value


def stage_overlay(original: Path, overlay: Path) -> None:
    """Caller creates separate immutable clone; no in-place writes."""
    original = Path(original)
    overlay = Path(overlay)
    if original.resolve() == overlay.resolve():
        raise ValueError("refuse in-place patch")
    for filename in PATCHES:
        source = original / filename
        target = overlay / filename
        if source.is_symlink() or not source.is_file() or not target.is_file():
            raise ValueError("untrusted source path")
        target.write_text(patched_text(filename, source.read_text()), encoding="utf-8")
