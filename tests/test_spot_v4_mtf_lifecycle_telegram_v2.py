from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_mtf_lifecycle_telegram_v2.py"
_spec = importlib.util.spec_from_file_location("spot_v4_mtf_lifecycle_telegram_v2_test", SCRIPT)
assert _spec and _spec.loader
MOD = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = MOD
_spec.loader.exec_module(MOD)
P = MOD.PROFILE


def test_phase_mapping_keeps_signal_entry_canonical_only():
    assert MOD._phase_for_stage(P.EARLY_STRUCTURE_DETECTED) == MOD.PHASE_DETECTION
    assert MOD._phase_for_stage(P.LH_RECLAIM_PENDING) == MOD.PHASE_DETECTION
    assert MOD._phase_for_stage(P.W1_IMPULSE_CONFIRMED) == MOD.PHASE_MONITORING
    assert MOD._phase_for_stage(P.W2_30M_FIB_ZONE) == MOD.PHASE_MONITORING
    assert MOD._phase_for_stage(P.ENTRY_REFINEMENT_15M) == MOD.PHASE_ENTRY_CANDIDATE
    assert MOD._phase_for_stage(P.W3_ENTRY_CANDIDATE) == MOD.PHASE_ENTRY_CANDIDATE
    assert MOD._phase_for_stage(P.INVALID) == MOD.PHASE_INVALID


def test_xvg_style_w2_to_w1_regression_is_terminal_loss():
    assert MOD._regression_invalid(MOD._rank(P.W2_30M_FIB_ZONE_PROVISIONAL), P.W1_IMPULSE_CONFIRMED)
    assert MOD._regression_invalid(MOD._rank(P.W2_30M_FIB_ZONE), P.W1_IMPULSE_CONFIRMED)


def test_w1_to_early_regression_is_structure_loss():
    assert MOD._regression_invalid(MOD._rank(P.W1_IMPULSE_CONFIRMED), P.EARLY_STRUCTURE_DETECTED)
    assert MOD._regression_invalid(MOD._rank(P.W1_IMPULSE_CONFIRMED), P.LH_RECLAIM_PENDING)


def test_small_w2_family_reclassification_is_not_terminal():
    assert not MOD._regression_invalid(MOD._rank(P.W2_30M_FIB_ZONE), P.W2_30M_PULLBACK)
    assert not MOD._regression_invalid(MOD._rank(P.W2_30M_FIB_ZONE_PROVISIONAL), P.W2_30M_PULLBACK)


def test_entry_candidate_legacy_route_is_retired_fail_closed(monkeypatch, tmp_path):
    calls = []

    def fake_route_for_family(family):
        calls.append(family)
        return "token", "chat", 282

    monkeypatch.setattr(MOD.hm, "route_for_family", fake_route_for_family)
    token, chat, thread, route = MOD._route_for_phase(tmp_path, MOD.PHASE_ENTRY_CANDIDATE)
    assert (token, chat, thread) == ("", "", None)
    assert route == "RETIRED_PEMANTAUAN_AWAL"
    assert calls == []


def test_detection_legacy_route_is_retired_fail_closed(tmp_path):
    token, chat, thread, route = MOD._route_for_phase(tmp_path, MOD.PHASE_DETECTION)
    assert (token, chat, thread) == ("", "", None)
    assert route == "RETIRED_DETEKSI_AWAL"


def test_lifecycle_version_is_explicit():
    assert MOD.SCHEMA_VERSION == "2.1.0"
    assert MOD.LIFECYCLE_VERSION == "MTF_LIFECYCLE_V2"
    assert MOD.LEGACY_TELEGRAM_TOPICS_RETIRED is True
