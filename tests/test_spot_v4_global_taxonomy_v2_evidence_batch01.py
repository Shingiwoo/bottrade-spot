from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals
from scripts.spot_v4_global_taxonomy_v2_merge_evidence_batch import merge_rows


ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "research_inputs" / "spot_v4_global_taxonomy_v2" / "evidence_batch_01_20261006.jsonl"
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


def _rows():
    return [
        json.loads(line)
        for line in BATCH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_batch01_has_exact_expected_symbols_and_no_other():
    rows = _rows()
    assert len(rows) == 9
    assert {row["symbol"] for row in rows} == EXPECTED
    assert all(row["source_type"] == "OFFICIAL_PROJECT_DOCUMENTATION" for row in rows)
    assert all(row["claim_type"] == "SECTOR_MEMBERSHIP" for row in rows)
    assert all(row["primary_sector_claim"] != "OTHER" for row in rows)
    assert all("OTHER" not in row.get("secondary_sector_claims", []) for row in rows)
    assert all(str(row["source_url"]).startswith("https://") for row in rows)


def test_batch01_merge_is_idempotent_and_conflict_safe():
    rows = _rows()
    merged = merge_rows([], rows)
    assert len(merged) == 9
    merged_twice = merge_rows(merged, rows)
    assert merged_twice == merged


def test_batch01_builds_proposals_only_against_real_t1_shape_fixture():
    framework = json.loads(FRAMEWORK.read_text(encoding="utf-8"))
    t1 = {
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
    out = build_t2_proposals(
        t1=t1,
        sector_framework=framework,
        evidence_rows=_rows(),
        generated_at="X",
    )
    assert out["counts"]["evidence_rows_accepted"] == 9
    assert out["counts"]["evidence_rows_rejected"] == 0
    assert out["counts"]["proposals"] == 9
    assert out["counts"]["ambiguous_proposals"] == 0
    assert out["canonical_registry_mutation"] is False
    assert all(p["canonical_write"] is False for p in out["proposals"])
    assert all(p["taxonomy_confidence"] is None for p in out["proposals"])
