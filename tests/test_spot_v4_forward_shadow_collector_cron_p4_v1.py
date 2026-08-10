from __future__ import annotations

from pathlib import Path
import subprocess


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "install_spot_v4_forward_shadow_collector_cron_p4_v1.sh"


def test_cron_installer_shell_syntax_is_valid() -> None:
    result = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


def test_cron_installer_uses_managed_marker_and_two_minute_launcher() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert "BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR" in text
    assert "END SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR" in text
    assert '*/2 * * * * /usr/bin/bash $LAUNCHER' in text
    assert "install|check|remove" in text
