from research import spot_v4_normal_timing_exposure_audit_v1 as m


def _tf(*, available=True, adverse=False, supportive=False):
    return {
        "available": available,
        "adverse": adverse,
        "supportive": supportive,
    }


def _stack(s12, s4, s1, s15, s5):
    return {
        "timeframes": {
            "12h": s12,
            "4h": s4,
            "1h": s1,
            "15m": s15,
            "5m": s5,
        }
    }


def test_primary_ready_does_not_require_1h_alignment():
    flags = m._state_flags(_stack(
        _tf(),
        _tf(supportive=True),
        _tf(adverse=True),
        _tf(supportive=True),
        _tf(supportive=True),
    ))
    assert flags["primary_ready_15m5m"] is True
    assert flags["ltf_leading"] is True
    assert flags["aligned_ideal"] is False


def test_aligned_ideal_requires_1h_supportive():
    flags = m._state_flags(_stack(
        _tf(),
        _tf(supportive=True),
        _tf(supportive=True),
        _tf(supportive=True),
        _tf(supportive=True),
    ))
    assert flags["primary_ready_15m5m"] is True
    assert flags["aligned_ideal"] is True
    assert flags["ltf_leading"] is False


def test_4h_adverse_blocks_normal_primary_ready():
    flags = m._state_flags(_stack(
        _tf(),
        _tf(adverse=True, supportive=True),
        _tf(supportive=True),
        _tf(supportive=True),
        _tf(supportive=True),
    ))
    assert flags["normal_parent_clear"] is False
    assert flags["primary_ready_15m5m"] is False


def test_12h_adverse_is_not_normal_path():
    flags = m._state_flags(_stack(
        _tf(adverse=True),
        _tf(supportive=True),
        _tf(supportive=True),
        _tf(supportive=True),
        _tf(supportive=True),
    ))
    assert flags["normal_parent_clear"] is False
    assert flags["primary_ready_15m5m"] is False


def test_decision_rule_needs_both_exposure_and_latency():
    rows = []
    for i in range(8):
        rows.append({
            "symbol": f"S{i}",
            "stable_plan_anchor": True,
            "first_parent_clear_at": "x",
            "first_primary_ready_at": "x",
            "first_aligned_ideal_at": None if i < 4 else "x",
            "first_ltf_leading_at": "x" if i < 4 else None,
            "primary_ready_lead_vs_baseline_minutes": 30,
            "aligned_ideal_lead_vs_baseline_minutes": None if i < 4 else 20,
            "primary_to_1h_alignment_minutes": None if i < 4 else 10,
            "primary_without_predecision_1h_alignment": i < 4,
            "primary_at_least_15m_before_1h_alignment": i < 4,
        })
    summary = m._summary(rows)
    assert summary["decision_rule"]["predictive_holdout_justified"] is True
