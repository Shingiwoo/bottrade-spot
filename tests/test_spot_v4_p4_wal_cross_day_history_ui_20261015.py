"""P4 WAL-style longitudinal historical Watch visibility: no trading authority."""
from __future__ import annotations

import json
from urllib.parse import parse_qs, urlsplit

from spot_v4_web import app as ui


def _read(url):
    """Test the existing GET-only route implementation without network clients."""
    u = urlsplit(url)
    symbol = u.path.split("/")[-2]
    args = {k: v[-1] for k, v in parse_qs(u.query).items()}
    for numeric in ("limit", "offset"):
        if numeric in args:
            args[numeric] = int(args[numeric])
    return ui.candidate_workspace_detection_history(symbol, **args)


def _journal(root, folder, rows):
    p = root / folder / "events.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    return p


def _fixture(tmp_path):
    root = tmp_path / "research"
    sonar = [
        dict(symbol="WALUSDT", observed_at="2026-10-12T02:00:00Z",
             event="ENTRY_DECISION_CHANGED", **{"from":"WAIT_RETEST", "to":"WAIT_PULLBACK"}, decision_id="SD-12"),
        dict(symbol="WALUSDT", observed_at="2026-10-13T07:18:00Z",
             event="ENTRY_DECISION_CHANGED", **{"from":"WAIT_PULLBACK", "to":"WAIT_RECLAIM"}, decision_id="SD-13"),
        dict(symbol="WALUSDT", observed_at="2026-10-14T01:46:00Z",
             event="ENTRY_DECISION_CHANGED", **{"from":"WAIT_RECLAIM", "to":"BREAKOUT_CONFIRMATION"}, decision_id="SD-14A"),
        dict(symbol="WALUSDT", observed_at="2026-10-14T01:47:00Z",
             event="ENTRY_DECISION_CHANGED", **{"from":"BREAKOUT_CONFIRMATION", "to":"DIRECT_ENTRY"}, decision_id="SD-14B"),
        dict(symbol="WALUSDT", observed_at="2026-10-14T21:17:00Z",
             event="ENTRY_DECISION_CHANGED", **{"from":"DIRECT_ENTRY", "to":"WAIT_RETEST"}, decision_id="SD-15"),
    ]
    # 200 newer duplicate states would bury 13 October on a latest-40 page.
    for i in range(200):
        sonar.append(dict(symbol="WALUSDT",
             observed_at=f"2026-10-14T21:30:{i%60:02d}Z",
             event="ENTRY_DECISION_CHANGED", **{"from":"WAIT_RETEST", "to":"WAIT_RETEST"},
             decision_id=f"SD-REPEAT-{i}"))
    _journal(root, "spot_v4_sonar_entry_decision_v1", sonar)
    _journal(root, "spot_v4_fast_strength_ingress_v1", [
        dict(symbol="WALUSDT", observed_at="2026-10-12T02:14:00Z", event="FAST_STRENGTH_EPISODE_OPENED", episode_id="FSI-12"),
        dict(symbol="WALUSDT", observed_at="2026-10-13T07:09:00Z", event="FAST_STRENGTH_EPISODE_OPENED", episode_id="FSI-13"),
    ])
    _journal(root, "spot_v4_unified_opportunity_v1", [
        dict(symbol="WALUSDT", observed_at="2026-10-13T07:09:10Z", event="OPPORTUNITY_CREATED", opportunity_id="UO-13"),
    ])
    return root


