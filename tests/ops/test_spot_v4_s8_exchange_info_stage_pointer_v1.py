"""Candidate-only source stage: BS effective pointer after rollback != d230 source.

Synthetic offline gates: no systemd changes, no filesystem mutation.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py"
BS = "spot-s8-unified-bs-paper.service"
PAPER = "spot-s8-signal-dev-paper.service"
BROKER_BS = "spot-s8-public-market-bs.service"
BROKER_PAPER = "spot-s8-public-market-paper.service"
NOTIFIER = "spot-s8-telegram-notifier.service"


def load(monkeypatch):
    monkeypatch.setattr(sys, "argv", [str(SOURCE), "f" * 40])
    spec = importlib.util.spec_from_file_location("s8_exchange_stage_qa", SOURCE)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def effective(pinned: str) -> str:
    root = "/opt/bottrade-spot/releases/" + pinned
    return ("ExecStart={ path=" + root +
            "/venv/bin/python ; argv[]=" + root +
            "/venv/bin/python fake_command ; ignore_errors=no }\n"
            "WorkingDirectory=" + root + "/app\n")


def outputs(mod):
    return {
        BS: effective(mod.BS_POINTER_SHA),
        PAPER: effective(mod.PAPER_SHA),
        BROKER_BS: effective(mod.BROKER_SHA),
        BROKER_PAPER: effective(mod.BROKER_SHA),
        NOTIFIER: effective(mod.BROKER_SHA),
    }


def test_previous_failed_bs_cycle_rolls_pointer_back_while_source_remains_d230(monkeypatch):
    mod = load(monkeypatch)
    assert mod.OLD_SHA == "d23038e1d2cccbdf4d9c22b31df67560f1ce5e73"
    assert mod.BS_POINTER_SHA == "1dfe2c311d9a24af351d9370028224529be1340f"
    assert mod.BS_POINTER_SHA != mod.OLD_SHA
    assert mod.BASE == mod.RELEASES / mod.OLD_SHA
    mapping = outputs(mod)
    calls = []

    def mock_call(*argv, **kwargs):
        assert argv == ("systemctl", "show", argv[2], "-p",
                        "ExecStart,WorkingDirectory")
        calls.append(argv[2])
        return subprocess.CompletedProcess(argv, 0, mapping[argv[2]], "")

    monkeypatch.setattr(mod, "call", mock_call)
    mod.assert_candidate_unit_pointers()
    assert set(calls) == set(mapping)
    assert len(calls) == 5


@pytest.mark.parametrize("unit", [
    BS, PAPER, BROKER_BS, BROKER_PAPER, NOTIFIER,
])
def test_unexpected_effective_unit_pointer_is_fail_closed(monkeypatch, unit):
    mod = load(monkeypatch)
    mapping = outputs(mod)
    mapping[unit] = effective(mod.OLD_SHA)
    monkeypatch.setattr(
        mod, "call",
        lambda *argv, **kw: subprocess.CompletedProcess(
            argv, 0, mapping[argv[2]], ""))
    with pytest.raises(RuntimeError, match="candidate_unit_release_drift"):
        mod.assert_candidate_unit_pointers()


@pytest.mark.parametrize("mutation", [
    "wrong_workdir", "wrong_exec", "stage_target_exec",
])
def test_effective_bs_pointer_requires_correct_command_and_workdir(monkeypatch, mutation):
    mod = load(monkeypatch)
    mapping = outputs(mod)
    if mutation == "wrong_workdir":
        mapping[BS] = mapping[BS].replace(
            "WorkingDirectory=/opt/bottrade-spot/releases/" + mod.BS_POINTER_SHA,
            "WorkingDirectory=/opt/bottrade-spot/releases/" + mod.OLD_SHA)
    elif mutation == "wrong_exec":
        mapping[BS] = mapping[BS].replace(
            "path=/opt/bottrade-spot/releases/" + mod.BS_POINTER_SHA,
            "path=/opt/bottrade-spot/releases/" + mod.BROKER_SHA)
    else:
        mapping[BS] = mapping[BS].replace(
            "path=/opt/bottrade-spot/releases/" + mod.BS_POINTER_SHA,
            "path=/opt/bottrade-spot/releases/" + mod.SOURCE_SHA)
    monkeypatch.setattr(
        mod, "call",
        lambda *argv, **kw: subprocess.CompletedProcess(
            argv, 0, mapping[argv[2]], ""))
    with pytest.raises(RuntimeError, match="candidate_unit_release_drift"):
        mod.assert_candidate_unit_pointers()
