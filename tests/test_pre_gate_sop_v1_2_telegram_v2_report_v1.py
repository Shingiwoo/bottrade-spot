from __future__ import annotations

from copy import deepcopy

import pytest

from screener_v33.spot_v4.sop_analysis_packet_v1_2 import (
    AVAILABLE_CAUSAL,
    NOT_AVAILABLE_CAUSAL,
    assert_update_cannot_feed_decision,
    normalize_decision_packet,
    normalize_update_packet,
)
from screener_v33.spot_v4.telegram_presentation_v2 import (
    TOPICS,
    assert_no_deprecated_public_topic,
    lifecycle_delivery_action,
    market_lines,
    public_topic_for_event,
    render_event_time,
    render_ready_lifecycle,
)
from screener_v33.spot_v4.signal_performance_report_v1 import (
    aggregate,
    render_report_telegram,
)
from screener_v33.spot_v4.telegram_public_episode_v1 import (
    select_entry_owner,
)


def decision_fixture(*, strategy="CONTINUATION_V4", embedded=True):
    source_type = "generation_id" if strategy == "CONTINUATION_V4" else "detection_id"
    source_id = "SG-1" if source_type == "generation_id" else "DET-1"
    embedded_ctx = {
        "model": "SPOT_V4_CAUSAL_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "source_identity_type": source_type,
        "source_identity": source_id,
        "decision_at": "2026-09-19T18:00:00Z",
        "captured_at": "2026-09-19T18:00:01Z",
        "context_complete": True,
        "retrospective_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
    }
    context = {}
    if embedded:
        if strategy == "CONTINUATION_V4":
            context["market_context"] = embedded_ctx
        else:
            context["macro_context"] = {
                **embedded_ctx,
                "model": "SPOT_V4_MACRO_CONTEXT_SHADOW_V1",
            }
    return {
        "packet_version": "SOP_ANALYSIS_PACKET_V1_1",
        "schema_version": "1.1.0",
        "packet_class": "DECISION_PACKET",
        "identity": {
            "signal_id": "MSP-1",
            "symbol": "TESTUSDT",
            "generation_id": "SG-1" if source_type == "generation_id" else None,
            "detection_id": "DET-1" if source_type == "detection_id" else None,
            "source_identity_type": source_type,
            "source_identity": source_id,
            "decision_at": "2026-09-19T18:00:00Z",
        },
        "state": {
            "lane": "FAST",
            "strategy": strategy,
            "profile": "CONFIRMED_HL_BOS_CONTINUATION",
        },
        "price": {"entry_reference": 100.0},
        "risk": {"invalidation": 95.0},
        "market": {
            "availability": (
                "AVAILABLE_CAUSAL_SOURCE_JOIN"
                if embedded
                else "NOT_AVAILABLE_EXACT_JOIN"
            ),
            "source_identity_type": source_type,
            "source_identity": source_id,
            "btc_regime": {"value": "NEUTRAL"},
            "usdt_d_regime": {"value": "FALLING"},
            "relative_strength": {"value": "STRONGER_THAN_BTC"},
            "macro_regime": {"value": "BTC_NEUTRAL_USDTD_FALLING"},
            "join_semantics": (
                "EMBEDDED_PRE_FREEZE_CAUSAL_CONTEXT"
                if embedded
                else "NO_RETROSPECTIVE_FALLBACK"
            ),
        },
        "targets": [
            {
                "level": 1,
                "label": "TP1",
                "price": 104.0,
                "return_pct": 4.0,
                "kind": "CANONICAL",
                "source": "CANONICAL_TP1",
            },
            {
                "level": 2,
                "label": "TP2",
                "price": 110.0,
                "return_pct": 10.0,
                "kind": "RESEARCH_EXTENSION",
                "source": "RESEARCH_EXTENSION",
            },
            {
                "level": 3,
                "label": "TP3",
                "price": 120.0,
                "return_pct": 20.0,
                "kind": "RESEARCH_EXTENSION",
                "source": "RESEARCH_EXTENSION",
            },
        ],
        "source_decision": {
            "snapshot": {
                "decision_context": context,
            }
        },
        "provenance": {
            "outcome_sources_read": False,
            "lifecycle_source_read": False,
            "p2_sources_read": False,
            "packet_sha256": "0" * 64,
        },
    }


