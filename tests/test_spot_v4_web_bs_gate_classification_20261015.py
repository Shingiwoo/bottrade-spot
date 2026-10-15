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
