from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_micro_sonar_service_is_research_only_and_bounded():
    text = (
        ROOT
        / "ops/systemd/spot-v4-micro-sonar-observer-v1.service"
    ).read_text(encoding="utf-8")
    assert "micro-sonar-runtime-v1" in text
    assert "spot_v4_micro_sonar_observer_v1.py" in text
    assert "ReadWritePaths=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1" in text
    assert "TimeoutStartSec=45" in text
    assert "MemoryMax=256M" in text
    assert "CPUQuota=25%" in text
    assert "PrivateDevices=true" in text


def test_micro_sonar_timer_runs_once_per_minute():
    text = (
        ROOT
        / "ops/systemd/spot-v4-micro-sonar-observer-v1.timer"
    ).read_text(encoding="utf-8")
    assert "OnCalendar=*-*-* *:*:10" in text
    assert "AccuracySec=1s" in text
    assert "Persistent=false" in text
    assert "Unit=spot-v4-micro-sonar-observer-v1.service" in text
