from __future__ import annotations
import json
from pathlib import Path
from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals
from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews
from scripts.spot_v4_global_taxonomy_v2_merge_evidence_batch import merge_rows as merge_evidence
from scripts.spot_v4_global_taxonomy_v2_merge_review_batch import merge_rows as merge_reviews

ROOT=Path(__file__).resolve().parents[1]
BATCHES=tuple(range(1,50))
FRAMEWORK=ROOT/"config"/"spot_v4_global_taxonomy_v2_sector_framework.json"
EXPECTED={"AGPUBUSDT","CYPHBUSDT","ATUSDT","AUSDT","GENIUSUSDT","GRAMUSDT","OPGUSDT","CHIPUSDT"}
EXCLUSIONS={"AGPUBUSDT","CYPHBUSDT"}
EXCLUSION_REASON="TOKENIZED_SECURITY_NON_CRYPTO_ROTATION"

def _path(kind,b):
    date="20261006" if b<=15 else "20261007"
    return ROOT/"research_inputs"/"spot_v4_global_taxonomy_v2"/f"{kind}_batch_{b:02d}_{date}.jsonl"
def _jsonl(p): return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def _merged(kind):
    rows=[]; fn=merge_evidence if kind=="evidence" else merge_reviews
    for b in BATCHES: rows=fn(rows,_jsonl(_path(kind,b)))
    return rows
def _t1(symbols):
    return {"snapshot_at":"2026-10-05T23:59:59.999000Z","coverage":{"universe_resolution_coverage_pct":8.148148148148149,"taxonomy_classification_coverage_pct":None},"registry":[{"symbol":s,"active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION"} for s in sorted(symbols)]}

def test_batch49_exact_symbols_and_semantics():
    rows=_jsonl(_path("evidence",49))
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED
    by={r["symbol"]:r for r in rows}
    for s in EXCLUSIONS:
        assert by[s]["claim_type"]=="EXCLUSION"
        assert by[s]["exclusion_reason_claim"]==EXCLUSION_REASON
    assert by["ATUSDT"]["primary_sector_claim"]=="ORACLE"
    assert by["AUSDT"]["primary_sector_claim"]=="L1_L2_SCALING"
    assert by["GENIUSUSDT"]["primary_sector_claim"]=="DEX_TRADING_PERPS"
    assert by["GRAMUSDT"]["primary_sector_claim"]=="L1_L2_SCALING"
    assert by["OPGUSDT"]["primary_sector_claim"]=="AI_DATA_COMPUTE"
    assert by["CHIPUSDT"]["primary_sector_claim"]=="RWA"
    assert all("OTHER" not in r.get("secondary_sector_claims",[]) for r in rows)

def test_batch49_reviews_match():
    rows=_jsonl(_path("review",49))
    assert len(rows)==8
    by={r["symbol"]:r for r in rows}
    for s in EXCLUSIONS: assert by[s]["action"]=="ACCEPT_EXCLUSION"
    assert all(r["action"]=="ACCEPT_PROPOSAL" for s,r in by.items() if s not in EXCLUSIONS)

def test_batches_01_through_49_builds_393_reviewed_noncanonical():
    e=_merged("evidence"); rr=_merged("review")
    assert len(e)==393 and len(rr)==393
    fw=json.loads(FRAMEWORK.read_text())
    t2=build_t2_proposals(t1=_t1({r["symbol"] for r in e}),sector_framework=fw,evidence_rows=e,generated_at="T2")
    t3=build_t3_reviews(t2=t2,review_rows=rr,generated_at="T3")
    assert t2["counts"]["evidence_rows_accepted"]==393
    assert t2["counts"]["evidence_rows_rejected"]==0
    assert t2["counts"]["proposals"]==393
    assert t2["counts"]["ambiguous_proposals"]==0
    assert t3["counts"]["reviewed_symbols"]==393
    assert t3["counts"]["review_rows_rejected"]==0
    assert t3["counts"]["unreviewed_proposals"]==0
    p={r["symbol"]:r for r in t2["proposals"]}; rv={r["symbol"]:r for r in t3["accepted_reviews"]}
    for s in EXCLUSIONS:
        assert p[s]["proposal_type"]=="EXCLUSION"
        assert rv[s]["disposition"]=="REVIEWED_EXCLUSION"
        assert rv[s]["selected_exclusion_reason"]==EXCLUSION_REASON
    assert t3["canonical_registry_mutation"] is False
    assert all(x["canonical_write"] is False for x in t3["accepted_reviews"])
