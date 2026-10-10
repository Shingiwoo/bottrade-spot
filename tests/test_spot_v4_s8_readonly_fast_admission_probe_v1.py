"""No-writer acceptance tests. No running Signal Dev, Binance, or Telegram."""
from __future__ import annotations

import ast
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



def _minute_fixture(root, now):
    research = root / "research"
    values = {
        "micro": ("spot_v4_micro_sonar_observer_v1/latest.json",
                  "SPOT_V4_MICRO_SONAR_OBSERVER_V1"),
        "fast_ingress": ("spot_v4_fast_strength_ingress_v1/latest.json",
                         "SPOT_V4_FAST_STRENGTH_INGRESS_V1"),
        "fast_qualification": ("spot_v4_sonar_fast_qualification_v1/latest.json",
                               "SPOT_V4_SONAR_FAST_QUALIFICATION_V1"),
        "entry_decision": ("spot_v4_sonar_entry_decision_v1/latest.json",
                           "SPOT_V4_SONAR_ENTRY_DECISION_V1"),
    }
    paths = {}
    for label, (rel, model) in values.items():
        target = research / rel
        schema = {"fast_qualification": "1.5.0", "entry_decision": "1.2.0"}.get(label, "1.0.0")
        data = {"model": model, "schema_version": schema,
                "decision_authority": "NONE", "execution_effect": "NONE",
                "evaluated_at": now.isoformat(), "rows": [{"symbol": "ABCUSDT"}]}
        if label == "fast_ingress":
            data["source_freshness"] = {"micro": {
                "status": "FRESH", "fresh": True,
                "observed_at": now.isoformat()}}
        if label == "entry_decision":
            data["upstream_model"] = "SPOT_V4_SONAR_FAST_QUALIFICATION_V1"
            data["upstream_evaluated_at"] = now.isoformat()
        _write(target, data)
        paths[label] = target
    return paths


