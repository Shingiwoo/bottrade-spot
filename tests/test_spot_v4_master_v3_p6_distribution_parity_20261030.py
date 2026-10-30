from pathlib import Path

from spot_v4_web.adapter import (
    ECONOMIC_CAPITAL_ACTIVE_STATES,
    _economic_capital_active_state,
)


ROOT = Path(__file__).resolve().parents[1]


def test_web_capital_active_states_include_partial_and_runner():
    assert ECONOMIC_CAPITAL_ACTIVE_STATES == {
        "OPEN",
        "PARTIAL_TP1_60",
        "RUNNER_ACTIVE_20",
    }
    assert _economic_capital_active_state("OPEN") is True
    assert _economic_capital_active_state("PARTIAL_TP1_60") is True
    assert _economic_capital_active_state("RUNNER_ACTIVE_20") is True
    assert _economic_capital_active_state("CLOSED_TP1") is False
    assert _economic_capital_active_state("CLOSED_INVALID") is False


def test_web_js_uses_capital_active_helper_and_p5b_labels():
    js = (ROOT / "spot_v4_web/static/app.js").read_text()
    assert 'function isCapitalActiveState(value)' in js
    assert '"PARTIAL_TP1_60"' in js
    assert '"RUNNER_ACTIVE_20"' in js
    assert 'TP1 60% REALIZED · SISA ' in js
    assert 'RUNNER ' in js and '% AKTIF' in js
    assert 'economic active position' in js


def test_web_index_busts_cached_open_only_javascript():
    html = (ROOT / "spot_v4_web/static/index.html").read_text()
    assert (
        '/static/app.js?v=master-v3-p6-paper-parity-20261030'
        in html
    )
    assert 'PARTIAL_TP1_60' in html
    assert 'RUNNER_ACTIVE_20' in html


def test_adapter_no_longer_recomputes_obsolete_four_percent_two_r_gate():
    source = (ROOT / "spot_v4_web/adapter.py").read_text()
    assert 'execution_checks.get("TP1_NET_OK") is True' in source
    assert 'execution_geometry.get("passed") is True' in source
    obsolete = '''tp1_edge is not None and tp1_edge + 1e-9 >= 4.0
        and tp1_rr is not None and tp1_rr + 1e-9 >= 2.0'''
    assert obsolete not in source


def test_web_does_not_put_capital_active_states_into_observation_monitoring():
    source = (ROOT / "spot_v4_web/adapter.py").read_text()
    assert 'if _economic_capital_active_state(row.get("position_state"))' in source
    assert 'if not _economic_capital_active_state(row.get("position_state"))' in source
