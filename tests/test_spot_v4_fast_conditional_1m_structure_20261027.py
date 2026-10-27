from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pandas as pd

from scripts.spot_v4_final_qualification_v1 import (
    MAX_CANDIDATES, FAST_1M_MODEL, build_conditional_fast_1m_shadow,
)

NOW = datetime(2026, 10, 27, 12, 0, tzinfo=UTC)
NOW_ISO = "2026-10-27T12:00:00Z"


def source_pair(symbol: str = "TREEUSDT", *, suffix: str = "1", lane: str = "FAST"):
    oid, gid, mcid = "UO-" + suffix, "UG-" + suffix, "MC-" + suffix
    p = {
        "symbol": symbol, "opportunity_id": oid, "generation_id": gid,
        "market_context_id": mcid, "entry_policy_id": "P-" + suffix,
        "generation_seq": 1, "side": "LONG",
        "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
        "candidate_entry_reference": 1.0,
        "entry_reference_observed": 1.002,
        "evaluated_at": NOW_ISO, "anti_chase": {"state": "CLEAR"},
    }
    q = {
        "symbol": symbol, "opportunity_id": oid, "generation_id": gid,
        "market_context_id": mcid, "entry_policy_id": "P-" + suffix,
        "generation_seq": 1, "side": "LONG", "lane": lane,
        "qualification_id": "Q-" + suffix,
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
        "evaluated_at": NOW_ISO, "anti_chase": {"state": "CLEAR"},
    }
    return p, q


def states(*pairs):
    return (
        {"model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1", "contexts": [a for a, b in pairs],
         "evaluated_at": NOW_ISO, "ready_mutation": False, "execution_effect": "NONE"},
        {"model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1", "contexts": [b for a, b in pairs],
         "evaluated_at": NOW_ISO, "ready_mutation": False, "execution_effect": "NONE"},
    )


class FakeClient:
    def __init__(self, *, future=False, reverse=False, stale=False, short=False, break_out=True):
        self.calls = []
        self.future, self.reverse, self.stale = future, reverse, stale
        self.short, self.break_out = short, break_out

    def get_klines(self, symbol, interval, limit, as_of=None):
        self.calls.append((symbol, interval, limit))
        assert interval == "1m"
        assert limit == 80
        length = 12 if self.short else 80
        end = (
            NOW + timedelta(minutes=1) if self.future
            else NOW - timedelta(minutes=4) if self.stale
            else NOW - timedelta(milliseconds=1)
        )
        times = [end - timedelta(minutes=i) for i in reversed(range(length))]
        if self.reverse:
            times.reverse()
        wave = [0.0, 0.03, 0.06, 0.02, -0.02, -0.04, 0.0, 0.02]
        closes = [1.0 + i * 0.0003 + wave[i % 8] for i in range(length)]
        if self.break_out:
            closes[-1] = max(closes[-6:-1]) + 0.06
        opens = [v - 0.005 for v in closes]
        highs = [v + 0.012 for v in closes]
        lows = [v - 0.015 for v in closes]
        return pd.DataFrame({
            "open": opens, "high": highs, "low": lows, "close": closes,
            "volume": [1000.0] * length,
            "close_time": pd.to_datetime(times, utc=True),
        })


def test_exact_fast_observer_closed_1m_and_idempotent_event_id():
    p, q = states(source_pair())
    original = deepcopy((p, q))
    client = FakeClient()
    result = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q,
        client=client, evaluated_at=NOW,
    )
    assert result["model"] == FAST_1M_MODEL
    assert result["status"] == "PASS_OBSERVATION_ONLY"
    assert len(result["contexts"]) == 1
    assert result["fetch_count"] == 1
    assert client.calls == [("TREEUSDT", "1m", 80)]
    row = result["contexts"][0]
    assert row["status"] in {"CLOSED_1M_BREAKOUT_OBSERVED", "WAIT_1M_MICRO_BREAKOUT"}
    assert row["causal_boundary_verified"] is True
    assert row["closed_bar_cutoff"] <= NOW_ISO
    assert row["event_id"].startswith("FM1-")
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"
    assert row["ready_mutation"] is False
    assert result["m19_qualification_recalculated"] is False
    assert result["m21_ready_mutated"] is False
    assert (p, q) == original
    repeat = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q,
        client=FakeClient(), evaluated_at=NOW,
    )
    assert repeat["contexts"][0]["event_id"] == row["event_id"]


