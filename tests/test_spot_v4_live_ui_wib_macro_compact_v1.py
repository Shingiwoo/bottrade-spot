from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _js() -> str:
    return (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")


def test_ui1_has_single_wib_formatter_and_local_time_delegates():
    js = _js()
    assert "function formatWibDateTime(iso" in js
    assert 'timeZone: "Asia/Jakarta"' in js
    assert 'return formatWibDateTime(iso, { seconds: true });' in js


def test_ui1_macro_event_timestamp_never_renders_raw_iso():
    js = _js()
    assert "formatWibDateTime(macro.next_event_at_wib)" in js
    assert "String(macro.next_event_at_wib" not in js
    assert '+ String(macro.next_event_at_wib' not in js


def test_ui1_weekly_regime_is_compacted_not_stringified_array():
    js = _js()
    assert "function compactMacroRegime(value, limit = 2)" in js
    assert "compactMacroRegime(macro.weekly_regime, 2)" in js
    assert "String(macro.weekly_regime)" not in js


def test_ui1_macro_card_does_not_embed_full_event_name():
    js = _js()
    block = js.split("function macroPresentationContext(payload)", 1)[1].split(
        "function macroFreshnessText", 1
    )[0]
    assert "durationMinutesText(mins)" in block
    assert 'eventName + " "' not in block
    assert "compactMacroRegime(macro.weekly_regime, 2)" in block


def test_ui1_macro_states_are_humanized_for_operator_surface():
    js = _js()
    block = js.split("function renderWindowContext(payload)", 1)[1].split(
        "function primaryRowForSlot", 1
    )[0]
    for raw in (
        "macro.event_risk",
        "macro.pre_priced_state",
        "macro.reaction_timing",
        "macro.catalyst_state",
        "macro.transmission_conflict_state",
        "macro.btc_path_state",
        "macro.macro_alignment",
    ):
        assert raw in block
    assert "humanizeMacroToken" in block


def test_ui1_asset_cache_bust_present():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert '/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5' in html
    assert '/static/app.js?v=macro5a1' not in html


def test_ui1_does_not_add_macro_authority_to_selector_or_alert():
    js = _js()
    quick = js.split("function quickLensMatches(row, payload)", 1)[1].split(
        "function renderQuickLensState", 1
    )[0]
    alert = js.split("function blockerAlertSpec(row)", 1)[1].split(
        "async function armBlockerAlert", 1
    )[0]
    assert "macro" not in quick.lower()
    assert "macro" not in alert.lower()
