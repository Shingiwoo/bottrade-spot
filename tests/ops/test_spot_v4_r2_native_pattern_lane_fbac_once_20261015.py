"""Exact safe optional native L4 Watch source runner contract, no network."""
from __future__ import annotations
import importlib.util,hashlib,json
from pathlib import Path
import pytest

PATH=Path(__file__).resolve().parents[2]/'scripts/ops/spot_v4_r2_native_pattern_lane_fbac_once_20261015.py'

def operator():
    spec=importlib.util.spec_from_file_location('native_r2_once_v1',PATH)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_exact_source_sha_old_release_and_inert_network_boundary(tmp_path):
    mod=operator()
    assert mod.SOURCE_SHA=='fbac70d539d055a5b3332012c6ae065a4940fdc1'
    assert mod.ORIGINAL_RELEASE=='5c00ee928b8f192b8d4e5c483c0c8b45c965eb6f'
    token='r2native2-20261015-test00001'
    bname,broker=mod.broker_command(token,mod.SOCKET_ROOT/token/'pub.sock')
    name,argv=mod.stage_command(token,tmp_path,mod.SOCKET_ROOT/token/'pub.sock')
    assert name!=bname
    assert '--emit-native-lane-watch' in argv and '--stage-receipts-only' in argv
    assert '--setenv=BLOCK_LIVE_ORDER=true' in argv
    assert '--setenv=LIVE_TRADING=false' in argv
    assert '--property=PrivateNetwork=yes' in argv
    assert '--property=RestrictAddressFamilies=AF_UNIX' in argv
    assert '--property=IPAddressDeny=any' in argv
    assert '--property=ProtectSystem=strict' in argv
    assert '--property=ReadWritePaths='+str(tmp_path) in argv
    assert '--property=NoNewPrivileges=yes' in argv
    assert '--property=User=spotv4market' in broker
    assert '--allowed-peer-uid' in broker and '979' in broker
    assert not any('API_KEY' in x or 'TELEGRAM_TOKEN' in x for x in argv+broker)


def diagnostic(*,native=0):
    return dict(status='PASS_RESEARCH_STAGE_RECEIPT_CYCLE',
      decision_authority='NONE',execution_effect='NONE',
      ready_mutation=False,paper_mutation=False,be_mutation=False,
      live_order_change=False,checked=3,receipts_appended=0,
      blocker_counts={'NO_CAUSAL_NEW_STAGE_EVENT':3},
      native_watch_enabled=True,native_watch_checked=3,
      native_watch_appended=native,native_watch_blocker_counts={
        'CURRENT_GENERATION_MISSING':3},context_snapshot_rollovers_verified=0)


def fixture(tmp_path,diag=None):
    state=tmp_path/'spot_v4_unified_opportunity_v1';state.mkdir()
    (state/'stage_provenance_cycle_diagnostics.json').write_text(
         json.dumps(diag if diag is not None else diagnostic()))
    return tmp_path


def test_real_no_native_packet_stays_a_valid_observational_no_signal(tmp_path):
    mod=operator()
    d=mod.verify_research_result(fixture(tmp_path))
    assert d['status']=='PASS_ISOLATED_NATIVE_PATTERN_LANE_OWNER_CYCLE'
    assert d['native_watch_checked']==3 and d['native_watch_appended']==0
    assert d['receipts_appended']==0
    assert d['natural_transition_confirmed'] is False
    assert d['native_verified_timeframes']=={tf:0 for tf in ('15m','1h','4h','1d')}
    assert d['ready_mutation'] is False and d['be_mutation'] is False


@pytest.mark.parametrize('mutation',[
 {'native_watch_enabled':False},
 {'native_watch_checked':2},
 {'native_watch_appended':4},
 {'live_order_change':True},
])
def test_native_or_live_diagnostics_invalid_fail_closed(tmp_path,mutation):
    mod=operator()
    d=diagnostic();d.update(mutation)
    with pytest.raises(RuntimeError):
        mod.verify_research_result(fixture(tmp_path,d))


def test_native_ledger_count_disagrees_with_claim_fails_closed(tmp_path):
    mod=operator()
    with pytest.raises(RuntimeError,match='NATIVE_LEDGER_COUNT_MISMATCH'):
        mod.verify_research_result(fixture(tmp_path,diagnostic(native=1)))


def test_canonical_owner_nosignal_default_never_changed():
    content=PATH.read_text()
    assert content.count('--emit-native-lane-watch')>=2
    assert '--execute-once' in content and '--preflight-only' in content
    assert 'systemctl\',\'restart' not in content


def test_real_independent_15m_plus_closed_htf_native_source_attested():
    mod=operator()
    frames={tf:{'patterns':{str(i):{} for i in range(14)}}
            for tf in ('15m','1h','4h','1d')}
    hashes={k:'a'*64 for k in (
        'opportunity','market_context','phase3','generation','native_htf','fast_15m')}
    assert mod.verified_native_timeframe_source(frames,hashes) is True
    assert mod.verified_native_timeframe_source({k:v for k,v in frames.items() if k!='15m'},
        {k:v for k,v in hashes.items() if k!='fast_15m'}) is True
    assert mod.verified_native_timeframe_source(frames,
        {k:v for k,v in hashes.items() if k!='fast_15m'}) is False
    assert mod.verified_native_timeframe_source(dict(frames,**{'5m':frames['15m']}),hashes) is False
    assert mod.verified_native_timeframe_source({**frames,'15m':{'patterns':{}}},hashes) is False
    assert mod.verified_native_timeframe_source(frames,{**hashes,'unknown': 'a'*64}) is False
    assert mod.verified_native_timeframe_source(frames,{**hashes,'fast_15m':'../opaque'}) is False