def test_wrong_lane_and_missing_generations_do_not_fetch():
    pair = source_pair(lane="SWING")
    c = FakeClient()
    p, q = states(pair)
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q, client=c, evaluated_at=NOW,
    )
    assert r["fetch_count"] == 0 and not c.calls
    pair = source_pair()
    pair[1]["generation_id"] = "UG-OLDER"
    p, q = states(pair)
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q, client=c, evaluated_at=NOW,
    )
    assert r["fetch_count"] == 0 and not c.calls
    assert r["skip_reasons"]["EXACT_M18_M19_IDENTITY_MISMATCH"] == 1


def test_not_entryable_or_near_entry_or_qualified_cannot_promote():
    for mutation in (
        lambda p, q: p.update(entry_reference_observed=1.10),
        lambda p, q: q.update(qualification_status="WAIT_MARKET_CONTEXT", qualification_pass=False),
        lambda p, q: q.update(anti_chase={"state": "CHASE_PREMIUM_WITHOUT_REBASE"}),
        lambda p, q: q.update(qualification_pass=False),
        lambda p, q: q.update(entry_policy_status="WAIT_RETEST"),
    ):
        p0, q0 = source_pair()
        mutation(p0, q0)
        p, q = states((p0, q0))
        c = FakeClient()
        r = build_conditional_fast_1m_shadow(
            entry_policy_state=p, qualification_state=q, client=c, evaluated_at=NOW,
        )
        assert r["fetch_count"] == 0
        assert not c.calls


def test_wait_execution_readiness_can_be_observed_but_not_promoted():
    p0, q0 = source_pair()
    q0["qualification_status"] = "WAIT_EXECUTION_READINESS"
    q0["qualification_pass"] = False
    p, q = states((p0, q0))
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q,
        client=FakeClient(), evaluated_at=NOW,
    )
    assert r["fetch_count"] == 1
    assert r["contexts"][0]["qualification_pass"] is False
    assert r["contexts"][0]["ready_mutation"] is False


def test_future_inverted_stale_and_short_1m_candles_fail_closed():
    p, q = states(source_pair())
    for kwargs, expected in (
        ({"future": True}, "WAIT_1M_UNCLOSED_FUTURE_BAR"),
        ({"reverse": True}, "WAIT_1M_CAUSAL_CHRONOLOGY"),
        ({"stale": True}, "WAIT_1M_STALE_CLOSED_BAR"),
        ({"short": True}, "WAIT_1M_CLOSED_BARS"),
    ):
        r = build_conditional_fast_1m_shadow(
            entry_policy_state=p, qualification_state=q,
            client=FakeClient(**kwargs), evaluated_at=NOW,
        )
        assert r["contexts"][0]["status"] == expected
        assert r["contexts"][0]["trigger_observed"] is False
        assert r["contexts"][0]["ready_mutation"] is False


def test_max_three_exact_candidates_and_no_symbol_only_rebind():
    pairs = [source_pair(symbol=f"COIN{i}USDT", suffix=str(i)) for i in range(6)]
    pairs[0][0]["entry_reference_observed"] = 1.0
    pairs[1][0]["entry_reference_observed"] = 1.001
    p, q = states(*pairs)
    c = FakeClient()
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q, client=c, evaluated_at=NOW,
    )
    assert MAX_CANDIDATES == 3
    assert r["fetch_count"] == 3
    assert len(c.calls) == 3
    assert r["skip_reasons"]["CAP_NOT_FETCHED"] == 3
    p0, q0 = source_pair("SAMEUSDT", suffix="1")
    p1, q1 = source_pair("SAMEUSDT", suffix="2")
    p, q = states((p0, q0), (p1, q1))
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q, client=FakeClient(),
        evaluated_at=NOW,
    )
    assert r["fetch_count"] == 1
    assert r["skip_reasons"]["DUPLICATE_SYMBOL_DROPPED_NO_REBIND"] == 1


def test_stale_upstreams_stop_before_request():
    p, q = states(source_pair())
    q["evaluated_at"] = "2026-10-27T11:45:00Z"
    c = FakeClient()
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q, client=c, evaluated_at=NOW,
    )
    assert r["fetch_count"] == 0
    assert r["skip_reasons"]["UPSTREAM_STALE_OR_FUTURE"] == 1
    assert not c.calls


def test_duplicate_m18_opportunity_cannot_be_silently_joined():
    p, q = states(source_pair())
    p["contexts"].append(deepcopy(p["contexts"][0]))
    c = FakeClient()
    r = build_conditional_fast_1m_shadow(
        entry_policy_state=p, qualification_state=q, client=c, evaluated_at=NOW,
    )
    assert r["fetch_count"] == 0
    assert r["skip_reasons"]["M18_MISSING_OR_DUPLICATE"] == 1
    assert not c.calls
