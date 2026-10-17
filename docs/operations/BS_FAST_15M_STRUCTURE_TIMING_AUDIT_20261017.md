# BS FAST 15m structural entry timing audit — 2026-10-17

Status: READ_ONLY_DIAGNOSIS; NO CODE FIX; NO PRODUCTION DEPLOY. Companion: docs/operations/BS_FAST_SL_FIRST_CAUSAL_FORENSIC_20261017.md.

## Operator intent
Keep BS Discovery candidate quality. Repair premature entry timing: scalping 15m bias / 5m confirmation / 1m trigger expected; do not equate a 5m execution swing with failure of a 15m trade thesis. Classify market chart structure (uptrend, downtrend, consolidation/compression, horizontal range, ascending/descending channels where corroborated), not merely BTC/USDT.D macro regime.

## Verified canonical-code root cause
Source screener_v33/spot_v4/unified_invalidation_research_v1.py, function _classify_execution_readiness_snapshot: current FAST readiness metadata is setup authority 1h, primary entry structure 15m, execution 5m. The NORMAL_RETEST branch ACCEPTS whenever 15m latest low = HL plus 5m latest high = HH and latest low = HL. It DOES NOT condition on whether the 15m latest high is HH or LH. Thus a 5m bullish rebound in 15m LH+HL compression can emit EXECUTION_READY_NORMAL_RETEST. The current FAST code path does not use a canonical 1m trigger.

Exact historical immutable plan.qualification.execution_readiness_gate rows in VPS:
| Symbol | 15m structure at READY | 5m structure at READY | NORMAL_RETEST decision | Binance Spot first touched from READY |
|---|---|---|---|---|
| GMXUSDT | HH + HL | HH + HL | READY | TP1 first |
| GTCUSDT | LH + HL | HH + HL | READY | STOP first |
| AMPUSDT | LH + HL | HH + HL | READY | STOP first |
| EDUUSDT | LH + HL | HH + HL | READY | STOP first |

IMPORTANT LIMITATION: all three STOP-first records also report BREAKOUT_RETEST_ACCEPTED on a local resistance/role reversal; this does NOT prove the current 15m LH itself was broken and accepted. This sample does not authorize a blanket rejection of LH+HL, as viable early breakouts may start during compression. Four records cannot estimate system win rate.

Git source screener_v33/spot_v4/dual_invalidation_v1.py separates FAST economic execution candidates (5m then 15m) from thesis invalidation (15m); final_qualification_research_v1.py prioritizes execution 5m. Snapshot example EDU thesis HL 15m 0.0736, selected execution HL 5m 0.0743, yielding micro stop first. Do not widen existing immutable plans after issuance. Separate planned-entry timing failure and thesis invalidation structurally.

Git source screener_v33/spot_v4/native_htf_structure_v1.py already has double-reversal, flag, triangle, wedge, pennant and related patterns, but marks pattern evidence as observational, without canonical READY authority. A single 15m LH+HL is COMPRESSION / unresolved, NOT proof of horizontal range, ascending channel or descending channel. For those require causally confirmed support/resistance touch series and slopes.

## Candidate repair to TEST, not deployed
1. Keep candidate discovery, sensors and Opportunity identity unchanged.
2. In the existing structural/evidence and Phase6 entry qualification owners, add causal chart-regime and entry-location classification: UP HH+HL; DOWN LH+LL; COMPRESSION LH+HL; EXPANSION HH+LL; explicit range/channel only with adequate confirmed boundaries and minimum touches, else UNKNOWN.
3. Test a specific WAIT_15M_STRUCTURE_RESOLUTION / RECHECK for compression with micro bullish bounce, except where exact parent-resistance breakout and acceptance, room, liquidity, flow and anti-chase pass with a causal closed-bar timestamp. Do not hard-block all compression.
4. Check entry location relative to range midpoint/support/retest/nearby resistance. Use 5m to time entry and optional 1m for precision only after causal promotion review. Do not trade fake 1m signals or bypass existing gates.
5. Maintain separate execution-stop versus thesis invalidation; evaluate price/tick/ATR buffer and TP1 RR, expected remaining move and risk BEFORE READY. If stop placement makes trade untenable, WAIT/SKIP rather than falsify signal or blindly increase risk.
6. Non-regression: GMX positive, GTC/AMP/EDU negative; independent causal holdout, closed-bar-only, same-candle ambiguity, misses/false negatives, realized capture and admission. No canonical writer or deployment changes until exact git/runtime SHA reconciliation, coherent checkpoint/verified restore, tests, rollback and explicit governance acceptance.

User SOP V2.1 canonical; V2.2 entry recheck experimental only. No service, timer, dataset, order or program files modified in this audit.
