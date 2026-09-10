from research.spot_v4_btc_down_exception_shadow_v1 import classify_candidate


def row(**kw):
    base = dict(
        btc_ret_15m_pct=-0.2,
        btc_ret_1h_pct=-0.2,
        coin_ret_1h_pct=1.0,
        rs_15m_vs_btc_pp=0.8,
        rs_1h_vs_btc_pp=1.0,
        rs_4h_vs_btc_pp=1.5,
        distance_prev_1h_high_pct=-1.2,
        move_from_checkpoint_pct=0.8,
    )
    base.update(kw)
    return base


def test_active_counter_btc_leader():
    d = classify_candidate(row())
    assert d.action == "ALLOW_SHADOW"
    assert d.state == "ACTIVE_COUNTER_BTC_LEADER"
    assert d.canonical_ready_allowed is False
    assert d.execution_effect == "NONE"
    assert d.outcome_used_for_selection is False


def test_weak_ignition_blocked_shadow_only():
    d = classify_candidate(row(move_from_checkpoint_pct=0.2))
    assert d.state == "WEAK_IGNITION"
    assert d.action == "BLOCK_SHADOW"


def test_micro_spike_without_1h_confirmation():
    d = classify_candidate(row(coin_ret_1h_pct=-0.1, rs_15m_vs_btc_pp=0.7, rs_1h_vs_btc_pp=-0.1))
    assert d.state == "MICRO_SPIKE"


def test_decaying_leader():
    d = classify_candidate(row(rs_15m_vs_btc_pp=0.07, rs_1h_vs_btc_pp=0.49, rs_4h_vs_btc_pp=4.2))
    assert d.state == "DECAYING_LEADER"


def test_room_constrained_waits():
    d = classify_candidate(row(distance_prev_1h_high_pct=-0.4))
    assert d.state == "ROOM_CONSTRAINED"
    assert d.action == "WAIT_ROOM"


def test_non_btc_down_out_of_scope():
    d = classify_candidate(row(btc_ret_15m_pct=0.1))
    assert d.action == "OUT_OF_SCOPE"


def test_missing_feature_waits_context():
    r = row(); r.pop("rs_1h_vs_btc_pp")
    assert classify_candidate(r).action == "WAIT_CONTEXT"
