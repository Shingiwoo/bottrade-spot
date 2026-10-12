"""Strict source-only tests for exact b8fc immutable S8 staging helper."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess

import pytest

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"scripts/ops/spot_v4_s8_c4ede_immutable_stage_v1.py"


def helper():
    spec=importlib.util.spec_from_file_location("s8_b8fc_stage",SOURCE)
    assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_exact_source_and_prior_release_unchanged():
    m=helper()
    assert m.SOURCE_SHA=="c4ede52ea40b041528158a6e33daccfefe4b7c70"
    assert m.OLD_SHA=="b8fc2822af38b33f40371e8abec94a9f42729706"
    assert m.BS_POINTER_SHA=="1dfe2c311d9a24af351d9370028224529be1340f"
    assert m.PAPER_SHA=="51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
    assert m.BROKER_SHA=="3b433d6758c152d1a01166e0ae2fd08971e51303"
    assert m.CUTOVER.name=="APPROVED_FOR_PAPER_CUTOVER"


def test_git_delta_is_exact_scoped_allowlist():
    m=helper()
    assert len(m.ALLOWED_CHANGED)==12
    assert "scripts/spot_v4_unified_market_context_v1.py" in m.ALLOWED_CHANGED
    assert "tests/ops/test_s8_opportunity_source_flags_v1.py" in m.ALLOWED_CHANGED
    assert "scripts/spot_v4_strategy_matrix_shadow_v1.py" in m.ALLOWED_CHANGED
    assert "tests/ops/test_spot_v4_s8_phase2_phase6_input_paths_v1.py" in m.ALLOWED_CHANGED


def test_never_start_or_cutover():
    c=SOURCE.read_text()
    for forbidden in ("systemctl start","systemctl enable","systemctl restart",
                      "systemctl daemon-reload","LIVE_TRADING=true",
                      "BLOCK_LIVE_ORDER=false","--run"):
        assert forbidden not in c
    assert "candidate_started" in c
    assert "paper_cutover" in c


def test_preflight_requires_root(monkeypatch):
    m=helper()
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    with pytest.raises(RuntimeError,match="root_required"):
        m.preflight()
