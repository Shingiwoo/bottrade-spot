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


EPISODE = load("spot_v4_promotion_bottleneck_v3_r1_episode_test", "spot_v4_promotion_bottleneck_forensic_v3_r1_episode.py")
REPAIR = load("spot_v4_promotion_bottleneck_v3_r1_repair_test", "spot_v4_promotion_bottleneck_forensic_v3_r1_repair.py")


def row(symbol, oid, checkpoint, discovered, first4, move):
    return {
        "symbol": symbol,
        "observation_id": oid,
        "checkpoint_at": checkpoint,
        "first_discovered_at": discovered,
        "first_watch_at": None,
        "first_armed_at": None,
        "first_ready_at": None,
        "first_4pct_at": first4,
        "max_forward_return_pct": move,
        "min_forward_return_pct": -1.0,
    }


def test_coherent_control_does_not_franken_merge_fields() -> None:
    rows = [
        row("OPNUSDT", "OPN:A", "2026-08-18T00:00:00Z", "2026-08-18T01:00:00Z", "2026-08-18T03:00:00Z", 5.0),
        row("OPNUSDT", "OPN:B", "2026-08-18T02:00:00Z", "2026-08-18T02:30:00Z", "2026-08-18T04:00:00Z", 8.0),
    ]
    selected = EPISODE.coherent_tracker_anchors(rows, ("OPNUSDT",))["OPNUSDT"]
    assert selected["observation_id"] == "OPN:B"
    assert selected["first_discovered_at"] == "2026-08-18T02:30:00+00:00"
    assert selected["first_4pct_at"] == "2026-08-18T04:00:00+00:00"
    assert selected["max_forward_return_pct"] == 8.0


def test_frozen_tut_identity_beats_later_354pct_episode() -> None:
    rows = [
        row("TUTUSDT", "TUT:EARLY", "2026-08-05T12:00:00Z", "2026-08-05T12:05:00Z", "2026-08-05T15:58:00Z", 24.4),
        row("TUTUSDT", "TUT:FROZEN", "2026-08-05T22:00:00Z", "2026-08-05T22:11:00Z", "2026-08-06T04:22:00Z", 11.138968),
        row("TUTUSDT", "TUT:LATE", "2026-08-06T08:00:00Z", "2026-08-06T08:05:00Z", "2026-08-06T10:00:00Z", 354.550971),
    ]
    selected = EPISODE.coherent_tracker_anchors(rows, ("TUTUSDT",))["TUTUSDT"]
    assert selected["observation_id"] == "TUT:FROZEN"
    assert selected["selection"]["identity_only"] is True
    assert selected["selection"]["method"] == "FROZEN_PRIMARY_OUTCOME_FINGERPRINT"


def test_fingerprint_absent_fails_closed() -> None:
    rows = [row("REDUSDT", "RED:LATE", "2026-08-18T00:00:00Z", "2026-08-18T00:05:00Z", "2026-08-18T02:00:00Z", 4.42)]
    selected = EPISODE.coherent_tracker_anchors(rows, ("REDUSDT",))["REDUSDT"]
    assert selected["error"] == "FROZEN_EPISODE_FINGERPRINT_NOT_FOUND"


def test_explicit_observation_id_override_is_exact() -> None:
    rows = [
        row("XAIUSDT", "XAI:A", "2026-08-18T00:00:00Z", "2026-08-18T00:05:00Z", "2026-08-18T02:00:00Z", 6.0),
        row("XAIUSDT", "XAI:B", "2026-08-18T02:00:00Z", "2026-08-18T02:05:00Z", "2026-08-18T04:00:00Z", 40.0),
    ]
    selected = EPISODE.coherent_tracker_anchors(rows, ("XAIUSDT",), explicit={"XAIUSDT": "XAI:B"})["XAIUSDT"]
    assert selected["observation_id"] == "XAI:B"
    assert selected["selection"]["method"] == "EXPLICIT_OBSERVATION_ID"


