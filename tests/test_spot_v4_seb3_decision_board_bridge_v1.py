from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile

# The adapter has legitimate relative imports from spot_v4_web. Import it as
# its real package instead of executing the file under an unrelated module name.
from spot_v4_web import adapter as ADAPTER

ROOT = Path(__file__).resolve().parents[1]

NOW = datetime(2026, 10, 1, 12, 0, tzinfo=timezone.utc)
NOW_ISO = "2026-10-01T12:00:00+00:00"


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def episode(
    symbol: str,
    episode_id: str,
    first: str,
    last: str,
    *,
    freshness: str,
    event_count: int = 1,
    opportunity_id: str | None = None,
    blocker: str | None = None,
):
    joined = bool(opportunity_id)
    return {
        "episode_id": episode_id,
        "symbol": symbol,
        "external_first_seen_at": first,
        "external_last_seen_at": last,
        "external_peak_at": last,
        "external_event_count": event_count,
        "external_persistence": {
            "persistent": event_count >= 2,
            "multi_hit": event_count >= 3,
            "event_count": event_count,
        },
        "external_peak_micro_move_pct": 1.5,
        "external_peak_alerts_this_hour": event_count,
        "external_peak_dominant_side": "BUYS",
        "external_peak_dominant_pct": 66.0,
        "external_current_state": {
            "event_type": "MICRO_ACCELERATION",
            "direction": "UP",
            "price": 1.0,
            "micro_price_change_pct": 1.0,
            "alerts_this_hour": event_count,
            "dominant_side": "BUYS",
            "dominant_pct": 66.0,
        },
        "internal_peak_state": None,
        "freshness_state": freshness,
        "evidence_age_sec": 60.0,
        "current_opportunity_id": opportunity_id,
        "current_generation_id": None,
        "current_generation_instance_id": None,
        "current_bs_present": True if joined else False,
        "current_bs_status": "WAIT_TARGET_EXIT_PLAN" if joined else "NO_CURRENT_OPPORTUNITY",
        "current_blocker": blocker,
        "current_blockers": [blocker] if blocker else [],
        "current_plan_available": False,
        "current_ready": False,
        "current_bs_join": {
            "status": "JOINED_CURRENT_OPPORTUNITY" if joined else "NO_CURRENT_OPPORTUNITY",
            "relation": "EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY" if joined else None,
            "generation_binding_status": "NO_ACTIVE_GENERATION",
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def bridge_payload(episodes):
    return {
        "model": ADAPTER.EARLY_EVIDENCE_MODEL,
        "schema_version": ADAPTER.EARLY_EVIDENCE_SCHEMA,
        "evaluated_at": NOW_ISO,
        "authority": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "automatic_promotion": False,
            "changes_admission": False,
            "changes_score": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
        "episodes": episodes,
    }


def test_seb3_adapter_selects_earliest_causal_bs_episode_and_fresh_external_only():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        payload = bridge_payload([
            episode(
                "HEMIUSDT", "EE-early",
                "2026-10-01T10:35:09Z", "2026-10-01T11:01:15Z",
                freshness="STALE", event_count=3,
                opportunity_id="UO-HEMI", blocker="PHASE5_NOT_ENTRYABLE",
            ),
            episode(
                "HEMIUSDT", "EE-later",
                "2026-10-01T11:40:00Z", "2026-10-01T11:45:00Z",
                freshness="FRESH", event_count=1,
                opportunity_id="UO-HEMI", blocker="PHASE5_NOT_ENTRYABLE",
            ),
            episode(
                "EXTUSDT", "EE-ext",
                "2026-10-01T11:58:00Z", "2026-10-01T11:59:00Z",
                freshness="FRESH", event_count=2,
            ),
            episode(
                "STALEUSDT", "EE-stale",
                "2026-10-01T09:00:00Z", "2026-10-01T09:10:00Z",
                freshness="STALE", event_count=5,
            ),
        ])
        write_json(root / "spot_v4_early_evidence_bridge_v1/latest.json", payload)

        rows, error = ADAPTER._optional_early_evidence_candidates(root, NOW)
        assert error is None
        by_symbol = {row["symbol"]: row for row in rows}

        assert set(by_symbol) == {"HEMIUSDT", "EXTUSDT"}
        hemi = by_symbol["HEMIUSDT"]
        assert hemi["episode_id"] == "EE-early"
        assert hemi["current_bs_joined"] is True
        assert hemi["current_opportunity_id"] == "UO-HEMI"
        assert hemi["current_blocker"] == "PHASE5_NOT_ENTRYABLE"
        assert hemi["attention_scope"] == "CURRENT_BS_CONTEXT"
        assert hemi["standalone_attention_eligible"] is True
        assert hemi["attention_only"] is True
        assert hemi["decision_authority"] == "NONE"

        ext = by_symbol["EXTUSDT"]
        assert ext["current_bs_joined"] is False
        assert ext["standalone_attention_eligible"] is True
        assert ext["external_persistence"]["persistent"] is True
        assert ext["current_plan_available"] is False
        assert ext["current_ready"] is False


def test_seb3_adapter_fail_open_for_missing_or_unsafe_bridge():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        rows, error = ADAPTER._optional_early_evidence_candidates(root, NOW)
        assert rows == []
        assert error == "SOURCE_UNAVAILABLE"

        unsafe = bridge_payload([])
        unsafe["authority"]["decision_authority"] = "TRADING"
        write_json(root / "spot_v4_early_evidence_bridge_v1/latest.json", unsafe)
        rows, error = ADAPTER._optional_early_evidence_candidates(root, NOW)
        assert rows == []
        assert error == "EARLY_EVIDENCE_AUTHORITY_INVALID"


def test_seb3_live_root_projects_attention_source_and_seb4_detail_reuses_same_bounded_source():
    app_source = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    root_block = app_source.split("def _live_root_payload(snapshot):", 1)[1].split("@app.get(\"/api/latest\")", 1)[0]
    assert '"early_evidence_candidates"' in root_block
    assert '[:20]' in root_block

    detail_block = app_source.split("def _candidate_deep_detail_payload(symbol: str):", 1)[1].split("@app.get(\"/api/v2/candidate-detail/{symbol}\")", 1)[0]
    assert 'payload.get("early_evidence_candidates")' in detail_block
    assert '"episode_id": early_episode_id' in detail_block
    assert '"decision_authority": "NONE"' in detail_block


def test_seb3_decision_board_external_only_never_becomes_near_entry_or_ready():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    block = "function readyPendingRows(payload)" + js.split("function readyPendingRows(payload)", 1)[1].split("function renderActiveRows(payload)", 1)[0]
    script = r"""
const state={decisionMode:"ALL",decisionAction:"ALL",liveSonarPayload:{rows:[]}};
const openPositionRows=p=>p.open_positions||[];
const planHasValidGeometry=p=>Boolean(p&&Number(p.entry_reference)>0&&Number(p.invalid_below)>0&&(p.targets||[]).some(t=>Number.isFinite(Number(t.price))));
const horizonNum=(v,f=0)=>Number.isFinite(Number(v))?Number(v):f;
const horizonExpectedStart=(c,h)=>(c.starts||{})[h]||{label:h==="HOLD"?"8–24h · REVIEW":"WAIT",velocity:"LOW"};
const horizonPotential=c=>({label:(c.room_to_30d_high_pct||0)>=20?"HIGH ROOM · +20%":(c.room_to_30d_high_pct||0)>=10?"MEDIUM ROOM · +10%":"LIMITED ROOM · +2%"});
const currentSonarForSymbol=s=>null;
const candidateRotationStrength=c=>({antiChase:Boolean(c?.antiChase)});
const rootBlocker=c=>c?.root||null;
const positionRotationHealth=p=>p.health||{state:"HOLD_HEALTHY"};
const canonicalLane=p=>p.lane||"—";
const fmtPrice=v=>String(v);
const fmtPct=v=>String(v);
""" + block + r"""
const safeEarly=(symbol,persistent,currentReady=false)=>({
 symbol,
 episode_id:"EE-"+symbol,
 external_persistence:{persistent,multi_hit:persistent,event_count:persistent?3:1},
 freshness_state:"FRESH",
 standalone_attention_eligible:true,
 attention_only:true,
 current_bs_joined:false,
 current_bs_present:false,
 current_ready:currentReady,
 current_plan_available:false,
 decision_authority:"NONE",
 execution_effect:"NONE",
 automatic_promotion:false,
 ready_mutation:false,
 paper_mutation:false,
 telegram_mutation:false,
 be_mutation:false,
 live_order_change:false,
 early_evidence_rank:1
});
const payload={
 open_positions:[],
 rotation_candidates:[
  {symbol:"MATCHUSDT",presentation_rank:1,change_1h_pct:.4,change_4h_pct:.5,volume_accel_1h:2,taker_buy_ratio_1h:.55,room_to_30d_high_pct:15,rs_24h_vs_btc_pct:2,structure_1h:"HL+BASE",freshness_state:"FRESH",root:{status:"WAIT_ENTRY_POLICY",code:"PHASE5_NOT_ENTRYABLE"},starts:{FAST:{label:"30–60m · BUILDING",velocity:"MEDIUM"},MEDIUM:{label:"2–4h · ACTIVE",velocity:"MEDIUM"},HOLD:{label:"8–24h · HEALTHY",velocity:"SLOW"}}},
  {symbol:"NEARUSDT",presentation_rank:2,change_1h_pct:.4,change_4h_pct:.5,volume_accel_1h:2,taker_buy_ratio_1h:.55,room_to_30d_high_pct:15,rs_24h_vs_btc_pct:2,structure_1h:"HL+NEAR_BOS",freshness_state:"FRESH",root:{status:"WAIT_RETEST",code:"PHASE3_RETEST_REQUIRED"},starts:{FAST:{label:"30–60m · BUILDING",velocity:"MEDIUM"},MEDIUM:{label:"2–4h · ACTIVE",velocity:"MEDIUM"},HOLD:{label:"8–24h · HEALTHY",velocity:"SLOW"}}}
 ],
 early_evidence_candidates:[
  safeEarly("MATCHUSDT",true),
  safeEarly("EXTUSDT",true,true),
  safeEarly("SINGLEUSDT",false),
  {...safeEarly("STALEUSDT",true),standalone_attention_eligible:false,freshness_state:"STALE"},
  {...safeEarly("UNSAFEUSDT",true),decision_authority:"TRADING"}
 ],
 ready_pending_positions:[
  {symbol:"READYUSDT",position_state:"READY",lane:"FAST",entry_reference:10,invalid_below:9,targets:[{price:10.4,return_pct:4}]}
 ]
};
const compact=rows=>rows.map(r=>({
 symbol:r.symbol,kind:r.kind,status:r.action.status,filter:r.action.filter,
 why:decisionWhy(r),next:decisionNext(r),modes:r.modes
}));
const all=compact(decisionBoardView(payload));
state.decisionAction="ENTRY";
const entry=compact(decisionBoardView(payload));
state.decisionAction="NEAR";
const near=compact(decisionBoardView(payload));
state.decisionAction="WATCH";
const watch=compact(decisionBoardView(payload));
state.decisionAction="ALL";
state.decisionMode="MEDIUM";
const medium=compact(decisionBoardView(payload));
state.decisionMode="FAST";
const fast=compact(decisionBoardView(payload));
console.log(JSON.stringify({all,entry,near,watch,medium,fast}));
"""
    result = subprocess.run(
        ["node", "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)

    all_by_symbol = {row["symbol"]: row for row in data["all"]}
    # A legacy READY row with no exact identity/executable quote is WAIT, never ENTRY NOW.
    assert all_by_symbol["READYUSDT"]["status"] == "WAIT"
    assert all_by_symbol["READYUSDT"]["filter"] == "WAIT"
    # A visual retest candidate without exact current BS generation can WATCH,
    # but cannot be promoted to NEAR as a substitute for canonical validation.
    assert all_by_symbol["NEARUSDT"]["status"] == "WATCH"
    assert all_by_symbol["NEARUSDT"]["filter"] == "WATCH"

    assert all_by_symbol["EXTUSDT"]["kind"] == "EARLY_EVIDENCE"
    assert all_by_symbol["EXTUSDT"]["status"] == "WATCH"
    assert all_by_symbol["EXTUSDT"]["filter"] == "WATCH"
    assert all_by_symbol["EXTUSDT"]["next"] == "WAIT CURRENT BS QUALIFICATION"
    assert all_by_symbol["SINGLEUSDT"]["status"] == "DETECTED"
    assert "STALEUSDT" not in all_by_symbol
    assert "UNSAFEUSDT" not in all_by_symbol

    assert all_by_symbol["MATCHUSDT"]["kind"] == "CANDIDATE"
    assert "EXT↑" in all_by_symbol["MATCHUSDT"]["why"]
    assert "PERSIST✓" in all_by_symbol["MATCHUSDT"]["why"]

    assert data["entry"] == []
    assert all(row["status"] != "ENTRY NOW" for row in data["all"])
    assert data["near"] == []
    assert all(row["kind"] != "EARLY_EVIDENCE" for row in data["near"])
    assert {"EXTUSDT", "SINGLEUSDT"}.issubset({row["symbol"] for row in data["watch"]})
    assert "EXTUSDT" not in {row["symbol"] for row in data["medium"]}
    assert "EXTUSDT" in {row["symbol"] for row in data["fast"]}


def test_seb3_early_only_rows_remain_attention_only_after_seb4_detail_click_support():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    block = js.split("function readyPendingRows(payload)", 1)[1].split("function renderActiveRows(payload)", 1)[0]
    assert 'kind:"EARLY_EVIDENCE"' in block
    assert 'modes:["FAST"]' in block
    assert '"WAIT CURRENT BS QUALIFICATION"' in block
    assert 'row.kind === "EARLY_EVIDENCE"' in block
    assert 'tr.classList.add("attention-only")' in block
    assert 'openCandidateWorkspace(row.earlyEvidence,"EARLY_EVIDENCE")' in block
    assert 'row.kind === "CANDIDATE"' in block
    assert 'openCandidateWorkspace(row.candidate,"DECISION_" + row.renderMode)' in block
