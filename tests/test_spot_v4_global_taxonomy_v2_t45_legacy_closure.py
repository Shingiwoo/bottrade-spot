from __future__ import annotations

import json
from pathlib import Path
import pytest

from screener_v33.spot_v4.global_taxonomy_v2_t45 import build_t45_canonical_registry

ROOT=Path(__file__).resolve().parents[1]
FRAMEWORK=json.loads((ROOT/"config"/"spot_v4_global_taxonomy_v2_sector_framework.json").read_text())
ANCHORS=json.loads((ROOT/"config"/"spot_v4_global_taxonomy_v2_anchor_policy.json").read_text())
LEGACY_PATH=ROOT/"research_inputs"/"spot_v4_global_taxonomy_v2"/"canonical_legacy_review_20261007.jsonl"
EXPECTED={"GTCUSDT","KMNOUSDT","NIGHTUSDT","NILUSDT","SENTUSDT","VTHOUSDT","WLDUSDT","ZAMAUSDT"}

def _rows():
    return [json.loads(x) for x in LEGACY_PATH.read_text().splitlines() if x.strip()]

def test_legacy_review_input_exact_symbols_and_no_other():
    rows=_rows()
    assert len(rows)==8
    assert {r["symbol"] for r in rows}==EXPECTED
    assert all(r["primary_sector"]!="OTHER" for r in rows)
    assert all("OTHER" not in r.get("secondary_sectors",[]) for r in rows)
    by={r["symbol"]:r for r in rows}
    assert by["GTCUSDT"]["primary_sector"]=="INFRASTRUCTURE_WEB3_INFRA"
    assert by["KMNOUSDT"]["primary_sector"]=="DEFI"
    assert by["NIGHTUSDT"]["primary_sector"]=="PRIVACY"
    assert by["NILUSDT"]["secondary_sectors"]==["AI_DATA_COMPUTE","INFRASTRUCTURE_WEB3_INFRA"]
    assert by["SENTUSDT"]["primary_sector"]=="AI_DATA_COMPUTE"
    assert by["VTHOUSDT"]["primary_sector"]=="L1_L2_SCALING"
    assert by["WLDUSDT"]["primary_sector"]=="SOCIAL_CONSUMER"
    assert by["ZAMAUSDT"]["primary_sector"]=="PRIVACY"

def test_legacy_review_closes_only_legacy_carried_forward_gap():
    legacy=_rows()[:2]
    t1={"snapshot_at":"T","registry":[
        {"symbol":"GTCUSDT","active_at_snapshot":True,"resolution_status":"CLASSIFIED","primary_sector":"INFRASTRUCTURE","review_status":"LEGACY_CARRIED_FORWARD","taxonomy_source":"LEGACY"},
        {"symbol":"KMNOUSDT","active_at_snapshot":True,"resolution_status":"CLASSIFIED","primary_sector":"DEFI","review_status":"LEGACY_CARRIED_FORWARD","taxonomy_source":"LEGACY"},
        {"symbol":"AAAUSDT","active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION","primary_sector":None,"review_status":"REVIEW_REQUIRED"},
    ]}
    t3={"counts":{"review_rows_rejected":0,"unreviewed_proposals":0},"accepted_reviews":[
        {"symbol":"AAAUSDT","decision_id":"AAA","reviewer_id":"R","reviewed_at":"T","disposition":"REVIEWED_CLASSIFICATION","selected_primary_sector":"DEFI","selected_secondary_sectors":[],"selected_exclusion_reason":None,"source_evidence_sha256":["x"]},
    ]}
    out=build_t45_canonical_registry(
        t1=t1,t3=t3,sector_framework=FRAMEWORK,anchor_policy=ANCHORS,
        legacy_review_rows=legacy,generated_at="G",
    )
    by={r["symbol"]:r for r in out["registry"]}
    assert out["counts"]["pending_canonical_review"]==0
    assert out["counts"]["resolved"]==3
    assert out["counts"]["legacy_canonical_reviewed_inputs"]==2
    assert out["counts"]["canonical_reviewed_inputs"]==3
    assert out["coverage"]["universe_resolution_coverage_pct"]==100.0
    assert out["coverage"]["taxonomy_classification_coverage_pct"]==100.0
    assert by["GTCUSDT"]["primary_sector"]=="INFRASTRUCTURE_WEB3_INFRA"
    assert by["GTCUSDT"]["review_status"]=="T4_CANONICAL_LEGACY_REVIEWED"
    assert by["GTCUSDT"]["taxonomy_source"].startswith("T45_LEGACY:")
    assert by["GTCUSDT"]["provenance"]["source_layer"]=="T45_LEGACY_CANONICAL_REVIEW"
    assert by["KMNOUSDT"]["primary_sector"]=="DEFI"
    assert out["exhaustive"] is False

def test_legacy_review_cannot_override_t3_reviewed_symbol():
    row=_rows()[0]
    t1={"snapshot_at":"T","registry":[
        {"symbol":"GTCUSDT","active_at_snapshot":True,"resolution_status":"CLASSIFIED","primary_sector":"INFRASTRUCTURE","review_status":"LEGACY_CARRIED_FORWARD"},
    ]}
    t3={"counts":{"review_rows_rejected":0,"unreviewed_proposals":0},"accepted_reviews":[
        {"symbol":"GTCUSDT","decision_id":"D","reviewer_id":"R","reviewed_at":"T","disposition":"REVIEWED_CLASSIFICATION","selected_primary_sector":"DEFI","selected_secondary_sectors":[],"selected_exclusion_reason":None,"source_evidence_sha256":[]},
    ]}
    with pytest.raises(ValueError,match="LEGACY_CANONICAL_REVIEW_OVERLAPS_T3"):
        build_t45_canonical_registry(
            t1=t1,t3=t3,sector_framework=FRAMEWORK,anchor_policy=ANCHORS,
            legacy_review_rows=[row],
        )

def test_legacy_review_requires_legacy_carried_forward_t1_row():
    row=_rows()[0]
    t1={"snapshot_at":"T","registry":[
        {"symbol":"GTCUSDT","active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION","primary_sector":None,"review_status":"REVIEW_REQUIRED"},
    ]}
    t3={"counts":{"review_rows_rejected":0,"unreviewed_proposals":0},"accepted_reviews":[]}
    with pytest.raises(ValueError,match="LEGACY_CANONICAL_REVIEW_NOT_LEGACY"):
        build_t45_canonical_registry(
            t1=t1,t3=t3,sector_framework=FRAMEWORK,anchor_policy=ANCHORS,
            legacy_review_rows=[row],
        )
