from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / 'deploy/spot-v4-focused-position-web-write.conf'
INSTALL = ROOT / 'deploy/fpi6_focused_store_write/install.sh'


def test_focused_position_web_write_dropin_is_narrow_and_explicit():
    src = CONF.read_text(encoding='utf-8')
    root = '/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1'
    assert '[Service]' in src
    assert f'Environment=SPOT_V4_FOCUSED_POSITION_ROOT={root}' in src
    lines = [line for line in src.splitlines() if line.startswith('ReadWritePaths=')]
    assert lines == [f'ReadWritePaths={root}']
    assert 'ProtectSystem' not in src


def test_focused_store_installer_follows_exact_sha_and_process_local_safe_directory():
    src = INSTALL.read_text(encoding='utf-8')
    assert 'ROOT_REQUIRED' in src
    assert 'EXACT_GIT_SHA_REQUIRED' in src
    assert '[[ "$SHA" =~ ^[0-9a-f]{40}$ ]]' in src
    assert 'export GIT_CONFIG_KEY_0=safe.directory' in src
    assert 'export GIT_CONFIG_VALUE_0="$REPO"' in src
    assert 'git config --global' not in src
    assert 'git -C "$REPO" diff --quiet' in src
    assert 'git -C "$REPO" diff --cached --quiet' in src
    assert 'rev-parse origin/main' in src


def test_focused_store_installer_verifies_namespace_write_and_safety():
    src = INSTALL.read_text(encoding='utf-8')
    for token in (
        '97-focused-position-write.conf',
        'systemctl daemon-reload',
        'systemctl restart fresh-rotation-web.service',
        'ReadWritePaths',
        'nsenter -t',
        'SERVICE_NAMESPACE_WRITE_PROBE=PASS',
        'FOCUSED_API_READ=PASS',
        'spot-v4-unified-bs-v1.timer',
        'spot-v4-canonical-signal-dev-paper-v1.timer',
        'spot-v4-custom-signal-v1.timer',
        'BE_TIMERS_ENABLED=0',
        'READY_MUTATION=NO',
        'PAPER_MUTATION=NO',
        'CANONICAL_TELEGRAM_MUTATION=NO',
        'BE_MUTATION=NO',
        'LIVE_ORDER_CHANGE=NO',
        'FINAL_STATUS=PASS_FPI6_FOCUSED_STORE_SYSTEMD_WRITE',
    ):
        assert token in src


def test_focused_store_installer_has_prebuilt_rollback():
    src = INSTALL.read_text(encoding='utf-8')
    assert 'ROLLBACK="$DEPLOY_DIR/rollback.sh"' in src
    assert 'cat > "$ROLLBACK"' in src
    assert 'ROLLBACK_FPI6_FOCUSED_STORE_WRITE=PASS' in src
