from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals
from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews
from scripts.spot_v4_global_taxonomy_v2_merge_evidence_batch import merge_rows as merge_evidence
from scripts.spot_v4_global_taxonomy_v2_merge_review_batch import merge_rows as merge_reviews

ROOT = Path(__file__).resolve().parents[1]
B1E = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "evidence_batch_01_20261006.jsonl"
B1R = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "review_batch_01_20261006.jsonl"
B2E = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "evidence_batch_02_20261006.jsonl"
B2R = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "review_batch_02_20261006.jsonl"
B3E = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "evidence_batch_03_20261006.jsonl"
B3R = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "review_batch_03_20261006.jsonl"
FRAMEWORK = ROOT / "config" / "spot_v4_global_taxonomy_v2_sector_framework.json"
EXPECTED_B3 = {"TIAUSDT","ATOMUSDT","AXSUSDT","GALAUSDT","CAKEUSDT","CRVUSDT","COMPUSDT","LDOUSDT"}

def _jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def _t1_for(symbols):
    return {
        "snapshot_at":"2026-10-05T23:59:59.999000Z",
        "coverage":{"universe_resolution_coverage_pct":8.148148148148149,"taxonomy_classification_coverage_pct":None},
        "registry":[{"symbol":s,"active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION"} for s in sorted(symbols)],
    }

def test_batch03_exact_symbols_and_official_sources():
    rows=_jsonl(B3E)
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED_B3
    assert all(r["source_type"].startswith("OFFICIAL_PROJECT_") for r in rows)
    assert all(r["claim_type"]=="SECTOR_MEMBERSHIP" for r in rows)
    assert all(r["primary_sector_claim"]!="OTHER" for r in rows)
    assert all("OTHER" not in r.get("secondary_sector_claims",[]) for r in rows)

def test_batch03_review_matches_evidence_symbols():
    rows=_jsonl(B3R)
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED_B3
    assert all(r["action"]=="ACCEPT_PROPOSAL" for r in rows)

def test_batches_01_02_03_merge_is_idempotent():
    e=merge_evidence(_jsonl(B1E),_jsonl(B2E))
    merged=merge_evidence(e,_jsonl(B3E))
    assert len(merged)==25
    assert merge_evidence(merged,_jsonl(B3E))==merged
    rr=merge_reviews(_jsonl(B1R),_jsonl(B2R))
    merged_r=merge_reviews(rr,_jsonl(B3R))
    assert len(merged_r)==25
    assert merge_reviews(merged_r,_jsonl(B3R))==merged_r

def test_batches_01_02_03_builds_25_reviewed_noncanonical_symbols():
    e=merge_evidence(merge_evidence(_jsonl(B1E),_jsonl(B2E)),_jsonl(B3E))
    rr=merge_reviews(merge_reviews(_jsonl(B1R),_jsonl(B2R)),_jsonl(B3R))
    symbols={r["symbol"] for r in e}
    framework=json.loads(FRAMEWORK.read_text(encoding="utf-8"))
    t2=build_t2_proposals(t1=_t1_for(symbols),sector_framework=framework,evidence_rows=e,generated_at="T2")
    t3=build_t3_reviews(t2=t2,review_rows=rr,generated_at="T3")
    assert t2["counts"]["evidence_rows_accepted"]==25
    assert t2["counts"]["evidence_rows_rejected"]==0
    assert t2["counts"]["proposals"]==25
    assert t2["counts"]["ambiguous_proposals"]==0
    assert t3["counts"]["reviewed_symbols"]==25
    assert t3["counts"]["review_rows_rejected"]==0
    assert t3["counts"]["unreviewed_proposals"]==0
    assert t3["coverage"]["proposal_review_coverage_pct"]==100.0
    assert t3["canonical_registry_mutation"] is False
    assert all(r["canonical_write"] is False for r in t3["accepted_reviews"])
