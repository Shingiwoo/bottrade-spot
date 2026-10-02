from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_r4_exact_forward_outcome_adjudicator_v1.py"
spec = importlib.util.spec_from_file_location("r4_outcome", P)
assert spec and spec.loader
M = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = M
spec.loader.exec_module(M)


def fixture(decision="2026-09-28T10:04:00.853582Z"):
    plan = {
        "signal_id": "BSP-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "lane": "FAST",
        "decision_at": decision,
        "entry_plan": {
            "entry_policy_id": "EP-1",
            "entry_reference": 100.0,
        },
        "invalidation": {"structural_price": 95.0},
        "targets": [{"level": 1, "price": 110.0}],
        "market_context": {"market_context_id": "MC-1"},
    }
    ready = {
        "signal_id": "BSP-1",
        "canonical_ready": True,
        "immutable": True,
        "decision_at": decision,
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "plan": plan,
        "plan_hash": M.digest(plan),
    }
    r2 = {
        "status": "READY_EXACT_LINEAGE",
        "signal_id": "BSP-1",
        "origin_event_id": "O-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_instance_id": "GI-1",
        "market_context_id": "MC-1",
        "entry_plan_id": "EP-1",
        "plan_hash": ready["plan_hash"],
    }
    owner = {
        "status": "OWNER_RESOLVED_RESEARCH_ONLY",
        "signal_id": "BSP-1",
        "origin_event_id": "O-1",
        "owner_first_seen_at": "2026-09-28T09:55:00Z",
        "origin_primary_strategy": "BREAKOUT",
        "owner_cell": "FAST_BREAKOUT",
        "owner_lane": "FAST",
        "canonical_lane": "FAST",
        "promotion_semantics_eligible": True,
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_instance_id": "GI-1",
        "market_context_id": "MC-1",
        "entry_plan_id": "EP-1",
    }
    return owner, r2, ready


def registration(activation="2026-09-28T10:00:00Z"):
    owner, r2, ready = fixture()
    return M.freeze_registration(
        owner=owner,
        r2=r2,
        ready=ready,
        activation_at=M.parse_dt(activation),
        registered_at=M.parse_dt("2026-09-28T10:06:00Z"),
    )


def bar(open_ms, high=105.0, low=99.0):
    return {
        "open_ms": open_ms,
        "close_ms": open_ms + 59_999,
        "open": 100.0,
        "high": high,
        "low": low,
        "close": 100.0,
    }


def test_freeze_registration_preserves_exact_identity_and_plan_hash():
    reg = registration()
    assert reg["signal_id"] == "BSP-1"
    assert reg["opportunity_id"] == "UO-1"
    assert reg["generation_id"] == "UG-1"
    assert reg["generation_instance_id"] == "GI-1"
    assert reg["market_context_id"] == "MC-1"
    assert reg["entry_plan_id"] == "EP-1"
    assert reg["entry_reference"] == 100.0
    assert reg["structural_stop"] == 95.0
    assert reg["tp1"] == 110.0
    assert reg["signal_plan_fingerprint_verified"] is True
    assert reg["legacy_paper_outcome_read"] is False
    assert reg["invalid_relabelled_as_stop_first"] is False


def test_ready_plan_hash_mismatch_fails_closed():
    owner, r2, ready = fixture()
    ready["plan_hash"] = "bad"
    try:
        M.freeze_registration(
            owner=owner,
            r2=r2,
            ready=ready,
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            registered_at=M.parse_dt("2026-09-28T10:06:00Z"),
        )
    except RuntimeError as exc:
        assert str(exc) == "READY_PLAN_HASH_MISMATCH"
    else:
        raise AssertionError("expected READY_PLAN_HASH_MISMATCH")


def test_exact_identity_mismatch_fails_closed():
    owner, r2, ready = fixture()
    owner["entry_plan_id"] = "EP-WRONG"
    try:
        M.freeze_registration(
            owner=owner,
            r2=r2,
            ready=ready,
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            registered_at=M.parse_dt("2026-09-28T10:06:00Z"),
        )
    except RuntimeError as exc:
        assert "EXACT_IDENTITY_MISMATCH:entry_plan_id" == str(exc)
    else:
        raise AssertionError("expected exact identity failure")


def test_pre_activation_plan_is_validation_only():
    reg = registration(activation="2026-09-28T10:05:00Z")
    assert reg["promotion_cohort_eligible"] is False
    assert reg["promotion_cohort_reason"] == "PRE_R4_ACTIVATION_VALIDATION_ONLY"


def test_post_activation_plan_is_promotion_eligible():
    owner, r2, ready = fixture(decision="2026-09-28T10:06:00Z")
    reg = M.freeze_registration(
        owner=owner,
        r2=r2,
        ready=ready,
        activation_at=M.parse_dt("2026-09-28T10:05:00Z"),
        registered_at=M.parse_dt("2026-09-28T10:07:00Z"),
    )
    assert reg["promotion_cohort_eligible"] is True


