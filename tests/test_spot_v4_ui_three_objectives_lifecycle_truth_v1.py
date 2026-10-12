"""Contract regression: UI cannot call rotation 'Movement Stage' or horizon 'canonical Lane'.

This checks the actual existing Candidate Detail JS helper with a Node VM and
causal negative controls; no browser, Binance calls, paper state or live orders.
"""
from pathlib import Path
import json
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "spot_v4_web/static/app.js"


@pytest.mark.skipif(shutil.which("node") is None, reason="node runtime unavailable")
def test_three_objective_lifecycle_helper_no_inferred_stage_lane():
    script = r"""
const fs=require('fs'), vm=require('vm'), assert=require('assert');
const src=fs.readFileSync(process.argv[1], 'utf8');
const a=src.indexOf('function candidateLifecycleTruthRows(');
const b=src.indexOf('\nfunction renderCandidateDetailV2(', a);
assert(a>=0 && b>a, 'missing unique lifecycle truth function');
const sandbox={Date}; vm.createContext(sandbox);
vm.runInContext(src.slice(a,b)+'\nthis.verify=candidateLifecycleTruthRows;',sandbox);
const fn=sandbox.verify;
const now=Date.parse('2026-10-12T14:15:00Z');
const base={
 ui:{source_evaluated_at:'2026-10-12T14:13:54Z'},
 market_reference:{updated_at:'2026-10-12T14:11:00Z',source_status:'COMPLETE',usdt_d_1h_trend:'UP'},
 candidate_reconciliation:{rows:[{symbol:'AUSDT',opportunity_id:'OP1',generation_id:'G1',
   identity_quality:'EXACT_OPPORTUNITY',canonical_lane_source:'CURRENT_BS_EXACT_GENERATION',
   canonical_lane:'MEDIUM',operational_explanation:{blocker:{text:'WAIT_ROOM'}}}]}
};
const c={symbol:'AUSDT',opportunity_id:'OP1',generation_id:'G1',rotation_state:'EARLY_IGNITION',
 structure_1h:'BOS',rs_24h_vs_btc_pct:3.14,flow_state:'STRONG',room_to_30d_high_pct:10};
const data=fn(c,{},null,{external_first_seen_at:'2026-10-12T14:00:00Z'},
 {entryNow:'NO · WAIT'},base,now);
function val(rows,key){const row=rows.find(x=>x[0]===key);assert(row,key);return row[1];}
assert(val(data.discovery,'Movement Stage SOP V2.1').startsWith('DATA_UNAVAILABLE'));
assert(!val(data.discovery,'Movement Stage SOP V2.1').includes('EARLY_IGNITION'));
assert(val(data.discovery,'Pattern 14 / confirmed pivots').startsWith('DATA_UNAVAILABLE'));
assert(val(data.discovery,'First seen external (telemetri)').includes('14:00:00'));
assert(val(data.tradability,'RS 24H vs BTC observasional').includes('3.14 pp'));
assert(val(data.tradability,'Ruang ke high 30D (bukan tradable room)').includes('10.00%'));
assert(val(data.lane,'Lane canonical').includes('MEDIUM'));
assert(val(data.lane,'Keputusan entry').startsWith('WATCH/WAIT'));
const mismatch=fn({...c,opportunity_id:'OTHER'}, {},null,null,{entryNow:'YES'},base,now);
assert(val(mismatch.lane,'Lane canonical').startsWith('BELUM TERKLASIFIKASI'));
assert(!val(mismatch.tradability,'Current canonical blocker').includes('WAIT_ROOM'));
const genMismatch=fn({...c,generation_id:'G2'}, {},null,null,{entryNow:'YES'},base,now);
assert(val(genMismatch.lane,'Lane canonical').startsWith('BELUM TERKLASIFIKASI'));
const stale=fn(c, {},null,null,{entryNow:'YES'},base,now+700000);
assert(val(stale.lane,'Lane canonical').startsWith('BELUM TERKLASIFIKASI'));
assert(val(stale.lane,'Freshness snapshot').startsWith('STALE/UNKNOWN'));
assert(val(stale.tradability,'Market BTC / USDT.D').startsWith('DATA_UNAVAILABLE/STALE'));
const noProof=fn({...c,opportunity_id:undefined}, {},null,null,{entryNow:'YES'},base,now);
assert(val(noProof.lane,'Lane canonical').startsWith('BELUM TERKLASIFIKASI'));
const conflict=fn(c,{symbol:'AUSDT',opportunity_id:'OP2'},null,null,{entryNow:'YES'},base,now);
assert(val(conflict.lane,'Lane canonical').startsWith('BELUM TERKLASIFIKASI'));
const afterAsOf=fn(c,{},null,{external_first_seen_at:'2026-10-12T14:14:00Z'}, {entryNow:'NO'},base,now);
assert(val(afterAsOf.discovery,'First seen external (telemetri)').startsWith('DATA_UNAVAILABLE'));
const falseHistory=fn(c,{},null,{external_first_seen_at:'2026-10-13T14:00:00Z'}, {entryNow:'NO'},base,now);
assert(val(falseHistory.discovery,'First seen external (telemetri)').startsWith('DATA_UNAVAILABLE'));
console.log('PASS_EVIDENCE_P123_STAGE_NOT_ROTATION');
console.log('PASS_LANE_EXACT_OPPORTUNITY_GENERATION_ONLY');
console.log('PASS_NO_FUTURE_FIRST_SEEN_AND_NO_SYNTHETIC_BUY');
console.log('PASS_STALE_AND_CONFLICT_FAIL_CLOSED');
"""
    p = subprocess.run(
        ["node", "-e", script, str(SOURCE)],
        capture_output=True, text=True, timeout=12, check=False,
    )
    assert p.returncode == 0, p.stdout + p.stderr
    assert "PASS_STALE_AND_CONFLICT_FAIL_CLOSED" in p.stdout


def test_ui_detail_has_conspicuous_three_objectives_and_honest_labels():
    s = SOURCE.read_text()
    for expected in (
        "BS LIFECYCLE · BUKTI TUJUAN 1–3",
        "data-detail-section=\"00\"",
        "1 · DETEKSI / STAGE / PATTERN",
        "2 · MARKET DAN KELAYAKAN KOIN",
        "3 · LANE DAN ENTRY TIMING",
        "Rotation State (bukan Stage SOP)",
        "Horizon indikatif (bukan Lane canonical)",
        "DATA_UNAVAILABLE · current L3 Stage + transition belum diproyeksikan",
        "Perbandingan kandidat pada T0",
        'row?.canonical_lane_source === "CURRENT_BS_EXACT_GENERATION"',
    ):
        assert expected in s
    assert '["Stage", movement ? statusLabel(movement) : null]' not in s
