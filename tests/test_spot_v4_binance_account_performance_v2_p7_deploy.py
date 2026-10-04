from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def test_p7_cutover_is_exact_sha_gated_and_no_replay():
    s=(ROOT/"deploy/spot_v4_account_performance_v2_p7/cutover.sh").read_text()
    assert "SHA_MISMATCH" in s
    assert "PASS_NIGHTLY_BOUNDED_RECONCILIATION" in s
    assert "full_replay_required" in s
    assert "29" not in s.lower()
    assert "BS_ACCOUNT_PERFORMANCE_V2_ENABLED=1" in s
    assert "spot_v4_binance_account_performance_v2_opening_basis_guard.py" in s
    assert "enable --now spot-v4-account-performance-v2.timer" in s

def test_p7_rollback_disables_v2_and_restores_presentation():
    s=(ROOT/"deploy/spot_v4_account_performance_v2_p7/rollback.sh").read_text()
    assert "disable --now spot-v4-account-performance-v2.timer" in s
    assert "96-account-performance-v2.conf" in s
    assert "PREVIOUS_PRESENTATION_TARGET" in s
    assert 'source_model"]!="SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL"' in s


def test_v2_wrapper_timestamps_after_nav_refresh():
    root=Path(__file__).resolve().parents[1]
    for rel in (
        "ops/run_spot_v4_binance_account_performance_v2.sh",
        "ops/run_spot_v4_binance_account_performance_v2_shadow.sh",
    ):
        text=(root/rel).read_text()
        nav=text.index("spot_v4_binance_account_current_snapshot_v1.py")
        asof=text.index("ASOF_MS=")
        assert nav < asof


def test_systemd_wrappers_export_runtime_pythonpath():
    root=Path(__file__).resolve().parents[1]
    for rel in (
        "ops/run_spot_v4_binance_account_performance_v2.sh",
        "ops/run_spot_v4_binance_account_performance_v2_shadow.sh",
        "ops/run_spot_v4_binance_account_performance_v2_reconcile.sh",
    ):
        text=(root/rel).read_text()
        assert 'export PYTHONPATH="${APP}${PYTHONPATH:+:${PYTHONPATH}}"' in text


def test_all_v2_systemd_jobs_share_writable_state_lock():
    root=Path(__file__).resolve().parents[1]
    expected='/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/.scheduler.lock'
    for rel in (
        'ops/systemd/spot-v4-account-performance-v2.service',
        'ops/systemd/spot-v4-account-performance-v2-shadow.service',
        'ops/systemd/spot-v4-account-performance-v2-reconcile.service',
    ):
        text=(root/rel).read_text()
        assert f'/usr/bin/flock -n {expected} ' in text
    reconcile=(root/'ops/systemd/spot-v4-account-performance-v2-reconcile.service').read_text()
    assert 'ProtectSystem=strict' in reconcile
    assert 'ReadWritePaths=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2' in reconcile


def test_cutover_defers_web_dropin_until_service_preflight():
    root=Path(__file__).resolve().parents[1]
    text=(root/'deploy/spot_v4_account_performance_v2_p7/cutover.sh').read_text()
    start_service=text.index('systemctl start spot-v4-account-performance-v2.service')
    start_reconcile=text.index('systemctl start spot-v4-account-performance-v2-reconcile.service')
    create_dropin=text.index('Environment=BS_ACCOUNT_PERFORMANCE_V2_ENABLED=1')
    switch_presentation=text.index('ln -sfn "$RELEASE" "$PRESENT/current"')
    assert start_service < start_reconcile < create_dropin < switch_presentation
    assert 'ERROR=UNRECORDED_WEB_DROPIN_PRESENT' in text

def test_rollback_clears_active_marker_after_success():
    root=Path(__file__).resolve().parents[1]
    text=(root/'deploy/spot_v4_account_performance_v2_p7/rollback.sh').read_text()
    validate=text.index('assert d["source_model"]!="SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL"')
    clear=text.index('rm -f "$ACTIVE"')
    assert validate < clear
