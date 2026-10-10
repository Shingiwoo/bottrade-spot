from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from screener_v33.spot_v4.multi_strategy_paper import (
    STRATEGY_EXECUTION_POLICIES,
    SignalStore,
    TelegramMessageStore,
    adapt_continuation_ready,
    adapt_macro_scalp,
    apply_1m_bar,
    apply_fill,
    build_frozen_signal,
    build_macro_scalp_execution_plan,
    current_observer_price,
    format_telegram_lifecycle,
    telegram_send_or_edit,
)


NOW = datetime(2026, 9, 2, 1, 0, tzinfo=UTC)


def test_current_observer_price_accepts_actual_early_entry_current_schema():
    row = {
        "current_price": 145.93,
        "last_settled_at": (NOW - timedelta(seconds=20)).isoformat(),
        "last_kline_open_ms": int((NOW - timedelta(minutes=1)).timestamp() * 1000),
    }
    assert current_observer_price(row, now=NOW, max_age_seconds=300) == 145.93


def test_current_observer_price_accepts_fresh_last_kline_fallback():
    row = {
        "current_price": 1.25,
        "last_kline_open_ms": int((NOW - timedelta(seconds=45)).timestamp() * 1000),
    }
    assert current_observer_price(row, now=NOW, max_age_seconds=300) == 1.25


def test_current_observer_price_keeps_stale_gate_strict():
    row = {
        "current_price": 1.25,
        "last_settled_at": (NOW - timedelta(seconds=301)).isoformat(),
    }
    with pytest.raises(ValueError, match="CURRENT_OBSERVER_PRICE_STALE"):
        current_observer_price(row, now=NOW, max_age_seconds=300)


def continuation(symbol: str = "TESTUSDT"):
    return adapt_continuation_ready(
        {
            "model": "SPOT_V4_RC1_PAPER_REARM_OWNER_V1",
            "state": "V4_SHADOW_READY",
            "symbol": symbol,
            "generation_id": "GEN-1",
            "ready_at": NOW.isoformat(),
            "entry_reference": 100.0,
            "invalid_below": 95.0,
            "tp1": 110.0,
            "targets": [
                {"price": 110.0, "source": "CANONICAL_TP1"},
                {"price": 120.0, "source": "STRUCTURAL"},
            ],
        }
    )


def target_builder(record):
    canonical = record["canonical_signal"]
    tp1 = canonical["targets"][0]["price"]
    return {
        "model": "SPOT_DYNAMIC_TARGET_LADDER_V1",
        "valid": True,
        "targets": [
            {"price": tp1, "source": "MACRO_SCALP_CANONICAL_TP1"},
            {"price": 116.0, "source": "STRUCTURAL_1H"},
            {"price": 130.0, "source": "RESEARCH_EXTENSION", "kind": "RESEARCH_EXTENSION"},
        ],
    }


def macro(symbol: str = "TESTUSDT"):
    return adapt_macro_scalp(
        early_registration={
            "symbol": symbol,
            "detection_id": "DET-1",
            "detection_executable_fill_price": 91.0,
            "detection_executable_fill_at": (NOW - timedelta(minutes=20)).isoformat(),
        },
        macro_context={
            "detection_id": "DET-1",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        },
        geometry={
            "model": "CAUSAL_STRUCTURAL_GEOMETRY_V1",
            "state": "MACRO_SCALP_POLICY_READY",
            "plan": {
                "state": "MACRO_SCALP_POLICY_READY",
                "entry_reference": 100.0,
                "invalid_below": 96.0,
                "tp1": 108.0,
                "policy_id": "MACRO_SCALP_QUALIFICATION_INVALIDATION_V2",
                "policy_version": "2.0.0",
            },
            "support_resistance": {},
            "smc": {
                "internal_execution": {
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_choch": {
                        "event_at": (NOW - timedelta(minutes=30)).isoformat(),
                        "direction": "BULLISH", "kind": "CHOCH",
                        "close": 96.0, "level": 95.5,
                    },
                    "bullish_bos_after_choch": {
                        "event_at": (NOW - timedelta(minutes=20)).isoformat(),
                        "direction": "BULLISH", "kind": "BOS",
                        "close": 98.0, "level": 97.0,
                    },
                },
                "setup_structure": {
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_choch": {
                        "event_at": (NOW - timedelta(hours=2)).isoformat(),
                        "direction": "BULLISH", "kind": "CHOCH",
                        "close": 95.0, "level": 94.0,
                    },
                    "bullish_bos_after_choch": {
                        "event_at": (NOW - timedelta(hours=1)).isoformat(),
                        "direction": "BULLISH", "kind": "BOS",
                        "close": 97.0, "level": 96.0,
                    },
                },
            },
        },
        decision_at=NOW,
        target_builder=target_builder,
        price_tick_size="0.01",
    )


