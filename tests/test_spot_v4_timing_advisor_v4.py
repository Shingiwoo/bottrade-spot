from research import spot_v4_timing_advisor_v4 as m


def _s(*, available=True, adverse=False, repaired=False, supportive=False, above_lower=True):
    return {
        "available": available,
        "adverse": adverse,
        "repaired": repaired,
        "supportive": supportive,
        "above_lower": above_lower,
    }


def test_v4_has_no_trade_or_geometry_authority():
    assert m.SAFETY["entry_gate_authority"] is False
    assert m.SAFETY["ready_authority"] is False
    assert m.SAFETY["quality_ranking_authority"] is False
    assert m.SAFETY["candidate_drop_authority"] is False
    assert m.SAFETY["frozen_geometry_replacement"] is False
    assert m.SAFETY["trendline_merge"] is False


def test_v4_fresh_holdout_excludes_all_prior_symbols():
    assert len(m.OLD_EXCLUDED) == 54
    assert len(m.FROZEN_HOLDOUT) == 12
    assert len(set(m.FROZEN_HOLDOUT)) == 12
    assert not (set(m.FROZEN_HOLDOUT) & set(m.OLD_EXCLUDED))


def test_4h_adverse_always_waits_even_when_ltf_ready():
    states = {
        "12h": _s(adverse=True, supportive=True),
        "4h": _s(adverse=True, supportive=True),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    r = m._classify_states(states)
    assert r["maturity"] == "WAIT_4H_ADVERSE"


def test_macro_adverse_needs_formal_4h_repair_not_merely_supportive():
    states = {
        "12h": _s(adverse=True, supportive=True),
        "4h": _s(repaired=False, supportive=True, above_lower=True),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    r = m._classify_states(states)
    assert r["maturity"] == "WAIT_MACRO_ADVERSE"
    assert r["four_hour_formally_repaired"] is False


def test_formal_4h_repair_can_unlock_parent_repair_transition():
    states = {
        "12h": _s(adverse=True, supportive=True),
        "4h": _s(repaired=True, supportive=True, above_lower=True),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    r = m._classify_states(states)
    assert r["maturity"] == "EARLY_PARENT_REPAIR"
    assert r["alignment"] == "MACRO_ADVERSE_4H_REPAIRED_LTF_ALIGNED"


def test_repair_without_1h_alignment_is_not_enough():
    states = {
        "12h": _s(adverse=True),
        "4h": _s(repaired=True, supportive=True, above_lower=True),
        "1h": _s(adverse=True, supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    assert m._classify_states(states)["maturity"] == "WAIT_MACRO_ADVERSE"


def test_clear_parent_with_full_alignment_is_ideal():
    states = {
        "12h": _s(),
        "4h": _s(supportive=True),
        "1h": _s(supportive=True),
        "15m": _s(supportive=True),
        "5m": _s(supportive=True),
    }
    assert m._classify_states(states)["maturity"] == "IDEAL"
