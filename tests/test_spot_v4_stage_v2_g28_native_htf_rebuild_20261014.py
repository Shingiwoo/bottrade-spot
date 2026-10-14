from datetime import datetime,timezone,timedelta
import os
import pytest
from test_spot_v4_native_htf_structure_v1 import HTFClient,AS_OF
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from scripts.ops.spot_v4_s8_p1_g28_native_htf_rebuild_trial_20261014 import rebuild_test_only,RebuildRejected

@pytest.fixture(scope="module")
def scope():
    packet=build_native_htf_structure(client=HTFClient(),symbol="TESTUSDT",as_of=AS_OF)
    assert packet["status"]=="PASS"
    return dict(test_market_client=HTFClient(),
        canonical_market_as_of=AS_OF.isoformat(),
        native_evaluated_at=(AS_OF+timedelta(minutes=2)).isoformat(),
        expected_symbol="TESTUSDT",
        expected_close_1h=packet["closed_bar_cutoffs"]["1h"],
        expected_native_sha256=_digest(packet),
        synthetic_test_source=True)

def test_complete_recomputation_still_does_not_authenticate_market_issuer(scope):
    got=rebuild_test_only(**scope)
    assert got["frames"]==3
    assert got["market_issuer_authenticated"] is False
    assert got["runtime_acceptance_authorized"] is False
    assert got["root_signer_authorized"] is False

def test_default_production_denial(scope):
    payload={**scope,"synthetic_test_source":False}
    with pytest.raises(RebuildRejected,match="ISSUER_UNAVAILABLE"):
        rebuild_test_only(**payload)

def test_forged_hash_after_candle_rebuild_denied(scope):
    with pytest.raises(RebuildRejected,match="DIGEST_MISMATCH"):
        rebuild_test_only(**{**scope,"expected_native_sha256":"f"*64})

def test_old_or_wrong_closed_1h_denied(scope):
    prior=(AS_OF-timedelta(minutes=30)).isoformat()
    with pytest.raises(RebuildRejected,match="1H_CLOSE_MISMATCH"):
        rebuild_test_only(**{**scope,"expected_close_1h":prior})

def test_native_future_4h_frame_denied(scope):
    with pytest.raises(RebuildRejected,match="NOT_CAUSAL"):
        rebuild_test_only(**{**scope,"test_market_client":HTFClient(future_timeframe="4h")})

def test_inconsistent_canonical_as_of_denied(scope):
    with pytest.raises(RebuildRejected,match="NATIVE_CANDLE_NOT_CAUSAL"):
        rebuild_test_only(**{**scope,"canonical_market_as_of":
            (AS_OF+timedelta(hours=1)).isoformat()})

def test_absent_trusted_client_denied(scope):
    with pytest.raises(RebuildRejected,match="TEST_MARKET_CLIENT_UNAVAILABLE"):
        rebuild_test_only(**{**scope,"test_market_client":None})

def test_naive_expected_close_time_denied(scope):
    with pytest.raises(RebuildRejected,match="TIME_NAIVE"):
        rebuild_test_only(**{**scope,"expected_close_1h":"2026-10-06T11:00:00"})

def test_root_environment_override_not_accepted(scope):
    assert os.geteuid()!=0
    assert "runtime_acceptance_authorized" in rebuild_test_only(**scope)

def test_protected_market_asof_drives_real_three_timeframe_rebuild(tmp_path):
    import json
    from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import (
        OWNER_MODELS,_digest as owner_digest,inspect_protected_bs_sources,
    )
    state=tmp_path/"bs"
    (state/"research").mkdir(parents=True)
    hashes={}
    for key,(folder,model,field,stamp) in OWNER_MODELS.items():
        loc=state/"research"/folder
        loc.mkdir()
        row={"opportunity_id":"test-spot-stage","symbol":"TESTUSDT","tag":key}
        if key=="market_context":
            row["market_data_as_of"]=AS_OF.isoformat()
        (loc/"latest.json").write_text(json.dumps({
            "model":model,field:[row],stamp:AS_OF.isoformat()}))
        hashes[key]=owner_digest(row)
    packet=build_native_htf_structure(client=HTFClient(),symbol="TESTUSDT",as_of=AS_OF)
    hashes.update({"native_htf":_digest(packet),"stage_fact":"a"*64})
    witness={"symbol":"TESTUSDT","source_packet_sha256":hashes}
    confirmed=inspect_protected_bs_sources(
        source_witness=witness,
        checked_at=(AS_OF+timedelta(minutes=2)).isoformat(),
        test_state_root=state,test_owner_uid=os.geteuid(),
    )
    result=rebuild_test_only(
        test_market_client=HTFClient(),
        canonical_market_as_of=confirmed["canonical_market_data_as_of"],
        native_evaluated_at=(AS_OF+timedelta(minutes=2)).isoformat(),
        expected_symbol="TESTUSDT",
        expected_close_1h=packet["closed_bar_cutoffs"]["1h"],
        expected_native_sha256=hashes["native_htf"],
        synthetic_test_source=True,
    )
    assert result["frames"]==3
    assert confirmed["actual_1h_native_htf_authenticated"] is False
    assert result["market_issuer_authenticated"] is False
    assert result["runtime_acceptance_authorized"] is False