def test_cross_day_timeline_recovers_13_october_even_if_latest_page_only_15(monkeypatch, tmp_path):
    monkeypatch.setattr(ui, "RESEARCH", _fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    packet = _read("/api/v2/candidate-workspace/WALUSDT/history?limit=40")
    assert packet["read_only"] and packet["execution_effect"] == "NONE"
    assert packet["current_ready_authority"] == "NONE"
    assert packet["historical_timeline_scope"] == "SOURCE_EVENT_EXCERPT_LAST_5_WIB_DAYS"
    assert packet["historical_timeline_authority"] == "OBSERVATION_ONLY"
    assert len(packet["historical_timeline"]) <= 15
    assert all(row["observed_at"].startswith("2026-10-14T21:") for row in packet["events"])
    dates = {row["observed_at"][:10] for row in packet["historical_timeline"]}
    assert {"2026-10-12", "2026-10-13", "2026-10-14"} <= dates
    assert any(row["to"] == "WAIT_RECLAIM" and row["source"] == "SONAR_DECISION"
               for row in packet["historical_timeline"])
    assert any(row["to"] in ("DIRECT_ENTRY", "BREAKOUT_CONFIRMATION")
               for row in packet["historical_timeline"])
    assert all(row["exact_cross_source_link"] is False for row in packet["historical_timeline"])
    assert all(row["historical_detection_price"] is None for row in packet["historical_timeline"])
    assert all(row["authority"] != "CURRENT_CANONICAL_READY" for row in packet["historical_timeline"])



def test_wal_exact_wib_day_filter_surfaces_13_oct_1418_without_future_join(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    day13 = _read("/api/v2/candidate-workspace/WALUSDT/history?day=2026-10-13")
    assert day13["selected_wib_day"] == "2026-10-13"
    assert any(row["observed_at"] == "2026-10-13T07:18:00Z"
               and row["to"] == "WAIT_RECLAIM"
               for row in day13["events"])
    assert all(row["observed_at"].startswith("2026-10-13") for row in day13["events"])
    assert any(row["to"] == "DIRECT_ENTRY" for row in day13["historical_timeline"]) is True
    assert day13["current_ready_authority"] == "NONE"
    assert day13["historical_price_status"] == "HISTORICAL_PRICE_UNAVAILABLE"
    day15 = _read("/api/v2/candidate-workspace/WALUSDT/history?day=2026-10-15")
    assert day15["selected_wib_day"] == "2026-10-15"
    assert day15["events"] and all(row["observed_at"].startswith("2026-10-14T21:")
                                   for row in day15["events"])


def test_invalid_or_blank_day_never_fabricates_historical_events(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    response = _read("/api/v2/candidate-workspace/WALUSDT/history?day=2026-02-30")
    assert response.status_code == 400
    assert json.loads(response.body)["detail"] == "INVALID_WIB_DAY"
    response = _read("/api/v2/candidate-workspace/WALUSDT/history?day=../../bad")
    assert response.status_code == 400
    assert _read("/api/v2/candidate-workspace/WALUSDT/history?day=2026-10-10")["events"] == ()


def test_future_and_unparseable_event_dates_are_rejected():
    rows = [
        {"source":"SONAR_DECISION", "observed_at":"3026-01-01T01:00:00Z", "event":"ENTRY_DECISION_CHANGED","to":"DIRECT_ENTRY"},
        {"source":"SONAR_DECISION", "observed_at":"bad-date", "event":"ENTRY_DECISION_CHANGED","to":"DIRECT_ENTRY"},
        {"source":"SONAR_DECISION", "observed_at":"2026-10-13T07:18:00Z", "event":"ENTRY_DECISION_CHANGED","to":"WAIT_RECLAIM"},
    ]
    result = ui._p4_recent_observed_status_timeline(rows)
    assert len(result) == 1
    assert result[0]["to"] == "WAIT_RECLAIM"


def test_selected_source_filter_preserves_full_all_source_summary(monkeypatch, tmp_path):
    monkeypatch.setattr(ui, "RESEARCH", _fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    packet = _read("/api/v2/candidate-workspace/WALUSDT/history?source=FAST_STRENGTH")
    assert all(x["source"] == "FAST_STRENGTH" for x in packet["events"])
    assert any(x["source"] == "SONAR_DECISION" for x in packet["historical_timeline"])
    assert packet["execution_effect"] == "NONE"


def test_empty_source_gives_zero_timeline_and_no_ready(monkeypatch,tmp_path):
    monkeypatch.setattr(ui, "RESEARCH", tmp_path / "empty_research")
    ui._p4_history_project.cache_clear()
    p = _read("/api/v2/candidate-workspace/WALUSDT/history")
    assert not p["historical_timeline"]
    assert p["history_status"] == "EVIDENCE_UNAVAILABLE"
    assert p["current_ready_authority"] == "NONE"


def test_ui_renders_only_verified_source_events_in_existing_workspace():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "spot_v4_web" / "static"
    js = (root / "candidate-workspace.js").read_text()
    html = (root / "candidate.html").read_text()
    css = (root / "candidate-workspace.css").read_text()
    assert html.count('id="candidateCrossDayTimeline"') == 1
    assert html.count('id="candidateCrossDayHint"') == 1
    assert html.count('id="candidateHistoryDay"') == 1
    assert 'args.set("day", day)' in js
    assert 'packet?.historical_timeline_authority !== "OBSERVATION_ONLY"' in js
    assert 'packet?.historical_timeline_scope !== "SOURCE_EVENT_EXCERPT_LAST_5_WIB_DAYS"' in js
    assert 'if (!append && source === "ALL") renderCrossDayHistory(packet);' in js
    assert 'name.textContent = historyMilestoneLabel(row)' in js
    assert ".candidate-cross-day-timeline" in css
    assert 'packet.current_ready_authority !== "NONE"' in js
