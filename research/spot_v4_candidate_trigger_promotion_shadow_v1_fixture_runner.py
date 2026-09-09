#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "research" / "spot_v4_candidate_trigger_promotion_shadow_v1.py"
FIXTURE_PATH = ROOT / "research" / "spot_v4_candidate_trigger_promotion_shadow_v1_fixtures.json"

spec = importlib.util.spec_from_file_location("promotion_shadow_v1", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

payload = json.loads(FIXTURE_PATH.read_text())
failures = []
for fixture in payload["fixtures"]:
    decision = mod.classify_candidate(fixture)
    ok = decision.action == fixture["expected_action"]
    print(f"{fixture['symbol']} {decision.action} {'PASS' if ok else 'FAIL'}")
    if not ok:
        failures.append((fixture["symbol"], fixture["expected_action"], decision.action))
    assert decision.canonical_ready_allowed is False
    assert decision.execution_effect == "NONE"
    assert decision.outcome_used_for_selection is False

if failures:
    raise SystemExit(f"fixture failures: {failures}")
print("TARGETED_FIXTURE_REPLAY=PASS")
