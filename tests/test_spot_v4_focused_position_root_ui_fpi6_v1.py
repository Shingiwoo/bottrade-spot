from __future__ import annotations

from pathlib import Path
import asyncio
from datetime import datetime, timezone
import json

import pytest
from starlette.requests import Request

import spot_v4_web.app as app_module

ROOT = Path(__file__).resolve().parents[1]


def _html() -> str:
    return (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")


def _js() -> str:
    return (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")


def _css() -> str:
    return (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")


def _request(
    origin: str | None = None,
    *,
    path: str = "/api/v2/focused-positions",
    method: str = "POST",
) -> Request:
    headers = [(b"host", b"testserver")]
    if origin:
        headers.append((b"origin", origin.encode("ascii")))
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "headers": headers,
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }
    )


def _json_response(response):
    return json.loads(response.body.decode("utf-8"))


def test_fpi6_operator_order_matches_requested_top_placement():
    html = _html()

    live = html.index("<h2>Live Alert / Signal Notifications</h2>")
    focused = html.index("<h2>Focused Positions</h2>")
    priority = html.index("<h2>Four Priority Candidates</h2>")
    movers = html.index("<h2>Market Movers · Gainer / Loser</h2>")
    decision = html.index("<h2>Trade Decision Board</h2>")
    rotation = html.index("<h2>Rotation Candidates</h2>")
    paper = html.index("<h2>Open PAPER Positions</h2>")

    # V4 Master Plan v1.1: Market Movers is the third operational panel,
    # above Primary-4 and Board. Preserve the original FPI isolation/IDs.
    assert live < focused < movers < priority < decision < rotation < paper
    assert html.count("<h2>Live Alert / Signal Notifications</h2>") == 1
    assert html.count("<h2>Focused Positions</h2>") == 1
    assert html.count("<h2>Market Movers · Gainer / Loser</h2>") == 1
    assert 'class="alert-focused-grid ops-trio"' in html
    wrapper_start = html.index('class="alert-focused-grid ops-trio"')
    wrapper_end = html.index('<section class="panel live-funnel-panel"', wrapper_start)
    assert wrapper_start < live < focused < movers < wrapper_end < priority


def test_fpi6_focused_root_is_compact_manual_surface_not_paper():
    html = _html()
    js = _js()

    assert 'aria-label="Focused manual positions"' in html
    assert "MANUAL POSITION · ADVISORY ONLY" in html
    assert "Terpisah dari Open PAPER Positions" in html
    assert "compact truth + current price, tanpa deep evidence" in html
    assert "focusedPositionRows" in html
    assert "+ Add Position" in html

    assert 'fetch("/api/v2/focused-positions"' in js
    assert 'deep_evidence_loaded !== false' in js
    assert 'browser_binance_connections || 0' in js
    assert "Focused Position added" in js


def test_fpi6_add_position_modal_contains_watch_and_manual_truth_inputs():
    html = _html()

    assert 'id="focusedPositionAddDialog"' in html
    assert 'value="ACTIVE_MANUAL_POSITION"' in html
    assert 'value="WATCH_ONLY"' in html
    assert 'id="focusedPositionSymbol"' in html
    assert 'id="focusedPositionEntry"' in html
    assert 'id="focusedPositionMode"' in html
    assert 'value="SCALP_HOLD"' in html
    assert 'id="focusedPositionEntryAt"' in html
    assert 'id="focusedPositionQuantity"' in html
    assert 'id="focusedPositionInvalidation"' in html
    assert 'id="focusedPositionTargets"' in html
    assert "Tidak membuat READY, PAPER position, BE instruction, atau live order." in html


def test_fpi6_add_position_modal_option_help_is_scoped_to_use_case_and_mode():
    html = _html()
    js = _js()
    css = _css()

    assert html.count('class="focused-field-help"') == 2
    assert 'id="focusedPositionTypeHelp"' in html
    assert 'id="focusedPositionModeHelp"' in html
    assert html.count('data-help=') == 5

    assert 'value="ACTIVE_MANUAL_POSITION" data-help=' in html
    assert 'value="WATCH_ONLY" data-help=' in html
    assert 'value="HOLD" data-help=' in html
    assert 'value="SCALP" data-help=' in html
    assert 'value="SCALP_HOLD" data-help=' in html

    assert "syncFocusedSelectHelp" in js
    assert 'syncFocusedSelectHelp("focusedPositionType", "focusedPositionTypeHelp")' in js
    assert 'syncFocusedSelectHelp("focusedPositionMode", "focusedPositionModeHelp")' in js
    assert '$("focusedPositionMode")?.addEventListener("change", syncFocusedPositionOptionHelp)' in js
    assert "select.title = copy" in js

    assert ".focused-field-help::after" in css
    assert ".focused-field-help:hover::after" in css
    assert ".focused-field-help:focus-visible::after" in css

    # The clarification applies to Add Position fields, not the top navigation.
    assert "nav-tooltip" not in html
    assert ".nav-tooltip" not in css


def test_fpi6_focused_monitoring_uses_dynamic_shadow_state_not_static_monitoring():
    html = _html()
    js = _js()
    css = _css()

    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
    assert "shadow_ui_state" in js
    assert "shadow_intelligence_summary" in js
    assert "SHADOW · WARMING UP" in js
    assert "SHADOW · DATA STALE" in js
    assert 'badge.textContent = displayState' in js
    assert 'badge.textContent = "MONITORING"' not in js
    assert ".focused-shadow-state" in css
    assert '[data-state="HOLD"]' in css
    assert '[data-state="EXTEND"]' in css
    assert '[data-state="PROTECT"]' in css
    assert '[data-state="EXIT_WARN"]' in css
    assert '[data-state="EXIT"]' in css


def test_fpi6_focused_rows_have_edit_and_stop_monitoring_actions():
    html = _html()
    js = _js()
    css = _css()

    assert "<th>Action</th>" in html
    assert 'id="focusedPositionEditDialog"' in html
    assert 'id="focusedPositionStopDialog"' in html
    assert "Rotate to Stronger Coin" in html
    assert "Tidak menjual coin" in html
    assert "History monitoring tetap disimpan" in html

    assert "openFocusedPositionEditDialog" in js
    assert "submitFocusedPositionEdit" in js
    assert 'method: "PATCH"' in js
    assert "openFocusedPositionStopDialog" in js
    assert "submitFocusedPositionStop" in js
    assert '"/stop"' in js
    assert "Stop Monitor — tidak menjual posisi" in js
    assert "ROTATE_TO_STRONGER_COIN" in js

    assert ".focused-edit-btn" in css
    assert ".focused-stop-btn" in css
    assert ".focused-stop-danger" in css


def test_fpi7_root_adds_lazy_focused_detail_modal_without_execution_actions():
    html = _html()
    assert "focusedPositionDetailDialog" in html
    assert "Open Candidate Workspace" in html
    assert "No SELL · No CLOSE ORDER · No SEND TO BE" in html


def test_fpi7_assets_are_versioned_together():
    html = _html()
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html


def test_fpi6_css_has_desktop_two_column_and_mobile_stack():
    css = _css()
    assert ".alert-focused-grid" in css
    assert "grid-template-columns: repeat(2, minmax(0, 1fr));" in css
    assert "@media (max-width: 980px)" in css
    assert "grid-template-columns: 1fr;" in css


def test_fpi6_focused_table_has_compact_proportional_columns_and_two_line_wib_time():
    css = _css()
    js = _js()

    for token in (
        "min-width: 0;",
        "width: 24%;",
        "width: 14%;",
        "width: 17%;",
        "width: 18%;",
        "width: 10%;",
        ".focused-updated-cell",
        ".focused-updated-date",
        ".focused-updated-time",
        "font-variant-numeric: tabular-nums;",
    ):
        assert token in css

    assert "focusedUpdatedParts" in js
    assert 'timeZone: "Asia/Jakarta"' in js
    assert 'date: [parts.day, parts.month, parts.year].join("/")' in js
    assert 'time: [parts.hour, parts.minute, parts.second].join(".") + " WIB"' in js
    assert 'updated.className = "focused-updated-cell"' in js
    assert 'updatedDate.className = "focused-updated-date"' in js
    assert 'updatedTime.className = "focused-updated-time"' in js


def test_fpi6_focused_table_uses_v4_local_horizontal_scroll_no_document_overflow():
    css = _css()
    html = _html()
    # FPI6 retained the base compact table, but V4 ops-trio overrides it for
    # narrower desktop cards; scrolling is local, keyboard-accessible.
    assert ".focused-position-table-wrap" in css
    assert "overflow-y: auto;" in css
    assert "min-width: 0;" in css
    scroll_block = css.split(".ops-trio .focused-position-table-wrap {", 1)[1].split("}", 1)[0]
    assert "overflow-x: auto;" in scroll_block
    assert "overscroll-behavior-x: contain;" in scroll_block
    table_block = css.split(".ops-trio .focused-position-table {", 1)[1].split("}", 1)[0]
    assert "min-width: 620px;" in table_block
    assert 'class="table-wrap focused-position-table-wrap" role="region" tabindex="0"' in html
    assert ".focused-position-table td {" in css
    assert "overflow-wrap: anywhere;" in css
    assert ".focused-position-actions {" in css
    assert "flex-direction: column;" in css
    assert "min-width: 24px;" in css
    assert "font-size: 6.5px;" in css


def test_fpi6_css_has_compact_table_and_mobile_safe_modal():
    css = _css()
    assert ".focused-position-table-wrap" in css
    assert "max-height: 252px" in css
    assert ".focused-position-dialog" in css
    assert ".focused-position-form-grid" in css
    assert "@media (max-width: 700px)" in css


def test_fpi6_root_projects_fresh_shadow_intelligence_without_deep_payload(tmp_path, monkeypatch):
    focused_root = tmp_path / "focused"
    snapshot_path = focused_root / "intelligence_latest.json"
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", focused_root)
    monkeypatch.setattr(app_module, "FOCUSED_INTELLIGENCE_SNAPSHOT", snapshot_path)

    row = app_module._focused_position_store().add(
        {
            "position_type": "ACTIVE_MANUAL_POSITION",
            "symbol": "SAGAUSDT",
            "actual_entry": 0.02357,
            "entry_at": "2026-10-05T08:15:00Z",
            "mode": "SCALP",
            "initial_invalidation": 0.0228,
        }
    )

    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(
        json.dumps(
            {
                "model": "SPOT_V4_FOCUSED_POSITION_COMPACT_INTELLIGENCE_SHADOW_V1",
                "schema_version": "1.0.0",
                "status": "FRESH",
                "observed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "active_count": 1,
                "rows": [
                    {
                        "focused_position_id": row["focused_position_id"],
                        "symbol": "SAGAUSDT",
                        "internal_state": "CONTINUATION_ACTIVE",
                        "ui_state_shadow": "HOLD",
                        "intelligence_summary": "CONTINUATION · BUILDING",
                        "confidence": "MEDIUM",
                        "sonar_state": "BUILDING",
                        "continuation": "ACTIVE",
                        "shadow_only": True,
                        "automatic_promotion": False,
                        "recommendation": None,
                        "user_visible_action": None,
                        "decision_authority": "NONE_CANONICAL",
                        "execution_effect": "NONE",
                    }
                ],
                "shadow_only": True,
                "automatic_promotion": False,
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            }
        )
    )

    monkeypatch.setattr(
        app_module.SPOT_ALERT_PRICE_CACHE,
        "snapshot",
        lambda symbol: {
            "symbol": symbol,
            "price": 0.02416,
            "observed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source": "TEST_PRICE",
            "stale": False,
        },
    )

    payload = app_module.focused_positions_compact()
    assert payload["intelligence_snapshot_status"] == "FRESH"
    assert payload["shadow_only"] is True
    assert payload["automatic_promotion"] is False
    assert payload["deep_evidence_loaded"] is False
    projected = payload["rows"][0]
    assert projected["shadow_internal_state"] == "CONTINUATION_ACTIVE"
    assert projected["shadow_ui_state"] == "HOLD"
    assert projected["shadow_intelligence_summary"] == "CONTINUATION · BUILDING"
    assert projected["shadow_sonar_state"] == "BUILDING"
    assert projected["shadow_continuation"] == "ACTIVE"
    assert projected["intelligence_status"] == "SHADOW_FRESH"


def test_fpi6_api_add_and_compact_list_are_separate_from_paper(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "focused")

    def fake_price(symbol: str):
        assert symbol == "DYMUSDT"
        return {
            "symbol": symbol,
            "price": 0.022627,
            "observed_at_utc": "2026-10-05T03:20:00Z",
            "source": "BINANCE_SPOT_REST_SYMBOL_PRICE_TICKER",
            "stale": False,
            "browser_binance_connections": 0,
        }

    monkeypatch.setattr(app_module.SPOT_ALERT_PRICE_CACHE, "snapshot", fake_price)

    add = asyncio.run(
        app_module.focused_positions_add(
            _request(),
            {
                "position_type": "ACTIVE_MANUAL_POSITION",
                "symbol": "DYMUSDT",
                "actual_entry": 0.02057,
                "entry_at": "2026-10-05T09:30:00+07:00",
                "mode": "HOLD",
                "quantity": 1000,
                "initial_invalidation": 0.0194,
                "targets": [0.022, 0.0245, 0.027],
                "note": "manual operator position",
            },
        )
    )
    assert add.status_code == 201
    body = _json_response(add)
    assert body["status"] == "ADDED"
    assert body["decision_authority"] == "NONE_CANONICAL"
    assert body["execution_effect"] == "NONE"
    assert body["canonical_ready_mutation"] is False
    assert body["paper_mutation"] is False
    assert body["be_mutation"] is False
    assert body["live_order_change"] is False

    payload = app_module.focused_positions_compact()
    assert payload["model"] == "SPOT_V4_FOCUSED_POSITION_LIST_V1"
    assert payload["active_count"] == 1
    assert payload["deep_evidence_loaded"] is False
    assert payload["browser_binance_connections"] == 0
    assert payload["decision_authority"] == "MANUAL_ADVISORY"
    assert payload["execution_effect"] == "NONE"
    row = payload["rows"][0]
    assert row["symbol"] == "DYMUSDT"
    assert row["actual_entry"] == pytest.approx(0.02057)
    assert row["current_price"] == pytest.approx(0.022627)
    assert row["return_pct"] == pytest.approx(10.0)
    assert row["monitor_status"] == "MONITORING"
    assert row["intelligence_status"] == "SHADOW_WARMING_UP"
    assert row["deep_evidence_loaded"] is False

    assert (tmp_path / "focused/registry.json").exists()
    assert (tmp_path / "focused/history.jsonl").exists()


def test_fpi6_watch_only_does_not_require_trade_truth_or_price_fetch(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "focused")

    def forbidden_price(_symbol: str):
        raise AssertionError("WATCH_ONLY must not request current price")

    monkeypatch.setattr(app_module.SPOT_ALERT_PRICE_CACHE, "snapshot", forbidden_price)

    add = asyncio.run(
        app_module.focused_positions_add(
            _request(),
            {
                "position_type": "WATCH_ONLY",
                "symbol": "ONEUSDT",
                "note": "watch only",
            },
        )
    )
    assert add.status_code == 201

    payload = app_module.focused_positions_compact()
    row = payload["rows"][0]
    assert row["position_type"] == "WATCH_ONLY"
    assert row["actual_entry"] is None
    assert row["return_pct"] is None
    assert row["price_status"] == "NOT_APPLICABLE"


def test_fpi6_duplicate_active_symbol_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "focused")
    payload = {
        "position_type": "WATCH_ONLY",
        "symbol": "ARBUSDT",
    }
    first = asyncio.run(app_module.focused_positions_add(_request(), payload))
    assert first.status_code == 201
    duplicate = asyncio.run(app_module.focused_positions_add(_request(), payload))
    assert duplicate.status_code == 400
    assert _json_response(duplicate)["detail"] == "DUPLICATE_ACTIVE_SYMBOL"


