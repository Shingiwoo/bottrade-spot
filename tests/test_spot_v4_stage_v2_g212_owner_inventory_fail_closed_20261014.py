"""G2.12 diagnostic source gate tests; NEVER root-issue receipts."""
from datetime import datetime, timedelta, timezone

import pytest

from scripts.ops.spot_v4_s8_p1_g212_owner_root_inventory_readonly_20261014 import (
    OwnerInventoryRejected,
    require_root_readonly_owner_inventory,
    summarize_readonly_owner_packets,
)
from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import OWNER_MODELS

NOW = datetime(2026, 10, 14, 13, 0, tzinfo=timezone.utc)
STAMP = NOW.isoformat()


def packet_set(age_seconds=15, *, different_id=False, context_drift=False):
    stamp = (NOW - timedelta(seconds=age_seconds)).isoformat()
    out = {}
    for name, (_, model, records_field, timestamp_field) in OWNER_MODELS.items():
        item = {
            "symbol": "BTCUSDT",
            "opportunity_id": "example-id" if not (
                different_id and name == "generation"
            ) else "different-id",
            "market_context_id": "mc-main" if not (
                context_drift and name == "phase3"
            ) else "mc-wrong",
        }
        if name == "market_context":
            item["market_data_as_of"] = stamp
        out[name] = {
            "model": model, timestamp_field: stamp,
            records_field: [item],
        }
    return out


def inspect(packets):
    return summarize_readonly_owner_packets(
        owner_packets=packets, checked_at=STAMP,
    )


def test_one_fresh_four_way_id_is_a_diagnostic_only():
    got = inspect(packet_set())
    assert got["status"] == "ROOT_OWNER_INVENTORY_CANDIDATES_ONLY"
    assert got["fresh_consistent_identity_count"] == 1
    assert got["identity_intersection_count"] == 1
    assert got["source_fd_attested_by_root"] is False
    assert got["root_native_prior_authenticated"] is False
    assert got["root_signed_receipt_committed"] is False
    assert got["runtime_acceptance_authorized"] is False
    assert got["decision_authority"] == "NONE"


@pytest.mark.parametrize("packets,expect", [
    (packet_set(age_seconds=120474), "OWNER_SNAPSHOT_NOT_FRESH"),
    (packet_set(different_id=True), "NO_FRESH_CROSS_OWNER_CANDIDATE"),
    (packet_set(context_drift=True), "NO_FRESH_CROSS_OWNER_CANDIDATE"),
])
def test_no_fresh_candidate_fail_closed(packets, expect):
    got = inspect(packets)
    assert got["status"] == "ROOT_OWNER_INVENTORY_HOLD"
    assert got["fresh_consistent_identity_count"] == 0
    assert any(expect in item for item in got["hold_reasons"])
    assert got["root_signed_receipt_committed"] is False


def test_empty_four_owners_hold_without_faking_pass():
    packets = packet_set()
    for name, (_, _, field, _) in OWNER_MODELS.items():
        packets[name][field] = []
    got = inspect(packets)
    assert got["identity_intersection_count"] == 0
    assert got["status"] == "ROOT_OWNER_INVENTORY_HOLD"
    assert "NO_FRESH_CROSS_OWNER_CANDIDATE" in got["hold_reasons"]


def test_duplicate_identity_excluded_and_held():
    packets = packet_set()
    folder, model, field, stamp = OWNER_MODELS["opportunity"]
    packets["opportunity"][field].append(
        dict(packets["opportunity"][field][0]))
    got = inspect(packets)
    assert got["duplicate_opportunity_keys"]["opportunity"] == 1
    assert got["status"] == "ROOT_OWNER_INVENTORY_HOLD"
    assert got["fresh_consistent_identity_count"] == 0


def test_unprivileged_invocation_cannot_read_protected_owner():
    with pytest.raises(OwnerInventoryRejected, match="ROOT_READONLY_SOURCE_READER_REQUIRED"):
        require_root_readonly_owner_inventory()