def test_decision_candle_is_excluded():
    dt = M.parse_dt("2026-09-28T10:04:00.853582Z")
    assert M.first_full_minute_open_ms(dt) == int(
        datetime(2026, 9, 28, 10, 5, tzinfo=UTC).timestamp() * 1000
    )


def test_tp1_first():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))
    out = M.adjudicate_bars(reg, [bar(start, high=111.0, low=99.0)])
    assert out["outcome_state"] == "TP1_FIRST"
    assert out["decisive"] is True


def test_stop_first():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))
    out = M.adjudicate_bars(reg, [bar(start, high=104.0, low=94.0)])
    assert out["outcome_state"] == "STOP_FIRST"
    assert out["decisive"] is True


def test_same_closed_minute_is_ambiguous_not_forced():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))
    out = M.adjudicate_bars(reg, [bar(start, high=111.0, low=94.0)])
    assert out["outcome_state"] == "AMBIGUOUS"
    assert out["decisive"] is False
    assert out["same_candle_ambiguous"] is True


def test_no_touch_is_wait_maturity_without_invented_horizon():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))
    out = M.adjudicate_bars(reg, [bar(start, high=109.0, low=96.0)])
    assert out["outcome_state"] == "WAIT_MATURITY"
    assert out["decisive"] is False
    assert reg["forced_maturity_horizon"] is None


def test_first_touch_order_across_bars_is_chronological():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))
    out = M.adjudicate_bars(
        reg,
        [
            bar(start, high=109.0, low=96.0),
            bar(start + 60_000, high=111.0, low=98.0),
            bar(start + 120_000, high=103.0, low=94.0),
        ],
    )
    assert out["outcome_state"] == "TP1_FIRST"


def test_parse_closed_1m_rejects_gap():
    start = 1_000_000_000_000
    raw = [
        [start, "100", "101", "99", "100", "1", start + 59_999],
        [start + 120_000, "100", "101", "99", "100", "1", start + 179_999],
    ]
    try:
        M.parse_closed_1m(raw, start_ms=start, end_ms=start + 180_000)
    except RuntimeError as exc:
        assert str(exc) == "KLINE_SEQUENCE_GAP"
    else:
        raise AssertionError("gap must fail closed")


def test_observe_registration_never_reads_legacy_invalid():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))

    def fetcher(**kwargs):
        assert kwargs["start_ms"] == start
        return [
            [start, "100", "104", "94", "96", "1", start + 59_999]
        ]

    out = M.observe_registration(
        reg,
        now=M.parse_dt("2026-09-28T10:07:00Z"),
        fetcher=fetcher,
    )
    assert out["outcome_state"] == "STOP_FIRST"
    assert out["legacy_paper_outcome_read"] is False
    assert out["invalid_relabelled_as_stop_first"] is False


def test_only_preregistered_outcome_states_exist():
    assert M.OUTCOME_STATES == {
        "TP1_FIRST",
        "STOP_FIRST",
        "AMBIGUOUS",
        "WAIT_MATURITY",
    }


def test_no_mutation_or_strategy_feedback():
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"
    assert all(v is False for v in M.MUTATION_CONTRACT.values())


def test_cumulative_path_extrema_are_preserved_across_pages():
    reg = registration()
    start = M.first_full_minute_open_ms(M.parse_dt(reg["decision_at"]))
    first = M.adjudicate_bars(
        reg,
        [bar(start, high=108.0, low=97.0)],
    )
    assert first["outcome_state"] == "WAIT_MATURITY"
    second = M.adjudicate_bars(
        reg,
        [bar(start + 60_000, high=106.0, low=98.0)],
        prior_max_high=first["path_max_high"],
        prior_min_low=first["path_min_low"],
    )
    assert second["path_max_high"] == 108.0
    assert second["path_min_low"] == 97.0
    assert second["mfe_pct"] == 8.0
    assert second["mae_pct"] == -3.0



def test_r3_known_wait_owner_is_observable_skip_not_cycle_error():
    import json
    import tempfile

    owner, r2, ready = fixture()
    owner["status"] = "WAIT_EXACT_LANE_ORIGIN"
    owner["owner_cell"] = None
    owner["origin_primary_strategy"] = None
    owner["promotion_semantics_eligible"] = False

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        r3_path = root / "r3.jsonl"
        r2_path = root / "r2.jsonl"
        ready_path = root / "ready.json"
        r3_path.write_text(json.dumps(owner) + "\n")
        r2_path.write_text(json.dumps(r2) + "\n")
        ready_path.write_text(json.dumps({"signals": [ready]}) + "\n")

        out = M.run_once(
            r3_path=r3_path,
            r2_path=r2_path,
            ready_path=ready_path,
            root=root / "state",
            now=M.parse_dt("2026-09-30T04:50:00Z"),
            fetcher=lambda **kwargs: (_ for _ in ()).throw(AssertionError("no fetch expected")),
        )

        assert out["status"] == "PASS_R4_FORWARD_OUTCOME"
        assert out["cycle_error_count"] == 0
        assert out["registration_count"] == 0
        assert out["new_registration_count"] == 0
        assert out["r3_waiting_owner_count"] == 1
        assert out["r3_waiting_owner_status_counts"] == {"WAIT_EXACT_LANE_ORIGIN": 1}
        assert out["r3_waiting_owner_is_error"] is False


