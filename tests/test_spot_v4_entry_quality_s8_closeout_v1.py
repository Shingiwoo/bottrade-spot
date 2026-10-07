from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = (
    ROOT
    / "research"
    / "spot_v4_signal_entry_quality_forensic_v1"
    / "S8_regression_and_production_readiness_v1.json"
)
DOC = ROOT / "docs" / "SPOT_V4_ENTRY_QUALITY_P0_S8_PRODUCTION_READINESS_20261006.md"


def _payload() -> dict:
    return json.loads(EVIDENCE.read_text(encoding="utf-8"))


def test_s8_regression_has_no_pr_unique_failures() -> None:
    row = _payload()["regression"]
    assert row["clean_pytest"]["passed"] == 324
    assert row["clean_pytest"]["deselected_known_main_baseline"] == 13
    assert row["clean_pytest"]["failed"] == 0
    assert row["pr_unique_regression_failures"] == 0
    assert row["all_known_failures_reproduced_on_exact_main"] is True
    assert row["effective_clean_assertions"] == 352


def test_s8_safety_boundary_remains_non_live() -> None:
    payload = _payload()
    assert payload["scripts_changed"] is False
    assert payload["systemd_changed"] is False
    assert payload["network_or_order_action_tokens_added_to_changed_source_diff"] is False
    assert payload["safety"]["live_order_change"] is False
    assert payload["safety"]["telegram_delivery_code_changed"] is False
    assert payload["safety"]["be_handoff_code_changed"] is False
    assert payload["safety"]["runtime_mutated"] is False


def test_s8_causal_replay_is_carried_forward() -> None:
    replay = _payload()["causal_replay"]
    assert replay["signals"] == 23
    assert replay["future_leak_free"] is True
    assert replay["source_feature_parity_pass"] is True
    assert replay["remain_ready"] == 5
    assert replay["changed_to_wait"] == 18


def test_s8_separates_review_readiness_from_runtime_cutover() -> None:
    decision = _payload()["decision"]
    assert decision["pr_review_merge"] == "READY"
    assert decision["runtime_cutover"] == "BLOCKED"
    assert "FORWARD_VALIDATION_NOT_COMPLETED" in decision["runtime_cutover_blockers"]
    assert "PR_NOT_MERGED_TO_REVIEWED_EXACT_SHA" in decision["runtime_cutover_blockers"]


def test_s8_closeout_document_records_git_first_cutover_gate() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "PR_REVIEW_MERGE          = READY" in text
    assert "RUNTIME_CUTOVER          = BLOCKED" in text
    assert "merged exact SHA" in text
    assert "deployment receipt" in text
    assert "BLOCK_LIVE_ORDER=true" in text
