from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web" / "static" / "capital-rotation.js"
HTML = ROOT / "spot_v4_web" / "static" / "capital-rotation.html"
CSS = ROOT / "spot_v4_web" / "static" / "capital-rotation.css"


def test_null_values_are_not_coerced_to_zero_or_down():
    text = JS.read_text(encoding="utf-8")
    assert 'if(v===null||v===undefined||v==="")return null' in text
    assert 'function arrow(v){const n=numeric(v);if(n===null)return"—"' in text
    assert 'const score=numeric(r.sector_strength_score)' in text
    assert 'Number(r.sector_strength_score)||0' not in text


def test_rotation_and_ignition_show_component_coverage():
    text = JS.read_text(encoding="utf-8")
    assert "component_coverage" in text
    assert "missing_components" in text
    assert "scoreCell(sc.rotation_potential,r.rotation_components)" in text
    assert "scoreCell(sc.ignition_now,r.ignition_components)" in text
    assert "coverageLabel(row.rotation_components)" in text
    assert "coverageLabel(row.ignition_components)" in text


def test_sector_member_and_global_taxonomy_coverage_are_distinct():
    js = JS.read_text(encoding="utf-8")
    html = HTML.read_text(encoding="utf-8")
    assert "Member coverage" in js
    assert "Global taxonomy" in js
    assert ">Global Taxonomy<" in html


def test_compact_table_and_detail_replay_padding_are_present():
    css = CSS.read_text(encoding="utf-8")
    assert ".cr-table{min-width:1080px" in css
    assert "#candidateDetail,#replayDetail{padding:14px 16px 18px" in css
    assert ".cr-replay-controls{padding:14px 16px 0" in css


def test_static_asset_version_bumped_for_correctness_release():
    html = HTML.read_text(encoding="utf-8")
    assert "/static/capital-rotation.css?v=5" in html
    assert "/static/capital-rotation.js?v=5" in html


def test_top_rotation_candidates_has_coin_search_and_combined_filtering():
    html = HTML.read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")

    assert 'id="coinSearch"' in html
    assert 'type="search"' in html
    assert "Contoh: ARB, ONE, CELR" in html
    assert '$("coinSearch")?.value' in js
    assert 'symbol.includes(q)||base.includes(q)' in js
    assert '$("coinSearch").addEventListener("input",renderCandidates)' in js
    assert ".cr-candidate-controls" in css
    assert ".cr-search input" in css