def update_fixture():
    return {
        "packet_version": "SOP_ANALYSIS_PACKET_V1_1",
        "schema_version": "1.1.0",
        "packet_class": "UPDATE_PACKET",
        "identity": {"signal_id": "MSP-1", "symbol": "TESTUSDT"},
        "monitoring": {
            "observed_at": "2026-09-20T18:07:00Z",
            "current_price": {"value": 111.0},
            "high_since_signal": {"value": 112.0},
            "low_since_signal": {"value": 99.0},
            "mfe_pct": {"value": 12.0},
            "mae_pct": {"value": -1.0},
            "tp_reached": ["TP1", "TP2"],
            "invalidation_hit": False,
            "lifecycle": "TP2_HIT",
        },
        "provenance": {
            "can_feed_decision_packet": False,
            "p2_sources_read": False,
        },
    }


def lifecycle_fixture():
    return {
        "signal_id": "MSP-1",
        "state": "TP2_HIT",
        "observed_at": "2026-09-20T18:07:00Z",
        "highest_tp_hit": 2,
        "first_hit_at": {
            "TP1": "2026-09-19T18:35:00Z",
            "TP2": "2026-09-20T18:07:00Z",
        },
        "invalid_at": None,
    }


def test_detection_identity_parity():
    result = normalize_decision_packet(decision_fixture(strategy="MACRO_SCALP_V1"))
    assert result["market"]["source_identity_type"] == "detection_id"
    assert result["market"]["source_identity"] == "DET-1"


def test_generation_identity_parity():
    result = normalize_decision_packet(decision_fixture())
    assert result["market"]["source_identity_type"] == "generation_id"
    assert result["market"]["source_identity"] == "SG-1"


def test_embedded_continuation_context_parity():
    result = normalize_decision_packet(decision_fixture())
    assert result["market"]["availability"] == AVAILABLE_CAUSAL
    assert result["market"]["context_model"] == "SPOT_V4_CAUSAL_MARKET_CONTEXT_V1"
    assert result["market"]["context_schema_version"] == "1.0.0"


def test_legacy_continuation_stays_not_available():
    result = normalize_decision_packet(decision_fixture(embedded=False))
    assert result["market"]["availability"] == NOT_AVAILABLE_CAUSAL
    assert result["market"]["join_semantics"] == "NO_RETROSPECTIVE_FALLBACK"


def test_no_retrospective_join():
    row = decision_fixture()
    row["source_decision"]["snapshot"]["decision_context"]["market_context"][
        "retrospective_join"
    ] = True
    with pytest.raises(ValueError, match="RETROSPECTIVE_JOIN_FORBIDDEN"):
        normalize_decision_packet(row)


def test_future_source_rejected():
    row = decision_fixture()
    row["source_decision"]["snapshot"]["decision_context"]["market_context"][
        "future_source_read"
    ] = True
    with pytest.raises(ValueError, match="FUTURE_SOURCE_READ_FORBIDDEN"):
        normalize_decision_packet(row)


@pytest.mark.parametrize(
    "field,error",
    [
        ("lifecycle_source_read", "LIFECYCLE_SOURCE_READ_FORBIDDEN"),
        ("outcome_sources_read", "OUTCOME_SOURCE_READ_FORBIDDEN"),
        ("p2_sources_read", "P2_SOURCE_READ_FORBIDDEN"),
    ],
)
def test_decision_forbidden_sources(field, error):
    row = decision_fixture()
    row["provenance"][field] = True
    with pytest.raises(ValueError, match=error):
        normalize_decision_packet(row)


def test_target_price_return_kind_source_parity():
    source = decision_fixture()
    result = normalize_decision_packet(source)
    assert result["targets"] == source["targets"]


def test_decision_packet_reproducible():
    source = decision_fixture()
    one = normalize_decision_packet(source)
    two = normalize_decision_packet(source)
    assert one["provenance"]["packet_sha256"] == two["provenance"]["packet_sha256"]


def test_update_target_hits_normalization_and_utc():
    decision = normalize_decision_packet(decision_fixture())
    update = normalize_update_packet(
        update_fixture(),
        decision_packet=decision,
        lifecycle_signal=lifecycle_fixture(),
    )
    rows = update["monitoring"]["target_hits"]
    assert rows[0] == {
        "level": 1,
        "label": "TP1",
        "price": 104.0,
        "return_pct": 4.0,
        "hit": True,
        "hit_at": "2026-09-19T18:35:00Z",
    }
    assert rows[1]["hit_at"] == "2026-09-20T18:07:00Z"
    assert update["monitoring"]["highest_tp_hit"] == 2


