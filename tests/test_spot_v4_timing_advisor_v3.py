from research import spot_v4_timing_advisor_v3 as m


def _s(*, available=True, adverse=False, repaired=False, supportive=False):
    return {
        "available": available,
        "adverse": adverse,
        "repaired": repaired,
        "supportive": supportive,
    }


def test_v3_has_no_trade_or_geometry_authority():
    assert m.SAFETY["entry_gate_authority"] is False
    assert m.SAFETY["ready_authority"] is False
    assert m.SAFETY["quality_ranking_authority"] is False
    assert m.SAFETY["candidate_drop_authority"] is False
    assert m.SAFETY["frozen_geometry_replacement"] is False
    assert m.SAFETY["trendline_merge"] is False


def test_v3_fresh_holdout_excludes_prior_research_symbols():
    assert len(m.OLD_EXCLUDED) == 42
    assert len(m.FROZEN_HOLDOUT) == 12
    assert len(set(m.FROZEN_HOLDOUT)) == 12
    assert not (set(m.FROZEN_HOLDOUT) & set(m.OLD_EXCLUDED))


def test_parent_adverse_blocks_only_early_timing_advice():
    states = {
        "12h": _s(adverse=True),
        "4h": _s(supportive=True),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    r = m._classify_states(states)
    assert r["maturity"] == "WAIT_HTF_ADVERSE"
    assert r["alignment"] == "LTF_LEADING_HTF_ADVERSE"


def test_clear_parent_ltf_ready_with_transitioning_1h_is_early():
    states = {
        "12h": _s(),
        "4h": _s(repaired=True, supportive=True),
        "1h": _s(adverse=True),
        "15m": _s(repaired=True, supportive=True),
        "5m": _s(repaired=True, supportive=True),
    }
    r = m._classify_states(states)
    assert r["maturity"] == "EARLY"
    assert r["alignment"] == "HTF_CLEAR_LTF_LEADING"


def test_clear_parent_and_supportive_1h_15m_5m_is_ideal():
    states = {
        "12h": _s(),
        "4h": _s(supportive=True),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    r = m._classify_states(states)
    assert r["maturity"] == "IDEAL"
    assert r["alignment"] == "ALIGNED_BULLISH"


def test_4h_is_required_for_early_advice():
    states = {
        "12h": _s(supportive=True),
        "4h": _s(available=False),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    assert m._classify_states(states)["maturity"] == "WAIT_PARENT_UNAVAILABLE"
