# BOTTRADE-SPOT P0 — Frozen 67-cohort Phase4→8 causal acceptance

**Date:** 13 October 2026 (WIB)  
**Program:** Library `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13.md`  
**Verdict:** `P0_SOURCE_AND_FROZEN_COHORT_PASS / ZERO_QUALIFIED_EXPLAINED / CANONICAL_PENDING / NO_RUNTIME_PROMOTION`  
**Scope:** Phase4→5→Lane evidence→Phase6→Phase7→Phase8 and 15M reset, not P1 Stage/Pattern, P2 API, P3 UI or deployment.

## Grounded cohort — same S8 immutable natural T0

Actual **root-only pinned read-only** diagnostic output was supplied by the operator.
Source release `0e90dfb0889684d185f97d5e8097c054d04e7258`,
six snapshots `2026-10-13 01:34:23–01:36:16 UTC`.
This diagnostic was a restricted owner-model / regular-file / source-time /
exact-identity counter, not a raw per-coin record or independent market
candlestick re-evaluation. Legacy 72-cohort is **different** and excluded.

| Stage | Cohort total | As-of UTC | Frozen reason/status |
|---|---:|---|---|
| Phase4 | 67 | 01:34:23.391951 | 18 `GENERATION_ACTIVE_RESEARCH`, 23 `THESIS_INVALIDATED_RESEARCH`, 22 `WAIT_RETEST_CANDIDATE`, 3 `WAIT_GEOMETRY`, 1 `WAIT_REQUALIFICATION` |
| Phase5 | 67 | 01:34:25.327508 | 12 `ENTRYABLE_RESEARCH_CANDIDATE`, 23 `WAIT_THESIS_RESET`, 24 `WAIT_RETEST`, 4 `OBSERVE_PRE_ACTIVATION_GENERATION`, 3 `WAIT_GEOMETRY`, 1 `WAIT_REQUALIFICATION` |
| Phase6 Lane evidence | 12 | 01:34:27.623284 | 11 `WAIT_STRATEGY_PROFILE/NO_REVIEWABLE_MATCH`, 1 `IDENTITY_EVIDENCE_VERIFIED` |
| Phase6 qualification | 67 | 01:36:04.542191 | 55 `WAIT_ENTRY_POLICY`, 11 `WAIT_LANE_EVIDENCE`, 1 `WAIT_EXECUTION_READINESS`; 0 QUALIFIED |
| Phase7 Target/Exit | 67 | 01:36:12.697517 | 67 `WAIT_FINAL_QUALIFICATION` |
| Phase8 BS Plan | 67 | 01:36:16.391573 | 67 `WAIT_TARGET_EXIT_PLAN`, `CANONICAL_PENDING`, `ready_registry=0`, `ready_mutation=false` |

Phase4 has 18 Generation IDs, 49 without; Phase5 repeats 18.
Opportunity set matches across Phase4/5/6/7/8 (all missing/extra counts
zero); Lane evidence intentionally sparse on 12 Phase5 entryables, so
55 `lane_evidence_cohort_missing` is not data loss. No mismatches were
reported by the collector's exact Phase4↔5, Phase5↔6 and entryable↔Lane
Generation/MarketContext counter checks (zero keys omitted). This
does not claim immutable row-level plan identities were independently
inspected or that Phase7/8 are READY.

## P0.3 actual frozen T0 Strategy Matrix reason audit

Operator's second root-only aggregate diagnostic, as-of same natural source:

- `no_match_rows=11`, `EXACT_T0_DIAGNOSTIC_PROVEN=11`,
  `HAS_FAILED_THRESHOLD_REASON=11`;
  **0 `HAS_MISSING_FEATURE_REASON`** returned.
- `NON_FAST_STRENGTH_FULL_MATRIX=11`; no source-ingress suppressed match
  count. Thus **no FAST-only suppression** is implicated in these 11.
- **271 `FAIL_CELL_RULE_EVENTS`**, across the matrix cells evaluated
  for 11 opportunities. These are **rule events, not 271 distinct trades**
  and not 271 independent snapshots.
- Number of those 11 Opportunity rows containing each failure:
  `FAILED_coin_ret_4h_pct=11`,
  `FAILED_ema15_hold=11`,
  `FAILED_rs_1h_vs_btc_pp=11`,
  `FAILED_rs_4h_vs_btc_pp=11`,
  `FAILED_vs_prev4h_high_pct=8`,
  `FAILED_coin_ret_1h_pct=4`,
  `FAILED_ema5_hold=2`,
  `FAILED_above_ema13_5m=1`,
  `FAILED_vs_prev1h_high_pct=1`.