def macro_scalp_geometry(
    *,
    room_pct=2.5,
    risk_pct=0.5,
    chase_pct=0.5,
    smc_pass=False,
    inside=False,
    setup_sequence=True,
    setup_bos_level=None,
):
    entry = 100.0

    invalid = entry * (
        1.0 - risk_pct / 100.0
    )

    resistance = (
        None
        if room_pct is None
        else {
            "direction": "RESISTANCE",
            "bottom": entry * (
                1.0 + room_pct / 100.0
            ),
            "top": entry * (
                1.0
                + (room_pct + 0.3)
                / 100.0
            ),
            "timeframe": "15m",
            "strength_score": 20.0,
        }
    )

    return {
        "entry": entry,

        "fresh_structural_invalid":
            invalid,

        "fresh_local_chase_pct":
            chase_pct,

        "support_resistance": {
            "structural_invalid":
                invalid,

            "nearest_resistance":
                resistance,

            "nearest_resistance_room_pct":
                room_pct,

            "inside_active_resistance":
                inside,

            "support_maturity_gate_pass":
                True,
        },

        "smc_direction_pass":
            smc_pass,

        "smc": {
            "setup_structure": ({
                "fresh_bullish_choch_then_bos": True,
                "bullish_choch": {"level": invalid * 0.99},
                "bullish_bos_after_choch": {
                    "level": (setup_bos_level if setup_bos_level is not None else invalid)
                },
            } if setup_sequence else {
                "fresh_bullish_choch_then_bos": False,
                "bullish_choch": None,
                "bullish_bos_after_choch": None,
            }),
        },

        "trigger_frame_freshness":
            {"passed": True},

        "setup_frame_freshness":
            {"passed": True},

        "market_guard_pass":
            True,
    }


def test_macro_scalp_policy_uses_four_percent_tp1_with_observational_room():
    plan = build_macro_scalp_execution_plan(
        macro_scalp_geometry(
            room_pct=2.5,
            risk_pct=0.5,
            smc_pass=False,
        )
    )

    # TP1 minimum is 4%, while finite resistance distance is observational.
    assert (
        plan["state"]
        == "MACRO_SCALP_POLICY_READY"
    )

    assert (
        plan["required_tp1_edge_pct"]
        == pytest.approx(4.0)
    )
    assert plan["room_distance_hard_gate"] is False
    assert plan["room_pass"] is True

    assert (
        plan["room_available_pct"]
        == pytest.approx(2.5)
    )

    assert plan["room_required_pct"] is None

    assert plan["tp1"] == pytest.approx(
        104.0
    )

    assert plan["rr_tp1"] == pytest.approx(
        8.0
    )

    # SMC is deliberately not a hard gate.
    assert (
        plan["smc_direction_pass"]
        is False
    )

    assert (
        plan["smc_role"]
        == "QUALITY_OVERLAY_NOT_HARD_GATE"
    )

    assert (
        plan[
            "global_snr_room_gate_used_for_admission"
        ]
        is False
    )


def test_macro_scalp_policy_does_not_block_finite_room_below_tp1():
    plan = build_macro_scalp_execution_plan(
        macro_scalp_geometry(
            room_pct=1.5,
            risk_pct=0.5,
        )
    )

    assert (
        plan["state"]
        == "MACRO_SCALP_POLICY_READY"
    )
    assert plan["nearest_resistance_before_tp1"] is True
    assert plan["room_distance_hard_gate"] is False

    assert (
        "SCALP_ROOM_BELOW_REQUIRED_TP1"
        not in plan["failures"]
    )

    assert (
        "ROOM_NOT_OPEN"
        not in plan["failures"]
    )


