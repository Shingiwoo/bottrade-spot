"""Bounded S4 +4 SONAR anchor accounting; never an entry-profit outcome."""
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import pytest

from screener_v33.spot_v4.sonar_generation_entry_timing_v1 import (
    SCHEMA_VERSION, classify_plus4_snapshot_context,
)

ENTRY = "2026-10-05T12:00:00Z"
AFTER = "2026-10-05T12:15:00Z"


def row(room, observed=ENTRY, *, identity=None):
    return {
        "entryable_first_observed_at": ENTRY,
        "primary_objective_plus4_first_observed_at": observed,
        "remaining_capture_room_to_plus4_pct": room,
        "identity_failures": identity or [],
    }


def test_additive_research_schema_bumped_no_canonical_authority():
    assert SCHEMA_VERSION == "1.2.0"


@pytest.mark.parametrize("room", [0, -0.01, -5.8884, -38.878])
def test_target_already_reached_when_entryable_is_not_post_entry_capture(room):
    assert classify_plus4_snapshot_context(row(room)) == "TARGET_ALREADY_CONSUMED_AT_ENTRYABLE"


def test_positive_entry_room_and_strictly_later_observation():
    assert classify_plus4_snapshot_context(row(1.125, AFTER)) == (
        "TARGET_LATER_OBSERVED_WITH_POSITIVE_ENTRY_ROOM"
    )


@pytest.mark.parametrize("field,value", [
    ("entryable_first_observed_at", None),
    ("entryable_first_observed_at", "invalid"),
    ("primary_objective_plus4_first_observed_at", "bad-date"),
    ("primary_objective_plus4_first_observed_at", "2026-10-05T11:00:00Z"),
    ("remaining_capture_room_to_plus4_pct", None),
    ("remaining_capture_room_to_plus4_pct", "NaN"),
    ("remaining_capture_room_to_plus4_pct", float("inf")),
])
def test_unknown_or_inconsistent_snapshots_remain_unclassified(field, value):
    data = row(1.2, AFTER)
    data[field] = value
    assert classify_plus4_snapshot_context(data) == "UNCLASSIFIED_EVIDENCE"


def test_same_snapshot_positive_room_cannot_establish_later_capture():
    assert classify_plus4_snapshot_context(row(0.3)) == (
        "UNCLASSIFIED_SAME_SNAPSHOT_POSITIVE_ROOM"
    )


def test_retained_identity_failure_excluded_from_positive_attribution():
    assert classify_plus4_snapshot_context(row(1.0, AFTER, identity=["LINEAGE_EVIDENCE_INCOMPLETE"])) == (
        "UNCLASSIFIED_IDENTITY"
    )


def test_no_plus4_is_not_a_negative_forward_trade_result():
    data = row(2.0, None)
    assert classify_plus4_snapshot_context(data) == "NOT_OBSERVED"


def test_post_entry_objective_is_relative_to_earlier_sonar_anchor_not_4pct_from_entry():
    # 100 SONAR anchor, 103 entryable, 104.1 later = only +1.068% after
    # entryable, even though the historic 4% SONAR anchor threshold is reached.
    assert classify_plus4_snapshot_context(row(1.0, AFTER)) == (
        "TARGET_LATER_OBSERVED_WITH_POSITIVE_ENTRY_ROOM"
    )
    assert (104.1 / 103.0 - 1.0) * 100 < 4.0
