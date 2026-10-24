"""No-network micro-fed Sonar OnSuccess regression."""
from pathlib import Path
ROOT=Path(__file__).parents[1]
P=ROOT/'ops/systemd/development/99-sonar-unblock-bs-on-success-micro-20261024.conf'


def test_does_not_wait_for_immediately_restarted_bs():
    s=P.read_text()
    assert '[Unit]\nAfter=\nAfter=local-fs.target' in s
    assert 'After=spot-v4-unified-bs-v1.service' not in s
    hook=(ROOT/'ops/systemd/development/zz-dev-sonar-on-bs-success-20261024.conf').read_text()
    assert 'OnSuccess=spot-v4-dev-sonar-fresh.service' in hook


def test_micro_canonical_live_source_is_optional_and_freshness_gated():
    s=P.read_text()
    assert '--micro-sonar-latest /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json' in s
    script=(ROOT/'scripts/spot_v4_unified_attention_sonar_v1.py').read_text()
    assert 'load_fresh_json(args.micro_sonar_latest)' in script
    assert 'max_age_minutes: float = 3.0' in script


def test_no_concurrent_history_writer_or_order_execution_added():
    s=P.read_text()
    assert '/usr/bin/flock -n' in s
    assert 'ExecStart=\nExecStart=' in s
    assert '--disable-independent-leader-shadow' in s
    assert '/api/v3/order' not in s
    assert 'telegram' not in s.lower()
