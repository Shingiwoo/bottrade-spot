"""G2.9 G2.8+G2.10 content join only; never a forged UID0 acceptance."""
from copy import deepcopy
from datetime import timedelta
import pytest

from test_spot_v4_unified_opportunity_stage_facts_l3_2 import (
    OPP, NOW, CURRENT_CLOSE, PAST_CLOSE,
    iso, packet, pattern, prior, gen_registry, bridge,
)
from scripts.ops.spot_v4_s8_p1_g29_stage_fact_rebuild_trial_20261014 import (
    StageFactTrialRejected, recompute_stage_fact_from_prior_content_only,
)

ONE_MS = timedelta(milliseconds=1)


@pytest.fixture
def inputs():
    prior_stage = prior("PRE_GAINER")
    native = packet()
    native["closed_bar_cutoffs"]["1h"] = iso(CURRENT_CLOSE - ONE_MS)
    native["timeframes"]["1h"]["closed_bar_cutoff"] = iso(CURRENT_CLOSE - ONE_MS)
    # The pattern's actual underlying observation closes at 11:00.
    # Native Binance cutoffs are inclusive ...59.999. Every pattern's
    # source_close_time must match the SAME raw Native cutoff; Stage's
    # exclusive hour boundary is separately derived as +1ms.
    for evidence in native["timeframes"]["1h"]["pattern_evidence"].values():
        evidence["source_close_time"] = iso(CURRENT_CLOSE - ONE_MS)
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"] = pattern(
        "CONFIRMED", confirmed=CURRENT_CLOSE - ONE_MS, pivot=PAST_CLOSE,
    )
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"][
        "source_close_time"] = iso(CURRENT_CLOSE - ONE_MS)
    generation = gen_registry()
    read = {
        "status": "PRIOR_STAGE_SOURCE_CHAIN_READ_ONLY",
        "prior_receipt_id": "a" * 64,
        "prior_stage": prior_stage,
        "prior_source_close_time": prior_stage["last_source_close_time"],
        "rows_checked": 1,
        "verified_ledger_tail_receipt_id": "a" * 64,
        "root_commit_signed": False,
        "root_writer_authorized": False,
        "runtime_acceptance_authorized": False,
    }
    return dict(
        owner_opportunity=dict(OPP),
        owner_market_context=dict(OPP),
        owner_generation=dict(generation["contexts"][0]),
        native_rebuilt=native,
        prior_read_result=read,
        evaluated_at=iso(NOW),
    )


def perform(values):
    return recompute_stage_fact_from_prior_content_only(**values)


def test_g29_recomputes_without_trusting_prior_result_as_root_proof(inputs):
    r = perform(inputs)
    assert r["status"] == "G29_STAGE_FACT_FROM_G28_AND_G210_CONTENT_ONLY"
    assert len(r["stage_fact_sha256"]) == 64
    assert len(r["native_htf_sha256"]) == 64
    assert r["event_kind"] == "FIRST_RECLAIM_ACCEPTED"
    for key in (
        "owner_root_fd_authenticated", "market_issuer_authenticated",
        "immutable_release_authenticated",
        "prior_native_ledger_attested_to_caller",
        "root_pidfd_held_through_commit", "root_native_receipt_appended",
        "root_hmac_receipt_signed", "runtime_acceptance_authorized",
    ):
        assert r[key] is False
    assert r["decision_authority"] == "NONE"
    assert r["execution_effect"] == "NONE"


@pytest.mark.parametrize("changed", [
    lambda v: v.update(prior_read_result=None),
    lambda v: v["prior_read_result"].update({"status": "NOT_ROOT"}),
    lambda v: v["prior_read_result"].update({"root_writer_authorized": True}),
    lambda v: v["prior_read_result"].update({"root_commit_signed": True}),
    lambda v: v["prior_read_result"].update({"runtime_acceptance_authorized": True}),
    lambda v: v["prior_read_result"].update({"rows_checked": 0}),
])
def test_missing_or_self_approved_prior_result_denied(inputs, changed):
    changed(inputs)
    with pytest.raises(StageFactTrialRejected, match="PRIOR_READ_RESULT_NOT_VALID"):
        perform(inputs)


