from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "spot_v4_web" / "static"


def test_wait_invalidation_not_terminal_invalid():
    js = (WEB / "app.js").read_text()
    start = js.index("function decisionActionForCandidate(")
    end = js.index("\nfunction ", start)
    source = js[start:end]
    assert 'code.includes("INVALID")' not in source
    assert '["INVALID", "INVALIDATED"].includes(gate)' in source
    assert '/(?:^|_)(?:INVALID|INVALIDATED)(?:_|$)/.test(code)' in source
    assert 'if (terminalInvalid) return {status:"INVALID",filter:"SKIP"' in source


def test_actual_bs_blocker_explained_in_both_panels():
    js = (WEB / "app.js").read_text()
    html = (WEB / "index.html").read_text()
    assert "Rotasi / Gate BS" in html
    assert "Stage / Status" not in html
    assert "bsGateCaption" in js and "safeText(bsGate.label)" in js
    assert 'sourceBlocker?.status === "WAIT_RETEST"' in js
    assert "BS menyetujui stop/invalidation final" in js

def test_actual_javascript_verdict_execution():
    import subprocess
    js = (WEB / "app.js").read_text()
    start = js.index("function decisionActionForCandidate(")
    end = js.index("\\nfunction ", start)
    source = js[start:end]
    setup = """
const rootBlocker = c => c.bs_dev.root_blocker;
const candidateRotationStrength = c => ({antiChase:!!c.antiChase});
const decisionExpectedStart = () => "BUILDING";
const decisionImmediateFlow = c => ({rank:c.flow==="WEAK"?2:0});
const horizonNum = x => Number(x);
const decisionStructureRank = () => 0;
const decisionSonarSupport = () => false;
"""
    assertions = """
const assert=require("node:assert/strict");
function candidate(code, status, options={}) {
 return {rs_24h_vs_btc_pct:7,flow:"STRONG",
  bs_dev:{root_blocker:{code,status,blocker_class:"RESEARCH"}},...options};
}
const invalidationWait=candidate("MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP","WAIT_RETEST");
assert.equal(decisionActionForCandidate(invalidationWait,"FAST").filter,"WATCH");
assert.equal(decisionActionForCandidate(candidate("STRUCTURE_INVALID","WAIT_RETEST"),"FAST").status,"INVALID");
assert.equal(decisionActionForCandidate(candidate("THESIS_INVALIDATED","INVALIDATED"),"FAST").filter,"SKIP");
assert.equal(decisionActionForCandidate(candidate("GEOMETRY_NOT_ENTRYABLE","WAIT_GEOMETRY",{flow:"WEAK",rs_24h_vs_btc_pct:0}),"FAST").filter,"WAIT");
assert.equal(decisionActionForCandidate(candidate("MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP","WAIT_RETEST",{antiChase:true}),"FAST").status,"EXTENDED");
console.log("DECISION_VERDICTS_PASS");
"""
    result = subprocess.run(["node", "-e", setup + source + assertions], capture_output=True, text=True, timeout=8)
    assert result.returncode == 0, result.stderr
    assert "DECISION_VERDICTS_PASS" in result.stdout
