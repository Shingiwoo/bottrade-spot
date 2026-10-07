from __future__ import annotations

from copy import deepcopy

import pytest

from screener_v33.spot_v4.global_taxonomy_v2_t1 import build_t1_registry


def _memory():
    return {
        "model": "MEMORY",
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "rows": [
            {"symbol": "AAAUSDT", "active_at_snapshot": True},
            {"symbol": "BBBUSDT", "active_at_snapshot": True},
            {"symbol": "CCCUSDT", "active_at_snapshot": True},
            {"symbol": "OLDUSDT", "active_at_snapshot": False},
        ],
    }


def _taxonomy():
    return {
        "model": "LEGACY",
        "taxonomy_version": "LEGACY_V1",
        "source_document": "docs/example.md",
        "source_policy": "CURATED",
        "sectors": {
            "L1_L2": {"symbols": ["AAA"]},
            "DEFI": {"symbols": ["BBB"]},
        },
    }


def test_t1_freezes_only_active_symbols_and_preserves_pending():
    out = build_t1_registry(memory=_memory(), legacy_taxonomy=_taxonomy(), generated_at="2026-10-06T00:00:00Z")
    assert out["counts"] == {
        "active_universe": 3,
        "classified": 2,
        "explicitly_excluded": 0,
        "pending_classification": 1,
        "resolved": 2,
    }
    assert out["coverage"]["universe_resolution_coverage_pct"] == pytest.approx(66.6666666667)
    assert out["coverage"]["taxonomy_classification_coverage_pct"] is None
    assert out["coverage"]["taxonomy_classification_coverage_status"] == "PENDING_ELIGIBILITY_RESOLUTION"
    rows = {row["symbol"]: row for row in out["registry"]}
    assert "OLDUSDT" not in rows
    assert rows["CCCUSDT"]["resolution_status"] == "PENDING_CLASSIFICATION"
    assert rows["CCCUSDT"]["eligible_for_rotation"] is None
    assert rows["CCCUSDT"]["primary_sector"] is None
    assert rows["CCCUSDT"]["review_status"] == "REVIEW_REQUIRED"


def test_legacy_membership_is_carried_forward_but_not_given_fake_confidence():
    out = build_t1_registry(memory=_memory(), legacy_taxonomy=_taxonomy())
    row = next(row for row in out["registry"] if row["symbol"] == "AAAUSDT")
    assert row["resolution_status"] == "CLASSIFIED"
    assert row["eligible_for_rotation"] is True
    assert row["primary_sector"] == "L1_L2"
    assert row["secondary_sectors"] == []
    assert row["taxonomy_confidence"] is None
    assert row["review_status"] == "LEGACY_CARRIED_FORWARD"
    assert row["provenance"]["source_type"] == "LEGACY_TAXONOMY_V1"


def test_t1_never_uses_other_bucket_or_marks_exhaustive():
    out = build_t1_registry(memory=_memory(), legacy_taxonomy=_taxonomy())
    assert out["anti_other_bucket_rule"] is True
    assert out["exhaustive"] is False
    assert all(row.get("primary_sector") != "OTHER" for row in out["registry"])


def test_duplicate_legacy_membership_is_rejected_as_primary_ambiguity():
    taxonomy = deepcopy(_taxonomy())
    taxonomy["sectors"]["DEFI"]["symbols"].append("AAA")
    with pytest.raises(ValueError, match="LEGACY_PRIMARY_AMBIGUITY"):
        build_t1_registry(memory=_memory(), legacy_taxonomy=taxonomy)


def test_registry_hash_is_deterministic_for_same_rows():
    a = build_t1_registry(memory=_memory(), legacy_taxonomy=_taxonomy(), generated_at="A")
    b = build_t1_registry(memory=_memory(), legacy_taxonomy=_taxonomy(), generated_at="B")
    assert a["registry_sha256"] == b["registry_sha256"]
