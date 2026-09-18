from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "spot_v4_p2_profile_characterization_v2.py"
spec = importlib.util.spec_from_file_location("p2v2", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def test_post_pump_retrace_is_profile_specific_blocker():
    row = module.classify_phase("POST_PUMP_RETRACE")
    assert row["profile_specific_blocked"] is True
    assert row["profile_specific_blocker"] == "POST_PUMP_RETRACE"
    assert row["profile_match"] is False


def test_active_continuation_remains_in_profile():
    row = module.classify_phase("ACTIVE_CONTINUATION")
    assert row["profile_specific_blocked"] is False
    assert row["profile_match"] is True


def test_no_recent_impulse_remains_in_profile():
    row = module.classify_phase("NO_RECENT_IMPULSE")
    assert row["profile_specific_blocked"] is False
    assert row["profile_match"] is True


def test_blocker_is_not_global_or_production_rule():
    assert module.SAFETY["profile_blocker_scope"] == "CONFIRMED_HL_BOS_CONTINUATION_ONLY"
    assert module.SAFETY["global_blocker_promotion"] is False
    assert module.SAFETY["production_profile_classifier"] is False
    assert module.SAFETY["selection_uses_outcome"] is False
