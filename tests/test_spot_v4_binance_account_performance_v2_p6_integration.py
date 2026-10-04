from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def test_p6_web_read_model_is_env_gated_and_v1_default():
    app=(ROOT/"spot_v4_web/app.py").read_text()
    assert "ACCOUNT_PERFORMANCE_V2_ENABLED" in app
    assert '"BS_ACCOUNT_PERFORMANCE_V2_ENABLED", "0"' in app
    assert "PASS_ACCOUNT_PERFORMANCE_V2_READ_MODEL" in app
    assert "V2_SHADOW_GATED" in app
    assert "V1_DEFAULT" in app
    section=app.split('@app.get("/api/v2/account/performance")',1)[1].split('@app.get("/api/v2/sonar")',1)[0]
    for forbidden in ("api_key", "secret_key", "order_create(", "withdraw("):
        assert forbidden not in section.lower()


def test_p6_account_ui_surfaces_nav_freshness():
    js=(ROOT/"spot_v4_web/static/account.js").read_text()
    assert "nav_age_seconds" in js
    assert "NAV age" in js
    assert "ui.status" in js


def test_p6_shadow_scheduler_has_overlap_guard_and_bounded_cadence():
    service=(ROOT/"ops/systemd/spot-v4-account-performance-v2-shadow.service").read_text()
    timer=(ROOT/"ops/systemd/spot-v4-account-performance-v2-shadow.timer").read_text()
    wrapper=(ROOT/"ops/run_spot_v4_binance_account_performance_v2_shadow.sh").read_text()
    assert "/usr/bin/flock -n /run/spot-v4-account-performance-v2.lock" in service
    assert "OnCalendar=*-*-* *:0/3:00" in timer
    assert "RandomizedDelaySec=15" in timer
    assert "Persistent=false" in timer
    assert "account-intelligence.env" not in wrapper
    assert "spot_v4_binance_account_current_snapshot_v1.py" in wrapper
    assert "spot_v4_binance_account_performance_v2_read_model.py" in wrapper
    assert "29" not in wrapper.lower()
