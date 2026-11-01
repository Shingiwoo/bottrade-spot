"""M37 UI transient canonical contract tests; Node-only testing sandbox."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_web_s3_node_behavior():
    node = shutil.which("node")
    if not node:
        pytest.skip("node runtime not installed")
    result = subprocess.run(
        [node, str(ROOT / "tests/js/web_s3_transient.test.cjs")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=40,
        check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    assert "WEB_S3_TRANSIENT_NODE_TESTS_PASS" in result.stdout


def test_canonical_transient_contract_in_main_ui():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert "LIVE_ROOT_MAX_ATTEMPTS = 3" in js
    assert "LIVE_ROOT_FETCH_TIMEOUT_MS = 8000" in js
    assert "LIVE_ROOT_RECOVERY_REFRESH_MS = 5000" in js
    assert "last_completed_snapshot_age_seconds" in js
    assert 'presentation_snapshot_mode !== "LAST_COMPLETED_CANONICAL"' in js
    assert "state.liveMarketMoverPayload = null;" in js
    assert "if (!state.payload) return;" in js
    assert "LIVE_ROOT_PRESENTATION_CONTRACT_INVALID" in js
