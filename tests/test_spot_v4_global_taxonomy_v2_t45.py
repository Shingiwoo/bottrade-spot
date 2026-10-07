from __future__ import annotations

import json
from pathlib import Path
import pytest

from screener_v33.spot_v4.global_taxonomy_v2_t45 import build_t45_canonical_registry

ROOT=Path(__file__).resolve().parents[1]
FRAMEWORK=json.loads((ROOT/"config"/"spot_v4_global_taxonomy_v2_sector_framework.json").read_text())
ANCHORS=json.loads((ROOT/"config"/"spot_v4_global_taxonomy_v2_anchor_policy.json").read_text())


def _t1():
    return {
        "snapshot_at":"2026-10-05T23:59:59.999000Z",
        "registry":[
            {"symbol":"ETHUSDT","active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION","primary_sector":None,"review_status":"REVIEW_REQUIRED"},
            {"symbol":"AAAUSDT","active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION","primary_sector":None,"review_status":"REVIEW_REQUIRED"},
            {"symbol":"LEGACYUSDT","active_at_snapshot":True,"resolution_status":"CLASSIFIED","primary_sector":"AI_DATA","review_status":"LEGACY_CARRIED_FORWARD","taxonomy_source":"LEGACY"},
        ],
    }


def _t3():
    return {
        "counts":{"review_rows_rejected":0,"unreviewed_proposals":0},
        "accepted_reviews":[
            {
                "symbol":"ETHUSDT","decision_id":"D-ETH","reviewer_id":"R","reviewed_at":"T",
                "disposition":"REVIEWED_CLASSIFICATION","selected_primary_sector":"L1_L2_SCALING",
                "selected_secondary_sectors":[],"selected_exclusion_reason":None,
                "source_evidence_sha256":["e1"],
            },
            {
                "symbol":"AAAUSDT","decision_id":"D-AAA","reviewer_id":"R","reviewed_at":"T",
                "disposition":"REVIEWED_EXCLUSION","selected_primary_sector":None,
                "selected_secondary_sectors":[],"selected_exclusion_reason":"STABLECOIN",
                "source_evidence_sha256":["e2"],
            },
        ],
    }


def test_t45_applies_eth_policy_preserves_btc_external_anchor_and_exposes_legacy_gap():
    out=build_t45_canonical_registry(t1=_t1(),t3=_t3(),sector_framework=FRAMEWORK,anchor_policy=ANCHORS,generated_at="G")
    by={r["symbol"]:r for r in out["registry"]}
    assert out["counts"]=={
        "active_universe":3,
        "classified":1,
        "explicitly_excluded":1,
        "pending_canonical_review":1,
        "resolved":2,
        "external_anchors":1,
        "t3_reviewed_inputs":2,
        "legacy_canonical_reviewed_inputs":0,
        "canonical_reviewed_inputs":2,
    }
    assert abs(out["coverage"]["universe_resolution_coverage_pct"]-(2/3*100))<1e-12
    assert out["coverage"]["taxonomy_classification_coverage_pct"] is None
    assert out["exhaustive"] is False
    assert by["ETHUSDT"]["primary_sector"]=="L1_SMART_CONTRACT"
    assert by["ETHUSDT"]["secondary_sectors"]==["STAKING_RESTAKING"]
    assert by["ETHUSDT"]["resolution_status"]=="CLASSIFIED_ANCHOR"
    assert by["ETHUSDT"]["rotation_scoring"]=="YES"
    assert by["LEGACYUSDT"]["resolution_status"]=="PENDING_CANONICAL_REVIEW"
    assert by["LEGACYUSDT"]["primary_sector"] is None
    assert by["LEGACYUSDT"]["provenance"]["legacy_primary_sector"]=="AI_DATA"
    btc=out["anchor_registry"][0]
    assert btc["symbol"]=="BTCUSDT"
    assert btc["primary_sector"]=="BTC_CORE"
    assert btc["rotation_scoring"]=="ANCHOR_ONLY"
    assert btc["rs_benchmark"] is True
    assert out["decision_authority"]=="NONE"
    assert out["execution_effect"]=="NONE"
    assert out["runtime_mutation"] is False


def test_t45_classification_coverage_is_only_defined_after_eligibility_is_fully_resolved():
    t1={"snapshot_at":"T","registry":[
        {"symbol":"AAAUSDT","active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION","primary_sector":None,"review_status":"REVIEW_REQUIRED"},
        {"symbol":"BBBUSDT","active_at_snapshot":True,"resolution_status":"PENDING_CLASSIFICATION","primary_sector":None,"review_status":"REVIEW_REQUIRED"},
    ]}
    t3={"counts":{"review_rows_rejected":0,"unreviewed_proposals":0},"accepted_reviews":[
        {"symbol":"AAAUSDT","decision_id":"A","reviewer_id":"R","reviewed_at":"T","disposition":"REVIEWED_CLASSIFICATION","selected_primary_sector":"DEFI","selected_secondary_sectors":[],"selected_exclusion_reason":None,"source_evidence_sha256":[]},
        {"symbol":"BBBUSDT","decision_id":"B","reviewer_id":"R","reviewed_at":"T","disposition":"REVIEWED_EXCLUSION","selected_primary_sector":None,"selected_secondary_sectors":[],"selected_exclusion_reason":"NON_ELIGIBLE","source_evidence_sha256":[]},
    ]}
    out=build_t45_canonical_registry(t1=t1,t3=t3,sector_framework=FRAMEWORK,anchor_policy=ANCHORS,generated_at="G")
    assert out["counts"]["pending_canonical_review"]==0
    assert out["coverage"]["universe_resolution_coverage_pct"]==100.0
    assert out["coverage"]["taxonomy_classification_coverage_pct"]==100.0
    assert out["coverage"]["taxonomy_classification_coverage_status"]=="RESOLVED"
    assert out["exhaustive"] is False


def test_t45_rejects_unclosed_t3():
    t3=_t3()
    t3["counts"]["unreviewed_proposals"]=1
    with pytest.raises(ValueError,match="T3_NOT_CLOSED"):
        build_t45_canonical_registry(t1=_t1(),t3=t3,sector_framework=FRAMEWORK,anchor_policy=ANCHORS)


def test_framework_has_canonical_anchor_sectors_and_no_other():
    sectors=set(FRAMEWORK["sectors"])
    assert "BTC_CORE" in sectors
    assert "L1_SMART_CONTRACT" in sectors
    assert "OTHER" not in sectors