def test_macro_scalp_policy_has_own_risk_and_chase_caps():
    plan = build_macro_scalp_execution_plan(
        macro_scalp_geometry(
            room_pct=8.0,
            risk_pct=2.5,
            chase_pct=1.6,
        )
    )

    assert (
        "SCALP_RISK_CAP_EXCEEDED"
        in plan["failures"]
    )

    assert (
        "SCALP_REQUIRED_TP1_ABOVE_CAP"
        in plan["failures"]
    )

    assert (
        "SCALP_LOCAL_CHASE_EXCEEDED"
        in plan["failures"]
    )


def test_macro_scalp_no_active_resistance_is_open_room():
    plan = build_macro_scalp_execution_plan(
        macro_scalp_geometry(
            room_pct=None,
            risk_pct=0.75,
            chase_pct=0.3,
        )
    )

    assert (
        plan["state"]
        == "MACRO_SCALP_POLICY_READY"
    )

    assert (
        plan["active_resistance_present"]
        is False
    )

    assert plan["room_pass"] is True


def test_ctsi_fixture_blocks_ready_when_causal_structure_provenance_is_missing():
    geometry = macro_scalp_geometry(
        room_pct=8.0,
        risk_pct=0.5652,
        setup_sequence=False,
    )
    geometry["entry"] = 0.02477
    geometry["fresh_structural_invalid"] = 0.02463
    geometry["support_resistance"]["structural_invalid"] = 0.02463

    plan = build_macro_scalp_execution_plan(geometry)

    assert plan["state"] == "MACRO_SCALP_POLICY_BLOCKED"
    assert "SCALP_SETUP_STRUCTURE_SEQUENCE_REQUIRED" in plan["failures"]
    assert plan["local_execution_invalid_below"] == pytest.approx(0.02463)


def test_lsk_fixture_uses_15m_bos_thesis_anchor_and_blocks_false_tiny_risk():
    geometry = macro_scalp_geometry(
        room_pct=8.0,
        risk_pct=0.4084,
        setup_sequence=True,
        setup_bos_level=0.1044,
    )
    geometry["entry"] = 0.109
    geometry["fresh_structural_invalid"] = 0.1085548
    geometry["support_resistance"]["structural_invalid"] = 0.1085548
    geometry["smc"]["setup_structure"]["bullish_bos_after_choch"]["level"] = 0.1044

    plan = build_macro_scalp_execution_plan(geometry)

    assert plan["local_execution_invalid_below"] == pytest.approx(0.1085548)
    assert plan["setup_bos_thesis_anchor"] == pytest.approx(0.1044)
    assert plan["invalid_below"] == pytest.approx(0.1044)
    assert plan["risk_pct"] == pytest.approx((0.109 - 0.1044) / 0.109 * 100.0, rel=1e-6)
    assert "SCALP_RISK_CAP_EXCEEDED" in plan["failures"]
    assert plan["state"] == "MACRO_SCALP_POLICY_BLOCKED"


def test_macro_adapter_rejects_incomplete_structure_provenance_defense_in_depth():
    kwargs = {
        "early_registration": {"symbol": "CTSIUSDT", "detection_id": "DET-CTSI"},
        "macro_context": {
            "detection_id": "DET-CTSI",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        },
        "geometry": {
            "model": "CAUSAL_STRUCTURAL_GEOMETRY_V1",
            "state": "MACRO_SCALP_POLICY_READY",
            "plan": {
                "state": "MACRO_SCALP_POLICY_READY",
                "entry_reference": 0.02477,
                "invalid_below": 0.02463,
                "tp1": 0.02526,
            },
            "support_resistance": {},
            "smc": {},
        },
        "decision_at": NOW,
        "target_builder": lambda record: {
            "model": "TEST", "valid": True,
            "targets": [{"price": 0.02526, "source": "TEST"}],
        },
        "price_tick_size": "0.00001",
    }
    with pytest.raises(ValueError, match="MACRO_STRUCTURE_PROVENANCE_INCOMPLETE"):
        adapt_macro_scalp(**kwargs)


