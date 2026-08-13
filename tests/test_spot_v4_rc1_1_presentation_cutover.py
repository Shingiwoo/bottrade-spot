from __future__ import annotations

from pathlib import Path


def _src(name: str) -> str:
    return (Path(__file__).resolve().parents[1] / "scripts" / name).read_text(encoding="utf-8")


def test_rc1_1_manager_preserves_strategy_and_cohort_and_fixed_storage():
    src = _src("manage_spot_v4_rc1_1_presentation_hotfix.sh")
    for required in (
        'OLD_RUNTIME="${SPOT_V4_RC1_RUNTIME:-/home/coin_screener_v4_0_0_rc1}"',
        'NEW_RUNTIME="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"',
        'RUNTIME_VERSION="4.0.0-rc1.1-paper"',
        'STRATEGY_VERSION="4.0.0-rc1-paper"',
        'PRESENTATION_CONTRACT="INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1"',
        'BACKUP_DIR="/mnt/spot/backup/config"',
        'STAGE_DIR="/mnt/spot/ext/tmp"',
        'cp -a "$OLD_RUNTIME/CUTOVER_AT" "$NEW_RUNTIME/CUTOVER_AT"',
        "'cohort_reset':False",
        "'strategy_semantics_changed':False",
        'LIVE_ORDER_CHANGE=NO',
    ):
        assert required in src
    assert "/tmp/" not in src
    assert "/root/" not in src


def test_rc1_1_manager_removes_old_cron_before_copying_cohort_state():
    src = _src("manage_spot_v4_rc1_1_presentation_hotfix.sh")
    assert '# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY' in src
    assert '# BEGIN SPOT_V4_RC1_PAPER_REARM' in src
    assert '# BEGIN SPOT_V4_RC1_1_NATIVE_DISCOVERY' in src
    assert '# BEGIN SPOT_V4_RC1_1_PAPER_REARM' in src
    cutover = src.split("cutover() {", 1)[1]
    assert cutover.index('crontab "$paused"') < cutover.index('wait_old_jobs_clear')
    assert cutover.index('wait_old_jobs_clear') < cutover.index('copy_cohort_state')
    assert 'OLD_RC1_RUNTIME_MODIFIED=FALSE' in cutover


def test_rc1_1_forces_presentation_refresh_only_in_new_runtime_copy():
    src = _src("manage_spot_v4_rc1_1_presentation_hotfix.sh")
    assert 'latest_states.before_rc1_1_presentation.json' in src
    assert 'telegram_delivery_v4.before_rc1_1.json' in src
    assert 'Frozen paper' in src
    assert 'settlements' in src
    assert 'OLD_RUNTIME/state' in src
    assert 'OLD_RUNTIME/paper' in src


def test_rc1_1_verifier_checks_routes_contract_and_single_owner():
    src = _src("verify_spot_v4_rc1_1_paper_runtime.sh")
    for required in (
        "COHORT_CUTOVER_CONTINUITY",
        "NO_OLD_RC1_DISCOVERY_CRON",
        "NO_OLD_RC1_REARM_CRON",
        "EARLY_ROUTE_CONFIGURED",
        "READY_ROUTE_CONFIGURED",
        "RC1_1_METADATA_AND_PRESENTATION_CONTRACT",
        "VERIFY_SINGLE_V4_RC1_1_OWNER",
        "VERIFY_TELEGRAM_PRESENTATION_CONTRACT",
        "COHORT_RESET=NO",
        "STRATEGY_CHANGE=NO",
        "LIVE_ORDER_CHANGE=NO",
    ):
        assert required in src
    assert "/tmp/" not in src
    assert "/root/" not in src
