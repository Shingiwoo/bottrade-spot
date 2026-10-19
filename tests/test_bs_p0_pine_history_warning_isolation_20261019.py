from __future__ import annotations
"""P0 controlled Pine warning isolation: static source invariants, NOT TV execution."""
from datetime import datetime,timezone,timedelta
from hashlib import sha256
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[1]
F=ROOT/"research/fixtures/bs_p0_pine_history_warning_isolation_20261019.json"
ROOTP=ROOT/"research/pine"
PARENT=ROOTP/"bs_p0_hhll_tv5x5_pine_logs_basic_20261019.pine"

def states():
    data=json.loads(F.read_text())
    orig=PARENT.read_text()
    versions={k:(ROOT/v["path"]).read_text() for k,v in data["variants"].items()}
    return data,orig,versions

def normalized(text):
    text=re.sub(r'indicator\("HH & LL Scalper \(v6\) P0_[A-Z_]+"',
                'indicator("HH & LL Scalper (v6) + Toggles"',text)
    text=re.sub(r'\n\s*"\|variant=P0_[A-Z_]+" \+', '', text)
    return text

def replaced_shadow(text):
    origin='''float fp1 = na
float fp2 = na
float fp3 = na
float fp4 = na

'''
    assert origin in text
    text=text.replace(origin,"")
    assert '[fp1, fp2, fp3, fp4] = findprevious()' in text
    return text.replace('''if not na(hl)
    [fp1, fp2, fp3, fp4] = findprevious()
    a := zz
    b := fp1
    c := fp2
    d := fp3
    e := fp4''','''if not na(hl)
    [p0loc1, p0loc2, p0loc3, p0loc4] = findprevious()
    a := zz
    b := p0loc1
    c := p0loc2
    d := p0loc3
    e := p0loc4''')

def test_source_sha256_pinned_exact_before_any_experiment():
    m,baseline,v=states()
    assert m["source_baseline_sha256"]==sha256(baseline.encode()).hexdigest()
    assert m["original_user_pine_sha256"]=="d7e57c52b42cd1a308170702312810a2a4c89f703dbc0ba52ac12ecf4f9359b3"

def test_all_variant_files_digest_bind_manifests():
    m,_,v=states()
    assert len(v)==3
    for k,body in v.items():
        assert sha256(body.encode()).hexdigest()==m["variants"][k]["sha256"]
        assert len(body.encode())==m["variants"][k]["bytes"]

def test_shadow_only_diff_is_exclusively_variable_scope_and_variant_logging():
    _,base,v=states()
    assert normalized(v["shadow_only"])==replaced_shadow(base)

def test_shadow_only_original_findprevious_stays_conditional():
    _,_,v=states()
    s=v["shadow_only"]
    assert "if not na(hl)\n    [p0loc1, p0loc2, p0loc3, p0loc4] = findprevious()" in s
    assert s.count("ta.valuewhen(")==8
    assert s.count("findprevious()")==2 # function declaration and one invocation

def test_valuewhen_globals_all_eight_call_sites_unconditional():
    _,_,v=states()
    for name in ("valuewhen_global","full_history_global"):
        s=v[name]
        assert s.count("ta.valuewhen(")==8
        for i in range(1,5):
            assert f"float p0vwHl{i} = ta.valuewhen(hl != 0, hl, 1)" in s
            assert f"float p0vwZz{i} = ta.valuewhen(not na(zz), zz, 1)" in s
        assert not re.search(r"(?:zz|hl) := .*ta.valuewhen\(",s)
        assert not re.search(r"\bif .*ta.valuewhen\(",s)

def test_valuewhen_stages_preserve_original_source_order():
    _,_,v=states()
    s=v["valuewhen_global"]
    assignments=[s.index(f"float p0vwHl{i}") for i in range(1,5)]
    filtered=[
        s.index("zz := (not na(pl)"),
        s.index("zz := (not na(ph)"),
        s.index("hl := (hl == -1"),
        s.index("hl := (hl ==  1"),
    ]
    assert all(assignments[i]<filtered[i]<assignments[i+1] for i in range(3))
    assert assignments[-1]<filtered[-1]

