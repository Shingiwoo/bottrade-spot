# Chat C — T1 Prior Stage Archive Provenance Audit (2026-10-11)

SOURCE ONLY, READ ONLY. No new engine/scheduler/writer/trading rule.
Stacked on Draft PR #1123 parent exact SHA
614c24fb99d725b56e773f00ff0552f59d057f5a.

## Scope, sources, causal T1 boundaries

Retain the exact four frozen symbol/Opportunity ID keys
from docs/operations/data/CHAT_C_L3_POST_T0_EXISTING_REPLAY_RECEIPT_20261011.json.
No future Top Gainers, TP/MFE/PnL or selected winning price was
used. The first generation cycle occurred 25.597–27.962
seconds after the real Opportunity event T0 and no new 5M–1D
bar closed during that brief interval, as previously confirmed.
T1 here means the FIRST eligible 15M and 1H closed bar
boundary AFTER that original decision, not an independently
attested Stage or READY timestamp.

Real read-only VPS source roots:
  /home/coin_screener_v4_0_0_rc1_1/research/
- spot_v4_unified_opportunity_v1/events.jsonl
- spot_v4_unified_market_context_v1/events.jsonl
- spot_v4_unified_invalidation_research_v1/events.jsonl
- spot_v4_unified_generation_requalification_v1/events.jsonl

Filter on EXACT same symbol + Opportunity ID, observed_at
(or evaluated_at) after T1, within 10–11 October 2026.
These are change-event logs, not complete per-cycle
immutable Stage observations.

| Coin | 15M T1 UTC Oct 10 | 1H T1 UTC Oct 10 | 15M onward Phase2/Phase3/Generation changes | 1H onward Phase2/Phase3/Generation changes |
|---|---|---|---|---|
| STRK | 00:15 | 01:00 | 1 / 0 / 0 | 0 / 0 / 0 |
| MBL | 09:00 | 09:00 | 0 / 0 / 0 | 0 / 0 / 0 |
| CHIP | 05:30 | 06:00 | 5 / 3 / 0 | 1 / 0 / 0 |
| LUMIA | 04:00 | 04:00 | 0 / 0 / 0 | 0 / 0 / 0 |

ZERO complete ordered Phase2→Phase3→Generation
changed-event triples at these selected T1 boundaries
for the exact four Opportunity IDs. CHIP has real
Phase2/Phase3 changes after 05:30 but no accompanying
Generation change event for the same ID. STRK
has a Phase2 state-change after about 00:15:53
without Phase3/Generation changes for the same ID.

**Missing changed-state events do not prove that
the periodic runner failed or that no market
structure/price change occurred**. A successful no-change
cycle may not emit any event. Also, an active
market-facing producer is not automatically
the L3 prior movement-stage owner.

## Stage producer deployment and archive boundary

The current GitHub main exact SHA verified at audit
bb77e37dea21d18ad092ab8baf5d0d562d434541
does NOT yet contain the Chat C source-only
replay_movement_stages_v1() function. L3 Stage
is on unmerged Draft PRs and no L3 Stage
production deployment occurred in Chat C.
Original production owner directories checked
have current latest snapshots and changed-state
event logs, not attested prior L3 stage rows.

Using current latest.json as a supposed immutable
October 10 per-episode Stage snapshot would leak
newer state and break provenance. No such inference.
Historical Phase3 and Generation change-event
records omit original full per-snapshot market_context_id
and complete as-of Native HTF closed pivots, thus
exact L3.5 and L3.6 current snapshot joins
cannot be reconstructed from them alone.

The existing replay_movement_stages_v1() was
reused offline at each first eligible 1H T1
with NO fabricated prior Stage or new observation.
Result 4/4:
- stage=UNAVAILABLE
- transition_count=0
- recheck=WAIT_CAUSAL_STAGE_FACTS
- all READY/PAPER/Telegram/BE/LIVE mutations=false.
A fake event one hour AFTER T1 is ignored
by the owner no-lookahead guard.

This is a **SOURCE_INSUFFICIENT verdict** for Stage
provenance, not an assertion that four trade setups
failed, that available Binance OHLCV was missing,
or that the system could not possibly classify a
future Stage after production wiring.

## Frozen evidence, tests and next gate

Frozen owner event coverage receipt:
docs/operations/data/CHAT_C_L3_T1_EVENT_COVERAGE_RECEIPT_20261011.json
SHA256:
c37034e720af64a3e6114b8af995e1fd88dbd554c273ed4d444eb58dde5334ab.

Unit tests:
tests/test_spot_v4_l3_t1_archive_provenance_gate_v1.py
19 deterministic tests. They cover exact four
cohorts, T1 strict clock ordering, 15M/1H
incomplete event triples, missing Stage source,
future injected reclaim ignored, CHIP partial
provenance, and MBL change-event ambiguity.
No HTTP, account endpoint or background loop.

Next source change must be separately approved:
- decide with Chat B/S8 owner whether and how to
  persist immutable Stage observations including
  exact Opportunity episode, old/new Market Context,
  Native HTF 5M/15M/1H/4H cutoff and right-confirmed
  BOS/CHoCH, invalidation, Generation lineage;
- no production Stage writer/observer in this session;
- only replay using genuinely attested T1 Stage facts;
  complete natural failed-reclaim negative control;
- reconcile Draft PR stack with latest main and
  verify strict S7/full regression before any merge.

FINAL_STATUS=PASS_T1_OWNER_EVENT_ARCHIVE_REVIEW
NATURAL_T1_STAGE_PROOF=0_OF_4_SOURCE_INSUFFICIENT
MARKET_OHLCV_AVAILABLE=YES_4_OF_4
T1_COMPLETE_CHANGE_EVENT_TRIPLES=0_OF_4
PRIOR_L3_STAGE_ARCHIVE=NOT_VERIFIED
STAGE_CARRYOVER_AUTHORIZED=FALSE
SOURCE_CODE_MUTATION=NO
READY_PAPER_BE_LIVE_MUTATION=NO
REPLAY_ENGINE_NEW=NO
MAIN_MERGE=NO
DEPLOYMENT=NONE
