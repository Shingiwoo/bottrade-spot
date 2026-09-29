from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.sonar_entry_decision_v1 import (
    build_decision_snapshot,
    build_fresh_registry,
)
from screener_v33.spot_v4.sonar_forward_validation_v1 import build_forward_snapshot


NOW = datetime(2026, 9, 26, 12, 45, tzinfo=UTC)


def qual_row(status="EARLY_ENTRY_VALID", symbol="AAAUSDT", price=1.0, activity="ACTIVE", motion="FRESH"):
    return {
        "symbol": symbol,
        "qualification_status": status,
        "candidate_stage": "HEALTHY_CONTINUATION",
        "reason_codes": ["TEST"],
        "decision_snapshot": {
            "price_at_decision": price,
            "recent_expansion_high": price * 1.01,
            "drawdown_from_high_pct": -0.99,
            "ema13_15m_acceptance": True,
        },
        "relative_strength": {
            "verdict": "STRONG",
            "rs_slope_1h_pp": 1.0,
            "rs_slope_15m_pp": 0.5,
        },
        "flow": {"pass": True},
        "extension": {"chase": False},
        "support_resistance": {"inside_active_resistance": False},
        "target_feasibility": {"status": "STRUCTURALLY_FEASIBLE"},
        "btc_context": {"verdict": "PASS"},
        "sonar_context": {
            "sonar_state": "IGNITION",
            "activity_state": activity,
            "motion_lane": motion,
            "attention_score": 70,
            "source_class": "MICRO_ONLY",
            "micro_state": "EARLY_ARMED",
        },
    }


def micro(symbol="AAAUSDT", price=1.0, at=NOW):
    return {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "evaluated_at": at.isoformat(),
        "rows": [{"symbol": symbol, "price": price}],
    }


def test_entry_decision_episode_is_stable_until_action_changes():
    q1 = {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "evaluated_at": NOW.isoformat(),
        "rows": [qual_row()],
    }
    snap1, state1, events1 = build_decision_snapshot(q1, evaluated_at=NOW)
    row1 = snap1["rows"][0]
    assert row1["action"] == "DIRECT_ENTRY"
    assert row1["decision_lane"] == "FRESH"
    assert row1["actionable_entry_shadow"] is True
    assert len(events1) == 1

    snap2, state2, events2 = build_decision_snapshot(
        q1, prior_state=state1, evaluated_at=NOW + timedelta(minutes=1)
    )
    row2 = snap2["rows"][0]
    assert row2["decision_id"] == row1["decision_id"]
    assert row2["decision_at"] == row1["decision_at"]
    assert events2 == []

    q3 = {
        "model": q1["model"],
        "evaluated_at": (NOW + timedelta(minutes=2)).isoformat(),
        "rows": [qual_row(status="WAIT_RETEST")],
    }
    snap3, _, events3 = build_decision_snapshot(
        q3, prior_state=state2, evaluated_at=NOW + timedelta(minutes=2)
    )
    assert snap3["rows"][0]["action"] == "WAIT_RETEST"
    assert snap3["rows"][0]["decision_id"] != row1["decision_id"]
    assert len(events3) == 1


def test_second_leg_and_reaccel_mapping():
    q = {
        "rows": [
            qual_row(status="SECOND_LEG_ARMED", symbol="SECONDUSDT", activity="SECOND_LEG"),
            qual_row(status="REACCEL_WATCH", symbol="REACCELUSDT", activity="REACCELERATION", motion="REACCEL"),
        ]
    }
    snap, _, _ = build_decision_snapshot(q, evaluated_at=NOW)
    by_symbol = {r["symbol"]: r for r in snap["rows"]}
    assert by_symbol["SECONDUSDT"]["action"] == "DIRECT_ENTRY"
    assert by_symbol["SECONDUSDT"]["decision_lane"] == "SECOND_LEG"
    assert by_symbol["REACCELUSDT"]["action"] == "WAIT_RETEST"
    assert by_symbol["REACCELUSDT"]["decision_lane"] == "REACCEL"


