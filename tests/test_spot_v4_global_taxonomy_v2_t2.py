from __future__ import annotations

from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals


def _t1():
    rows = []
    for symbol, status in (
        ("AAAUSDT", "CLASSIFIED"),
        ("BBBUSDT", "PENDING_CLASSIFICATION"),
        ("CCCUSDT", "PENDING_CLASSIFICATION"),
        ("DDDUSDT", "PENDING_CLASSIFICATION"),
    ):
        rows.append({
            "symbol": symbol,
            "active_at_snapshot": True,
            "resolution_status": status,
            "primary_sector": "DEFI" if symbol == "AAAUSDT" else None,
        })
    return {
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "coverage": {
            "universe_resolution_coverage_pct": 25.0,
            "taxonomy_classification_coverage_pct": None,
        },
        "registry": rows,
    }


def _framework():
    return {
        "sectors": {
            "DEFI": "DeFi",
            "ORACLE": "Oracle",
            "PAYMENTS": "Payments",
        }
    }


def _evidence(symbol, claim_type="SECTOR_MEMBERSHIP", primary="ORACLE", secondary=None, exclusion=None, source_id="SRC1"):
    return {
        "symbol": symbol,
        "source_id": source_id,
        "source_url": f"https://example.test/{source_id}",
        "source_type": "DOCUMENTED_METADATA",
        "source_timestamp": "2026-10-01T00:00:00Z",
        "retrieved_at": "2026-10-06T00:00:00Z",
        "source_hash": source_id,
        "claim_type": claim_type,
        "claim_basis": "Explicit documented category evidence",
        "primary_sector_claim": primary if claim_type == "SECTOR_MEMBERSHIP" else None,
        "secondary_sector_claims": secondary or [],
        "exclusion_reason_claim": exclusion,
    }


def test_valid_sector_evidence_creates_proposal_only_not_canonical_mutation():
    out = build_t2_proposals(
        t1=_t1(),
        sector_framework=_framework(),
        evidence_rows=[_evidence("BBBUSDT", primary="ORACLE", secondary=["PAYMENTS"])],
        generated_at="X",
    )
    assert out["proposal_only"] is True
    assert out["canonical_registry_mutation"] is False
    assert out["counts"]["proposals"] == 1
    p = out["proposals"][0]
    assert p["proposal_type"] == "CLASSIFICATION"
    assert p["proposed_primary_sector"] == "ORACLE"
    assert p["proposed_secondary_sectors"] == ["PAYMENTS"]
    assert p["review_status"] == "PROPOSED"
    assert p["taxonomy_confidence"] is None
    assert out["coverage"]["canonical_universe_resolution_coverage_pct"] == 25.0
    assert out["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None


def test_explicit_exclusion_creates_reviewable_proposal():
    out = build_t2_proposals(
        t1=_t1(),
        sector_framework=_framework(),
        evidence_rows=[_evidence("CCCUSDT", claim_type="EXCLUSION", primary=None, exclusion="STABLECOIN")],
    )
    p = out["proposals"][0]
    assert p["proposal_type"] == "EXCLUSION"
    assert p["proposed_primary_sector"] is None
    assert p["proposed_exclusion_reasons"] == ["STABLECOIN"]
    assert p["review_status"] == "PROPOSED"


def test_conflicting_primary_claims_require_ambiguous_review():
    rows = [
        _evidence("DDDUSDT", primary="ORACLE", source_id="SRC1"),
        _evidence("DDDUSDT", primary="PAYMENTS", source_id="SRC2"),
    ]
    out = build_t2_proposals(t1=_t1(), sector_framework=_framework(), evidence_rows=rows)
    p = out["proposals"][0]
    assert p["proposal_type"] == "AMBIGUOUS"
    assert p["proposed_primary_sector"] is None
    assert p["review_status"] == "AMBIGUOUS_REVIEW_REQUIRED"
    assert out["counts"]["ambiguous_proposals"] == 1


def test_other_and_unknown_sector_are_rejected():
    rows = [
        _evidence("BBBUSDT", primary="OTHER", source_id="OTHER"),
        _evidence("CCCUSDT", primary="MADE_UP", source_id="BAD"),
    ]
    out = build_t2_proposals(t1=_t1(), sector_framework=_framework(), evidence_rows=rows)
    assert out["counts"]["proposals"] == 0
    reasons = {row["reason"] for row in out["rejected_evidence"]}
    assert "OTHER_SECTOR_PROHIBITED" in reasons
    assert "UNKNOWN_PRIMARY_SECTOR" in reasons


def test_non_active_symbol_evidence_is_rejected():
    out = build_t2_proposals(
        t1=_t1(),
        sector_framework=_framework(),
        evidence_rows=[_evidence("ZZZUSDT")],
    )
    assert out["counts"]["evidence_rows_accepted"] == 0
    assert out["rejected_evidence"][0]["reason"] == "SYMBOL_NOT_IN_ACTIVE_T1_UNIVERSE"


def test_empty_evidence_leaves_canonical_coverage_untouched():
    out = build_t2_proposals(t1=_t1(), sector_framework=_framework(), evidence_rows=[])
    assert out["counts"]["proposals"] == 0
    assert out["counts"]["symbols_with_evidence"] == 0
    assert out["coverage"]["proposal_evidence_coverage_pct"] == 0.0
    assert out["coverage"]["canonical_universe_resolution_coverage_pct"] == 25.0
    assert out["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None