def test_continuation_four_percent_room_remains_unchanged():
    from screener_v33.config import CONFIG

    assert (
        CONFIG[
            "SNR_MIN_ROOM_TO_RESISTANCE_PCT"
        ]
        == 4.0
    )

    assert (
        CONFIG[
            "MAIN_CONTINUATION_ROOM_MIN_PCT"
        ]
        == 4.0
    )

    policy = (
        STRATEGY_EXECUTION_POLICIES[
            "MACRO_SCALP_V1"
        ]
    )

    assert (
        policy["min_tp1_edge_pct"]
        == 4.0
    )

    assert (
        policy["max_risk_pct"]
        == 2.0
    )

    assert (
        policy["max_chase_pct"]
        == 1.5
    )


def test_continuation_adapter_is_strategy_only_and_preserves_geometry():
    row = {
        "state": "V4_SHADOW_READY",
        "symbol": "ABCUSDT",
        "generation_id": "G-ABC",
        "ready_at": NOW.isoformat(),
        "entry_reference": 1.0,
        "invalid_below": 0.95,
        "tp1": 1.1,
        "targets": [{"price": 1.1}, {"price": 1.2}],
        "risk_gate": "UNCHANGED",
        "room_gate": "UNCHANGED",
        "smc_gate": "UNCHANGED",
        "anti_chase": "UNCHANGED",
    }
    before = deepcopy(row)
    signal = adapt_continuation_ready(row)
    assert row == before
    assert signal["strategy_id"] == "CONTINUATION_V4"
    assert signal["entry_reference"] == row["entry_reference"]
    assert signal["invalid_below"] == row["invalid_below"]
    assert signal["targets"][0]["price"] == row["tp1"]
    assert signal["provenance"]["qualification_behavior_changed"] is False


def test_same_symbol_different_strategy_coexists_and_dedup_is_strategy_aware(tmp_path):
    store = SignalStore(tmp_path)
    a, created_a = store.freeze(continuation())
    b, created_b = store.freeze(macro())
    assert created_a and created_b
    assert a["symbol"] == b["symbol"]
    assert a["signal_id"] != b["signal_id"]
    assert a["strategy_signal_key"] != b["strategy_signal_key"]
    duplicate, created_duplicate = SignalStore(tmp_path).freeze(continuation())
    assert created_duplicate is False
    assert duplicate["signal_id"] == a["signal_id"]


def test_macro_requires_exact_detection_join_and_admitted_regime():
    kwargs = {
        "early_registration": {"symbol": "XUSDT", "detection_id": "DET-A"},
        "macro_context": {
            "detection_id": "DET-B",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        },
        "geometry": {
            "state": "READY",
            "entry_reference": 10,
            "invalid_below": 9,
            "tp1": 12,
        },
        "decision_at": NOW,
        "target_builder": target_builder,
        "price_tick_size": "0.01",
    }
    with pytest.raises(ValueError, match="EXACT_DETECTION_ID"):
        adapt_macro_scalp(**kwargs)
    kwargs["macro_context"] = {
        "detection_id": "DET-A",
        "macro_regime": "BTC_STRONG_USDTD_FALLING",
    }
    with pytest.raises(ValueError, match="REGIME_NOT_ADMITTED"):
        adapt_macro_scalp(**kwargs)


def test_macro_uses_causal_geometry_and_does_not_backdate_research_fill():
    signal = macro()
    assert signal["entry_reference"] == 100.0
    assert signal["invalid_below"] == 96.0
    assert signal["targets"][0]["price"] == 108.0
    assert signal["fill_at"] is None
    assert signal["provenance"]["detection_reference_fill_price"] == 91.0
    assert signal["provenance"]["detection_reference_is_paper_fill"] is False


def test_fill_cannot_be_backdated():
    with pytest.raises(ValueError, match="BACKDATED"):
        apply_fill(
            macro(),
            price=100,
            filled_at=NOW - timedelta(seconds=1),
            model="TEST",
        )


def test_first_forward_bar_fills_but_cannot_score_outcome():
    signal = macro()
    filled = apply_1m_bar(
        signal,
        {
            "open_time": NOW.isoformat(),
            "open": 101.0,
            "high": 140.0,
            "low": 90.0,
        },
    )
    assert filled["fill_price"] == 101.0
    assert filled["state"] == "OPEN"
    assert filled["highest_tp_hit"] == 0
    assert filled["invalid_at"] is None
    assert filled["mfe_pct"] is None
    assert filled["mae_pct"] is None


