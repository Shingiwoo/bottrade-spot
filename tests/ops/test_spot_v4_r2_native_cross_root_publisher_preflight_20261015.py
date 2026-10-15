"""No fake native current data from two asynchronous research roots."""
import importlib.util
import json
from datetime import datetime,timedelta,timezone
from pathlib import Path
import ast
import pytest

FILE=Path(__file__).resolve().parents[2]/'scripts/ops/spot_v4_r2_native_cross_root_publisher_preflight_20261015.py'

def mod():
    spec=importlib.util.spec_from_file_location('r2_native_bridge_preflight',FILE)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

NOW=datetime(2026,10,15,8,0,tzinfo=timezone.utc)

def packets(when=NOW):
    at=(when-timedelta(seconds=15)).isoformat()
    oid='UO-test-same'; symbol='IOTXUSDT';mid='MC-test-exact';gid='UG-test-current'
    op={'opportunity_id':oid,'symbol':symbol,'episode_index':82}
    ctx={'opportunity_id':oid,'symbol':symbol,'market_context_id':mid,'market_data_as_of':at}
    phase=dict(ctx)
    gen={'opportunity_id':oid,'symbol':symbol,'market_context_id':mid,
         'generation_alive':True,'generation':{'generation_id':gid,'status':'ACTIVE_RESEARCH'}}
    return tuple({oid:row} for row in (op,ctx,phase,gen))

def test_exact_same_four_source_snapshots_still_not_authorized_to_publish():
    m=mod();p=packets()
    row=m.audit_cross_root(s8_packets=p,web_packets=packets(),now=NOW)
    assert row['status']=='PASS_EXACT_CURRENT_SOURCE_ALIGNMENT_NOT_PUBLICATION'
    assert row['matching_identity_count']==1
    assert row['matching_four_packet_source_hash_count']==1
    assert row['native_web_publication_performed'] is False
    assert row['owner_bridge_authorized'] is False
    for x in ('ready_mutation','paper_mutation','be_mutation','live_order_change'):
        assert row[x] is False

@pytest.mark.parametrize('tamper',[
    lambda p:p[0]['UO-test-same'].update(episode_index=81),
    lambda p:p[0]['UO-test-same'].update(symbol='OTHERUSDT'),
    lambda p:p[1]['UO-test-same'].update(market_context_id='MC-prior'),
    lambda p:p[2]['UO-test-same'].update(market_data_as_of='2026-10-15T07:59:40+00:00'),
    lambda p:p[3]['UO-test-same']['generation'].update(generation_id='UG-replaced'),
    lambda p:p[3]['UO-test-same'].update(generation_alive=False),
])
def test_no_cross_root_publish_with_mismatch_or_changed_packet(tamper):
    import copy
    m=mod();a=packets();b=copy.deepcopy(a);tamper(b)
    row=m.audit_cross_root(s8_packets=a,web_packets=b,now=NOW)
    assert row['status']=='BLOCKED_NO_EXACT_CURRENT_SOURCE_ALIGNMENT'
    assert row['matching_four_packet_source_hash_count']==0
    assert row['native_web_publication_performed'] is False


def test_expired_source_must_fail_even_if_packet_and_epoch_identical():
    m=mod();p=packets(NOW-timedelta(days=2))
    result=m.audit_cross_root(s8_packets=p,web_packets=p,now=NOW)
    assert result['status']=='BLOCKED_NO_EXACT_CURRENT_SOURCE_ALIGNMENT'
    assert result['s8_exact_current_active_generations']==0
    assert result['web_exact_current_active_generations']==0


def test_no_trading_or_write_or_systemd_mutation_entrypoints():
    tree=ast.parse(FILE.read_text())
    calls=[ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)]
    for prohibited in ('open','Path.write_text','Path.write_bytes',
                       'os.replace','os.rename','os.chmod','subprocess.Popen',
                       'subprocess.check_call','urllib.request.urlopen'):
        assert prohibited not in calls
    assert 'systemctl' in FILE.read_text()
    assert 'preflight-only' in FILE.read_text()
    assert 'ACTIVE_RESEARCH' in FILE.read_text()
