from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web" / "static" / "capital-rotation.js"
CSS = ROOT / "spot_v4_web" / "static" / "capital-rotation.css"


def test_candidate_detail_is_split_into_operator_decision_sections():
    text = JS.read_text(encoding="utf-8")
    for token in (
        "ROTATION CONTEXT",
        "LIVE CONFIRMATION",
        "STRUCTURE",
        "DOWNSTREAM AUTHORITY",
    ):
        assert token in text


def test_candidate_detail_uses_existing_runtime_evidence_only():
    text = JS.read_text(encoding="utf-8")
    for token in (
        "sector_strength_score",
        "rs30_accel_raw",
        "live_rs_score",
        "rank_velocity_score",
        "volume_acceleration_score",
        "price_persistence_score",
        "oi_reservoir_score",
        "oi_impulse_score",
        "immediate_buy_flow_score",
        "flow_present_factor",
        "base_structure_score",
        "structure_trigger_score",
        "room_score",
        "source_states",
    ):
        assert token in text


def test_candidate_detail_does_not_mislabel_memory_close_as_current_price():
    text = JS.read_text(encoding="utf-8")
    assert 'evidenceLine("Memory close",priceValue(row.latest_close))' in text
    assert 'evidenceLine("Memory close source",sourceTime(row.latest_close_source_at))' in text
    assert 'evidenceLine("Current price"' not in text


def test_missing_trend_metric_remains_single_unavailable_marker():
    text = JS.read_text(encoding="utf-8")
    assert 'function trendMetric(v,d=0){return numeric(v)===null?"—"' in text


def test_candidate_detail_v2_layout_styles_exist():
    css = CSS.read_text(encoding="utf-8")
    assert ".cr-detail-section{" in css
    assert ".cr-section-title{" in css
    assert ".cr-detail-summary-grid{" in css
