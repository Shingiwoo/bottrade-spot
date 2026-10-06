from __future__ import annotations

from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews


def _t2():
    return {
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "coverage": {
            "canonical_universe_resolution_coverage_pct": 8.148148148148149,
            "canonical_taxonomy_classification_coverage_pct": None,
        },
        "accepted_evidence": [
            {
                "symbol": "AAAUSDT",
                "claim_type": "SECTOR_MEMBERSHIP",
                "primary_sector_claim": "ORACLE",
                "secondary_sector_claims": ["INFRASTRUCTURE_WEB3_INFRA"],
            },
            {
                "symbol": "AAAUSDT",
                "claim_type": "SECTOR_MEMBERSHIP",
                "primary_sector_claim": "INFRASTRUCTURE_WEB3_INFRA",
                "secondary_sector_claims": ["ORACLE"],
            },
            {
                "symbol": "BBBUSDT",
                "claim_type": "SECTOR_MEMBERSHIP",
                "primary_sector_claim": "DEFI",
                "secondary_sector_claims": [],
            },
            {
                "symbol": "CCCUSDT",
                "claim_type": "EXCLUSION",
                "exclusion_reason_claim": "STABLECOIN",
            },
        ],
        "proposals": [
            {
                "symbol": "AAAUSDT",
                "proposal_type": "AMBIGUOUS",
                "proposed_primary_sector": None,
                "proposed_secondary_sectors": [],
                "proposed_exclusion_reasons": [],
                "evidence_sha256": ["a", "b"],
            },
            {
                "symbol": "BBBUSDT",
                "proposal_type": "CLASSIFICATION",
                "proposed_primary_sector": "DEFI",
                "proposed_secondary_sectors": [],
                "proposed_exclusion_reasons": [],
                "evidence_sha256": ["c"],
            },
            {
                "symbol": "CCCUSDT",
                "proposal_type": "EXCLUSION",
                "proposed_primary_sector": None,
                "proposed_secondary_sectors": [],
                "proposed_exclusion_reasons": ["STABLECOIN"],
                "evidence_sha256": ["d"],
            },
        ],
    }


def _review(symbol, action, **extra):
    row = {
        "symbol": symbol,
        "decision_id": "D-" + symbol,
        "reviewer_id": "reviewer-1",
        "reviewed_at": "2026-10-06T00:00:00Z",
        "action": action,
        "review_basis": "Reviewed source evidence",
    }
    row.update(extra)
    return row


def test_select_primary_resolves_ambiguous_proposal_without_canonical_write():
    out = build_t3_reviews(
        t2=_t2(),
        review_rows=[
            _review(
                "AAAUSDT",
                "SELECT_PRIMARY",
                selected_primary_sector="ORACLE",
                selected_secondary_sectors=["INFRASTRUCTURE_WEB3_INFRA"],
            )
        ],
    )
    row = out["accepted_reviews"][0]
    assert row["disposition"] == "REVIEWED_CLASSIFICATION"
    assert row["selected_primary_sector"] == "ORACLE"
    assert row["selected_secondary_sectors"] == ["INFRASTRUCTURE_WEB3_INFRA"]
    assert row["canonical_write"] is False
    assert row["taxonomy_confidence"] is None
    assert out["canonical_registry_mutation"] is False


def test_accept_non_ambiguous_classification_proposal():
    out = build_t3_reviews(
        t2=_t2(),
        review_rows=[_review("BBBUSDT", "ACCEPT_PROPOSAL")],
    )
    row = out["accepted_reviews"][0]
    assert row["disposition"] == "REVIEWED_CLASSIFICATION"
    assert row["selected_primary_sector"] == "DEFI"


def test_accept_exclusion_requires_evidenced_reason():
    out = build_t3_reviews(
        t2=_t2(),
        review_rows=[_review("CCCUSDT", "ACCEPT_EXCLUSION")],
    )
    row = out["accepted_reviews"][0]
    assert row["disposition"] == "REVIEWED_EXCLUSION"
    assert row["selected_exclusion_reason"] == "STABLECOIN"


def test_ambiguous_proposal_cannot_use_generic_accept():
    out = build_t3_reviews(
        t2=_t2(),
        review_rows=[_review("AAAUSDT", "ACCEPT_PROPOSAL")],
    )
    assert out["counts"]["review_rows_accepted"] == 0
    assert out["rejected_reviews"][0]["reason"] == "AMBIGUOUS_PROPOSAL_REQUIRES_EXPLICIT_SELECTION"


def test_selected_primary_must_be_evidenced():
    out = build_t3_reviews(
        t2=_t2(),
        review_rows=[_review("AAAUSDT", "SELECT_PRIMARY", selected_primary_sector="RWA")],
    )
    assert out["rejected_reviews"][0]["reason"] == "SELECTED_PRIMARY_NOT_EVIDENCED"


def test_duplicate_symbol_review_is_rejected():
    out = build_t3_reviews(
        t2=_t2(),
        review_rows=[
            _review("BBBUSDT", "ACCEPT_PROPOSAL"),
            {**_review("BBBUSDT", "NEED_MORE_EVIDENCE"), "decision_id": "D2"},
        ],
    )
    assert out["counts"]["review_rows_accepted"] == 1
    assert out["counts"]["review_rows_rejected"] == 1
    assert out["rejected_reviews"][0]["reason"] == "DUPLICATE_REVIEW_DECISION"


def test_empty_t2_has_explicit_source_gap_and_zero_review_coverage():
    t2 = {
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "coverage": {
            "canonical_universe_resolution_coverage_pct": 8.148148148148149,
            "canonical_taxonomy_classification_coverage_pct": None,
        },
        "accepted_evidence": [],
        "proposals": [],
    }
    out = build_t3_reviews(t2=t2, review_rows=[])
    assert out["source_gap"] == "NO_T2_PROPOSALS_TO_REVIEW"
    assert out["counts"]["t2_proposals"] == 0
    assert out["coverage"]["proposal_review_coverage_pct"] == 0.0
    assert out["coverage"]["canonical_taxonomy_classification_coverage_pct"] is None
