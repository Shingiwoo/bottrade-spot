import json

from scripts.spot_v4_opportunity_recall_runtime_adapter_v1 import (
    load_latency_forensic,
    load_never_ready_cohort,
    normalize_blockers,
)


def test_string_blocker_is_one_blocker_not_characters(tmp_path):
    path = tmp_path / "lat.json"
    path.write_text(
        json.dumps(
            {
                "episodes": [
                    {
                        "checkpoint_mfe_pct": 8,
                        "event_blockers": "PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED",
                    }
                ],
                "unique_symbol_earliest_notification": [],
            }
        )
    )
    result = load_latency_forensic(path)
    assert result["all_episodes"]["blockers_ge4"] == {
        "PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED": 1
    }


def test_list_blockers_stay_atomic():
    assert normalize_blockers(["A", "B"]) == ["A", "B"]
    assert normalize_blockers("ROOM") == ["ROOM"]


def test_never_ready_tracker_is_explicit_selected_cohort(tmp_path):
    root = tmp_path / "never_ready"
    (root / "anchors").mkdir(parents=True)
    (root / "current").mkdir()
    (root / "anchors" / "a.json").write_text(
        json.dumps(
            {
                "opportunity_id": "OPP-1",
                "anchor_at": "2026-01-01T00:00:00Z",
                "entry_reference": 1,
            }
        )
    )
    (root / "current" / "a.json").write_text(
        json.dumps(
            {
                "opportunity_id": "OPP-1",
                "symbol": "AAAUSDT",
                "generation_id": "g1",
                "ready_transition": False,
                "outcome": {
                    "horizon_complete": True,
                    "mfe_pct": 22,
                    "mae_pct": -2,
                    "terminal_event": {"state": "TP1_FIRST"},
                },
            }
        )
    )
    result = load_never_ready_cohort(root, {})
    assert result["selection_semantics"].startswith(
        "NEVER_READY_TRACKER_SELECTED_COHORT"
    )
    assert result["reached_without_ready_transition"]["ge_20pct"]["reached"] == 1
    assert (
        result["reached_without_ready_transition"]["ge_20pct"][
            "no_ready_transition"
        ]
        == 1
    )