def test_pre4_lane_excludes_acceptance_after_outcome_boundary() -> None:
    lane = {
        "acceptance_found": True,
        "accepted_at": "2026-08-18T03:00:00Z",
        "counterfactual_ready": True,
        "trigger_attribution": {"volume_accel": {"pass": True}},
        "blockers": [],
    }
    fixed = REPAIR.pre4_lane(lane, EPISODE.ts("2026-08-18T02:00:00Z"), EPISODE.ts)
    assert fixed["acceptance_found"] is False
    assert fixed["counterfactual_ready"] is False
    assert fixed["trigger_attribution"] is None
    assert fixed["blockers"] == ["POST_FIRST_4_ACCEPTANCE_EXCLUDED_R1"]


def test_parse_episode_ids_rejects_bad_token() -> None:
    try:
        EPISODE.parse_episode_ids(["TUTUSDT"])
    except RuntimeError as exc:
        assert str(exc) == "EPISODE_ID_INVALID:TUTUSDT"
    else:
        raise AssertionError("RuntimeError expected")


def test_repair_report_caps_primary_evidence_at_first_4() -> None:
    class Base:
        @staticmethod
        def candidate_before_first_4(candidate, first_4):
            left, right = EPISODE.ts(candidate), EPISODE.ts(first_4)
            return left is not None and right is not None and left <= right

        @staticmethod
        def _component_counts(generations, lane):
            total = sum(bool((g.get(lane) or {}).get("trigger_attribution")) for g in generations)
            return {"attributed_generations": total, "formula_mismatch_count": 0, "components": {}}

    first_4 = "2026-08-06T04:22:00Z"

    def generation(n: int, trigger: str, accepted: str):
        lane = {
            "acceptance_found": True,
            "accepted_at": accepted,
            "counterfactual_ready": False,
            "trigger_attribution": {
                "higher_low": {"pass": True},
                "acceptance": {"pass": True},
                "volume_accel": {"pass": False},
                "chase": {"pass": True},
            },
            "blockers": ["TRIGGER_CONFIRMATION_REQUIRED"],
        }
        return {
            "generation_number": n,
            "original_trigger_at": trigger,
            "current": dict(lane),
            "dynamic_hl": dict(lane),
        }

    raw = {
        "model": "BASE_V3",
        "symbols": [{
            "symbol": "TUTUSDT",
            "observation_id": "TUTUSDT:20260805T2200Z",
            "episode_fields_from_single_observation": True,
            "first_4pct_at": first_4,
            "selection": {"delta": 0.038968, "tolerance": 1.0},
            "generations": [
                generation(1, "2026-08-05T22:30:00Z", "2026-08-05T22:45:00Z"),
                generation(2, "2026-08-05T23:30:00Z", "2026-08-05T23:45:00Z"),
                generation(3, "2026-08-06T00:30:00Z", "2026-08-06T00:45:00Z"),
                generation(4, "2026-08-06T01:30:00Z", "2026-08-06T01:45:00Z"),
                generation(5, "2026-08-06T03:30:00Z", "2026-08-06T04:30:00Z"),
                generation(6, "2026-08-06T05:30:00Z", "2026-08-06T05:45:00Z"),
            ],
        }],
        "frame_errors": [],
    }
    repaired = REPAIR.repair_report(
        raw,
        base=Base,
        episode=EPISODE,
        model="R1",
        schema_version="1.0.0",
        integrity_version="TEST_R1",
    )
    tut = repaired["symbols"][0]
    assert tut["generation_before_4_count"] == 5
    assert tut["current_acceptance_before_4_count"] == 4
    assert tut["dynamic_hl_acceptance_before_4_count"] == 4
    assert tut["cohort_integrity"]["generation_count_match"] is True
    assert tut["cohort_integrity"]["passed"] is True
    assert tut["generations"][-1]["current"]["blockers"] == ["POST_FIRST_4_ACCEPTANCE_EXCLUDED_R1"]