def test_s8r3_micro_minute_observation_is_not_candidate_attestation(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    before = _hashes(tmp_path)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "OBSERVED_LEGACY_MINUTE_CHAIN_UNAUTHENTICATED"
    assert len(report["snapshots"]) == 4
    assert report["fast_ingress_claims_micro_fresh"] is True
    for key in ("micro_rootless_producer_attested", "immutable_code_imports_attested",
                "packet_consumer_identity_attested", "candidate_optin_fast_continuity_proven",
                "state_mutation", "live_order_change"):
        assert report[key] is False
    assert report["deployment_acceptance"] == "NOT_EVALUATED"
    assert _hashes(tmp_path) == before


def test_s8r3_micro_minute_stale_is_inconclusive(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    data = json.loads(paths["micro"].read_text())
    data["evaluated_at"] = (now-timedelta(seconds=121)).isoformat()
    _write(paths["micro"], data)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"


def test_s8r3_micro_minute_future_is_inconclusive(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    data = json.loads(paths["micro"].read_text())
    data["evaluated_at"] = (now+timedelta(seconds=11)).isoformat()
    _write(paths["micro"], data)
    assert probe.inspect_minute_ingress_continuity(tmp_path, now=now)["verdict"] == "INCONCLUSIVE_OBSERVATION"


def test_s8r3_micro_minute_bad_model_and_authority_fail_closed(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    data = json.loads(paths["entry_decision"].read_text())
    data["decision_authority"] = "READY"
    data["model"] = "WRONG"
    _write(paths["entry_decision"], data)
    result = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert result["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert result["snapshots"]["entry_decision"]["model_match"] is False


def test_s8r3_micro_minute_no_false_fresh_when_upstream_marked_stale(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    data = json.loads(paths["fast_ingress"].read_text())
    data["source_freshness"]["micro"]["fresh"] = False
    _write(paths["fast_ingress"], data)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert "fast_ingress:MICRO_SOURCE_NOT_FRESH" in report["inconclusive_reasons"]


def test_s8r3_micro_minute_symlink_refused(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    data = paths["micro"].read_bytes()
    paths["micro"].unlink()
    target = tmp_path / "unsafe-replacement.json"
    target.write_bytes(data)
    paths["micro"].symlink_to(target)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert report["snapshots"]["micro"]["valid"] is False


def test_s8r3_micro_minute_oversized_refused(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    paths["micro"].write_bytes(b"x" * (2*1024*1024+1))
    assert probe.inspect_minute_ingress_continuity(tmp_path, now=now)["verdict"] == "INCONCLUSIVE_OBSERVATION"


def test_s8r3_micro_minute_duplicate_and_nonfinite_json_refused(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    for blob in (b'{"rows":[],"rows":[]}', b'{"rows":[],"metric":NaN}', b'{"rows":[],"metric":1e999}'):
        paths["micro"].write_bytes(blob)
        report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
        assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
        assert report["snapshots"]["micro"]["valid"] is False


def test_s8r3_micro_minute_no_mutation_flag_authorized(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    obj=json.loads(paths["fast_qualification"].read_text())
    obj["ready_mutation"]=True
    _write(paths["fast_qualification"], obj)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert report["snapshots"]["fast_qualification"]["valid"] is False


def test_s8r3_minute_cli_explicit_path_without_canonical_import():
    source = PATH.read_text()
    ast.parse(source)
    assert 'if args.micro_fast_minute_readonly:' in source
    assert 'return 3' in source.split('if args.micro_fast_minute_readonly:')[1].split('try:')[0]
    assert source.index('if args.micro_fast_minute_readonly:') < source.index(
        'report = inspect(args.runtime_root)')

def test_s8r3_micro_minute_wrong_schema_rejected(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    obj = json.loads(paths["fast_qualification"].read_text())
    obj["schema_version"] = "INVALID"
    _write(paths["fast_qualification"], obj)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert report["snapshots"]["fast_qualification"]["schema_match"] is False



def test_s8r3_fd_based_intermediate_symlink_replacement_is_refused(tmp_path, monkeypatch):
    import os
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    source_dir = paths["micro"].parent
    parked = tmp_path / "original-micro"
    outside = tmp_path / "outside-micro"
    outside.mkdir()
    (outside / "latest.json").write_bytes(paths["micro"].read_bytes())
    original_open = os.open
    swapped = False

    def switching_open(path, flags, *args, **kwargs):
        nonlocal swapped
        if path == "spot_v4_micro_sonar_observer_v1" and not swapped:
            swapped = True
            source_dir.rename(parked)
            source_dir.symlink_to(outside, target_is_directory=True)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(probe.os, "open", switching_open)
    output = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert swapped is True
    assert output["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert output["snapshots"]["micro"]["valid"] is False
    assert output["micro_rootless_producer_attested"] is False


def test_s8r3_fd_based_research_anchor_is_pinned_across_rename(tmp_path, monkeypatch):
    import os
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    _minute_fixture(tmp_path, now)
    research = tmp_path / "research"
    parked = tmp_path / "previous-research"
    outside = tmp_path / "outside-research"
    outside.mkdir()
    original_open = os.open
    swapped = False

    def switching_open(path, flags, *args, **kwargs):
        nonlocal swapped
        if path == "spot_v4_micro_sonar_observer_v1" and not swapped:
            swapped = True
            research.rename(parked)
            research.symlink_to(outside, target_is_directory=True)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(probe.os, "open", switching_open)
    output = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert swapped is True
    assert output["snapshots"]["micro"]["valid"] is True
    assert output["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert output["candidate_optin_fast_continuity_proven"] is False


def test_s8r3_fd_based_hardlinked_snapshot_refused(tmp_path):
    import os
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    os.link(paths["micro"], tmp_path / "extra-hardlink.json")
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert report["snapshots"]["micro"]["valid"] is False


def test_s8r3_fd_based_relative_parent_traversal_rejected(tmp_path):
    import pytest
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    _minute_fixture(tmp_path, now)
    with pytest.raises(ValueError, match="INVALID_RELATIVE_PATH"):
        probe._minute_json_no_follow(tmp_path / "research", "../outside.json")
    with pytest.raises(ValueError, match="INVALID_RELATIVE_PATH"):
        probe._minute_json_no_follow(tmp_path / "research", "/etc/passwd")


def test_s8r3_fd_based_research_root_symlink_refused(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    _minute_fixture(tmp_path, now)
    research = tmp_path / "research"
    parked = tmp_path / "moved-research"
    research.rename(parked)
    research.symlink_to(parked, target_is_directory=True)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert all(not s.get("valid") for s in report["snapshots"].values())


def test_s8r3_fd_based_bad_packet_closes_all_handles(tmp_path):
    import os
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    paths["micro"].write_text('{"rows":[],"rows":[]}', encoding="utf-8")
    fd_dir = Path("/proc/self/fd")
    if not fd_dir.is_dir():
        return
    before = len(list(fd_dir.iterdir()))
    for _ in range(25):
        assert probe.inspect_minute_ingress_continuity(
            tmp_path, now=now
        )["verdict"] == "INCONCLUSIVE_OBSERVATION"
    after = len(list(fd_dir.iterdir()))
    assert after == before



def test_s8r3_causal_micro_timestamp_not_selfreported_fresh_only(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    obj = json.loads(paths["fast_ingress"].read_text())
    obj["source_freshness"]["micro"]["observed_at"] = (
        now-timedelta(minutes=1)).isoformat()
    _write(paths["fast_ingress"], obj)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["fast_ingress_claims_micro_fresh"] is True
    assert report["fast_ingress_micro_timestamp_match"] is False
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert "fast_ingress:MICRO_SOURCE_TIMESTAMP_MISMATCH" in report["inconclusive_reasons"]


def test_s8r3_causal_entry_decision_upstream_timestamp_mismatch(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    obj = json.loads(paths["entry_decision"].read_text())
    obj["upstream_evaluated_at"] = (now-timedelta(seconds=61)).isoformat()
    _write(paths["entry_decision"], obj)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["entry_decision_qualification_timestamp_match"] is False
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert "entry_decision:QUALIFICATION_LINEAGE_MISMATCH" in report["inconclusive_reasons"]


def test_s8r3_causal_entry_decision_wrong_upstream_model(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    paths = _minute_fixture(tmp_path, now)
    obj = json.loads(paths["entry_decision"].read_text())
    obj["upstream_model"] = "FAKE_MODEL"
    _write(paths["entry_decision"], obj)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "INCONCLUSIVE_OBSERVATION"
    assert report["entry_decision_qualification_timestamp_match"] is False


def test_s8r3_causal_healthy_fixture_remains_untrusted(tmp_path):
    now = datetime(2026, 10, 10, 9, 0, tzinfo=UTC)
    _minute_fixture(tmp_path, now)
    report = probe.inspect_minute_ingress_continuity(tmp_path, now=now)
    assert report["verdict"] == "OBSERVED_LEGACY_MINUTE_CHAIN_UNAUTHENTICATED"
    assert report["fast_ingress_micro_timestamp_match"] is True
    assert report["entry_decision_qualification_timestamp_match"] is True
    assert report["micro_rootless_producer_attested"] is False
    assert report["candidate_optin_fast_continuity_proven"] is False
