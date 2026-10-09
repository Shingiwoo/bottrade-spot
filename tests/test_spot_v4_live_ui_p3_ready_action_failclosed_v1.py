"""P3 S01: test exact current READY actionability, no invented price/zone."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web/static/app.js"


def test_p3_ready_action_requires_exact_current_owner_quote_and_zone():
    js = JS.read_text(encoding="utf-8")
    # Evaluate the actual browser policy function, without a network or clock dependency.
    block = "function decisionActionForReady(plan, payload, nowMs=Date.now())" + js.split(
        "function decisionActionForReady(plan, payload, nowMs=Date.now())", 1
    )[1].split("function decisionActionForOpen(", 1)[0]
    script = """
const planHasValidGeometry=p=>Boolean(p&&Number(p.entry_reference)>0&&Number(p.invalid_below)>0
 &&(p.targets||[]).some(t=>Number.isFinite(Number(t.price))&&Number(t.price)>0));
""" + block + """
const NOW=Date.parse("2026-10-09T04:40:00Z");
const plan={
 symbol:"FIXUSDT",position_state:"READY",signal_id:"BSP-exact",
 opportunity_id:"UO-exact",generation_id:"UG-exact",plan_hash:"hash-exact",
 entry_reference:10,entry_zone_low:9.90,entry_zone_high:10.01,
 invalid_below:9,targets:[{price:10.5}],highest_tp_hit:0
};
const owner={
 symbol:"FIXUSDT",canonical_ready:true,current_plan_available:true,plan_status:"CANONICAL_READY",
 signal_id:"BSP-exact",opportunity_id:"UO-exact",generation_id:"UG-exact",
 plan_hash:"hash-exact",evaluated_at:"2026-10-09T04:39:30Z"
};
const root={
 open_positions:[],candidate_reconciliation:{rows:[owner]},
 ui:{source_evaluated_at:"2026-10-09T04:39:30Z"},
 market_movers:{captured_at_utc:"2026-10-09T04:39:45Z",gainers:[{symbol:"FIXUSDT",price:9.98}],losers:[]}
};
const run=(p=plan,r=root)=>decisionActionForReady(p,r,NOW).status;
const tests={
 good:run(),
 no_ready:run({...plan,position_state:"WAIT"}),
 missing_plan_hash:run({...plan,plan_hash:null}),
 wrong_generation:run({...plan,generation_id:"UG-other"}),
 wrong_hash:run({...plan,plan_hash:"hash-other"}),
 old_ready:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,canonical_ready:false}]}}),
 missing_owner:run(plan,{...root,candidate_reconciliation:{rows:[]}}),
 ambiguous_owner:run(plan,{...root,candidate_reconciliation:{rows:[owner,owner]}}),
 plan_not_current:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,current_plan_available:false}]}}),
 historical_source:run(plan,{...root,ui:{source_evaluated_at:"2026-10-09T03:00:00Z"}}),
 stale_owner:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,evaluated_at:"2026-10-09T03:00:00Z"}]}}),
 stale_quote:run(plan,{...root,market_movers:{...root.market_movers,captured_at_utc:"2026-10-09T03:00:00Z"}}),
 missing_quote:run(plan,{...root,market_movers:{...root.market_movers,gainers:[]}}),
 quote_wrong_symbol:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"OTHERUSDT",price:9.98}]}}),
 conflicting_quote:run(plan,{...root,market_movers:{...root.market_movers,losers:[{symbol:"FIXUSDT",price:10.22}]}}),
 outside_zone:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"FIXUSDT",price:10.20}]}}),
 missing_zone:run({...plan,entry_zone_low:null}),
 invalidated_quote:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"FIXUSDT",price:8.99}]}}),
 consumed_tp1:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"FIXUSDT",price:10.51}]}}),
 consumed_history:run({...plan,highest_tp_hit:1}),
 open_duplicate:run(plan,{...root,open_positions:[{symbol:"FIXUSDT",position_state:"OPEN"}]})
};
console.log(JSON.stringify(tests));
"""
    proc = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    result = json.loads(proc.stdout)
    assert result["good"] == "WAIT"  # All identity/zone checks pass, but source lacks executable best ask.
    assert result["invalidated_quote"] == "SKIP"
    assert result["consumed_tp1"] == "SKIP"
    assert result["consumed_history"] == "SKIP"
    assert all(value == "WAIT" for key, value in result.items() if key not in {
        "good", "invalidated_quote", "consumed_tp1", "consumed_history"
    }), result


def test_p3_board_does_not_claim_unverified_ready_is_entry():
    js = JS.read_text(encoding="utf-8")
    assert "decisionActionForReady(row.plan, payload)" in js
    assert "row.action?.filter !== \"ENTRY\" ? \"VERIFY CURRENT PLAN\"" in js
    assert 'if (row.kind === "READY") return row.action?.reason' in js
    assert 'if (row.kind === "READY") return row.action?.next' in js
    assert 'Array.isArray(movers.gainers) ? movers.gainers : []' in js
    assert 'Array.isArray(movers.losers) ? movers.losers : []' in js
    assert "plan.entry_zone_low" in js and "plan.entry_zone_high" in js
    assert "EXECUTABLE BUY QUOTE NOT VERIFIED" in js
    assert 'status:"ENTRY NOW"' not in js.split("function decisionActionForReady(",1)[1].split("function decisionActionForOpen(",1)[0]
    assert 'entryNow: verdict.filter === "ENTRY" ? "YES · CURRENT PLAN" : "NO · VERIFY CURRENT PRICE / PLAN"' in js
    assert 'const verdict = decisionActionForReady(plan, state.payload || {});' in js
    assert 'if (verdict.filter !== "ENTRY") return [' in js


def test_p3_skip_filter_keeps_existing_invalid_extended_reasons():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    assert 'data-decision-action="SKIP"' in html
    assert '{status:"INVALID",filter:"SKIP",className:"invalid"}' in js
    assert '{status:"EXTENDED",filter:"SKIP",className:"extended"}' in js
    assert 'return skip("ENTRY INVALIDATED OR TP1 CONSUMED"' in js