def test_forward_validation_registers_once_and_resolves_180m():
    q = {"rows": [qual_row(price=1.0)]}
    decisions, _, _ = build_decision_snapshot(q, evaluated_at=NOW)

    snap1, state1, events1 = build_forward_snapshot(
        decisions, micro(price=1.0), evaluated_at=NOW
    )
    assert snap1["summary"]["registered_episodes"] == 1
    assert len(events1) == 1
    assert snap1["summary"]["promotion_status"] == "FORWARD_COLLECTION_ONLY"

    snap2, state2, events2 = build_forward_snapshot(
        decisions,
        micro(price=1.04, at=NOW + timedelta(minutes=60)),
        prior_state=state1,
        evaluated_at=NOW + timedelta(minutes=60),
    )
    assert snap2["summary"]["registered_episodes"] == 1
    assert events2 == []
    reg2 = snap2["registrations"][0]
    assert reg2["first_3pct_at"] is not None
    assert reg2["first_5pct_at"] is None
    assert reg2["milestones"]["60"] is not None

    snap3, _, _ = build_forward_snapshot(
        decisions,
        micro(price=1.06, at=NOW + timedelta(minutes=181)),
        prior_state=state2,
        evaluated_at=NOW + timedelta(minutes=181),
    )
    reg3 = snap3["registrations"][0]
    assert reg3["resolved_180m"] is True
    assert reg3["outcome_plus3"] is True
    assert reg3["outcome_plus5"] is True
    assert reg3["outcome_plus8"] is False
    assert snap3["summary"]["actionable_resolved_180m"] == 1
    assert snap3["summary"]["precision_plus3_180m_pct"] == 100.0
    assert snap3["summary"]["sample_gate"]["pass"] is False
    assert snap3["summary"]["automatic_promotion"] is False


def test_actionable_guard_downgrades_active_resistance():
    row = qual_row()
    row["support_resistance"]["inside_active_resistance"] = True
    q = {"rows": [row]}
    snap, _, _ = build_decision_snapshot(q, evaluated_at=NOW)
    assert snap["rows"][0]["action"] == "WAIT_RECLAIM"
    assert snap["rows"][0]["actionable_entry_shadow"] is False



def test_actionable_fresh_resistance_breakout_is_not_downgraded():
    row = qual_row(status="SECOND_LEG_ARMED", symbol="MARSCOINUSDT", activity="SECOND_LEG")
    row["support_resistance"] = {
        "inside_active_resistance": True,
        "fast_resistance_gate_pass": True,
        "fast_resistance_authority": {
            "state": "BREAKOUT_ACCEPTED",
            "fresh_breakout_zone": True,
            "hard_block": False,
        },
    }
    snap, _, _ = build_decision_snapshot({"rows": [row]}, evaluated_at=NOW)
    decision = snap["rows"][0]
    assert decision["action"] == "DIRECT_ENTRY"
    assert decision["entry_mode"] == "SECOND_LEG"
    assert decision["actionable_entry_shadow"] is True


def test_mature_resistance_still_downgrades_actionable():
    row = qual_row(status="SECOND_LEG_ARMED", symbol="BLOCKEDUSDT", activity="SECOND_LEG")
    row["support_resistance"] = {
        "inside_active_resistance": True,
        "fast_resistance_gate_pass": False,
        "fast_resistance_authority": {
            "state": "HARD_BLOCK_MATURE_RESISTANCE",
            "fresh_breakout_zone": False,
            "hard_block": True,
        },
    }
    snap, _, _ = build_decision_snapshot({"rows": [row]}, evaluated_at=NOW)
    decision = snap["rows"][0]
    assert decision["action"] == "WAIT_RECLAIM"
    assert decision["actionable_entry_shadow"] is False


def test_minute_chain_orders_fast_then_decision_then_forward_and_preserves_primary_rc():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    text = (root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py").read_text(
        encoding="utf-8"
    )
    assert "def _run_sonar_entry_decision_sidecar()" in text
    assert "def _run_sonar_forward_validation_sidecar()" in text
    main = text.split("def main() -> int:", 1)[1]
    assert main.index("_run_sonar_fast_qualification_sidecar()") < main.index(
        "_run_sonar_entry_decision_sidecar()"
    )
    assert main.index("_run_sonar_entry_decision_sidecar()") < main.index(
        "_run_sonar_forward_validation_sidecar()"
    )
    assert "SONAR_ENTRY_DECISION_SIDECAR=" in main
    assert "SONAR_FORWARD_VALIDATION_SIDECAR=" in main
    assert "return primary_rc" in main


