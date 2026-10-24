from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_static_unit_not_serialize_against_next_bs_job():
    s=(ROOT/'ops/systemd/development/spot-v4-dev-sonar-fresh.service').read_text()
    assert 'After=spot-v4-unified-bs-v1.service' not in s
    assert 'After=local-fs.target' in s
    assert 'PrivateNetwork=yes' in s
    assert 'RestrictAddressFamilies=AF_UNIX' in s
    assert 'IPAddressDeny=any' in s
    assert '/usr/bin/flock -n' in s
def test_true_live_micro_only_optional_in_sonar():
    s=(ROOT/'ops/systemd/development/spot-v4-dev-sonar-fresh.service').read_text()
    assert '--micro-sonar-latest /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json' in s
    sonar=(ROOT/'scripts/spot_v4_unified_attention_sonar_v1.py').read_text()
    assert 'load_fresh_json(args.micro_sonar_latest)' in sonar
    assert 'max_age_minutes: float = 3.0' in sonar