def test_tp_first_hit_times_highest_tp_and_mfe_mae():
    signal = apply_fill(macro(), price=100, filled_at=NOW, model="TEST")
    one = apply_1m_bar(
        signal,
        {
            "open_time": (NOW + timedelta(minutes=1)).isoformat(),
            "open": 100,
            "high": 117,
            "low": 98,
            "close": 111,
        },
    )
    assert one["state"] == "TP2_HIT"
    assert one["highest_tp_hit"] == 2
    assert one["first_hit_at"]["TP1"] is not None
    assert one["first_hit_at"]["TP2"] == one["first_hit_at"]["TP1"]
    assert one["first_hit_at"]["TP3"] is None
    assert one["mfe_pct"] == pytest.approx(17.0)
    assert one["mae_pct"] == pytest.approx(-2.0)
    two = apply_1m_bar(
        one,
        {
            "open_time": (NOW + timedelta(minutes=2)).isoformat(),
            "open": 117,
            "high": 131,
            "low": 110,
            "close": 125,
        },
    )
    assert two["state"] == "TARGETS_REACHED"
    assert two["highest_tp_hit"] == 3
    assert two["first_hit_at"]["TP1"] == one["first_hit_at"]["TP1"]


def test_same_bar_target_and_invalid_resolves_conservatively():
    signal = apply_fill(macro(), price=100, filled_at=NOW, model="TEST")
    settled = apply_1m_bar(
        signal,
        {
            "open_time": (NOW + timedelta(minutes=1)).isoformat(),
            "open": 100,
            "high": 120,
            "low": 95,
            "close": 100,
        },
    )
    assert settled["state"] == "INVALID"
    assert settled["highest_tp_hit"] == 0
    assert all(value is None for value in settled["first_hit_at"].values())
    assert settled["same_bar_ambiguity"]["resolution"] == "CONSERVATIVE_INVALID_FIRST"


def test_targets_are_immutable_across_restart(tmp_path):
    store = SignalStore(tmp_path)
    frozen, _ = store.freeze(macro())
    updated = apply_fill(frozen, price=100, filled_at=NOW, model="TEST")
    SignalStore(tmp_path).save_lifecycle(updated)
    mutated = deepcopy(updated)
    mutated["targets"][0]["price"] = 999
    with pytest.raises(RuntimeError, match="TARGET_MUTATION"):
        SignalStore(tmp_path).save_lifecycle(mutated)


class Response:
    def __init__(self, body, *, ok=True):
        self._body = body
        self.ok = ok
        self.content = True

    def json(self):
        return self._body


def test_telegram_sends_once_then_edits_same_message_after_restart(tmp_path):
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        if url.endswith("sendMessage"):
            return Response({"ok": True, "result": {"message_id": 42}})
        return Response({"ok": True, "result": {"message_id": 42}})

    path = tmp_path / "telegram_messages.json"
    first = telegram_send_or_edit(
        signal=macro(),
        mapping_store=TelegramMessageStore(path),
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post,
        rendered_at=NOW,
    )
    assert first == {"action": "sendMessage", "message_id": 42}
    second = telegram_send_or_edit(
        signal=macro(),
        mapping_store=TelegramMessageStore(path),
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post,
        rendered_at=NOW,
    )
    assert second["action"] == "editMessageText"
    assert second["message_id"] == 42
    assert calls[0][0].endswith("sendMessage")
    assert calls[1][0].endswith("editMessageText")
    assert calls[0][1]["json"]["message_thread_id"] == 7
    assert "message_thread_id" not in calls[1][1]["json"]


def test_telegram_message_not_modified_is_harmless(tmp_path):
    mapping = TelegramMessageStore(tmp_path / "mapping.json")
    mapping.put(signal_id=macro()["signal_id"], chat_id="chat", message_id=9, thread_id=7)

    def post(url, **kwargs):
        return Response(
            {"ok": False, "description": "Bad Request: message is not modified"},
            ok=False,
        )

    result = telegram_send_or_edit(
        signal=macro(),
        mapping_store=mapping,
        token="token",
        chat_id="chat",
        thread_id=7,
        post=post,
        rendered_at=NOW,
    )
    assert result["not_modified"] is True
    assert result["action"] == "editMessageText"


