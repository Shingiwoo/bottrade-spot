from __future__ import annotations

import hashlib
import json

import pytest

from screener_v33.spot_v4.global_taxonomy_v2_t7 import (
    build_t7_confidence_provenance_audit,
)


def _sha(value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _fixtures(source_type="OFFICIAL_PROJECT_DOCUMENTATION"):
    ev={
        "symbol":"AAAUSDT",
        "source_id":"SRC1",
        "source_url":"https://example.org/docs",
        "source_type":source_type,
        "source_timestamp":None,
        "retrieved_at":"2026-10-07T00:00:00Z",
        "source_hash":None,
        "claim_type":"SECTOR_MEMBERSHIP",
        "claim_basis":"Official source supports DeFi classification.",
        "primary_sector_claim":"DEFI",
        "secondary_sector_claims":[],
        "exclusion_reason_claim":None,
    }
    ev["evidence_sha256"]=_sha(ev)
    review={
        "symbol":"AAAUSDT",
        "decision_id":"D1",
        "reviewer_id":"R1",
        "reviewed_at":"2026-10-07T00:01:00Z",
        "action":"ACCEPT_PROPOSAL",
        "review_basis":"Evidence reviewed.",
        "disposition":"REVIEWED_CLASSIFICATION",
        "selected_primary_sector":"DEFI",
        "selected_secondary_sectors":[],
        "selected_exclusion_reason":None,
        "source_evidence_sha256":[ev["evidence_sha256"]],
    }
    canonical={
        "taxonomy_version":"V2",
        "snapshot_at":"2026-10-05T23:59:59Z",
        "counts":{"active_universe":1,"resolved":1,"pending_canonical_review":0},
        "coverage":{"universe_resolution_coverage_pct":100.0},
        "canonical_gaps":[],
        "registry":[{
            "symbol":"AAAUSDT",
            "active_at_snapshot":True,
            "resolution_status":"CLASSIFIED_ROTATION_ELIGIBLE",
            "eligible_for_rotation":True,
            "primary_sector":"DEFI",
            "secondary_sectors":[],
            "taxonomy_confidence":None,
            "confidence_status":"PENDING_T7_AUDIT",
            "taxonomy_source":"T3:D1",
            "taxonomy_version":"V2",
            "valid_from":"2026-10-05T23:59:59Z",
            "exclusion_reason":None,
            "review_status":"T4_CANONICAL_REVIEWED",
            "canonical":True,
            "role":"ROTATION_MEMBER",
            "rotation_scoring":"YES",
            "rs_benchmark":False,
            "provenance":{
                "source_layer":"T3_REVIEW",
                "decision_id":"D1",
                "reviewer_id":"R1",
                "reviewed_at":"2026-10-07T00:01:00Z",
                "source_evidence_sha256":[ev["evidence_sha256"]],
                "policy_override":None,
            },
        }],
        "anchor_registry":[{
            "symbol":"BTCUSDT",
            "external_anchor":True,
            "resolution_status":"CLASSIFIED_ANCHOR",
            "eligible_for_rotation":False,
            "primary_sector":"BTC_CORE",
            "secondary_sectors":[],
            "taxonomy_confidence":None,
            "confidence_status":"PENDING_T7_AUDIT",
            "taxonomy_source":"CANONICAL_HANDOFF_20261006",
            "taxonomy_version":"V2",
            "valid_from":"2026-10-05T23:59:59Z",
            "review_status":"CANONICAL_POLICY_ANCHOR",
            "canonical":True,
            "role":"MARKET_ANCHOR_RS_BENCHMARK",
            "rotation_scoring":"ANCHOR_ONLY",
            "rs_benchmark":True,
            "provenance":{"source_layer":"CANONICAL_ANCHOR_POLICY","source_policy":"CANONICAL_HANDOFF_20261006"},
        }],
    }
    t2={"counts":{"evidence_rows_rejected":0},"accepted_evidence":[ev]}
    t3={"counts":{"review_rows_rejected":0,"unreviewed_proposals":0},"accepted_reviews":[review]}
    policy={
        "source_policy":"CANONICAL_HANDOFF_20261006",
        "external_anchors":{
            "BTCUSDT":{
                "primary_sector":"BTC_CORE",
                "rotation_scoring":"ANCHOR_ONLY",
                "rs_benchmark":True,
                "role":"MARKET_ANCHOR_RS_BENCHMARK",
            }
        },
    }
    return canonical,t2,t3,policy


def test_t7_high_source_and_anchor_pass():
    canonical,t2,t3,policy=_fixtures()
    out=build_t7_confidence_provenance_audit(
        canonical=canonical,t2=t2,t3=t3,legacy_review_rows=[],anchor_policy=policy
    )
    assert out["t7_status"]=="PASS"
    assert out["counts"]["high"]==1
    assert out["counts"]["medium"]==0
    assert out["counts"]["low"]==0
    assert out["metrics"]["confidence_coverage_pct"]==100.0
    assert out["metrics"]["high_plus_medium_pct"]==100.0
    assert out["counts"]["external_anchors_audited"]==1
    assert out["audited_registry"][0]["taxonomy_confidence"]=="HIGH"
    assert out["audited_anchor_registry"][0]["taxonomy_confidence"]=="HIGH"
    assert out["taxonomy_exhaustive"] is False


@pytest.mark.parametrize(
    ("source_type","expected"),
    [
        ("OFFICIAL_PROJECT_DOCUMENTATION","HIGH"),
        ("OFFICIAL_PROJECT_WHITEPAPER","HIGH"),
        ("OFFICIAL_PROJECT_REPOSITORY","HIGH"),
        ("OFFICIAL_PROJECT_SUPPORT","HIGH"),
        ("OFFICIAL_PROJECT_WEBSITE","MEDIUM"),
        ("OFFICIAL_EXCHANGE_ANNOUNCEMENT","MEDIUM"),
        ("OFFICIAL_EXCHANGE_RESEARCH","MEDIUM"),
        ("OFFICIAL_ECOSYSTEM_BLOG","MEDIUM"),
        ("OFFICIAL_PROJECT_SOCIAL","LOW"),
    ],
)
def test_t7_confidence_is_deterministic_from_source_authority(source_type,expected):
    canonical,t2,t3,policy=_fixtures(source_type)
    out=build_t7_confidence_provenance_audit(
        canonical=canonical,t2=t2,t3=t3,legacy_review_rows=[],anchor_policy=policy
    )
    assert out["audited_registry"][0]["taxonomy_confidence"]==expected


def test_t7_rejects_tampered_evidence_hash():
    canonical,t2,t3,policy=_fixtures()
    t2["accepted_evidence"][0]["claim_basis"]="tampered"
    with pytest.raises(ValueError,match="EVIDENCE_HASH_MISMATCH"):
        build_t7_confidence_provenance_audit(
            canonical=canonical,t2=t2,t3=t3,legacy_review_rows=[],anchor_policy=policy
        )


def test_t7_reports_missing_canonical_hash_link_as_provenance_failure():
    canonical,t2,t3,policy=_fixtures()
    canonical["registry"][0]["provenance"]["source_evidence_sha256"]=[]
    out=build_t7_confidence_provenance_audit(
        canonical=canonical,t2=t2,t3=t3,legacy_review_rows=[],anchor_policy=policy
    )
    assert out["t7_status"]=="FAIL"
    assert out["counts"]["audited_active_rows"]==0
    assert out["counts"]["provenance_failures"]==1
    assert out["gates"]["provenance_complete"] is False


def test_t7_unknown_source_type_fails_closed():
    canonical,t2,t3,policy=_fixtures("UNVERIFIED_BLOG")
    with pytest.raises(ValueError,match="UNSUPPORTED_CONFIDENCE_SOURCE_TYPE"):
        build_t7_confidence_provenance_audit(
            canonical=canonical,t2=t2,t3=t3,legacy_review_rows=[],anchor_policy=policy
        )


def test_t7_legacy_review_hash_and_source_are_audited():
    canonical,t2,t3,policy=_fixtures()
    canonical["counts"]={"active_universe":1,"resolved":1,"pending_canonical_review":0}
    legacy={
        "symbol":"GTCUSDT",
        "decision_id":"L1",
        "reviewer_id":"R",
        "reviewed_at":"2026-10-07T01:00:00Z",
        "review_basis":"First-party review.",
        "primary_sector":"INFRASTRUCTURE_WEB3_INFRA",
        "secondary_sectors":["SOCIAL_CONSUMER"],
        "source_url":"https://gtc.gitcoin.co/",
        "source_type":"OFFICIAL_PROJECT_WEBSITE",
        "claim_basis":"Official source.",
    }
    ev={
        "symbol":"GTCUSDT",
        "source_url":legacy["source_url"],
        "source_type":legacy["source_type"],
        "claim_basis":legacy["claim_basis"],
        "primary_sector":legacy["primary_sector"],
        "secondary_sectors":legacy["secondary_sectors"],
    }
    canonical["registry"]=[{
        "symbol":"GTCUSDT",
        "active_at_snapshot":True,
        "resolution_status":"CLASSIFIED_ROTATION_ELIGIBLE",
        "eligible_for_rotation":True,
        "primary_sector":"INFRASTRUCTURE_WEB3_INFRA",
        "secondary_sectors":["SOCIAL_CONSUMER"],
        "taxonomy_confidence":None,
        "confidence_status":"PENDING_T7_AUDIT",
        "taxonomy_source":"T45_LEGACY:L1",
        "taxonomy_version":"V2",
        "valid_from":"2026-10-05T23:59:59Z",
        "exclusion_reason":None,
        "review_status":"T4_CANONICAL_LEGACY_REVIEWED",
        "canonical":True,
        "role":"ROTATION_MEMBER",
        "rotation_scoring":"YES",
        "rs_benchmark":False,
        "provenance":{
            "source_layer":"T45_LEGACY_CANONICAL_REVIEW",
            "decision_id":"L1",
            "reviewer_id":"R",
            "reviewed_at":"2026-10-07T01:00:00Z",
            "source_evidence_sha256":[_sha(ev)],
            "source_url":legacy["source_url"],
            "source_type":legacy["source_type"],
            "claim_basis":legacy["claim_basis"],
            "policy_override":None,
        },
    }]
    t2={"counts":{"evidence_rows_rejected":0},"accepted_evidence":[]}
    t3={"counts":{"review_rows_rejected":0,"unreviewed_proposals":0},"accepted_reviews":[]}
    out=build_t7_confidence_provenance_audit(
        canonical=canonical,t2=t2,t3=t3,legacy_review_rows=[legacy],anchor_policy=policy
    )
    assert out["t7_status"]=="PASS"
    assert out["audited_registry"][0]["taxonomy_confidence"]=="MEDIUM"
    assert out["audited_registry"][0]["confidence_basis"]["source_urls"]==["https://gtc.gitcoin.co/"]