def test_valuewhen_only_retains_conditional_findprevious_for_isolation():
    _,_,v=states()
    assert "if not na(hl)\n    [p0loc1, p0loc2, p0loc3, p0loc4] = findprevious()" in v["valuewhen_global"]

def test_full_variant_moves_one_findprevious_to_global():
    _,_,v=states()
    s=v["full_history_global"]
    assert "[p0loc1, p0loc2, p0loc3, p0loc4] = findprevious()\nif not na(hl)" in s
    assert s.count("findprevious()")==2
    assert "if not na(hl)\n    [p0loc1" not in s

def test_full_variant_does_not_reassign_abcde_on_bars_without_hl():
    _,_,v=states()
    s=v["full_history_global"]
    assert re.search(r'if not na\(hl\)\n    a := zz\n    b := p0loc1\n    c := p0loc2\n    d := p0loc3\n    e := p0loc4',s)

def test_all_four_classification_boolean_formulas_byte_identical():
    _,base,v=states()
    originals=[l for l in base.splitlines() if re.match(r"bool _(?:hh|hl|ll|lh) =",l)]
    assert len(originals)==4
    for s in v.values():
        assert [l for l in s.splitlines() if re.match(r"bool _(?:hh|hl|ll|lh) =",l)]==originals

def test_original_pivot_zz_filter_comparisons_not_changed_by_global_stage():
    _,base,v=states()
    assert "ph := ta.pivothigh(high, lb, rb)" in base
    assert "pl := ta.pivotlow (low,  lb, rb)" in base
    for s in v.values():
        assert "ph := ta.pivothigh(high, lb, rb)" in s
        assert "pl := ta.pivotlow (low,  lb, rb)" in s
        assert "float hl = na" in s and "float zz = na" in s
        assert "zz := na(hl) ? na : zz" in s

def test_original_asof_gmx_same_across_variants():
    m,base,v=states()
    for s in v.values():
        for line in base.splitlines():
            if "p0LogStart = " in line or "p0LogCutoff = " in line or "p0LogBar = " in line:
                assert line in s
        assert 'barstate.isconfirmed' in s
        assert 'barstate.ishistory' in s
        assert 'timestamp("15 Oct 2026 12:42 +0000")' in s
    assert m["original_ready_utc"]=="2026-10-15T12:42:59.164721Z"

def test_log_event_fields_and_variants_are_preserved():
    m,base,v=states()
    keys=("pivot_open_ms","confirm_open_ms","confirm_close_ms","binance_close_ms",
          "pivot_index","confirm_index","price","a","b","c","d","e","lb","rb")
    for name,s in v.items():
        assert f'|variant={m["variants"][name]["tag"]}' in s
        for k in keys:assert f'"|{k}="' in s
        assert 'log.info("BS_P0_SUMMARY" +' in s
        assert 'log.info("BS_P0_HHLL" +' in s

def test_no_trading_owner_and_no_false_parity_certification():
    m,base,v=states()
    assert m["historical_comparison_not_yet_repeated_with_variants"] is True
    assert m["tradingview_compiler_not_run"] is True
    assert m["no_canonical_mutation"] is True
    for s in v.values():
        assert not any(x in s for x in ("strategy.entry(", "strategy.exit(","request.security("))
    assert m["previous_independent_tv_baseline_event_count"]==15

def test_original_t0_15m_closed_grid():
    dt=lambda s: datetime.fromisoformat(s.replace("Z","+00:00"))
    decision=dt("2026-10-15T12:42:59.164721Z")
    max_close=dt("2026-10-15T12:30:00Z")
    next_close=max_close+timedelta(minutes=15)
    assert max_close<decision<next_close
