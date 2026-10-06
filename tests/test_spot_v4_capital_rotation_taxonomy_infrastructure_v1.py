from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.capital_rotation_sector_map_v1 import build_membership_index


ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "config" / "spot_v4_capital_rotation_sector_taxonomy_v1.json"

EXPECTED_INFRA = ["QNT", "GTC", "ZRO", "SYN", "GRT", "FLUX", "VTHO", "AR"]


def _load():
    return json.loads(TAXONOMY.read_text(encoding="utf-8"))


def test_infrastructure_membership_matches_approved_requirement_exactly():
    taxonomy = _load()
    infra = taxonomy["sectors"]["INFRASTRUCTURE"]
    assert infra["label"] == "Infrastructure / Web3 Infra"
    assert infra["symbols"] == EXPECTED_INFRA


def test_infrastructure_symbols_are_indexed_without_silent_extra_members():
    taxonomy = _load()
    index = build_membership_index(taxonomy)
    for symbol in EXPECTED_INFRA:
        assert "INFRASTRUCTURE" in index[f"{symbol}USDT"]

    infra_indexed = sorted(
        symbol for symbol, sectors in index.items()
        if "INFRASTRUCTURE" in sectors
    )
    assert infra_indexed == sorted(f"{symbol}USDT" for symbol in EXPECTED_INFRA)


def test_taxonomy_remains_explicitly_partial_and_non_promotable_by_taxonomy():
    taxonomy = _load()
    assert taxonomy["exhaustive"] is False
    assert taxonomy["status"] == "PARTIAL_CURATED_SEED_PLUS_APPROVED_INFRA"
    assert taxonomy["decision_authority"] == "NONE"
    assert taxonomy["execution_effect"] == "NONE"
    assert "APPROVED_CAPITAL_ROTATION_REQUIREMENT" in taxonomy["source_policy"]
