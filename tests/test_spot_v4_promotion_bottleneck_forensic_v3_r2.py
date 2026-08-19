from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "scripts"


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT_DIR / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


EPISODE = load("spot_v4_promotion_bottleneck_v3_r2_episode_test", "spot_v4_promotion_bottleneck_forensic_v3_r2_episode.py")
REPAIR = load("spot_v4_promotion_bottleneck_v3_r2_repair_test", "spot_v4_promotion_bottleneck_forensic_v3_r2_repair.py")


class FakeBase:
    @staticmethod
    def candidate_before_first_4(candidate_at, first_4_at):
        candidate = EPISODE.ts(candidate_at)
        first_4 = EPISODE.ts(first_4_at)
        if candidate is None or first_4 is None:
            return None
        return candidate <= first_4

    @staticmethod
    def _component_counts(generations, lane):
        attributed = 0
        mismatch = 0
        counts = {key: {"pass": 0, "fail": 0} for key in ("higher_low", "acceptance", "volume_accel", "chase")}
        for row in generations:
            detail = ((row.get(lane) or {}).get("trigger_attribution") or {})
            if not detail:
                continue
            attributed += 1
            if detail.get("trigger_formula_match") is False:
                mismatch += 1
            for key in counts:
                passed = bool((detail.get(key) or {}).get("pass"))
                counts[key]["pass" if passed else "fail"] += 1
        return {"attributed_generations": attributed, "formula_mismatch_count": mismatch, "components": counts}


def tracker_row(symbol, observation_id, *, first4="2026-08-06T04:00:00Z", move=0.0, checkpoint="2026-08-05T22:00:00Z"):
    return {
        "symbol": symbol,
        "observation_id": observation_id,
        "checkpoint_at": checkpoint,
        "first_discovered_at": "2026-08-05T22:05:00Z",
        "first_watch_at": None,
        "first_armed_at": None,
        "first_ready_at": None,
        "first_4pct_at": first4,
        "max_forward_return_pct": move,
        "min_forward_return_pct": -1.0,
    }


def generation(number, trigger, *, accepted=None, blockers=None, component_fail=None):
    lane = {
        "acceptance_found": accepted is not None,
        "accepted_at": accepted,
        "counterfactual_ready": False,
        "blockers": list(blockers or []),
        "trigger_attribution": None,
    }
    if component_fail:
        lane["trigger_attribution"] = {
            "trigger_formula_match": True,
            "higher_low": {"pass": component_fail != "higher_low"},
            "acceptance": {"pass": component_fail != "acceptance"},
            "volume_accel": {"pass": component_fail != "volume_accel"},
            "chase": {"pass": component_fail != "chase"},
        }
    return {
        "generation_number": number,
        "original_trigger_at": trigger,
        "current": dict(lane),
        "dynamic_hl": dict(lane),
    }


def raw_symbol(symbol, observation_id, first4, move, generations):
    return {
        "symbol": symbol,
        "observation_id": observation_id,
        "first_4pct_at": first4,
        "max_forward_return_pct": move,
        "episode_fields_from_single_observation": True,
        "generations": generations,
    }


def test_exact_red_identity_wins_even_when_tracker_move_drifted() -> None:
    frozen = EPISODE.FROZEN_PRIMARY["REDUSDT"]
    rows = [
        tracker_row("REDUSDT", frozen["observation_id"], move=4.423749),
        tracker_row("REDUSDT", "REDUSDT:OTHER", move=28.36),
    ]
    selected = EPISODE.coherent_tracker_anchors(rows, ("REDUSDT",))["REDUSDT"]
    assert selected["observation_id"] == frozen["observation_id"]
    assert selected["max_forward_return_pct"] == 4.423749
    assert selected["selection"]["method"] == "FROZEN_PRIMARY_OBSERVATION_ID_R2"
    assert selected["selection"]["identity_match"] is True


def test_missing_frozen_primary_id_fails_closed() -> None:
    selected = EPISODE.coherent_tracker_anchors(
        [tracker_row("TUTUSDT", "TUTUSDT:OTHER", move=11.1)],
        ("TUTUSDT",),
    )["TUTUSDT"]
    assert selected["error"] == "FROZEN_PRIMARY_OBSERVATION_ID_NOT_RESOLVED"
    assert selected["expected_observation_id"] == "TUTUSDT:20260805T2200Z"


def test_control_selector_keeps_one_latest_coherent_row() -> None:
    rows = [
        tracker_row("OPNUSDT", "OPN:A", checkpoint="2026-08-05T20:00:00Z"),
        tracker_row("OPNUSDT", "OPN:B", checkpoint="2026-08-05T22:00:00Z"),
    ]
    selected = EPISODE.coherent_tracker_anchors(rows, ("OPNUSDT",))["OPNUSDT"]
    assert selected["observation_id"] == "OPN:B"
    assert selected["selection"]["method"] == "LATEST_COHERENT_CONTROL_OBSERVATION_R2"


