from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals
from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews
from scripts.spot_v4_global_taxonomy_v2_merge_review_batch import merge_rows as merge_review_rows


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "evidence_batch_01_20261006.jsonl"
REVIEWS = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "review_batch_01_20261006.jsonl"
FRAMEWORK = ROOT / "config" / "spot_v4_global_taxonomy_v2_sector_framework.json"
EXPECTED = {
    "ADAUSDT",
    "ALGOUSDT",
    "AVAXUSDT",
    "BNBUSDT",
    "ETHUSDT",
    "EGLDUSDT",
    "CFXUSDT",
    "CELOUSDT",
    "ASTRUSDT",
}


def _jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _t1():
    return {
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "coverage": {
            "universe_resolution_coverage_pct": 8.148148148148149,
            "taxonomy_classification_coverage_pct": None,
        },
        "registry": [
            {
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "PENDING_CLASSIFICATION",
            }
            for symbol in sorted(EXPECTED)
        ],
    }


def test_review_batch01_matches_evidence_symbols_exactly():
    rows = _jsonl(REVIEWS)
    assert len(rows) == 9
    assert {row["symbol"] for row in rows} == EXPECTED
    assert all(row["action"] == "ACCEPT_PROPOSAL" for row in rows)
    assert all(row["reviewer_id"] == "ASSISTANT_SOURCE_REVIEW_V1" for row in rows)


def test_review_batch01_merge_is_idempotent():
    rows = _jsonl(REVIEWS)
    merged = merge_review_rows([], rows)
    assert len(merged) == 9
    assert merge_review_rows(merged, rows) == merged


def test_batch01_evidence_then_review_yields_reviewed_research_only_rows():
    framework = json.loads(FRAMEWORK.read_text(encoding="utf-8"))
    t2 = build_t2_proposals(
        t1=_t1(),
        sector_framework=framework,
        evidence_rows=_jsonl(EVIDENCE),
        generated_at="T2",
    )
    t3 = build_t3_reviews(
        t2=t2,
        review_rows=_jsonl(REVIEWS),
        generated_at="T3",
    )
    assert t2["counts"]["proposals"] == 9
    assert t3["counts"]["review_rows_accepted"] == 9
    assert t3["counts"]["review_rows_rejected"] == 0
    assert t3["counts"]["reviewed_symbols"] == 9
    assert t3["counts"]["unreviewed_proposals"] == 0
    assert t3["coverage"]["proposal_review_coverage_pct"] == 100.0
    assert t3["canonical_registry_mutation"] is False
    assert all(row["canonical_write"] is False for row in t3["accepted_reviews"])
    assert all(row["taxonomy_confidence"] is None for row in t3["accepted_reviews"])
