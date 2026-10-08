from __future__ import annotations

from pathlib import Path
import subprocess
REPO=Path(__file__).resolve().parents[1]


def test_fred_m9b_readonly_operator_probe_exact_sha_and_flags():
    file=REPO/"deploy/weekly_macro_fred_daily/m9b_readonly_probe.sh"
    body=file.read_text()
    assert "EUID != 0" in body
    assert "[0-9a-f]{40}" in body
    assert "SPOT_V4_MACRO_REACTION_AUTO=0" in body
    assert "SPOT_V4_MACRO_WEEKLY_AUTO=0" in body
    assert "PASS_FRED_DAILY_ISOLATED_REFRESH_TIMER" in body
    assert '--fred-cache-root "$CACHE"' in body
    assert "macro_baseline_active.json" in body
    assert "macro_revision_active.json" in body
    assert "FRED_NETWORK_REQUESTS=0" in body
    assert "macro_fred_daily_momentum_v1.py" in body
    assert "PASS_M9B_FRED_M9E_CALENDAR_READ_ONLY_PREVIEW" in body
    assert '--calendar-overlay-root "$STATE"' in body
    assert 'macro_m9b_calendar_overlay_bridge_v1.py' in body
    assert 'macro_m9b_btc_quality_v1.py' in body
    assert 'macro_m9b_btc_causal_swing_v1.py' in body
    assert 'macro_m9b_btc_closed_bars_v1.py' in body
    assert 'macro_m9b_btc_closed_15m_flow_v1.py' in body
    assert 'macro_m9b_treasury_fred_daily_crosscheck_v1.py' in body
    assert 'CALENDAR_WEEK_INVENTORY=UNVERIFIED' in body
    assert "systemctl restart" not in body
    assert "systemctl enable" not in body
    assert "--publish" not in body and "--output" not in body
    assert subprocess.run(["bash","-n",str(file)],check=False).returncode==0