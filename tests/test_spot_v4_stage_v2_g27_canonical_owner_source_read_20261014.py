import json
import os
import pytest
from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import (
 OWNER_MODELS,_digest,RootSourceRejected,inspect_protected_bs_sources)
T="2026-10-13T02:02:00+00:00"
@pytest.fixture
def packet(tmp_path):
 state=tmp_path/"bs"; (state/"research").mkdir(parents=True)
 paths={}; hashes={}
 for key,(folder,model,field,stamp) in OWNER_MODELS.items():
  p=state/"research"/folder;p.mkdir()
  row={"opportunity_id":"x1","symbol":"BTCUSDT","tag":key}
  if key=="market_context":
   row["market_data_as_of"]="2026-10-13T02:01:00+00:00"
  (p/"latest.json").write_text(json.dumps({"model":model,field:[row],stamp:"2026-10-13T02:01:00+00:00"}))
  paths[key]=p/"latest.json";hashes[key]=_digest(row)
 hashes["native_htf"]="a"*64;hashes["stage_fact"]="b"*64
 return state,paths,{"symbol":"BTCUSDT","source_packet_sha256":hashes}
def inspect(x):
 return inspect_protected_bs_sources(source_witness=x[2],checked_at=T,
  test_state_root=x[0],test_owner_uid=os.geteuid())
def test_actual_protected_packets_still_not_candle_auth(packet):
 r=inspect(packet)
 assert len(r["protected_packets"])==4
 assert not r["actual_1h_native_htf_authenticated"]
 assert not r["root_issuer_authorized"]
@pytest.mark.parametrize("key",list(OWNER_MODELS))
def test_hash_drift_denied(packet,key):
 f=packet[1][key];obj=json.loads(f.read_text())
 obj[OWNER_MODELS[key][2]][0]["tag"]="CHANGED";f.write_text(json.dumps(obj))
 with pytest.raises(RootSourceRejected,match="NOT_UNIQUE"):
  inspect(packet)
def test_nonroot_production_refused(packet):
 with pytest.raises(RootSourceRejected,match="ROOT_SUPERVISOR_REQUIRED"):
  inspect_protected_bs_sources(source_witness=packet[2],checked_at=T)
def test_future_market_context_denied(packet):
 f=packet[1]["market_context"];obj=json.loads(f.read_text())
 obj["observed_at"]="2026-10-13T03:00:00+00:00";f.write_text(json.dumps(obj))
 with pytest.raises(RootSourceRejected,match="STALE_OR_FUTURE"):inspect(packet)
def test_mode666_rejected(packet):
 packet[1]["generation"].chmod(0o666)
 with pytest.raises(RootSourceRejected,match="SNAPSHOT_UNTRUSTED"):inspect(packet)
def test_parent_permission_rejected(packet):
 packet[1]["phase3"].parent.chmod(0o770)
 with pytest.raises(RootSourceRejected,match="DIRECTORY_UNTRUSTED"):inspect(packet)
def test_symlink_snapshot_rejected(packet,tmp_path):
 f=packet[1]["phase3"];t=tmp_path/"target";t.write_bytes(f.read_bytes())
 f.unlink();f.symlink_to(t)
 with pytest.raises(RootSourceRejected,match="SOURCE_UNAVAILABLE"):inspect(packet)
def test_owning_htf_claim_alone_never_proves_closed_candle(packet):
 packet[2]["source_packet_sha256"]["native_htf"]="e"*64
 assert inspect(packet)["actual_1h_native_htf_authenticated"] is False


def test_naive_operator_checked_at_rejected(packet):
 with pytest.raises(RootSourceRejected,match="CHECK_TIME_INVALID"):
  inspect_protected_bs_sources(source_witness=packet[2],
    checked_at="2026-10-13T02:02:00",test_state_root=packet[0],
    test_owner_uid=os.geteuid())


def test_market_data_asof_from_protected_owner_not_caller(packet):
 r=inspect(packet)
 assert r["canonical_market_data_as_of"]=="2026-10-13T02:01:00Z"
 packet[2]["market_data_as_of"]="2099-01-01T00:00:00Z"
 assert inspect(packet)["canonical_market_data_as_of"]=="2026-10-13T02:01:00Z"

def test_stale_market_data_asof_denied_even_when_owner_evaluated_fresh(packet):
 f=packet[1]["market_context"];payload=json.loads(f.read_text())
 payload["contexts"][0]["market_data_as_of"]="2026-10-12T00:00:00+00:00"
 f.write_text(json.dumps(payload))
 packet[2]["source_packet_sha256"]["market_context"]=_digest(payload["contexts"][0])
 with pytest.raises(RootSourceRejected,match="MARKET_AS_OF_STALE_OR_FUTURE"):
  inspect(packet)


def test_forged_different_opportunity_id_across_four_valid_owner_hashes_denied(packet):
 f=packet[1]["generation"]
 payload=json.loads(f.read_text())
 payload["contexts"][0]["opportunity_id"]="another-episode"
 f.write_text(json.dumps(payload))
 packet[2]["source_packet_sha256"]["generation"]=_digest(payload["contexts"][0])
 with pytest.raises(RootSourceRejected,match="CROSS_OWNER_OPPORTUNITY_ID_DRIFT"):
  inspect(packet)

def test_owner_row_without_explicit_symbol_fails_even_when_claimed_hash_matches(packet):
 f=packet[1]["phase3"]
 payload=json.loads(f.read_text())
 del payload["contexts"][0]["symbol"]
 f.write_text(json.dumps(payload))
 packet[2]["source_packet_sha256"]["phase3"]=_digest(payload["contexts"][0])
 with pytest.raises(RootSourceRejected,match="SNAPSHOT_NOT_UNIQUE"):
  inspect(packet)