def test_update_cannot_feed_decision():
    decision = normalize_decision_packet(decision_fixture())
    update = normalize_update_packet(
        update_fixture(),
        decision_packet=decision,
        lifecycle_signal=lifecycle_fixture(),
    )
    assert_update_cannot_feed_decision(update)
    update["provenance"]["can_feed_decision_packet"] = True
    with pytest.raises(ValueError, match="UPDATE_FEEDBACK_FORBIDDEN"):
        assert_update_cannot_feed_decision(update)


def test_telegram_single_message_lifecycle_and_topics():
    assert lifecycle_delivery_action(existing_message_id=None) == "SEND_ENTRY_ONCE"
    assert lifecycle_delivery_action(existing_message_id=123) == "EDIT_SAME_MESSAGE"
    assert "🔥 SIAP ENTRY" in TOPICS
    assert "📈 UPDATE" not in TOPICS
    assert "📕 CLOSED" not in TOPICS


def test_telegram_same_day_and_cross_day_wib():
    entry = "2026-09-19T18:00:00Z"  # 20 Sep 01:00 WIB
    same = "2026-09-19T18:35:00Z"
    cross = "2026-09-20T18:07:00Z"  # 21 Sep 01:07 WIB
    assert render_event_time(same, entry_at=entry) == "01:35:00 WIB"
    assert render_event_time(cross, entry_at=entry) == "21 Sep 2026 01:07:00 WIB"


def test_telegram_target_return_and_hit_time_parity():
    decision = normalize_decision_packet(decision_fixture())
    update = normalize_update_packet(
        update_fixture(),
        decision_packet=decision,
        lifecycle_signal=lifecycle_fixture(),
    )
    text = render_ready_lifecycle(decision, update)
    assert "TP1: <code>104</code> (+4.00%) ✅ 01:35:00 WIB" in text
    assert "TP2: <code>110</code> (+10.00%) ✅ 21 Sep 2026 01:07:00 WIB" in text
    assert "🔥 UPDATE SIGNAL" not in text
    assert_no_deprecated_public_topic(text)


def test_telegram_market_context_remains_internal_when_ready_card_is_compact():
    new_decision = normalize_decision_packet(decision_fixture())
    ready = render_ready_lifecycle(new_decision)
    assert "BTC    :" not in ready
    assert "USDT.D :" not in ready
    assert market_lines(new_decision) == [
        "Market",
        "BTC    : NEUTRAL",
        "USDT.D : FALLING",
        "RS     : STRONG",
    ]
    legacy_decision = normalize_decision_packet(decision_fixture(embedded=False))
    assert market_lines(legacy_decision) == [
        "Market",
        "⚠️ Exact causal context unavailable",
    ]


def test_public_episode_first_publication_wins():
    incoming = {
        "signal_id": "MSP-NEW",
        "symbol": "TESTUSDT",
        "decision_at": "2026-09-19T18:10:00Z",
    }
    signals = {
        "MSP-OLD": {
            "signal_id": "MSP-OLD",
            "symbol": "TESTUSDT",
            "decision_at": "2026-09-19T18:00:00Z",
            "invalid_at": None,
        }
    }
    mappings = {
        "MSP-OLD": {
            "entry_message_id": 100,
            "public_entry_owner_signal_id": "MSP-OLD",
            "public_episode_key": "TESTUSDT|LONG|100",
        }
    }
    owner = select_entry_owner(
        incoming=incoming, signals_by_id=signals, mapping_payload=mappings
    )
    assert owner is not None
    assert owner[0] == "MSP-OLD"


def _pair(signal_id, highest=0, invalid=False, closed=False, lane="FAST"):
    d = normalize_decision_packet(decision_fixture())
    d["identity"]["signal_id"] = signal_id
    d["state"]["lane"] = lane
    d["provenance"]["packet_sha256"] = signal_id
    base_update = update_fixture()
    base_update["identity"] = {"signal_id": signal_id, "symbol": "TESTUSDT"}
    base_update["monitoring"]["tp_reached"] = [
        f"TP{i}" for i in range(1, highest + 1)
    ]
    base_update["monitoring"]["invalidation_hit"] = invalid
    base_update["monitoring"]["lifecycle"] = (
        "INVALID" if invalid else "TARGETS_REACHED" if closed else "OPEN"
    )
    u = normalize_update_packet(
        base_update,
        decision_packet=d,
        lifecycle_signal={
            "signal_id": signal_id,
            "state": "INVALID" if invalid else "TARGETS_REACHED" if closed else "OPEN",
            "observed_at": "2026-09-20T18:07:00Z",
            "highest_tp_hit": highest,
            "first_hit_at": {
                f"TP{i}": f"2026-09-{19+i:02d}T18:00:00Z"
                for i in range(1, highest + 1)
            },
            "invalid_at": "2026-09-20T18:07:00Z" if invalid else None,
        },
    )
    return d, u