@pytest.mark.parametrize("change", [
    lambda v: v["owner_market_context"].update({"market_context_id": "OTHER"}),
    lambda v: v["owner_generation"].update({"opportunity_id": "OTHER"}),
    lambda v: v["native_rebuilt"].update({"symbol": "OTHER"}),
    lambda v: v["owner_opportunity"].update({"ready_mutation": True}),
    lambda v: v["owner_market_context"].update({"live_order_change": True}),
])
def test_cross_owner_episode_and_trade_authority_fail_closed(inputs, change):
    change(inputs)
    with pytest.raises(StageFactTrialRejected, match="IDENTITY_DRIFT|EFFECT_FORBIDDEN"):
        perform(inputs)


@pytest.mark.parametrize("change", [
    lambda v: v["prior_read_result"]["prior_stage"].update(
        {"last_source_close_time": iso(CURRENT_CLOSE)}),
    lambda v: v["native_rebuilt"].update(
        {"market_data_as_of": iso(PAST_CLOSE)}),
    lambda v: v["native_rebuilt"].update(
        {"market_data_as_of": iso(NOW+timedelta(hours=1))}),
    lambda v: v["native_rebuilt"]["closed_bar_cutoffs"].update(
        {"1h": iso(CURRENT_CLOSE)}),
])
def test_prior_native_causal_time_drift_is_rejected(inputs, change):
    change(inputs)
    # If cutoff is changed without its matching Native 1H frame, the stricter
    # frame parity guard rejects BEFORE causal-timestamp validation.
    with pytest.raises(StageFactTrialRejected,
                       match="PRIOR_NATIVE_CAUSAL_DRIFT|FRAME_CUTOFF_DRIFT"):
        perform(inputs)


def test_missing_native_stage_pattern_event_is_not_faked(inputs):
    native = inputs["native_rebuilt"]
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"] = pattern("UNAVAILABLE")
    with pytest.raises(StageFactTrialRejected, match="NO_NEW_NATIVE_STAGE_EVENT"):
        perform(inputs)


def test_forged_prior_ledger_tail_from_client_is_not_accepted(inputs):
    inputs["prior_read_result"]["verified_ledger_tail_receipt_id"] = None
    with pytest.raises(StageFactTrialRejected, match="PRIOR_EPISODE_DRIFT"):
        perform(inputs)


@pytest.mark.parametrize("change", [
    lambda v: v["native_rebuilt"]["timeframes"]["1h"].update(
        {"closed_bar_cutoff": iso(CURRENT_CLOSE)}),
    lambda v: v["native_rebuilt"]["timeframes"]["4h"].update(
        {"status": "WAIT"}),
    lambda v: v["native_rebuilt"]["timeframes"]["1d"].update(
        {"causal_boundary_verified": False}),
])
def test_native_frame_top_level_cutoff_parity_required(inputs, change):
    change(inputs)
    with pytest.raises(StageFactTrialRejected, match="FRAME_CUTOFF_DRIFT"):
        perform(inputs)


@pytest.mark.parametrize("change", [
    lambda v: v["prior_read_result"].update({"prior_receipt_id": "Z"*64}),
    lambda v: v["prior_read_result"]["prior_stage"].update(
        {"ready_mutation": True}),
    lambda v: v["prior_read_result"]["prior_stage"].update(
        {"decision_authority": "LIVE"}),
])
def test_prior_witness_can_never_claim_unauthorized_effect(inputs, change):
    change(inputs)
    with pytest.raises(StageFactTrialRejected, match="PRIOR_EPISODE_DRIFT"):
        perform(inputs)
