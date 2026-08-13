from pathlib import Path


def text(name: str) -> str:
    return (Path(__file__).resolve().parents[1] / "scripts" / name).read_text(encoding="utf-8")


def test_cutover_replaces_old_active_owners_with_frozen_v4_crons():
    src = text("manage_spot_v4_rc1_paper_cutover.sh")
    assert "# BEGIN SPOT_FORWARD_READY_PRODUCER_V3335_V1" in src
    assert "# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR" in src
    assert "# BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1" in src
    assert "# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY" in src
    assert "# BEGIN SPOT_V4_RC1_PAPER_REARM" in src
    assert "*/15 * * * *" in src
    assert "*/5 * * * *" in src
    assert '$APP_ROOT/scripts/run_spot_v4_discovery_rc1.sh' in src
    assert '$APP_ROOT/scripts/run_spot_v4_paper_rearm_rc1.sh' in src
    assert "systemctl disable --now coin-screener-hm-telegram.service" in src
    assert "systemctl disable --now coin-screener-spot-paper-signal.service" in src


def test_cutover_preserves_fixed_spot_storage_policy():
    src = text("manage_spot_v4_rc1_paper_cutover.sh")
    assert "/mnt/spot/backup/config" in src
    assert "/mnt/spot/ext/tmp" in src
    assert 'STAGE_DIR="/tmp"' not in src
    assert "/root/" not in src
    assert "/home/coin_screener_v4_0_0_rc1" in src
    assert "/home/bottrade-spot-sync" in src


def test_cutover_freezes_exact_app_snapshot_before_cohort():
    src = text("manage_spot_v4_rc1_paper_cutover.sh")
    assert 'APP_ROOT="$RUNTIME_ROOT/app"' in src
    assert "git -C \"$GIT_ROOT\" archive --format=tar HEAD" in src
    assert "SOURCE_GIT_SHA" in src
    assert "SOURCE_TREE_SHA" in src
    assert "APP_MANIFEST.sha256" in src
    assert "sha256sum -c \"$APP_MANIFEST\"" in src
    assert "APP_SNAPSHOT_FROZEN=TRUE" in src
    assert "ACTIVE_OWNER.json" in src


def test_cutover_forces_paper_only_safety_and_telegram_owner():
    src = text("manage_spot_v4_rc1_paper_cutover.sh")
    assert 'set_env_key "PAPER_TRADING" "true"' in src
    assert 'set_env_key "LIVE_TRADING" "false"' in src
    assert 'set_env_key "BLOCK_LIVE_ORDER" "true"' in src
    assert 'set_env_key "SPOT_V4_PAPER_OWNER" "true"' in src
    assert 'set_env_key "SPOT_V4_SHADOW_TELEGRAM_ENABLED" "true"' in src
    assert "OLD_V3335_SIGNAL_OWNER=DISABLED" in src
    assert "V4_DISCOVERY_OWNER=TRUE" in src
    assert "V4_PAPER_READY_OWNER=TRUE" in src
    assert "V4_TELEGRAM_OWNER=TRUE" in src


def test_cutover_drains_old_jobs_before_immutable_cutover_clock():
    src = text("manage_spot_v4_rc1_paper_cutover.sh")
    assert "wait_old_jobs_clear" in src
    assert "V3335_OLD_JOBS_DRAINED=PASS" in src
    assert "CUTOVER_NOT_STARTED=TRUE" in src
    paused_pos = src.index('crontab "$paused"')
    drain_pos = src.index("if ! wait_old_jobs_clear")
    cutover_pos = src.index('date -u +%Y-%m-%dT%H:%M:%SZ >"$CUTOVER"')
    active_pos = src.index('crontab "$active"')
    assert paused_pos < drain_pos < cutover_pos < active_pos


def test_verifier_requires_single_frozen_v4_owner_and_no_old_crons():
    src = text("verify_spot_v4_rc1_paper_runtime.sh")
    assert "APP_SNAPSHOT_INTEGRITY" in src
    assert "FROZEN_SOURCE_METADATA_CONSISTENCY" in src
    assert "V4_DISCOVERY_CRON_FROZEN_APP" in src
    assert "V4_REARM_CRON_FROZEN_APP" in src
    assert "NO_V3335_FORWARD_PRODUCER_CRON" in src
    assert "NO_OLD_P4_COLLECTOR_CRON" in src
    assert "NO_OLD_V4_SHADOW_CRON" in src
    assert "V3335_HM_SERVICE_INACTIVE" in src
    assert "V3335_PAPER_SERVICE_INACTIVE" in src
    assert "NO_V3335_INFLIGHT_PRODUCER_OR_COLLECTOR" in src
    assert "V4_RUNTIME_OWNERSHIP_CONTRACT" in src
    assert "VERIFY_SINGLE_V4_SIGNAL_OWNER" in src
    assert "VERIFY_FROZEN_V4_APP" in src
    assert "V4_TELEGRAM_ROUTE_CONFIGURED" in src