- Existing Matrix `evaluate_cell()` returns `FAIL:<field>:<op>:<limit>`
  for unmet frozen rules and `MISSING:<field>` if absent. `NO_REVIEWABLE_MATCH`
  is the existing Arbitrator-V2 fail-closed result of zero reviewable
  matched cells. `REVIEWABLE_CELLS` has 11 non-reversal cells; three
  reversal cells remain under-specified and unpromoted. No new lane,
  15th strategy, FAST-only bypass, heuristic symbol/horizon inference,
  retroactive generation or altered threshold is justified by these facts.

**Classification:** All 11 WAITs are **supported by the current documented
Matrix logic and frozen T0 observed threshold failures**, rather than
missing feed values or an observed mapping/ingress defect. This establishes
*correct behavior under the active policy*; it does **not** prove the
thresholds maximize recall/returns or that some future/research market
move would not have followed. The trade-off belongs to later frozen
forward/holdout evaluation, not a silent P0 threshold relaxation.

## Single 15M structure reset

`structure_reset_rows=1`, and the operator's exact single-row
aggregates reported:
`EXACT_VERIFIED_LANE=1`, `GUARD_STATE_RESET=1`,
`GUARD_PASS_FALSE=1`, `CAUSAL_BOUNDARY_TRUE=1`.
Thus Phase6 returned `WAIT_EXECUTION_READINESS` with
`WAIT_15M_STRUCTURE_RESET` **as designed** for that recorded exact
Generation and Market Context. This is not a mistaken missing Lane or
a reason to bypass the 15M closed-bar recheck. The frozen guard asserts a
causal boundary, but the restricted report **does not independently replay
its underlying individual 15M candles/pivots**; do not infer numeric
structure levels or claim an independently verified reset price.

## P0.4 source tests — complete and blocked branches

New pure synthetic **Phase6→7→8 chained fixture** at
`tests/ops/test_spot_v4_p0_s8_phase678_pending_chain_20261013.py`:
the valid FAST/5M, exact-ID, trading-symbol, tick-feasible case generates:
`QUALIFIED_RESEARCH_CANDIDATE` → `TARGET_EXIT_PLAN_RESEARCH_CANDIDATE` →
`CANONICAL_PLAN_CANDIDATE`, `plan_complete=true` while
`CANONICAL_PENDING`, READY registry empty, no PAPER/BE/LIVE mutation.
This demonstrates a legal **possible** research/shadow plan, not a
real market candidate or trading instruction.

Negative chained fixtures preserve fail-closed:
`WAIT_RETEST` → no Phase6 admission; 15M reset → no Phase7/8 plan;
active role-reversal resistance with **0 room** → Phase6 WAIT;
exchange not trading → no qualified Phase6/Phase7;
missing tick size → Phase7 WAIT; structural risk geometry mismatch →
Phase7 WAIT; wrong Generation join or MarketContext ID → Phase8 NO PLAN.
Additional existing Phase6/7/8 suites protect stale, future, wrong
market ID, wrong Lane evidence, invalidation selection, post-cutover
immutability and no retroactive READY.

**Important policy boundary:** The present Phase6 `room_pct` proxy is
a `RESEARCH_ANNOTATION`, as demonstrated by existing tests
`test_phase6_missing_room_research_does_not_block` and
`test_phase6_sub_four_percent_room_proxy_is_annotation_only`.
Do not report this unpromoted proxy as an independent **canonical hard
room gate**. Actual causal *active-resistance conflict* and structural
risk/tick/tradability hard gates remain enforced. Review a stronger
authoritative remaining-room rule only via separate P1/P2/P5 causal
governance/promotion, **not** by silently promoting research.

## Release and non-activation decision

P0 is an **analysis and source validation** gate. The observed market
cohort had **zero plans** because the 11 matrix eligibility conditions
were not fulfilled and one exact Lane was not execution-ready.
Correspondingly Phase7 and Phase8 legally propagated WAIT; this is a
**data/market WAIT**, not a damaged or dead pipeline. The chained
positive/negative fixtures demonstrate functional pipeline candidate
formation when all constraints hold.

P0 acceptance does **not** grant S8 runtime cutover or UI acceptance.
PR #1153 Stage/Pattern/Lane and #1168 UI remain independent unmerged
reviews; S8 legacy once-only operators must not be rerun. Strategy
Forward/P4 preregistration remains a separate research gate. No
PAPER, Telegram, BE, LIVE or Futures changes authorized.

**Next priority:** P1 Stage/Pattern/three-Lane source coverage and frozen
as-of transition evidence under existing owners. No UI milestone is
considered complete from P0 alone.

## Session control

All changes Git-first, tests on exact PR SHA + 0 paid GitHub Actions,
canonical governance/doc sync. No need for Binance REST/filters
re-verification because exchange contracts were not modified: missing
tick size only tested as a negative input. Source helper and chain
fixtures require no new service, scheduler or privileged execution.