def test_telegram_timestamp_rule_within_and_after_24_hours():
    signal = apply_fill(macro(), price=100, filled_at=NOW, model="TEST")
    signal["first_hit_at"]["TP1"] = (NOW + timedelta(hours=1)).isoformat()
    within = format_telegram_lifecycle(signal, rendered_at=NOW + timedelta(hours=2))
    after = format_telegram_lifecycle(signal, rendered_at=NOW + timedelta(hours=25))
    assert "TP1: 108.0 ✅ 09:00 WIB" in within
    assert "02-09-2026" not in within
    assert "TP1: 108.0 ✅ 02-09-2026 09:00 WIB" in after


def test_shadow_strategy_cannot_enter_common_paper():
    with pytest.raises(ValueError, match="NOT_ADMITTED"):
        build_frozen_signal(
            strategy_id="EARLY_ENTRY_V1",
            strategy_version="1",
            symbol="XUSDT",
            source_identity_type="detection_id",
            source_identity="DET-X",
            decision_at=NOW,
            entry_reference=100,
            invalid_below=95,
            targets=[{"price": 110}],
            canonical_tp1=110,
            entry_model="TEST",
        )


def test_runtime_consumer_does_not_create_duplicate_macro_collectors():
    source = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_multi_strategy_paper_v1.py"
    ).read_text(encoding="utf-8")
    assert "CoinGecko" not in source
    assert "CoinPaprika" not in source
    assert "BTCUSDT" not in source
    assert "USDTD" not in source
    assert 'early_root / "registrations"' in source
    assert 'early_root / "current"' in source
    assert "macro_contexts" in source


def test_runtime_keeps_forward_only_cutover_and_no_historical_backfill():
    source = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_multi_strategy_paper_v1.py"
    ).read_text(encoding="utf-8")
    assert '"historical_backfill": False' in source
    assert "event_at < cutover" in source
    assert "FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_STRATEGY_DECISION" in (
        Path(__file__).resolve().parents[1]
        / "screener_v33"
        / "spot_v4"
        / "multi_strategy_paper.py"
    ).read_text(encoding="utf-8")


