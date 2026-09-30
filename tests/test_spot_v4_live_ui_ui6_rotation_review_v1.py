from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def _extract(js, start, end):
    return js.split(start, 1)[1].split(end, 1)[0]


def test_ui6_rotation_review_panel_is_after_horizons_and_before_market_movers():
    html, _, css = _assets()
    hold = html.index("HOLD / FRESH TODAY · 8–24H")
    review = html.index("Rotation / Replacement Review")
    movers = html.index("Market Movers · Gainer / Loser")
    assert hold < review < movers
    assert 'id="rotationReviewRows"' in html
    assert 'id="rotationReviewStatus"' in html
    assert "CURRENT POSITION vs NEW CANDIDATE" in html
    assert "Review priority ≠ SELL/BUY instruction" in html
    assert ".rotation-review-table" in css


def test_ui6_position_health_respects_lane_capture_budget_and_invalidation():
    _, js, _ = _assets()
    block = "function rotationLaneBudgetHours" + _extract(
        js, "function rotationLaneBudgetHours", "function candidateRotationStrength"
    )
    now = "2026-09-30T12:00:00Z"
    script = f"""
{block}
const nowMs = Date.parse({json.dumps(now)});
const at = h => new Date(nowMs - h*3600000).toISOString();
const rows = [
  positionRotationHealth({{lane:"FAST",fill_at:at(4),highest_tp_hit:0,current_price:10,invalid_below:9}}, nowMs).state,
  positionRotationHealth({{lane:"FAST",fill_at:at(7),highest_tp_hit:0,current_price:10,invalid_below:9}}, nowMs).state,
  positionRotationHealth({{lane:"FAST",fill_at:at(13),highest_tp_hit:0,current_price:10,invalid_below:9}}, nowMs).state,
  positionRotationHealth({{lane:"FAST",fill_at:at(20),highest_tp_hit:1,current_price:10,invalid_below:9}}, nowMs).state,
  positionRotationHealth({{lane:"MEDIUM",fill_at:at(10),highest_tp_hit:0,current_price:8,invalid_below:9}}, nowMs).state,
  positionRotationHealth({{lane:"UNKNOWN",fill_at:at(100),highest_tp_hit:0,current_price:10,invalid_below:9}}, nowMs).state
];
console.log(JSON.stringify(rows));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == [
        "HOLD_HEALTHY",
        "HOLD_STALLED",
        "HOLD_DEGRADED",
        "HOLD_HEALTHY",
        "INVALID",
        "HOLD_HEALTHY",
    ]


def test_ui6_candidate_comparison_excludes_open_symbols_and_keeps_anti_chase():
    _, js, _ = _assets()
    block = _extract(js, "function candidateRotationStrength", "function renderRotationReview")
    assert "h1 > 5 || room < 4" in block
    assert "points -= 3" in block
    assert "!openSymbols.has(c.symbol)" in block
    assert "c.symbol !== currentSymbol" in block
    assert 'priority = "HIGH"' in block
    assert 'priority = "MEDIUM"' in block
    assert 'priority = "LOW"' in block
    assert "anti-chase/room check prevents priority escalation" in block


def test_ui6_review_never_claims_execution_authority_or_auto_rotation():
    html, js, _ = _assets()
    assert "HUMAN DECISION ONLY" in html
    assert "review only · no auto rotate" in js
    assert "opportunity-cost only · no automatic sell/buy" in js
    assert "pre-signal gate remains authoritative" in js
    assert "candidate gate:" in js
    assert "sellOrder" not in js
    assert "buyOrder" not in js


def test_ui6_capital_locked_is_fail_closed_when_nominal_not_available():
    _, js, _ = _assets()
    assert "1 OPEN SLOT" in js
    assert "nominal unavailable in current presentation payload" in js
    assert "capital_usdt" not in js


def test_ui6_no_open_position_is_explicit_and_discovery_continues():
    _, js, _ = _assets()
    assert "Tidak ada OPEN PAPER position. Replacement review tidak diperlukan; market-wide discovery tetap berjalan." in js
    assert "0 OPEN slots · UI_ROTATION_REVIEW_V1 · no execution authority" in js


def test_ui6_candidate_click_reuses_candidate_detail_and_source_label():
    _, js, _ = _assets()
    assert 'selectCandidate(candidate, candidate.presentation_rank || candidate.rotation_rank || 1, "ROTATION_REVIEW")' in js
    assert 'ROTATION_REVIEW: "Rotation / Replacement Review"' in js
    assert 'source === "ROTATION_REVIEW"' in js


def test_ui6_priority_escalates_only_for_deterioration_plus_better_non_chase_candidate():
    _, js, _ = _assets()
    block = "function rotationLaneBudgetHours" + _extract(
        js, "function rotationLaneBudgetHours", "function renderRotationReview"
    )
    now = "2026-09-30T12:00:00Z"
    script = f"""
function horizonNum(value, fallback=0) {{
  const n = Number(value);
  return Number.isFinite(n) ? n : fallback;
}}
function horizonExpectedStart(c, horizon) {{
  return {{ label: c.startLabel || "30–60m · BUILDING", velocity: c.startVelocity || "MEDIUM" }};
}}
function horizonProjectionScore() {{ return 0; }}
function rootBlocker() {{ return {{code:"WAIT_RETEST", phase:"P6"}}; }}
function blockerPhase() {{ return "P6"; }}
function blockerText() {{ return "WAIT_RETEST"; }}
function fmtPct(v) {{ return String(v); }}
{block}
const nowMs = Date.parse({json.dumps(now)});
const at = h => new Date(nowMs - h*3600000).toISOString();
const strong = {{
  symbol:"NEWUSDT", change_1h_pct:1, change_4h_pct:2, room_to_30d_high_pct:20,
  rs_24h_vs_btc_pct:5, flow_state:"STRONG", freshness_state:"FRESH",
  startVelocity:"HIGH", startLabel:"15–30m · ACTIVE"
}};
const building = {{
  symbol:"BUILDUSDT", change_1h_pct:.5, change_4h_pct:.5, room_to_30d_high_pct:12,
  rs_24h_vs_btc_pct:2, flow_state:"BUILDING", freshness_state:"FRESH",
  startVelocity:"MEDIUM"
}};
const chase = {{...strong, symbol:"CHASEUSDT", change_1h_pct:6}};
const degraded = {{lane:"FAST",fill_at:at(13),highest_tp_hit:0,current_price:10,invalid_below:9}};
const stalled = {{lane:"FAST",fill_at:at(7),highest_tp_hit:0,current_price:10,invalid_below:9}};
const healthy = {{lane:"FAST",fill_at:at(4),highest_tp_hit:0,current_price:10,invalid_below:9}};
console.log(JSON.stringify([
  rotationReviewPriority(degraded,strong,nowMs).priority,
  rotationReviewPriority(stalled,building,nowMs).priority,
  rotationReviewPriority(healthy,strong,nowMs).priority,
  rotationReviewPriority(degraded,chase,nowMs).priority
]));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == ["HIGH", "MEDIUM", "LOW", "LOW"]