def test_unknown_r3_owner_status_remains_fail_closed():
    import tempfile

    owner, r2, ready = fixture()
    owner["status"] = "UNEXPECTED_OWNER_STATE"
    with tempfile.TemporaryDirectory() as td:
        created, errors, waits = M.ensure_registrations(
            owners=[owner],
            r2_rows=[r2],
            ready_feed={"signals": [ready]},
            root=Path(td),
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            now=M.parse_dt("2026-09-30T04:50:00Z"),
        )
        assert created == 0
        assert waits == {}
        assert errors == [{"signal_id": "BSP-1", "error": "R3_OWNER_NOT_RESOLVED"}]


def test_r3_wait_status_contract_matches_current_producer_states():
    assert M.R3_WAIT_OWNER_STATUSES == {
        "WAIT_CANONICAL_LANE",
        "WAIT_EXACT_LANE_ORIGIN",
        "WAIT_COMPLETE_ORIGIN_EVIDENCE",
    }


def test_equivalent_multi_origin_same_signal_collapses_to_earliest_exact_pair():
    import tempfile

    owner1, r21, ready = fixture()
    owner1["owner_first_seen_at"] = "2026-10-01T21:08:40Z"
    r21["origin_first_seen_at"] = "2026-10-01T21:08:40Z"

    owner2 = dict(owner1)
    owner2["origin_event_id"] = "O-2"
    owner2["owner_first_seen_at"] = "2026-10-02T01:08:39Z"
    r22 = dict(r21)
    r22["origin_event_id"] = "O-2"
    r22["origin_first_seen_at"] = "2026-10-02T01:08:39Z"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        created, errors, waits = M.ensure_registrations(
            owners=[owner2, owner1],
            r2_rows=[r22, r21],
            ready_feed={"signals": [ready]},
            root=root,
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            now=M.parse_dt("2026-10-02T01:35:00Z"),
        )

        assert created == 1
        assert errors == []
        assert waits == {}
        frozen = M.load_json(M.registration_path(root, "BSP-1"))
        assert frozen["origin_event_id"] == "O-1"
        assert frozen["owner_cell"] == "FAST_BREAKOUT"


def test_multi_origin_conflicting_r2_identity_fails_closed():
    import tempfile

    owner1, r21, ready = fixture()
    owner2 = dict(owner1)
    owner2["origin_event_id"] = "O-2"
    owner2["owner_first_seen_at"] = "2026-10-02T01:08:39Z"
    r22 = dict(r21)
    r22["origin_event_id"] = "O-2"
    r22["entry_plan_id"] = "EP-CONFLICT"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        created, errors, waits = M.ensure_registrations(
            owners=[owner1, owner2],
            r2_rows=[r21, r22],
            ready_feed={"signals": [ready]},
            root=root,
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            now=M.parse_dt("2026-10-02T01:35:00Z"),
        )

        assert created == 0
        assert waits == {}
        assert errors == [{
            "signal_id": "BSP-1",
            "error": "R2_CONFLICTING_EXACT_SIGNAL:BSP-1",
        }]


def test_multi_origin_conflicting_owner_semantics_fails_closed():
    import tempfile

    owner1, r21, ready = fixture()
    owner2 = dict(owner1)
    owner2["origin_event_id"] = "O-2"
    owner2["owner_first_seen_at"] = "2026-10-02T01:08:39Z"
    owner2["origin_primary_strategy"] = "PULLBACK"
    owner2["owner_cell"] = "FAST_PULLBACK"
    r22 = dict(r21)
    r22["origin_event_id"] = "O-2"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        created, errors, waits = M.ensure_registrations(
            owners=[owner1, owner2],
            r2_rows=[r21, r22],
            ready_feed={"signals": [ready]},
            root=root,
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            now=M.parse_dt("2026-10-02T01:35:00Z"),
        )

        assert created == 0
        assert waits == {}
        assert errors == [{
            "signal_id": "BSP-1",
            "error": "R3_CONFLICTING_OWNER_FOR_SIGNAL:BSP-1",
        }]


def test_freeze_registration_requires_exact_origin_pair():
    owner, r2, ready = fixture()
    r2["origin_event_id"] = "O-DIFFERENT"
    try:
        M.freeze_registration(
            owner=owner,
            r2=r2,
            ready=ready,
            activation_at=M.parse_dt("2026-09-28T10:00:00Z"),
            registered_at=M.parse_dt("2026-10-02T01:35:00Z"),
        )
    except RuntimeError as exc:
        assert str(exc) == "R3_R2_ORIGIN_EVENT_MISMATCH"
    else:
        raise AssertionError("expected exact origin mismatch")
