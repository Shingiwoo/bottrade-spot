from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "spot_v4_persistent_opportunity_engine_v1.py"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "spot_v4_vet_persistent_opportunity_20260813.json"
SPEC = importlib.util.spec_from_file_location("spot_v4_persistent_opportunity_engine_v1_fixture", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_vet_13_to_19_aug_remains_one_persistent_opportunity():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    early = fixture["source_evidence"]["early"]
    later = fixture["source_evidence"]["later"]

    opportunity = MODULE.new_opportunity(
        opportunity_id="VETUSDT:20260813",
        symbol=fixture["symbol"],
        detected_at=early["observed_at"],
        detected_price=0.00448,
        generation_id=early["generation_id"],
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": "2026-08-13T10:00:00Z",
            "dormant": True,
            "blockers": early["blockers"],
        },
    )
    MODULE.requalify(
        opportunity,
        {
            "observed_at": later["observed_at"],
            "pre_ignition": True,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
    )

    assert opportunity.opportunity_id == "VETUSDT:20260813"
    assert opportunity.first_detected_at == "2026-08-13T09:50:04.801511Z"
    assert opportunity.state == fixture["expected_research_semantics"]["later_state_minimum"]
    assert opportunity.invalidated_at is None
    assert opportunity.soft_evidence_blockers == ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"]
    assert later["price"] == 0.00468
