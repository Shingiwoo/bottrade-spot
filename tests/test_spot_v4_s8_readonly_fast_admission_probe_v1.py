"""No-writer acceptance tests. No running Signal Dev, Binance, or Telegram."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import types
from datetime import UTC, datetime, timedelta


PATH = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_readonly_fast_admission_probe_v1.py"
spec = importlib.util.spec_from_file_location("s8_readonly_probe", PATH)
probe = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = probe
spec.loader.exec_module(probe)


def _write(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def _snapshot(root: Path, now: datetime) -> None:
    research = root / "research"
    _write(research / "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json", {
        "model": "SPOT_V4_CANONICAL_READY_FEED_V1", "schema_version": "1.1.0",
        "signals": [{"signal_id": "BSP-123", "symbol": "ABCUSDT"}],
    })
    _write(research / "spot_v4_signal_dev_paper_v1/activation.json", {
        "activated_at": (now - timedelta(days=1)).isoformat()
    })
    _write(research / "spot_v4_fast_strength_ingress_v1/latest.json", {
        "evaluated_at": now.isoformat(), "rows": []
    })
    _write(research / "spot_v4_sonar_entry_decision_v1/fresh_registry.json", {
        "evaluated_at": now.isoformat(), "rows": [{"symbol": "ABCUSDT"}]
    })


def _patch_pure(monkeypatch, *, denominator: int, covered: int, missing: int):
    parent = types.ModuleType("screener_v33")
    parent.__path__ = []
    spot = types.ModuleType("screener_v33.spot_v4")
    spot.__path__ = []
    monkeypatch.setitem(sys.modules, "screener_v33", parent)
    monkeypatch.setitem(sys.modules, "screener_v33.spot_v4", spot)

    canonical = types.ModuleType("screener_v33.spot_v4.canonical_signal_dev_paper_v1")
    canonical.validate_ready_feed = lambda feed: (True, [])
    canonical.validate_ready_row = lambda row: (True, [])
    canonical.post_activation_rows = lambda feed, activation, *, already_admitted: feed["signals"]
    monkeypatch.setitem(sys.modules, canonical.__name__, canonical)

    gate = types.ModuleType("screener_v33.spot_v4.fast_strength_first_admission_v1")
    gate.MODE_PAPER_ENFORCE = "PAPER_ENFORCE"
    class Config:
        def __init__(self, **kwargs): self.__dict__.update(kwargs)
    gate.FastStrengthFirstConfig = Config
    def evaluate(row, decision, *, fast_strength_payload, now, config):
        assert config.mode == "PAPER_ENFORCE"
        assert config.fail_closed_on_decision_missing is True
        assert config.require_sonar_actionable is True
        assert config.decision_max_age_seconds == 120
        return {"is_fast": True, "gate_admitted": False, "reason_codes": ["WAIT_RETEST"]}
    gate.evaluate_fast_admission = evaluate
    monkeypatch.setitem(sys.modules, gate.__name__, gate)

    lifecycle = types.ModuleType("screener_v33.spot_v4.fast_admission_lifecycle_v1")
    lifecycle.build_fast_admission_lifecycle = (
        lambda *args, **kwargs: {
            "counts": {
                "active_coverage_denominator": denominator,
                "active_decision_covered": covered,
                "active_decision_missing": missing,
            },
            "rows": [
                {
                    "active_coverage_denominator": True,
                    "decision_covered": False,
                    "symbol": "ABCUSDT",
                    "gate_reason_codes": ["SONAR_DECISION_EVALUATION_STALE"],
                    "pending_reason_codes": ["SONAR_DECISION_EVALUATION_STALE"],
                }
            ] if denominator > covered else [],
        }
    )
    monkeypatch.setitem(sys.modules, lifecycle.__name__, lifecycle)


def _hashes(root: Path) -> dict:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in root.rglob("*") if path.is_file()
    }


def test_no_writer_and_explicit_enforce(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now)
    _patch_pure(monkeypatch, denominator=1, covered=1, missing=0)
    before = _hashes(tmp_path)
    result = probe.inspect(tmp_path, now=now)
    assert result["verdict"] == "PASS_COVERAGE_ONLY"
    assert result["gate_mode"] == "PAPER_ENFORCE"
    assert result["state_mutation"] is False
    assert result["telegram_mutation"] is False
    assert result["deployment_acceptance"] == "NOT_EVALUATED"
    assert _hashes(tmp_path) == before


def test_zero_missing_does_not_hide_coverage_gap(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now)
    _patch_pure(monkeypatch, denominator=10, covered=7, missing=0)
    before = _hashes(tmp_path)
    result = probe.inspect(tmp_path, now=now)
    assert result["verdict"] == "FAIL_ACTIVE_DECISION_COVERAGE"
    assert result["coverage"] == {"denominator": 10, "covered": 7, "missing": 0}
    assert result["uncovered_details"][0]["pending_reasons"] == [
        "SONAR_DECISION_EVALUATION_STALE"
    ]
    assert _hashes(tmp_path) == before


def test_stale_input_never_claims_pass(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now - timedelta(minutes=5))
    _patch_pure(monkeypatch, denominator=0, covered=0, missing=0)
    result = probe.inspect(tmp_path, now=now)
    assert result["verdict"] == "INCONCLUSIVE_STALE_INPUT"


# S8R-3 validator regressions: strict provenance and nonzero INCONCLUSIVE.

def test_s8r3_uncovered_cause_taxonomy():
    cases = (
        (["SONAR_DECISION_MISSING"], "TRUE_MISSING_DECISION"),
        (["SONAR_DECISION_EVALUATION_STALE"], "STALE_DECISION_OR_SNAPSHOT"),
        (["FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH"], "EXACT_LINEAGE_MISMATCH"),
        (["FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN"],
         "OLD_READY_NEW_EPISODE_FRESH_PLAN_REQUIRED"),
        (["SONAR_DECISION_ALLOCATION_DEFERRED"], "PENDING_OR_ALLOCATION_GAP"),
        (["WAIT_RECLAIM"], "UNCLASSIFIED_UNCOVERED"),
        ([], "UNCLASSIFIED_UNCOVERED"),
    )
    for reasons, expected in cases:
        assert probe._uncovered_cause({
            "gate_reason_codes": reasons, "pending_reason_codes": [],
        }) == expected


def test_s8r3_inconclusive_exit_nonzero():
    from io import StringIO
    from contextlib import redirect_stdout
    from unittest.mock import patch
    for verdict, expected in (
        ("INCONCLUSIVE_STALE_INPUT", 3),
        ("INCONCLUSIVE_NO_ACTIVE_FAST_READY", 3),
        ("FAIL_ACTIVE_DECISION_COVERAGE", 2),
        ("FAIL_CONTRACT", 2),
        ("PASS_COVERAGE_ONLY", 0),
    ):
        with patch.object(probe, "inspect", return_value={
            "verdict": verdict, "deployment_acceptance": "NOT_EVALUATED",
        }), patch.object(sys, "argv", ["probe"]), redirect_stdout(StringIO()) as output:
            assert probe.main() == expected
            assert json.loads(output.getvalue())["deployment_acceptance"] == "NOT_EVALUATED"


def test_s8r3_stale_source_precedes_coverage_gap(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now - timedelta(minutes=5))
    _patch_pure(monkeypatch, denominator=10, covered=7, missing=3)
    report = probe.inspect(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_STALE_INPUT"
    assert report["uncovered_cause_counts"] == {"STALE_DECISION_OR_SNAPSHOT": 1}
    assert report["natural_request_consumption"] == "NOT_EVALUATED"
    assert report["production_acceptance"] == "BLOCKED_NOT_EVALUATED"


def test_s8r3_future_snapshot_is_inconclusive(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now + timedelta(seconds=6))
    _patch_pure(monkeypatch, denominator=10, covered=7, missing=0)
    report = probe.inspect(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_STALE_INPUT"
    assert report["decision_age_seconds"] < -5
    assert report["strength_age_seconds"] < -5


def test_s8r3_no_active_denominator_is_never_pass(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now)
    _patch_pure(monkeypatch, denominator=0, covered=0, missing=0)
    report = probe.inspect(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_NO_ACTIVE_FAST_READY"
    assert report["deployment_acceptance"] == "NOT_EVALUATED"


def test_s8r3_covered_exceeds_denominator_fails_contract(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now)
    _patch_pure(monkeypatch, denominator=3, covered=4, missing=0)
    report = probe.inspect(tmp_path, now=now)
    assert report["verdict"] == "FAIL_COVERAGE_COUNTS_INCONSISTENT"


def test_s8r3_no_writer_new_fields(monkeypatch, tmp_path):
    now = datetime(2026, 10, 8, 3, 0, tzinfo=UTC)
    _snapshot(tmp_path, now)
    _patch_pure(monkeypatch, denominator=10, covered=7, missing=0)
    before = _hashes(tmp_path)
    report = probe.inspect(tmp_path, now=now)
    assert report["verdict"] == "FAIL_ACTIVE_DECISION_COVERAGE"
    assert report["uncovered_details"][0]["primary_cause"] == "STALE_DECISION_OR_SNAPSHOT"
    assert report["uncovered_cause_counts"] == {"STALE_DECISION_OR_SNAPSHOT": 1}
    assert _hashes(tmp_path) == before
