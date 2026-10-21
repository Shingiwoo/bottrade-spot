"""Sonar owned-state copy-elision: output parity and default copy safety.

Only synthetic, isolated inputs; no production research state or service mutation.
"""
from copy import deepcopy
import json
from pathlib import Path

from screener_v33.spot_v4.unified_attention_sonar_v1 import (
    update_forward_tracker,
    update_forward_tracker_v2,
)

NOW = "2026-10-21T15:00:00+00:00"
LATER = "2026-10-21T15:25:00+00:00"


def _registered_pulses(count: int):
    return [
        {
            "opportunity_id": f"SYNTH:{i}",
            "symbol": "ONEUSDT" if i % 2 else "BTCUSDT",
            "pulse_sequence": 1,
            "observed_at": NOW,
            "anchor_price": 0.25 if i % 2 else 1.0,
            "attention_score": 60,
        }
        for i in range(count)
    ]


def _copy(value):
    return json.loads(json.dumps(value, sort_keys=True))


def test_v1_owned_and_copied_state_match_and_default_does_not_mutate():
    snapshot = {"evaluated_at": NOW}
    _, prior = update_forward_tracker(snapshot, _registered_pulses(40))
    frozen = _copy(prior)

    kwargs = {
        "prior_state": _copy(frozen),  # identical JSON-loaded ordering for both modes
        "market_prices": {"ONEUSDT": 0.30, "BTCUSDT": 1.02},
        "market_price_observed_at": LATER,
    }
    reference, ref_state = update_forward_tracker(
        {"evaluated_at": LATER}, [], **kwargs
    )
    assert prior == frozen and ref_state is not prior

    owned = _copy(frozen)
    optimized, optimized_state = update_forward_tracker(
        {"evaluated_at": LATER},
        [],
        prior_state=owned,
        market_prices=kwargs["market_prices"],
        market_price_observed_at=LATER,
        owned_prior_state=True,
    )
    assert optimized_state is owned
    assert optimized == reference
    assert optimized_state == ref_state
    assert len(optimized_state["registrations"]) == 40

    # No drift after a second full historical update.
    ref2, state2 = update_forward_tracker(
        {"evaluated_at": "2026-10-21T15:40:00+00:00"},
        [],
        prior_state=ref_state,
        market_prices={"ONEUSDT": 0.29},
        market_price_observed_at=LATER,
    )
    opt2, owned2 = update_forward_tracker(
        {"evaluated_at": "2026-10-21T15:40:00+00:00"},
        [],
        prior_state=optimized_state,
        market_prices={"ONEUSDT": 0.29},
        market_price_observed_at=LATER,
        owned_prior_state=True,
    )
    assert opt2 == ref2 and owned2 == state2


def test_v2_owned_and_copied_state_match_and_default_does_not_mutate():
    snapshot = {"evaluated_at": NOW}
    _, prior = update_forward_tracker_v2(
        snapshot,
        _registered_pulses(35),
        activation_git_sha="test-sha",
    )
    frozen = _copy(prior)
    reference, ref_state = update_forward_tracker_v2(
        {"evaluated_at": LATER},
        [],
        prior_state=_copy(frozen),  # identical JSON-loaded ordering
        micro_prices={"ONEUSDT": 0.29, "BTCUSDT": 1.01},
        micro_price_observed_at=LATER,
        market_prices={"ONEUSDT": 0.28},
        market_price_observed_at=LATER,
    )
    assert prior == frozen and ref_state is not prior

    owned = _copy(frozen)
    candidate, cand_state = update_forward_tracker_v2(
        {"evaluated_at": LATER},
        [],
        prior_state=owned,
        micro_prices={"ONEUSDT": 0.29, "BTCUSDT": 1.01},
        micro_price_observed_at=LATER,
        market_prices={"ONEUSDT": 0.28},
        market_price_observed_at=LATER,
        owned_prior_state=True,
    )
    assert cand_state is owned
    assert candidate == reference and cand_state == ref_state
    assert len(cand_state["registrations"]) == 35
    assert all(x["source_valid_at_registration"] is False for x in cand_state["registrations"].values())


def test_opt_in_requires_exact_owned_dict_else_falls_back_to_copy():
    class DerivedDict(dict):
        pass

    _, owned = update_forward_tracker(
        {"evaluated_at": NOW},
        _registered_pulses(2),
    )
    derived = DerivedDict(_copy(owned))
    frozen = _copy(derived)
    _, result = update_forward_tracker(
        {"evaluated_at": LATER},
        [],
        prior_state=derived,
        owned_prior_state=True,
    )
    assert result is not derived
    assert derived == frozen


def test_script_only_opts_into_owned_state_loaded_from_json():
    script = (Path(__file__).resolve().parents[1] /
              "scripts/spot_v4_unified_attention_sonar_v1.py").read_text()
    assert script.count("owned_prior_state=True") == 2
    assert "prior_forward_state = load_json(forward_state_path)" in script
    assert "prior_forward_v2_state = load_json(forward_v2_state_path)" in script