def test_fresh_breakout_requires_positive_rs1_slope_calibration():
    strong = qual_row(status="BREAKOUT_CONFIRMATION", symbol="STRONGUSDT")
    strong["relative_strength"]["rs_slope_1h_pp"] = 0.9
    weak = qual_row(status="BREAKOUT_CONFIRMATION", symbol="WEAKUSDT")
    weak["relative_strength"]["rs_slope_1h_pp"] = 0.3
    snap, _, _ = build_decision_snapshot(
        {"rows": [strong, weak]},
        evaluated_at=NOW,
    )
    by_symbol = {row["symbol"]: row for row in snap["rows"]}
    assert by_symbol["STRONGUSDT"]["action"] == "BREAKOUT_CONFIRMATION"
    assert by_symbol["STRONGUSDT"]["actionable_entry_shadow"] is True
    assert by_symbol["WEAKUSDT"]["action"] == "WAIT_RETEST"
    assert by_symbol["WEAKUSDT"]["entry_mode"] == "BREAKOUT_RS_SLOPE_REVALIDATION_V1"
    assert "CALIBRATION_BREAKOUT_RS1_SLOPE_LT_0P8_OR_MISSING" in by_symbol["WEAKUSDT"]["reason_codes"]


def test_reaccel_breakout_requires_retest_even_with_strong_rs_slope():
    row = qual_row(
        status="BREAKOUT_CONFIRMATION",
        symbol="REACCELBREAKUSDT",
        activity="REACCELERATION",
        motion="REACCEL",
    )
    row["relative_strength"]["rs_slope_1h_pp"] = 2.0
    snap, _, _ = build_decision_snapshot({"rows": [row]}, evaluated_at=NOW)
    decision = snap["rows"][0]
    assert decision["decision_lane"] == "REACCEL"
    assert decision["action"] == "WAIT_RETEST"
    assert decision["entry_mode"] == "REACCEL_RETEST_REQUIRED_V1"
    assert "CALIBRATION_REACCEL_REQUIRES_RETEST" in decision["reason_codes"]


def test_forward_episode_keeps_decision_context_for_future_forensic():
    row = qual_row(status="BREAKOUT_CONFIRMATION", symbol="FORENSICUSDT")
    row["relative_strength"]["rs_slope_1h_pp"] = 1.2
    decisions, _, _ = build_decision_snapshot({"rows": [row]}, evaluated_at=NOW)
    snapshot, _, _ = build_forward_snapshot(
        decisions,
        micro(symbol="FORENSICUSDT", price=1.0),
        evaluated_at=NOW,
    )
    registration = snapshot["registrations"][0]
    assert registration["calibration_version"] == "ACTIONABLE_CALIBRATION_V1_2026-09-27"
    assert registration["relative_strength"]["rs_slope_1h_pp"] == 1.2
    assert registration["flow"]["pass"] is True
    assert registration["decision_snapshot"]["price_at_decision"] == 1.0
    assert snapshot["forward_measurement"]["decision_context_fields_persisted"] is True


def test_promotion_gate_excludes_pre_calibration_history():
    old = {}
    index = 0
    for lane, count in (("FRESH", 40), ("REACCEL", 40), ("SECOND_LEG", 20)):
        for _ in range(count):
            index += 1
            old[f"OLD-A-{index}"] = {
                "decision_id": f"OLD-A-{index}",
                "symbol": f"OLDA{index}USDT",
                "action": "DIRECT_ENTRY",
                "decision_lane": lane,
                "anchor_price": 1.0,
                "decision_at": (NOW - timedelta(minutes=300)).isoformat(),
                "actionable": True,
                "hard_control": False,
                "resolved_180m": True,
                "outcome_plus3": True,
                "max_return_pct": 4.0,
                "min_return_pct": -1.0,
            }
    for _ in range(30):
        index += 1
        old[f"OLD-C-{index}"] = {
            "decision_id": f"OLD-C-{index}",
            "symbol": f"OLDC{index}USDT",
            "action": "INVALID",
            "decision_lane": "FRESH",
            "anchor_price": 1.0,
            "decision_at": (NOW - timedelta(minutes=300)).isoformat(),
            "actionable": False,
            "hard_control": True,
            "resolved_180m": True,
            "outcome_plus3": False,
            "max_return_pct": 0.5,
            "min_return_pct": -2.0,
        }

    q = {"rows": [qual_row(symbol="NEWCALUSDT", price=1.0)]}
    decisions, _, _ = build_decision_snapshot(q, evaluated_at=NOW)
    snapshot, _, _ = build_forward_snapshot(
        decisions,
        micro(symbol="NEWCALUSDT", price=1.0),
        prior_state={"registrations": old},
        evaluated_at=NOW,
    )

    assert snapshot["summary"]["resolved_180m"] == 130
    assert snapshot["summary"]["sample_gate"]["scope"] == "CURRENT_CALIBRATION_ONLY"
    assert snapshot["summary"]["sample_gate"]["pass"] is False
    cohort = snapshot["summary"]["calibration_cohort"]
    assert cohort["calibration_version"] == "ACTIONABLE_CALIBRATION_V1_2026-09-27"
    assert cohort["registered_episodes"] == 1
    assert cohort["resolved_180m"] == 0
    assert cohort["actionable_registered"] == 1
    assert snapshot["summary"]["promotion_status"] == "FORWARD_COLLECTION_ONLY"


