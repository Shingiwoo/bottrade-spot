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
    assert "/usr/bin/flock -n /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/.scheduler.lock" in service
    assert "OnCalendar=*-*-* *:0/3:00" in timer
    assert "RandomizedDelaySec=15" in timer
    assert "Persistent=false" in timer
    assert "account-intelligence.env" not in wrapper
    assert "spot_v4_binance_account_current_snapshot_v1.py" in wrapper
    assert "spot_v4_binance_account_performance_v2_read_model.py" in wrapper
    assert "29" not in wrapper.lower()


def test_p6_fiat_provenance_rolls_into_weekly_monthly_cashout(tmp_path):
    from screener_v33.spot_v4.binance_account_performance_v2_daily import (
        refresh_daily_summary,
    )
    from screener_v33.spot_v4.binance_account_performance_v2_incremental_rest import (
        import_sanitized_fiat_provenance,
    )
    from screener_v33.spot_v4.binance_account_performance_v2_read_model import (
        build_read_model,
    )
    from screener_v33.spot_v4.binance_account_performance_v2_store import (
        AccountPerformanceV2Store,
    )

    payload={
        "weekly_usdt":"57.29150544",
        "monthly_usdt":"20.29150544",
        "by_wib_date":{"2026-09-29":"37.0","2026-10-02":"20.29150544"},
        "rows":[
            {
                "order_hash":"e1dc383c03f57f78b9e7934fb658dc6767bec6cd7aadc509f75a3a24565566bc",
                "status":"COMPLETED","createTime":1790641124000,
                "updateTime":1790641271000,"obtainAmount":"37.0",
                "cryptoCurrency":"USDT","sourceAmount":"661006.0",
                "fiatCurrency":"IDR","totalFee":"0.0","price":"17865.02702703",
            },
            {
                "order_hash":"030178723ba5678272414bf784952b364d5a496e98d7d7cdcf2751acdfb2ee91",
                "status":"COMPLETED","createTime":1790929806000,
                "updateTime":1790929985000,"obtainAmount":"20.29150544",
                "cryptoCurrency":"USDT","sourceAmount":"360000.0",
                "fiatCurrency":"IDR","totalFee":"0.0","price":"17741.41406435",
            },
        ],
    }
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        first=import_sanitized_fiat_provenance(store,payload)
        second=import_sanitized_fiat_provenance(store,payload)
        assert first["rows_inserted"]==2
        assert second["rows_inserted"]==0

        refresh_daily_summary(store,as_of_ms=1791069113108)
        daily={
            r["date_wib"]:r
            for r in store.connection.execute(
                "SELECT date_wib,fiat_cash_out_usdt FROM daily_summary"
            ).fetchall()
        }
        assert daily["2026-09-29"]["fiat_cash_out_usdt"]=="37"
        assert daily["2026-10-02"]["fiat_cash_out_usdt"]=="20.29150544"

        read_model=build_read_model(store,as_of_ms=1791069113108)
        weekly=read_model["periods"]["weekly"]["cashflow"]
        monthly=read_model["periods"]["monthly"]["cashflow"]
        assert weekly["fiat_sell_usdt_cash_out"]=="57.29150544"
        assert weekly["total_usdt_cash_out_including_fiat_sell"]=="57.29150544"
        assert monthly["fiat_sell_usdt_cash_out"]=="20.29150544"
        assert monthly["total_usdt_cash_out_including_fiat_sell"]=="20.29150544"