def test_report_no_double_count_and_arithmetic():
    pairs = [
        _pair("S1", highest=3, closed=True),
        _pair("S2", highest=1, closed=True),
        _pair("S3", invalid=True),
        _pair("S4", highest=2, closed=False),
    ]
    report = aggregate(pairs, cadence="DAILY")
    assert report["counts"]["total_signals"] == 4
    assert report["counts"]["open"] + report["counts"]["closed"] == 4
    assert report["tp_cumulative_reach"]["TP1"] == 3
    assert report["tp_cumulative_reach"]["TP2"] == 2
    assert report["tp_cumulative_reach"]["TP3"] == 1
    assert report["highest_target_distribution"]["TP3"] == 1
    assert sum(report["highest_target_distribution"].values()) == 4
    # S1 +20, S2 +4, S3 -5, S4 +10 = +29; each signal contributes once.
    assert report["performance"]["net_signal_performance_pct"] == pytest.approx(29.0)
    assert report["performance"]["contribution_count"] == 4
    assert report["performance"]["realized_paper_pnl"] is None


@pytest.mark.parametrize("cadence,title", [
    ("DAILY", "📊 LAPORAN HARIAN"),
    ("WEEKLY", "📊 LAPORAN MINGGUAN"),
    ("MONTHLY", "📊 LAPORAN BULANAN"),
])
def test_report_cadence_and_single_topic(cadence, title):
    report = aggregate([_pair("S1", highest=1, closed=True)], cadence=cadence)
    text = render_report_telegram(report)
    assert text.startswith(title)
    assert "Net Signal Performance:" in text
    assert "realized paper PnL" in text


def test_major_mover_is_internal_not_public_topic():
    assert public_topic_for_event("MAJOR_MOVER_CANDIDATE") is None
    assert public_topic_for_event("READY") == "🔥 SIAP ENTRY"


def test_cross_contract_ready_tp_invalid_single_message_flow():
    decision = normalize_decision_packet(decision_fixture())
    ready_text = render_ready_lifecycle(decision)
    assert lifecycle_delivery_action(existing_message_id=None) == "SEND_ENTRY_ONCE"
    assert "Status: <b>✅ READY</b>" in ready_text

    tp1_signal = {
        "signal_id": "MSP-1",
        "state": "TP1_HIT",
        "observed_at": "2026-09-19T18:35:00Z",
        "highest_tp_hit": 1,
        "first_hit_at": {"TP1": "2026-09-19T18:35:00Z"},
        "invalid_at": None,
    }
    base = update_fixture()
    base["monitoring"]["tp_reached"] = ["TP1"]
    update = normalize_update_packet(
        base, decision_packet=decision, lifecycle_signal=tp1_signal
    )
    tp_text = render_ready_lifecycle(decision, update)
    assert lifecycle_delivery_action(existing_message_id=100) == "EDIT_SAME_MESSAGE"
    assert "TP1: <code>104</code> (+4.00%) ✅ 01:35:00 WIB" in tp_text
    assert "🔥 UPDATE SIGNAL" not in tp_text

    invalid_signal = {
        **tp1_signal,
        "state": "INVALID",
        "invalid_at": "2026-09-20T18:07:00Z",
    }
    invalid = normalize_update_packet(
        base, decision_packet=decision, lifecycle_signal=invalid_signal
    )
    invalid_text = render_ready_lifecycle(decision, invalid)
    assert lifecycle_delivery_action(existing_message_id=100) == "EDIT_SAME_MESSAGE"
    assert "Status: <b>❌ INVALID / CLOSED</b>" in invalid_text
    assert "🔥 UPDATE SIGNAL" not in invalid_text

    report = aggregate([(decision, invalid)], cadence="DAILY")
    assert report["counts"]["total_signals"] == 1
    assert report["performance"]["contribution_count"] == 1
