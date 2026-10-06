from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals
from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews
from scripts.spot_v4_global_taxonomy_v2_merge_evidence_batch import merge_rows as merge_evidence
from scripts.spot_v4_global_taxonomy_v2_merge_review_batch import merge_rows as merge_reviews

ROOT = Path(__file__).resolve().parents[1]
BATCHES = (1, 2, 3, 4, 5, 6)
FRAMEWORK = ROOT / "config" / "spot_v4_global_taxonomy_v2_sector_framework.json"
EXPECTED_B6 = {"API3USDT","BANDUSDT","CELRUSDT","1INCHUSDT","COWUSDT","JTOUSDT","ETHFIUSDT","IOTXUSDT"}

def _path(kind: str, batch: int) -> Path:
    return ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / f"{kind}_batch_{batch:02d}_20261006.jsonl"

def _jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def _merged(kind: str):
    rows = []
    merger = merge_evidence if kind == "evidence" else merge_reviews
    for batch in BATCHES:
        rows = merger(rows, _jsonl(_path(kind, batch)))
    return rows

def _t1_for(symbols):
    return {
        "snapshot_at":"2026-10-05T23:59:59.999000Z",
        "coverage":{"universe_resolution_coverage_pct":8.148148148148149,"taxonomy_classification_coverage_pct":None},
        "registry":[{"symbol":s,"active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION"} for s in sorted(symbols)],
    }

def test_batch06_exact_symbols_and_official_sources():
    rows=_jsonl(_path("evidence",6))
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED_B6
    assert all(r["source_type"].startswith("OFFICIAL_PROJECT_") for r in rows)
    assert all(r["claim_type"]=="SECTOR_MEMBERSHIP" for r in rows)
    assert all(r["primary_sector_claim"]!="OTHER" for r in rows)
    assert all("OTHER" not in r.get("secondary_sector_claims",[]) for r in rows)

def test_batch06_review_matches_evidence_symbols():
    rows=_jsonl(_path("review",6))
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED_B6
    assert all(r["action"]=="ACCEPT_PROPOSAL" for r in rows)

def test_batches_01_through_06_merge_is_idempotent():
    evidence=_merged("evidence")
    reviews=_merged("review")
    assert len(evidence)==49
    assert len(reviews)==49
    assert merge_evidence(evidence,_jsonl(_path("evidence",6)))==evidence
    assert merge_reviews(reviews,_jsonl(_path("review",6)))==reviews

def test_batches_01_through_06_builds_49_reviewed_noncanonical_symbols():
    evidence=_merged("evidence")
    reviews=_merged("review")
    symbols={r["symbol"] for r in evidence}
    framework=json.loads(FRAMEWORK.read_text(encoding="utf-8"))
    t2=build_t2_proposals(t1=_t1_for(symbols),sector_framework=framework,evidence_rows=evidence,generated_at="T2")
    t3=build_t3_reviews(t2=t2,review_rows=reviews,generated_at="T3")
    assert t2["counts"]["evidence_rows_accepted"]==49
    assert t2["counts"]["evidence_rows_rejected"]==0
    assert t2["counts"]["proposals"]==49
    assert t2["counts"]["ambiguous_proposals"]==0
    assert t3["counts"]["reviewed_symbols"]==49
    assert t3["counts"]["review_rows_rejected"]==0
    assert t3["counts"]["unreviewed_proposals"]==0
    assert t3["coverage"]["proposal_review_coverage_pct"]==100.0
    assert t3["canonical_registry_mutation"] is False
    assert all(r["canonical_write"] is False for r in t3["accepted_reviews"])
