from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_m37_radar_exact_observational_1w_1m_label_is_not_buy_authority():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert js.count('x.status === "EXACT_CURRENT_OBSERVATIONAL"') >= 2
    assert js.count('x.observation_only === true && x.decision_authority === "NONE"') >= 2
    assert js.count('" · OBS ONLY"') >= 2
    assert '"LANE OBS · 1W / 1M"' in js
    assert '"LANE GAP · 1W / 1M"' in js
    # Preserve canonical current statuses independently of read-only shadow.
    assert js.count('x.status === "EXACT_CURRENT"') >= 2


def test_m37_candidate_detail_exact_observational_status_never_displays_ready():
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    assert 'x.status === "EXACT_CURRENT_OBSERVATIONAL"' in js
    assert 'x.observation_only === true && x.decision_authority === "NONE"' in js
    assert '" · OBS ONLY"' in js
    assert 'x.status === "EXACT_CURRENT"' in js


def test_optional_1m_1w_shadow_flags_are_off_without_opt_in():
    child = (ROOT / "scripts/spot_v4_final_qualification_v1.py").read_text(encoding="utf-8")
    parent = (ROOT / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(encoding="utf-8")
    for name in ("fast-1m-shadow", "swing-1w-shadow"):
        assert f'--{name}' in child
        assert f'--{name}' in parent
    assert 'SPOT_V4_FAST_1M_SHADOW_ENABLED", "0"' in parent
    assert 'SPOT_V4_SWING_1W_SHADOW_ENABLED", "0"' in parent
    assert 'default=False' in child


def test_m37_observational_renderer_browser_asset_versions_are_new():
    index = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    candidate = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    assert "/static/app.js?v=m37-s4-observational-20261027" in index
    assert "/static/candidate-workspace.js?v=m37-lifecycle-projection-20261024-r1-s4-obs-20261027" in candidate
