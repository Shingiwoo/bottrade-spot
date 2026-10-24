import datetime
from pathlib import Path
from scripts.ops.spot_v4_dev_sonar_freshness_preflight_v1 import qualified

NOW=datetime.datetime(2026,10,24,1,0,0,tzinfo=datetime.timezone.utc)

def _data(age=60):
 at=(NOW-datetime.timedelta(seconds=age)).isoformat()
 return ({'model':'SPOT_V4_UNIFIED_OPPORTUNITY_V1','execution_effect':'NONE',
          'opportunities':[],'evaluated_at':at},
         {'metadata':{'captured_at_utc':at}})

def test_real_timestamps_are_qualified_only_when_fresh():
 u,r=_data()
 assert qualified(u,r,now=NOW)

def test_old_evidence_never_gets_fake_now_stamp():
 u,r=_data(1801)
 assert not qualified(u,r,now=NOW)

def test_invalid_timestamps_or_exec_change_rejected():
 u,r=_data()
 u['execution_effect']='LIVE'
 assert not qualified(u,r,now=NOW)
 u['execution_effect']='NONE'
 r['metadata']['captured_at_utc']='not-a-date'
 assert not qualified(u,r,now=NOW)

def test_real_serial_bs_stages_and_long_pipeline_succeed():
    u,r=_data(age=750)
    r['metadata']['captured_at_utc']=(NOW-datetime.timedelta(seconds=925)).isoformat()
    assert qualified(u,r,now=NOW)

def test_reverse_stage_timestamps_rejected():
    u,r=_data(age=400)
    r['metadata']['captured_at_utc']=(NOW-datetime.timedelta(seconds=390)).isoformat()
    assert not qualified(u,r,now=NOW)

def test_over_30_minute_source_and_long_serial_gap_rejected():
    u,r=_data(age=1801)
    assert not qualified(u,r,now=NOW)
    u,r=_data(age=60)
    r['metadata']['captured_at_utc']=(NOW-datetime.timedelta(seconds=680)).isoformat()
    assert not qualified(u,r,now=NOW)

def test_trigger_only_on_original_success_and_network_denied():
 root=Path(__file__).resolve().parents[1]/'ops/systemd/development'
 hook=(root/'zz-dev-sonar-on-bs-success-20261024.conf').read_text()
 unit=(root/'spot-v4-dev-sonar-fresh.service').read_text()
 assert 'OnSuccess=spot-v4-dev-sonar-fresh.service' in hook
 for s in ('PrivateNetwork=yes','RestrictAddressFamilies=AF_UNIX',
           'IPAddressDeny=any','NoNewPrivileges=yes','--disable-independent-leader-shadow',
           'ExecCondition=','/usr/bin/flock -n','ReadWritePaths='):
  assert s in unit
 assert 'telegram' not in unit.lower() and '/api/v3/order' not in unit