def test_runtime_macro_scalp_policy_block_is_expected_rejection(
    tmp_path,
    monkeypatch,
):
    import importlib.util
    import sys

    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_multi_strategy_paper_v1.py"
    )

    name = (
        "spot_v4_multi_strategy_"
        "runtime_policy_test"
    )

    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    assert spec is not None
    assert spec.loader is not None

    runtime = importlib.util.module_from_spec(
        spec
    )

    sys.modules[name] = runtime
    spec.loader.exec_module(runtime)

    detection_id = (
        "DET-MACRO-POLICY-BLOCKED-1"
    )

    registration = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "registered_at": NOW.isoformat(),
    }

    current = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "current_price": 100.0,
        "last_settled_at": NOW.isoformat(),
    }

    macro_context = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "macro_regime":
            "BTC_NEUTRAL_USDTD_FALLING",
    }

    def fake_records(path):
        if path.name == "registrations":
            return {
                detection_id: registration
            }

        if path.name == "current":
            return {
                detection_id: current
            }

        return {
            detection_id: macro_context
        }

    class FakeGeometry:
        def __init__(self, app_root):
            self.client = object()

        def build(self, **kwargs):
            return {
                "model":
                    "TEST_MACRO_SCALP_GEOMETRY",

                "state":
                    "MACRO_SCALP_POLICY_BLOCKED",

                "source_continuation_plan": {
                    "state":
                        "COUNTERFACTUAL_NOT_READY",

                    "failures": [
                        "ROOM_NOT_OPEN",
                        "SMC_DIRECTION_NOT_CONFIRMED",
                    ],
                },

                "plan": {
                    "policy_id":
                        "MACRO_SCALP_QUALIFICATION_INVALIDATION_V2",

                    "state":
                        "MACRO_SCALP_POLICY_BLOCKED",

                    "failures": [
                        "SCALP_ROOM_BELOW_REQUIRED_TP1"
                    ],

                    "risk_pct": 0.5,
                    "max_risk_pct": 2.0,

                    "required_tp1_edge_pct":
                        2.0,

                    "tp1": 102.0,
                    "rr_tp1": 4.0,

                    "room_available_pct":
                        1.5,

                    "room_required_pct":
                        2.0,

                    "room_pass": False,

                    "inside_active_resistance":
                        False,

                    "local_chase_pct_at_trigger":
                        0.5,

                    "local_chase_limit_pct":
                        1.5,

                    "smc_direction_pass":
                        False,

                    "smc_role":
                        "QUALITY_OVERLAY_NOT_HARD_GATE",

                    "market_freshness_pass":
                        True,

                    "market_guard_pass":
                        True,
                },
            }

        def clear_cache(self):
            return None

    monkeypatch.setattr(
        runtime,
        "_records_by_detection_id",
        fake_records,
    )

    monkeypatch.setattr(
        runtime,
        "_continuation_feed",
        lambda explicit: None,
    )

    monkeypatch.setattr(
        runtime,
        "_current_observer_price",
        lambda row, now: 100.0,
    )

    monkeypatch.setattr(
        runtime,
        "CausalGeometry",
        FakeGeometry,
    )

    summary = runtime.run_cycle(
        app_root=tmp_path,
        state_root=tmp_path / "state",
        early_root=tmp_path / "early",
        macro_root=tmp_path / "macro",
        continuation_feed=None,
        observed_at=NOW,
    )

    pipeline = summary[
        "macro_pipeline"
    ]

    assert (
        pipeline[
            "geometry_build_complete"
        ]
        == 1
    )

    assert (
        pipeline[
            "source_continuation_policy_blocked"
        ]
        == 1
    )

    assert (
        pipeline["strategy_policy_ready"]
        == 0
    )

    assert (
        pipeline["strategy_policy_blocked"]
        == 1
    )

    assert (
        pipeline["tp_leader_ready"]
        == 0
    )

    assert (
        summary["macro_policy_failures"]
        == {
            "SCALP_ROOM_BELOW_REQUIRED_TP1":
                1
        }
    )

    assert summary["error_count"] == 0

    sample = summary[
        "macro_plan_samples"
    ][0]

    assert (
        sample[
            "source_continuation_plan_state"
        ]
        == "COUNTERFACTUAL_NOT_READY"
    )

    assert (
        "ROOM_NOT_OPEN"
        in sample[
            "source_continuation_failures"
        ]
    )

    assert (
        sample["failures"]
        == [
            "SCALP_ROOM_BELOW_REQUIRED_TP1"
        ]
    )


def test_runtime_stale_observer_is_expected_rejection_not_operational_error(
    tmp_path,
    monkeypatch,
):
    import importlib.util
    import sys

    script_path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_multi_strategy_paper_v1.py"
    )

    module_name = (
        "spot_v4_multi_strategy_"
        "observer_rejection_test"
    )

    spec = importlib.util.spec_from_file_location(
        module_name,
        script_path,
    )

    assert spec is not None
    assert spec.loader is not None

    runtime = importlib.util.module_from_spec(
        spec
    )

    sys.modules[module_name] = runtime
    spec.loader.exec_module(runtime)

    detection_id = "DET-STALE-OBSERVER"

    registration = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "registered_at": NOW.isoformat(),
    }

    current = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "current_price": 100.0,
        "last_settled_at": (
            NOW - timedelta(seconds=301)
        ).isoformat(),
    }

    macro_context = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "macro_regime":
            "BTC_NEUTRAL_USDTD_FALLING",
    }

    def fake_records(path):
        if path.name == "registrations":
            return {
                detection_id: registration
            }

        if path.name == "current":
            return {
                detection_id: current
            }

        return {
            detection_id: macro_context
        }

    monkeypatch.setattr(
        runtime,
        "_records_by_detection_id",
        fake_records,
    )

    monkeypatch.setattr(
        runtime,
        "_continuation_feed",
        lambda explicit: None,
    )

    # Do not initialize real geometry when there
    # are no admitted fresh candidates.
    class FakeGeometry:
        def __init__(self, app_root):
            self.client = object()

        def clear_cache(self):
            pass

    monkeypatch.setattr(
        runtime,
        "CausalGeometry",
        FakeGeometry,
    )

    summary = runtime.run_cycle(
        app_root=tmp_path,
        state_root=tmp_path / "state",
        early_root=tmp_path / "early",
        macro_root=tmp_path / "macro",
        continuation_feed=None,
        observed_at=NOW,
    )

    pipeline = summary["macro_pipeline"]

    assert pipeline["regime_eligible"] == 1

    assert (
        pipeline["observer_rejected_stale"]
        == 1
    )

    assert (
        pipeline["fresh_observer_price"]
        == 0
    )

    assert (
        pipeline["geometry_build_complete"]
        == 0
    )

    assert summary["error_count"] == 0
    assert summary["errors"] == []

    assert (
        summary["observer_rejection_policy"][
            "CURRENT_OBSERVER_PRICE_STALE"
        ]
        == "EXPECTED_CANDIDATE_REJECTION"
    )


