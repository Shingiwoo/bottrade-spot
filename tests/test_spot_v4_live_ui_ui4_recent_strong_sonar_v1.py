from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_ui4_recent_strong_route_is_static_before_symbol_route_and_read_only():
    app = _read("spot_v4_web/app.py")
    recent = app.index('@app.get("/api/v2/sonar/recent-strong")')
    symbol = app.index('@app.get("/api/v2/sonar/{symbol}")')
    assert recent < symbol
    assert 'model = "SPOT_V4_WEB_SONAR_RECENT_STRONG_V1"' in app
    assert '"decision_authority": "NONE"' in app
    assert '"execution_effect": "NONE"' in app
    assert '"presentation_only": True' in app
    assert '"market_fetch": False' in app
    assert '"bounded_memory": True' in app
    assert '"exhaustive": False' in app


def test_ui4_recent_memory_uses_pulse_events_and_latest_only_cache():
    app = _read("spot_v4_web/app.py")
    assert 'pulse_events_path = root / "pulse_events.jsonl"' in app
    assert "SONAR_RECENT_STRONG_WINDOW_HOURS = 24" in app
    assert "SONAR_RECENT_STRONG_MIN_SCORE = 44" in app
    assert "SONAR_RECENT_CACHE_TTL_SECONDS = 60.0" in app
    assert "def _sonar_latest_only_cached():" in app
    block = app.split('def sonar_recent_strong(', 1)[1].split('@app.get("/api/v2/sonar/{symbol}")', 1)[0]
    assert "source = _sonar_latest_only_cached()" in block
    assert "_sonar_snapshot_cached()" not in block
    assert 'not bool(row.get("current_top8"))' in block


def test_ui4_peak_selection_is_bounded_and_preserves_state_score_time():
    app = _read("spot_v4_web/app.py")
    block = app.split("def _build_recent_sonar_peaks", 1)[1].split("def _sonar_recent_cached", 1)[0]
    assert '_sonar_state_rank(state) < _sonar_state_rank("BUILDING")' in block
    assert '"peak_state": state' in block
    assert '"peak_score": score' in block
    assert '"peak_detected_at": event.get("observed_at")' in block
    assert '"peak_evidence_flags": list(event.get("evidence_flags") or [])' in block
    assert "candidate_key > previous_key" in block
    assert "current_top8" in block


def test_ui4_recent_strong_read_model_survives_root_simplification():
    html = _read("spot_v4_web/static/index.html")
    js = _read("spot_v4_web/static/app.js")
    css = _read("spot_v4_web/static/app.css")
    assert "Sonar · Current Pulse Top 8" not in html
    assert "Sonar · Recent Strong Detections" not in html
    assert 'id="recentSonarRows"' not in html
    assert 'id="recentSonarStatus"' not in html
    assert "/api/v2/sonar/recent-strong?limit=12&min_peak_score=44&exclude_current_top=true" in js
    assert "function renderRecentStrongSonar(payload)" in js
    assert "function recentStrongGate(row)" in js
    assert ".recent-sonar-table" in css


def test_ui4_candidate_detail_distinguishes_detection_semantics():
    js = _read("spot_v4_web/static/app.js")
    for label in (
        "SONAR MISSED · NO DETECTION IN CURRENT 24H MEMORY",
        "SONAR DETECTED · CURRENT TOP",
        "SONAR DETECTED · CURRENT ENTRY GATE BLOCKED",
        "SONAR DETECTED · CURRENT POSITION",
        "SONAR DETECTED · NO LONGER CURRENT TOP",
    ):
        assert label in js
    assert '["Peak"' in js
    assert "Sonar evidence is read-only detection context; history never becomes entry authority." in js


def test_ui4_symbol_detail_merges_historical_peak_without_inference():
    app = _read("spot_v4_web/app.py")
    js = _read("spot_v4_web/static/app.js")
    assert '"peak": peak' in app
    assert "row is None and peak is None" in app
    assert "if row is None:" in app
    assert "const peak = data.peak || {};" in js
    assert "peak_state: peak.peak_state ?? null" in js
    assert "peak_score: peak.peak_score ?? null" in js
    assert "peak_detected_at: peak.peak_detected_at ?? null" in js


def test_ui4_recent_rows_share_candidate_selection_shell():
    js = _read("spot_v4_web/static/app.js")
    assert 'openCandidateWorkspace(row, "SONAR_RECENT_STRONG")' in js
    assert 'const exactPlanSource = source === "READY_PENDING" || source === "OPEN_PAPER_POSITION";' in js
    assert 'SONAR_RECENT_STRONG: "Sonar Recent Strong Detection"' in js
    assert 'selection.source === "SONAR_RECENT_STRONG"' in js
    assert "state.recentSonarPayload" in js
