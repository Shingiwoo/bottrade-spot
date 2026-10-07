from __future__ import annotations
import json
from pathlib import Path
from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals
from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews
from scripts.spot_v4_global_taxonomy_v2_merge_evidence_batch import merge_rows as merge_evidence
from scripts.spot_v4_global_taxonomy_v2_merge_review_batch import merge_rows as merge_reviews

ROOT=Path(__file__).resolve().parents[1]
BATCHES=tuple(range(1,28))
FRAMEWORK=ROOT/"config"/"spot_v4_global_taxonomy_v2_sector_framework.json"
EXPECTED={"ACMUSDT","ASRUSDT","ATMUSDT","BARUSDT","CITYUSDT","JUVUSDT","OGUSDT","PSGUSDT"}
EXPECTED_SOURCES={
"ACMUSDT":"https://www.chiliz.com/chiliz-unveils-sportfi-ecosystem-with-25-key-partnerships-empowering-sports-brands-to-launch-innovative-products/",
"ASRUSDT":"https://www.chiliz.com/chiliz-unveils-sportfi-ecosystem-with-25-key-partnerships-empowering-sports-brands-to-launch-innovative-products/",
"ATMUSDT":"https://www.chiliz.com/atletico-de-madrid-launch-cryptocurrency-powered-atm-fan-token-on-socios-com/",
"BARUSDT":"https://www.chiliz.com/fc-barcelona-chiliz-join-forces-in-a-new-global-blockchain-alliance-2/",
"CITYUSDT":"https://www.chiliz.com/manchester-city-to-launch-fan-token-on-socios-com/",
"JUVUSDT":"https://www.chiliz.com/juventus-juv-fan-token-trading-starts-today-at-3pm-cet-april-15th-on-chiliz-net/",
"OGUSDT":"https://www.chiliz.com/chiliz-launch-chiliz-net-worlds-first-crypto-exchange-for-sports-entertainment/",
"PSGUSDT":"https://www.chiliz.com/chiliz-unveils-sportfi-ecosystem-with-25-key-partnerships-empowering-sports-brands-to-launch-innovative-products/",
}
def _path(kind,b):
    date="20261006" if b<=15 else "20261007"
    return ROOT/"research_inputs"/"spot_v4_global_taxonomy_v2"/f"{kind}_batch_{b:02d}_{date}.jsonl"
def _jsonl(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
def _merged(kind):
    rows=[]
    fn=merge_evidence if kind=="evidence" else merge_reviews
    for b in BATCHES: rows=fn(rows,_jsonl(_path(kind,b)))
    return rows
def _t1(symbols):
    return {"snapshot_at":"2026-10-05T23:59:59.999000Z","coverage":{"universe_resolution_coverage_pct":8.148148148148149,"taxonomy_classification_coverage_pct":None},"registry":[{"symbol":s,"active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION"} for s in sorted(symbols)]}
def test_batch27_exact_symbols_and_official_sources():
    rows=_jsonl(_path("evidence",27))
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED
    assert {r["symbol"]:r["source_url"] for r in rows}==EXPECTED_SOURCES
    assert all(r["source_type"].startswith("OFFICIAL_PROJECT_") for r in rows)
    assert all(r["claim_type"]=="SECTOR_MEMBERSHIP" for r in rows)
    assert all(r["primary_sector_claim"]!="OTHER" for r in rows)
    assert all("OTHER" not in r.get("secondary_sector_claims",[]) for r in rows)
def test_batch27_reviews_match():
    rows=_jsonl(_path("review",27))
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED
    assert all(r["action"]=="ACCEPT_PROPOSAL" for r in rows)
def test_batches_01_through_27_builds_217_reviewed_noncanonical():
    e=_merged("evidence"); rr=_merged("review")
    assert len(e)==217 and len(rr)==217
    fw=json.loads(FRAMEWORK.read_text())
    t2=build_t2_proposals(t1=_t1({r["symbol"] for r in e}),sector_framework=fw,evidence_rows=e,generated_at="T2")
    t3=build_t3_reviews(t2=t2,review_rows=rr,generated_at="T3")
    assert t2["counts"]["evidence_rows_accepted"]==217
    assert t2["counts"]["evidence_rows_rejected"]==0
    assert t2["counts"]["proposals"]==217
    assert t2["counts"]["ambiguous_proposals"]==0
    assert t3["counts"]["reviewed_symbols"]==217
    assert t3["counts"]["review_rows_rejected"]==0
    assert t3["counts"]["unreviewed_proposals"]==0
    assert t3["canonical_registry_mutation"] is False
    assert all(r["canonical_write"] is False for r in t3["accepted_reviews"])