def test_decision_snapshot_is_pre_lifecycle_and_immutable(tmp_path):
    store = SignalStore(tmp_path)
    frozen, created = store.freeze(macro())
    assert created is True

    context = {
        "context_model": "TEST_DECISION_CONTEXT",
        "macro_context": {
            "detection_id": frozen["detection_id"],
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        },
        "strategy_plan": {
            "risk_pct": 1.0,
            "local_chase_pct_at_trigger": 0.5,
        },
    }
    snapshot, snapshot_created = store.freeze_decision_snapshot(
        frozen,
        decision_context=context,
    )
    assert snapshot_created is True
    assert snapshot["immutable"] is True
    assert snapshot["historical_reconstruction"] is False
    assert snapshot["authoritative_ready"] is True
    assert snapshot["ready_source"] == "MULTI_STRATEGY_PAPER"
    assert snapshot["ready_owner_contract"] == "MACRO_SCALP_V1"
    assert snapshot["canonical_ready"] is None
    assert snapshot["causal_signal"]["entry_reference"] == frozen["entry_reference"]
    assert snapshot["causal_signal"]["invalid_below"] == frozen["invalid_below"]
    assert snapshot["causal_signal"]["targets"] == frozen["targets"]
    assert snapshot["causal_signal"]["structure_provenance"] == frozen["structure_provenance"]
    assert snapshot["causal_signal"]["provenance"] == frozen["provenance"]

    for field in (
        "state",
        "observed_at",
        "fill_price",
        "fill_at",
        "paper_fill_model",
        "highest_tp_hit",
        "first_hit_at",
        "invalid_at",
        "mfe_pct",
        "mae_pct",
        "same_bar_ambiguity",
        "telegram_message_id",
    ):
        assert field not in snapshot["causal_signal"]

    filled = apply_fill(frozen, price=100, filled_at=NOW, model="TEST")
    store.save_lifecycle(filled)
    assert store.get_decision(frozen["signal_id"]) == snapshot

    with pytest.raises(ValueError, match="PRISTINE_SIGNAL"):
        store.freeze_decision_snapshot(filled, decision_context=context)


def test_decision_snapshot_dedup_requires_identical_content(tmp_path):
    store = SignalStore(tmp_path)
    frozen, _ = store.freeze(macro())
    first, created = store.freeze_decision_snapshot(
        frozen,
        decision_context={"context_model": "TEST", "value": 1},
    )
    assert created is True

    second, created_again = store.freeze_decision_snapshot(
        frozen,
        decision_context={"context_model": "TEST", "value": 1},
    )
    assert created_again is False
    assert second == first

    with pytest.raises(RuntimeError, match="IMMUTABILITY_VIOLATION"):
        store.freeze_decision_snapshot(
            frozen,
            decision_context={"context_model": "TEST", "value": 2},
        )


def test_decision_snapshot_rejects_post_decision_context(tmp_path):
    store = SignalStore(tmp_path)
    frozen, _ = store.freeze(macro())
    with pytest.raises(ValueError, match="DECISION_CONTEXT_OUTCOME_FIELD"):
        store.freeze_decision_snapshot(
            frozen,
            decision_context={"mfe_pct": 4.2},
        )
