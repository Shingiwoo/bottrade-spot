from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "spot_v4_web" / "app.py"
JS = ROOT / "spot_v4_web" / "static" / "capital-rotation.js"
CSS = ROOT / "spot_v4_web" / "static" / "capital-rotation.css"


def test_replay_v2_keeps_t0_and_post_t0_evaluation_separate():
    text = APP.read_text(encoding="utf-8")
    assert 'SPOT_V4_WEB_CAPITAL_ROTATION_REPLAY_V2' in text
    assert '"future_outcome_read": bool(payload.get("future_outcome_read"))' in text
    assert '"evaluation_outcome_is_post_t0_only": True' in text
    assert '"evaluation_outcome_feedback_into_score": False' in text
    assert 'future_outcome_feedback_into_score' in text


def test_replay_v2_reads_only_mature_validation_detection_rows():
    text = APP.read_text(encoding="utf-8")
    assert '"validation" / "holdout_latest.json"' in text
    assert 'if str(raw.get("snapshot_day") or "") != parsed.isoformat()' in text
    assert 'if not bool(outcome.get("mature"))' in text
    for key in ("plus_5", "plus_10", "plus_20", "mfe_72h_pct", "mae_72h_pct"):
        assert key in text


def test_replay_ui_has_explicit_t0_and_outcome_sections():
    text = JS.read_text(encoding="utf-8")
    assert "SNAPSHOT T0" in text
    assert "OUTCOME AFTER T0" in text
    assert "evaluation only · never feedback into score" in text
    assert "Future outcome read by replay" in text
    assert "Feedback to score:" in text


def test_replay_ui_does_not_fabricate_unsupported_metrics():
    text = JS.read_text(encoding="utf-8")
    assert "Current evaluator provides +5/+10/+20 and MFE/MAE 72H only." in text
    assert "+3%, MFE 1H/6H/24H, and Top20/10/5 outcome are not produced yet" in text


def test_replay_v2_layout_styles_exist():
    css = CSS.read_text(encoding="utf-8")
    assert ".cr-replay-section{" in css
    assert ".cr-outcome-list{" in css
    assert ".cr-outcome-card{" in css
    assert ".cr-eval-boundary{" in css