def test_generation_reference_mismatch_is_diagnostic_not_identity_gate() -> None:
    symbol = "TUTUSDT"
    frozen = EPISODE.FROZEN_PRIMARY[symbol]
    raw = {
        "model": "BASE",
        "symbols": [raw_symbol(
            symbol,
            frozen["observation_id"],
            "2026-08-06T04:22:18Z",
            11.138968,
            [generation(1, "2026-08-05T22:34:59Z")],
        )],
        "frame_errors": [],
    }
    repaired = REPAIR.repair_report(raw, base=FakeBase, episode=EPISODE, model="R2", schema_version="1", integrity_version="R2")
    row = repaired["symbols"][0]
    assert row["identity_integrity"]["passed"] is True
    assert row["legacy_reconciliation"]["generation_count_match"] is False
    assert row["legacy_reconciliation"]["used_for_identity_gate"] is False


def test_historical_move_drift_is_diagnostic_not_identity_gate() -> None:
    symbol = "REDUSDT"
    frozen = EPISODE.FROZEN_PRIMARY[symbol]
    raw = {
        "model": "BASE",
        "symbols": [raw_symbol(symbol, frozen["observation_id"], "2026-08-06T16:42:44Z", 4.423749, [])],
        "frame_errors": [],
    }
    repaired = REPAIR.repair_report(raw, base=FakeBase, episode=EPISODE, model="R2", schema_version="1", integrity_version="R2")
    row = repaired["symbols"][0]
    assert row["identity_integrity"]["passed"] is True
    assert row["legacy_reconciliation"]["historical_max_move_reference"] == 28.36
    assert row["legacy_reconciliation"]["current_tracker_max_move"] == 4.423749
    assert row["identity_integrity"]["historical_max_move_is_identity_gate"] is False


def test_first_4_boundary_remains_mandatory_for_primary_identity() -> None:
    symbol = "XAIUSDT"
    frozen = EPISODE.FROZEN_PRIMARY[symbol]
    raw = {
        "model": "BASE",
        "symbols": [raw_symbol(symbol, frozen["observation_id"], None, 6.44, [])],
        "frame_errors": [],
    }
    repaired = REPAIR.repair_report(raw, base=FakeBase, episode=EPISODE, model="R2", schema_version="1", integrity_version="R2")
    assert repaired["symbols"][0]["identity_integrity"]["passed"] is False


def test_trigger_after_first4_and_acceptance_after_first4_are_excluded() -> None:
    symbol = "LAUSDT"
    frozen = EPISODE.FROZEN_PRIMARY[symbol]
    first4 = "2026-08-06T04:00:00Z"
    gens = [
        generation(1, "2026-08-06T03:00:00Z", accepted="2026-08-06T03:30:00Z", component_fail="volume_accel"),
        generation(2, "2026-08-06T03:45:00Z", accepted="2026-08-06T04:10:00Z", component_fail="volume_accel"),
        generation(3, "2026-08-06T04:05:00Z", accepted="2026-08-06T04:10:00Z", component_fail="volume_accel"),
    ]
    raw = {
        "model": "BASE",
        "symbols": [raw_symbol(symbol, frozen["observation_id"], first4, 18.75, gens)],
        "frame_errors": [],
    }
    repaired = REPAIR.repair_report(raw, base=FakeBase, episode=EPISODE, model="R2", schema_version="1", integrity_version="R2")
    row = repaired["symbols"][0]
    assert row["generation_before_4_count"] == 2
    assert row["current_acceptance_before_4_count"] == 1
    assert row["volume_fail_before_4_count"] == 1
    assert row["generations"][1]["current"]["blockers"] == ["POST_FIRST_4_ACCEPTANCE_EXCLUDED_R2"]


def test_primary_summary_passes_exact_ids_even_when_all_legacy_counts_differ() -> None:
    symbols = []
    for symbol, frozen in EPISODE.FROZEN_PRIMARY.items():
        symbols.append(raw_symbol(
            symbol,
            frozen["observation_id"],
            "2026-08-06T12:00:00Z",
            0.0,
            [generation(1, "2026-08-06T01:00:00Z")],
        ))
    repaired = REPAIR.repair_report(
        {"model": "BASE", "symbols": symbols, "frame_errors": []},
        base=FakeBase,
        episode=EPISODE,
        model="R2",
        schema_version="1",
        integrity_version="R2",
    )
    assert repaired["summary"]["primary_identity_integrity_pass"] is True
    assert repaired["summary"]["legacy_generation_reference_all_match"] is False
