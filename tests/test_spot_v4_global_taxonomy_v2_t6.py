from __future__ import annotations

from screener_v33.spot_v4.global_taxonomy_v2_t6 import build_t6_primary_breadth_taxonomy
from screener_v33.spot_v4.capital_rotation_sector_map_v1 import build_sector_map


def _framework():
    return {
        "sectors": {
            "DEFI": {"label": "DeFi"},
            "AI_DATA_COMPUTE": {"label": "AI / Data / Compute"},
            "INFRASTRUCTURE_WEB3_INFRA": {"label": "Infrastructure / Web3 Infra"},
            "BTC_CORE": {"label": "Bitcoin Core / Market Anchor"},
        }
    }


def _canonical():
    return {
        "taxonomy_version": "TEST_CANONICAL",
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "counts": {
            "active_universe": 4,
            "resolved": 4,
            "pending_canonical_review": 0,
        },
        "coverage": {
            "universe_resolution_coverage_pct": 100.0,
        },
        "canonical_gaps": [],
        "registry": [
            {
                "symbol": "AUSDT",
                "active_at_snapshot": True,
                "resolution_status": "CLASSIFIED_ROTATION_ELIGIBLE",
                "eligible_for_rotation": True,
                "primary_sector": "DEFI",
                "secondary_sectors": ["AI_DATA_COMPUTE"],
                "canonical": True,
                "rotation_scoring": "YES",
            },
            {
                "symbol": "BUSDT",
                "active_at_snapshot": True,
                "resolution_status": "CLASSIFIED_ROTATION_ELIGIBLE",
                "eligible_for_rotation": True,
                "primary_sector": "AI_DATA_COMPUTE",
                "secondary_sectors": ["DEFI", "INFRASTRUCTURE_WEB3_INFRA"],
                "canonical": True,
                "rotation_scoring": "YES",
            },
            {
                "symbol": "CUSDT",
                "active_at_snapshot": True,
                "resolution_status": "EXPLICITLY_EXCLUDED",
                "eligible_for_rotation": False,
                "primary_sector": None,
                "secondary_sectors": [],
                "canonical": True,
                "rotation_scoring": "NO",
            },
            {
                "symbol": "DUSDT",
                "active_at_snapshot": True,
                "resolution_status": "CLASSIFIED_ANCHOR",
                "eligible_for_rotation": False,
                "primary_sector": "BTC_CORE",
                "secondary_sectors": [],
                "canonical": True,
                "rotation_scoring": "ANCHOR_ONLY",
            },
        ],
        "anchor_registry": [
            {
                "symbol": "BTCUSDT",
                "rotation_scoring": "ANCHOR_ONLY",
            }
        ],
    }


def _row(symbol: str, value: float):
    return {
        "symbol": symbol,
        "active_at_snapshot": True,
        "history": {
            "return_30d_0": value,
            "return_30d_1": value / 2,
            "trajectory_raw": 1.0,
        },
        "relative_strength": {
            "rs30_0": value / 10,
            "rs30_accel_raw": 1.0,
        },
    }


def test_t6_primary_only_membership_prevents_secondary_double_count():
    out=build_t6_primary_breadth_taxonomy(
        canonical=_canonical(),
        sector_framework=_framework(),
    )
    tax=out["primary_breadth_taxonomy"]
    assert tax["membership_policy"]=="PRIMARY_ONLY"
    assert tax["sectors"]["DEFI"]["symbols"]==["AUSDT"]
    assert tax["sectors"]["AI_DATA_COMPUTE"]["symbols"]==["BUSDT"]
    assert tax["sectors"]["INFRASTRUCTURE_WEB3_INFRA"]["symbols"]==[]
    assert tax["sectors"]["BTC_CORE"]["symbols"]==[]
    assert out["secondary_context"]["AI_DATA_COMPUTE"]==["AUSDT"]
    assert out["secondary_context"]["DEFI"]==["BUSDT"]
    assert out["secondary_context"]["INFRASTRUCTURE_WEB3_INFRA"]==["BUSDT"]
    assert out["counts"]["primary_assignment_count"]==2
    assert out["counts"]["unique_primary_members"]==2
    assert out["counts"]["secondary_context_assignments"]==3
    assert out["audits"]["primary_double_count_count"]==0
    assert out["audits"]["secondary_used_in_breadth_denominator"] is False


def test_t6_excluded_and_anchor_only_do_not_enter_primary_denominator():
    out=build_t6_primary_breadth_taxonomy(
        canonical=_canonical(),
        sector_framework=_framework(),
    )
    tax=out["primary_breadth_taxonomy"]
    assert tax["excluded_symbols"]==["CUSDT"]
    assert tax["active_anchor_only_symbols"]==["DUSDT"]
    assert tax["external_anchor_symbols"]==["BTCUSDT"]
    assert out["counts"]["rotation_eligible_primary_members"]==2
    assert out["counts"]["explicitly_excluded"]==1
    assert out["counts"]["active_anchor_only"]==1
    assert out["counts"]["external_anchor_only"]==1
    assert out["audits"]["excluded_overlap_primary"]==[]
    assert out["audits"]["active_anchor_overlap_primary"]==[]
    assert out["audits"]["external_anchor_overlap_primary"]==[]