def test_repair_context_fields_persist_into_decision_and_forward_registration():
    row = qual_row(symbol="CONTEXTUSDT")
    row["setup_1h"] = {"pass": True, "close": 1.0}
    row["structure_15m"] = {"pass": False, "accepted": False}
    row["execution_5m"] = {"pass": True, "reclaim": True}
    decisions, _, _ = build_decision_snapshot({"rows": [row]}, evaluated_at=NOW)
    decision = decisions["rows"][0]
    assert decision["setup_1h"]["pass"] is True
    assert decision["structure_15m"]["pass"] is False
    assert decision["execution_5m"]["reclaim"] is True

    forward, _, _ = build_forward_snapshot(
        decisions,
        micro(symbol="CONTEXTUSDT", price=1.0),
        evaluated_at=NOW,
    )
    registration = forward["registrations"][0]
    assert registration["setup_1h"]["pass"] is True
    assert registration["structure_15m"]["pass"] is False
    assert registration["execution_5m"]["reclaim"] is True


def test_fresh_registry_keeps_rotated_symbol_only_until_row_age_limit():
    q1 = {"model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1", "rows": [qual_row(symbol="AAAUSDT")]}
    snap1, _, _ = build_decision_snapshot(q1, evaluated_at=NOW)
    reg1 = build_fresh_registry(snap1, evaluated_at=NOW)
    assert [row["symbol"] for row in reg1["rows"]] == ["AAAUSDT"]

    q2 = {"model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1", "rows": [qual_row(symbol="BBBUSDT")]}
    snap2, _, _ = build_decision_snapshot(q2, evaluated_at=NOW + timedelta(seconds=60))
    reg2 = build_fresh_registry(
        snap2,
        prior_registry=reg1,
        evaluated_at=NOW + timedelta(seconds=60),
    )
    assert {row["symbol"] for row in reg2["rows"]} == {"AAAUSDT", "BBBUSDT"}

    reg3 = build_fresh_registry(
        {"rows": [], "evaluated_at": (NOW + timedelta(seconds=121)).isoformat()},
        prior_registry=reg2,
        evaluated_at=NOW + timedelta(seconds=121),
    )
    assert [row["symbol"] for row in reg3["rows"]] == ["BBBUSDT"]
    assert reg3["freshness_basis"] == "ROW_EVALUATED_AT_NOT_REGISTRY_REFRESH_TIME"


def test_fast_strength_episode_change_rolls_decision_identity():
    first = qual_row(symbol="EPISODEUSDT")
    first["fast_strength_context"] = {
        "active": True,
        "episode_id": "FSI-EP-1",
        "episode_seq": 1,
        "ingress_path": "MICRO_SONAR_CONFIRMED",
    }
    snap1, state1, _ = build_decision_snapshot({"rows": [first]}, evaluated_at=NOW)

    second = qual_row(symbol="EPISODEUSDT")
    second["fast_strength_context"] = {
        "active": True,
        "episode_id": "FSI-EP-2",
        "episode_seq": 2,
        "ingress_path": "MARKET_MOVER_CONFIRMED",
    }
    snap2, _, events2 = build_decision_snapshot(
        {"rows": [second]},
        prior_state=state1,
        evaluated_at=NOW + timedelta(seconds=30),
    )
    assert snap1["rows"][0]["decision_id"] != snap2["rows"][0]["decision_id"]
    assert snap2["rows"][0]["fast_strength_episode_id"] == "FSI-EP-2"
    assert len(events2) == 1


def test_paper_runner_consumes_fresh_registry_and_current_fast_episode():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    text = (root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py").read_text(encoding="utf-8")
    assert "SONAR_ENTRY_DECISION_FRESH_REGISTRY" in text
    assert "FAST_STRENGTH_INGRESS_LATEST" in text
    assert "fast_strength_payload=fast_strength_ingress" in text
