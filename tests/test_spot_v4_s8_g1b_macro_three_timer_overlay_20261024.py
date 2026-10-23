"""Four narrow no-network tests of deterministic macro-only Binance hold."""
import pytest
from scripts.ops.spot_v4_s8_g1b_macro_three_timer_overlay_v1 import PATCHES, patched_text
from spot_v4_web.g1b_research_binance_rest_hold_v1 import (
    ResearchBinanceRestHold, require_binance_rest_admission,
)


@pytest.mark.parametrize("filename", list(PATCHES))
def test_exact_pattern_gets_one_pre_network_guard(filename):
    old, new=PATCHES[filename]
    text='from __future__ import annotations\n\ndef dummy():\n'+old+'\n        pass\n'
    result=patched_text(filename,text)
    assert result.count("require_binance_rest_admission(")==1
    assert result.index("require_binance_rest_admission(")>result.index("def dummy")
    assert old in result
    compile(result, filename, "exec")


def test_source_drift_or_second_patch_fails_closed():
    name="etf_btc_reaction_v1.py"
    source='from __future__ import annotations\n\ndef dummy():\n'+PATCHES[name][0]+'\n        pass\n'
    once=patched_text(name,source)
    with pytest.raises(ValueError):
        patched_text(name,once)
    with pytest.raises(ValueError):
        patched_text(name,"from __future__ import annotations\npass\n")


def test_hold_rejects_all_three_principals_without_network(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_RESEARCH_BINANCE_REST","hold")
    for owner in ("ETF_REACTION","MACRO_DAILY","BTC_WALLSTREET"):
        with pytest.raises(ResearchBinanceRestHold,match="DIRECT_HOLD"):
            require_binance_rest_admission(owner)


def test_original_default_direct_and_unreviewed_mode(monkeypatch):
    monkeypatch.delenv("SPOT_V4_G1B_RESEARCH_BINANCE_REST",raising=False)
    for owner in ("ETF_REACTION","MACRO_DAILY","BTC_WALLSTREET"):
        assert require_binance_rest_admission(owner) is None
    monkeypatch.setenv("SPOT_V4_G1B_RESEARCH_BINANCE_REST","other")
    with pytest.raises(ResearchBinanceRestHold,match="UNREVIEWED"):
        require_binance_rest_admission("ETF_REACTION")
    with pytest.raises(ResearchBinanceRestHold,match="UNREVIEWED_RESEARCH_OWNER"):
        require_binance_rest_admission("FARSIDE")
