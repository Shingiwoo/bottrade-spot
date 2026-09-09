from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_persistent_opportunity_forward_acceptance_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_forward_acceptance_v1", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def activation(root: Path, at: datetime, sha: str = "abc123") -> None:
    write_json(
        root / "activation.json",
        {
            "model": "SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2",
            "schema_version": "1.2.0",
            "activation_watermark_at": at.isoformat().replace("+00:00", "Z"),
            "source_git_sha": sha,
            "forward_only": True,
            "historical_backfill": False,
            "selection_uses_outcome": False,
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
    )


def candidate(
    root: Path,
    *,
    index: int,
    at: datetime,
    state: str,
    symbol: str | None = None,
    room_state: str = "BLOCKED",
    sha: str = "abc123",
) -> None:
    entry = 100.0
    invalid = 97.0
    outcome = {
        "state": state,
        "terminal": state != "OPEN",
        "event_at": (at + timedelta(hours=2)).isoformat().replace("+00:00", "Z") if state != "OPEN" else None,
        "mfe_pct": 4.2 if state == "TARGET4_FIRST" else 1.2,
        "mae_pct": -1.0 if state == "TARGET4_FIRST" else -3.0,
        "selection_uses_outcome": False,
    }
    write_json(
        root / "candidates" / f"opp-{index}.json",
        {
            "opportunity_id": f"opp-{index}",
            "lineage_id": f"lin-{index}",
            "symbol": symbol or f"C{index:03d}USDT",
            "entry_at": at.isoformat().replace("+00:00", "Z"),
            "entry_price": entry,
            "structural_invalid": invalid,
            "target4_price": 104.0,
            "risk_pct": 3.0,
            "risk_cap_pct": 4.0,
            "room_state": room_state,
            "source_git_sha": sha,
            "forward_only": True,
            "historical_backfill": False,
            "selection_uses_outcome": False,
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "outcome": outcome,
        },
    )


def test_empty_forward_cohort_waits_for_sample(tmp_path: Path) -> None:
    at = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)
    activation(tmp_path, at)
    result = module.evaluate(tmp_path, observed_at=at + timedelta(hours=1))
    assert result["decision"] == "WAIT_SAMPLE"
    assert result["integrity"]["status"] == "PASS"
    assert result["counts"]["candidate_total"] == 0
    assert result["automatic_promotion"] is False


def test_candidate_before_watermark_is_integrity_failure(tmp_path: Path) -> None:
    at = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)
    activation(tmp_path, at)
    candidate(tmp_path, index=1, at=at - timedelta(minutes=1), state="TARGET4_FIRST")
    result = module.evaluate(tmp_path, observed_at=at + timedelta(hours=1))
    assert result["decision"] == "INTEGRITY_FAIL"
    assert any("ENTRY_BEFORE_ACTIVATION_WATERMARK" in x for x in result["integrity"]["errors"])


def test_quality_failure_moves_to_review_after_minimum_sample(tmp_path: Path) -> None:
    at = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)
    activation(tmp_path, at)
    for i in range(12):
        state = "TARGET4_FIRST" if i < 5 else "STOP_FIRST"
        candidate(tmp_path, index=i, at=at + timedelta(minutes=i + 1), state=state)
    result = module.evaluate(tmp_path, observed_at=at + timedelta(hours=3))
    assert result["decision"] == "REVIEW"
    assert result["counts"]["decisive_total"] == 12
    assert result["quality"]["target4_first_rate_decisive"] < 0.65


def test_promotion_candidate_requires_large_diverse_quality_sample(tmp_path: Path) -> None:
    at = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)
    activation(tmp_path, at)
    states = ["TARGET4_FIRST"] * 22 + ["STOP_FIRST"] * 5 + ["AMBIGUOUS_TARGET_STOP_SAME_1M"] + ["HORIZON_24H"] * 2
    for i, state in enumerate(states):
        candidate(tmp_path, index=i, at=at + timedelta(minutes=i + 1), state=state, symbol=f"S{i % 20:02d}USDT")
    result = module.evaluate(tmp_path, observed_at=at + timedelta(hours=25))
    assert result["decision"] == "PROMOTION_CANDIDATE"
    assert result["counts"]["terminal_total"] == 30
    assert result["counts"]["decisive_total"] == 27
    assert result["counts"]["unique_symbols"] == 20
    assert all(result["gate_checks"].values())
    assert result["automatic_promotion"] is False
    assert result["human_review_required"] is True


def test_room_blocked_winner_is_descriptive_not_rejected(tmp_path: Path) -> None:
    at = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)
    activation(tmp_path, at)
    candidate(tmp_path, index=1, at=at + timedelta(minutes=1), state="TARGET4_FIRST", room_state="BLOCKED")
    result = module.evaluate(tmp_path, observed_at=at + timedelta(hours=3))
    assert result["room_soft_context_forensic"]["room_blocked_target4_first"] == 1
    assert result["integrity"]["status"] == "PASS"


def test_mutation_contract_violation_fails_integrity(tmp_path: Path) -> None:
    at = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)
    activation(tmp_path, at)
    candidate(tmp_path, index=1, at=at + timedelta(minutes=1), state="TARGET4_FIRST")
    path = tmp_path / "candidates" / "opp-1.json"
    row = json.loads(path.read_text(encoding="utf-8"))
    row["ready_mutation"] = True
    write_json(path, row)
    result = module.evaluate(tmp_path, observed_at=at + timedelta(hours=3))
    assert result["decision"] == "INTEGRITY_FAIL"
    assert any("READY_MUTATION_CONTRACT_VIOLATION" in x for x in result["integrity"]["errors"])