def test_fpi6_same_origin_guard_applies_to_add(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "focused")
    response = asyncio.run(
        app_module.focused_positions_add(
            _request("https://evil.example"),
            {"position_type": "WATCH_ONLY", "symbol": "ONEUSDT"},
        )
    )
    assert response.status_code == 403
    assert _json_response(response)["detail"] == "SAME_ORIGIN_REQUIRED"


def test_fpi6_api_edit_then_stop_preserves_history_and_does_not_execute(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "focused")

    add = asyncio.run(
        app_module.focused_positions_add(
            _request(),
            {
                "position_type": "ACTIVE_MANUAL_POSITION",
                "symbol": "APEUSDT",
                "actual_entry": 0.01689,
                "entry_at": "2026-10-05T12:00:00+07:00",
                "mode": "SCALP_HOLD",
                "initial_invalidation": 0.0164,
                "targets": [0.01705, 0.01728, 0.0176],
                "note": "initial input",
            },
        )
    )
    assert add.status_code == 201
    position_id = _json_response(add)["row"]["focused_position_id"]

    edit = asyncio.run(
        app_module.focused_positions_edit(
            position_id,
            _request(path=f"/api/v2/focused-positions/{position_id}", method="PATCH"),
            {
                "actual_entry": 0.01691,
                "mode": "HOLD",
                "targets": [0.0171, 0.0175, 0.018],
                "note": "corrected input",
            },
        )
    )
    assert edit["status"] == "UPDATED"
    assert edit["history_preserved"] is True
    assert edit["exchange_position_changed"] is False
    assert edit["execution_effect"] == "NONE"
    assert edit["canonical_ready_mutation"] is False
    assert edit["paper_mutation"] is False
    assert edit["be_mutation"] is False
    assert edit["live_order_change"] is False
    assert edit["row"]["actual_entry"] == pytest.approx(0.01691)
    assert edit["row"]["mode"] == "HOLD"

    stop = asyncio.run(
        app_module.focused_positions_stop(
            position_id,
            _request(path=f"/api/v2/focused-positions/{position_id}/stop"),
            {
                "reason": "ROTATE_TO_STRONGER_COIN",
                "note": "beralih ke coin yang bergerak lebih dulu",
            },
        )
    )
    assert stop["status"] == "STOPPED"
    assert stop["reason"] == "ROTATE_TO_STRONGER_COIN"
    assert stop["history_preserved"] is True
    assert stop["exchange_position_changed"] is False
    assert stop["execution_effect"] == "NONE"
    assert stop["canonical_ready_mutation"] is False
    assert stop["paper_mutation"] is False
    assert stop["canonical_telegram_signal_mutation"] is False
    assert stop["be_mutation"] is False
    assert stop["live_order_change"] is False

    compact = app_module.focused_positions_compact()
    assert compact["active_count"] == 0
    assert compact["rows"] == []

    store = app_module._focused_position_store()
    row = store.get(position_id)
    assert row["status"] == "STOPPED"
    assert row["close_note"].startswith("STOP_REASON=ROTATE_TO_STRONGER_COIN")

    actions = [event["action"] for event in store.read_events(position_id, limit=10)]
    assert actions == ["ADD", "EDIT_METADATA", "STOP_MONITORING"]
    history_actions = [item["action"] for item in store.read_history(position_id, limit=10)]
    assert history_actions == ["ADD", "EDIT_METADATA", "STOP_MONITORING"]


def test_fpi6_edit_and_stop_same_origin_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "focused")
    position = app_module._focused_position_store().add(
        {"position_type": "WATCH_ONLY", "symbol": "ONEUSDT", "note": "watch"}
    )
    position_id = position["focused_position_id"]

    edit = asyncio.run(
        app_module.focused_positions_edit(
            position_id,
            _request(
                "https://evil.example",
                path=f"/api/v2/focused-positions/{position_id}",
                method="PATCH",
            ),
            {"note": "bad origin"},
        )
    )
    assert edit.status_code == 403

    stop = asyncio.run(
        app_module.focused_positions_stop(
            position_id,
            _request(
                "https://evil.example",
                path=f"/api/v2/focused-positions/{position_id}/stop",
            ),
            {"reason": "NO_LONGER_INTERESTED"},
        )
    )
    assert stop.status_code == 403
