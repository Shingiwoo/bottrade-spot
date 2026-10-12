# BOTTRADE-SPOT — Real 14 Pattern + L3 T0 to T1 source-only validation

Run UTC: 2026-10-11 17:55:28 (WIB 2026-10-12 00:55).
Exact tested executable owner Git source:
7b37094392556c71c86da8721d1629ead70031d0.
This is SOURCE-ONLY evidence; NOT PAPER/READY/BE/LIVE
deployment, not a new daemon, scanner, scheduler or writer.

## Causal frozen selection

Four symbols selected from ORIGINAL Unified Opportunity
T0 event archive on 2026-10-10 BEFORE observing T1:
- STRKUSDT: SOURCE_PROVENANCE_CHANGED 00:05:19.550654Z
- MBLUSDT: OPPORTUNITY_CREATED 08:58:52.925566Z
- CHIPUSDT: SOURCE_PROVENANCE_CHANGED 05:15:52.699852Z
- LUMIAUSDT: OPPORTUNITY_CREATED 03:58:32.398669Z

Original identity/episode event T0 taken from previous Git
archive CHAT_C_L3_FOUR_COIN_NATURAL_T0_PREFLIGHT_20261011.json.
Do not reclassify a provenance change as a new entry.

Actual Binance public Spot /api/v3/klines OHLCV,
5M/15M/1H/4H/1D, 20 source candle series;
all zero timestamp gaps in fetched historical windows.
Four coins each fetched once per TF, frames filtered
to the exact as-of T0 and T1 BEFORE owner functions.
Existing build_native_htf_structure() generated
all 1H/4H/1D evidence; 4/4 symbol Native HTF
PASS at BOTH T0 and T1. Every closed-bar cutoff was
not later than its snapshot as-of, 14/14 evidence labels
per HTF: 4 coins x 2 snapshots x 3 HTFs x 14 labels
= 336 STATUS evaluations (NOT 336 confirmed patterns).

T1 last closed HTF cutoffs:
- 1H: 2026-10-11 16:59:59.999Z
- 4H: 2026-10-11 15:59:59.999Z
- 1D: 2026-10-10 23:59:59.999Z

## Observed historical pattern and price facts

Confirmed pattern-label counts per 1H / 4H / 1D:

| Symbol | T0 confirmed | T1 confirmed | Retrospective closed 1H price change T0→T1 |
|---|---|---|---:|
| STRK | 2 / 2 / 0 | 1 / 2 / 0 | +65.6361% |
| MBL | 0 / 1 / 0 | 0 / 0 / 0 | +23.0668% |
| CHIP | 1 / 2 / 1 | 0 / 1 / 1 | +32.2753% |
| LUMIA | 0 / 0 / 2 | 0 / 0 / 2 | +50.8393% |

Crucial counterexamples to using shape counts as BUY:
STRK T0 1H DOUBLE_BOTTOM and DOUBLE_TOP BOTH confirmed;
MBL T0 4H DOUBLE_TOP (bearish), despite later price rise;
CHIP T0 1H DOUBLE_TOP, with a D1 DOUBLE_BOTTOM;
LUMIA D1 DOUBLE_BOTTOM and HEAD_AND_SHOULDERS both
confirmed at T0 and T1. Opposing patterns must not be
collapsed into a trading-confidence score. Price changes
are retrospective observed spot price differences,
NOT trade PnL, win rate, entry performance or a forecast.

## L3 actual existing source replay results

Existing derive_movement_stage_facts_v1() was run at T0
and T1 using real Native HTF evidence, original T0
opportunity IDs, NO fabricated Generation and NO prior
historical Stage. ALL FOUR resulted in:
- T0 NO_NEW_VERIFIED_STAGE_EVENT, 0 facts.
- T1 NO_NEW_VERIFIED_STAGE_EVENT, 0 facts.
- Existing replay_movement_stages_v1() with no attested
  owner stage archive: stage UNAVAILABLE, transitions 0,
  recheck WAIT_CAUSAL_STAGE_FACTS.

This is NOT proof that no interim 1H stage event occurred
between T0 and T1; these are endpoint snapshots, not
every closed-hour producer event. No original persistent
prior Stage, complete Phase2↔Phase3↔Generation exact join,
or historical Market Context/USDT.D lineage was restored.
Original time-ordered Stage transitions attested: ZERO,
not a fabricated successful natural Stage replay.

## Reproducibility and release boundary

Frozen machine receipt:
docs/operations/data/SPOT_V4_L3_14_PATTERN_NATURAL_T0_T1_OBSERVATION_20261011.json
SHA256: 0a0115c9fde587201e12afef793f3dc01ba3669b0d6be4ee7097a7ee297a7cea.
620/620 selected SMC L1/L2, Native HTF, L3.1-L3.6,
original owner replay, Opportunity, S7 and P0.12B
safety regression tests PASS (5,270 warnings).
Preflight assertions PASS: 4 source selected opportunities,
20 gap-free public series, 336 HTF pattern status evaluations,
causal closed-bar cutoffs, all mutation flags false.
Only a temporary one-shot public-data observer was executed
under /mnt/spot/ext/tmp. No executable additions to Git,
new daemon, cron or external market service.

Production runtime Spot three owner modules still NOT
SHA-parity with integrated source. LIVE and inferred Stage
carryover prohibited. P0.12B 2715-file backup and isolated
restore PASS remains valid; S7 exact reviewed lineage PASS
on integration branch. Shared producer/state cutover still
requires existing applicable S8 release gates.

Next: use EXISTING as-of owner replay at intervening
closed 1H candle boundaries where genuine historical
Phase2/Phase3/Generation and prior Stage receipts exist.
Without them, retain SOURCE_INSUFFICIENT and no Stage
migration. No Futures dependency or Futures restart.

FINAL_STATUS=PASS_NATIVE_14_PATTERN_T0_T1__L3_STAGE_UNPROVEN
COIN_COVERAGE=4_OF_4
PUBLIC_KLINE_SERIES=20_ZERO_GAP
HTF_PATTERN_LABEL_STATUS_CHECKS=336
NATURAL_ARCHIVED_STAGE_TRANSITIONS_ATTESTED=0
STAGE_CARRYOVER_AUTHORIZED=FALSE
NEW_SERVICE_SCHEDULER_WRITER=NO
FUTURES_USED_OR_RESTARTED=NO
S8_CUTOVER_AUTHORIZED=FALSE
READY_PAPER_BE_LIVE_MUTATION=NO
PRODUCTION_DEPLOYMENT=NONE
ROLLBACK=REVERT_DOCS_AND_EVIDENCE_ONLY


## Follow-up: all intervening 1H closed bars

A dedicated one-shot validation sampled EVERY available
intervening 1H closed bar (148 across four symbols),
not just the T0/T1 endpoints. The existing L3.2
adapter emitted TWO causal SOURCE-ONLY watch facts
for STRK (BASE_CONFIRMED 07:59.999Z inverse H&S and
11:59.999Z double bottom, 2026-10-10). There were
zero new Stage facts for the other 146 checks.
No archived prior Stage, authenticated owner join or
historical Stage transitions were inferred.
Details/receipt:
docs/operations/SPOT_V4_L3_INTERVENING_HOURLY_NATIVE_WATCH_REPLAY_20261011.md.
