from pathlib import Path
import subprocess

REPO=Path(__file__).parent.parent


def test_timer_runs_once_daily_in_limited_window():
    timer=(REPO/"deploy/weekly_macro_fred_daily/spot-v4-fred-daily-v1.timer").read_text()
    assert "OnCalendar=*-*-* 05:15:00 UTC" in timer
    assert "RandomizedDelaySec=10min" in timer
    assert "Persistent=true" in timer
    assert "OnUnitInactiveSec=" not in timer
    assert "OnBootSec=" not in timer


def test_service_is_one_shot_isolated_and_no_trading_execution():
    service=(REPO/"deploy/weekly_macro_fred_daily/spot-v4-fred-daily-v1.service").read_text()
    assert "Type=oneshot" in service
    assert "ProtectSystem=strict" in service
    assert "NoNewPrivileges=true" in service
    assert "MemoryMax=256M" in service
    assert "ReadWritePaths=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fred_daily_history_v1" in service
    assert "spot_v4_macro_fred_daily_refresh_v1.py --refresh" in service
    assert "binance" not in service.lower()
    assert "macro_revision" not in service.lower()


def test_cutover_requires_exact_sha_secret_and_flag_guards():
    script=REPO/"deploy/weekly_macro_fred_daily/cutover_daily_refresh.sh"
    body=script.read_text()
    assert 'EUID != 0' in body
    assert "^" in body and "[0-9a-f]{40}" in body
    assert "SPOT_V4_MACRO_REACTION_AUTO=0" in body
    assert "FRED_CACHE_CANARY=PASS" in body
    assert "RUNTIME_PARITY=4/4_PASS" in body
    assert "rollback()" in body
    assert "spot-v4-unified-bs-v1.timer" in body
    assert "spot-v4-unified-bs-v1.service" not in body
    assert "systemctl restart" not in body
    assert "systemctl enable --now" in body
    assert "PASS_FRED_DAILY_ISOLATED_REFRESH_TIMER" in body
    assert subprocess.run(["bash","-n",str(script)],check=False).returncode==0


def test_refresh_cli_default_network_disabled(monkeypatch,capsys):
    import importlib.util
    import json
    import sys
    path=REPO/"scripts/spot_v4_macro_fred_daily_refresh_v1.py"
    spec=importlib.util.spec_from_file_location("fred_refresh_cli_test",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys,"argv",["fred_daily_refresh"])
    assert module.main()==0
    data=json.loads(capsys.readouterr().out)
    assert data["status"]=="DRY_RUN_NO_FETCH_NO_WRITE"
    assert data["network_call_count"]==0

def test_cutover_requires_live_hardened_service_validation():
    body=(REPO/"deploy/weekly_macro_fred_daily/cutover_daily_refresh.sh").read_text()
    assert 'systemctl start "$SERVICE"' in body
    assert 'FRED_HARDENED_SERVICE_CANARY=PASS' in body
    assert 'HARDENED_SERVICE_CANARY=PASS' in body
    assert 'ExecMainStatus --value' in body