def test_sector_map_uses_rotation_eligible_denominator_not_excluded_assets():
    out=build_t6_primary_breadth_taxonomy(
        canonical=_canonical(),
        sector_framework=_framework(),
    )
    rows=[_row("AUSDT",20),_row("BUSDT",30),_row("CUSDT",100),_row("DUSDT",200)]
    snap=build_sector_map(
        {"model":"MEM","snapshot_at":"T","rows":rows},
        out["primary_breadth_taxonomy"],
    )
    assert snap["membership_policy"]=="PRIMARY_ONLY"
    assert snap["counts"]["active_symbols"]==4
    assert snap["counts"]["eligible_active_symbols"]==2
    assert snap["counts"]["classified_active_symbols"]==2
    assert snap["counts"]["excluded_active_symbols"]==1
    assert snap["counts"]["anchor_only_active_symbols"]==1
    assert snap["counts"]["unclassified_active_symbols"]==0
    assert snap["taxonomy_coverage_pct"]==100.0
    assert snap["unclassified_symbols"]==[]
    assert snap["excluded_symbols"]==["CUSDT"]
    assert snap["anchor_only_symbols"]==["DUSDT"]


def test_sector_map_rejects_primary_only_duplicate_membership():
    tax={
        "membership_policy":"PRIMARY_ONLY",
        "sectors":{
            "A":{"symbols":["ONE"]},
            "B":{"symbols":["ONE"]},
        },
    }
    try:
        build_sector_map(
            {"rows":[_row("ONEUSDT",10)]},
            tax,
        )
    except ValueError as exc:
        assert "PRIMARY_ONLY_MEMBERSHIP_VIOLATION" in str(exc)
    else:
        raise AssertionError("duplicate primary membership must fail closed")


def test_sector_map_rejects_excluded_symbol_in_sector():
    tax={
        "membership_policy":"PRIMARY_ONLY",
        "excluded_symbols":["ONEUSDT"],
        "sectors":{"A":{"symbols":["ONE"]}},
    }
    try:
        build_sector_map(
            {"rows":[_row("ONEUSDT",10)]},
            tax,
        )
    except ValueError as exc:
        assert "EXCLUDED_SYMBOL_IN_SECTOR" in str(exc)
    else:
        raise AssertionError("excluded symbol sector overlap must fail closed")


def test_t6_stays_non_exhaustive_and_has_no_authority():
    out=build_t6_primary_breadth_taxonomy(
        canonical=_canonical(),
        sector_framework=_framework(),
    )
    assert out["taxonomy_exhaustive"] is False
    assert out["decision_authority"]=="NONE"
    assert out["execution_effect"]=="NONE"
    assert out["runtime_mutation"] is False
    assert out["primary_breadth_taxonomy"]["exhaustive"] is False


def test_t6_accepts_string_sector_labels_used_by_real_framework():
    framework={
        "sectors":{
            "DEFI":"DeFi",
            "AI_DATA_COMPUTE":"AI / Data / Compute",
            "INFRASTRUCTURE_WEB3_INFRA":"Infrastructure / Web3 Infra",
            "BTC_CORE":"Bitcoin Core / Market Anchor",
        }
    }
    out=build_t6_primary_breadth_taxonomy(
        canonical=_canonical(),
        sector_framework=framework,
    )
    assert out["primary_breadth_taxonomy"]["sectors"]["DEFI"]["label"]=="DeFi"
    assert out["primary_breadth_taxonomy"]["sectors"]["BTC_CORE"]["label"]=="Bitcoin Core / Market Anchor"


def test_sector_map_complete_coverage_but_non_exhaustive_is_audit_pending_not_unclassified():
    out=build_t6_primary_breadth_taxonomy(
        canonical=_canonical(),
        sector_framework=_framework(),
    )
    snap=build_sector_map(
        {
            "model":"MEM",
            "snapshot_at":"T",
            "rows":[_row("AUSDT",20),_row("BUSDT",30),_row("CUSDT",100),_row("DUSDT",200)],
        },
        out["primary_breadth_taxonomy"],
    )
    assert snap["taxonomy_coverage_state"]=="COMPLETE_COVERAGE_AUDIT_PENDING"
    assert snap["promotion_eligible"] is False
    assert snap["promotion_blocked_reason"]=="NON_EXHAUSTIVE_TAXONOMY"
    assert snap["counts"]["unclassified_active_symbols"]==0
