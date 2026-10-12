# BOTTRADE-SPOT — Original Phase2/Phase3/Generation event provenance closeout

Date: 2026-10-12 WIB / 2026-10-11 UTC.
Workscope: exact four previously selected T0 Opportunity IDs and
existing owner research event logs. Integration PR #1131, SOURCE-ONLY.
No new engine, writer, scheduler, Stage migration or runtime deployment.

## Original owner data — exact event lineage from runtime

Original append-only research event logs of Opportunity, Market
Context (Phase2), Invalidation (Phase3), Generation were streamed
read-only once, filtered only for STRK, MBL, CHIP, LUMIA original
Opportunity IDs and T0 through pre-frozen natural T1. No raw event
payloads, secrets or active account state copied to Git.

| Symbol | Opportunity events | Context events | Phase3 events | Generation events |
|---|---:|---:|---:|---:|
| STRK | 2 | 3 | 2 | 1 |
| MBL | 1 | 1 | 1 | 1 |
| CHIP | 2 | 7 | 5 | 1 |
| LUMIA | 1 | 1 | 1 | 1 |

All 12 Context events carried original market_context_id.
Of 9 original Phase3 events, zero carried market_context_id.
Of 4 original Generation events, zero carried market_context_id.
There were zero archived L3 Stage fields in all four
relevant owner event logs in these episode windows.

At BOTH earlier STRK source-only WATCH boundaries
(2026-10-10 07:59:59.999Z and 11:59:59.999Z), the latest
original owner log events were:
- Opportunity: 2026-10-10 00:20:21.646472Z
- Market Context: 2026-10-10 00:15:53.302439Z
- Phase3: 2026-10-10 00:14:04.896311Z
- Generation: 2026-10-10 00:05:45.147377Z

Thus original Phase2/Phase3/Generation at those later
1H boundaries are NOT archived as an exact Stage owner
snapshot join. Context identity alone does not supply
prior Stage or complete intervening structure evidence.
Historical Stage transitions legitimately attested: ZERO.
Never fill old gaps with later latest.json or synthetic
Generation identities.

Sanitized aggregate machine receipt:
docs/operations/data/SPOT_V4_L3_FOUR_OWNER_EXACT_EVENT_LINEAGE_COVERAGE_20261011.json

## Narrow source correction: additive future event metadata only

Existing current Phase3 and Generation context rows
already contained the correct identity fields.
The event classifiers were omitting some fields.

- Existing classify_invalidation_changes in
  screener_v33/spot_v4/unified_invalidation_research_v1.py:
  future event rows now retain market_context_id,
  market_context_observed_at, market_data_as_of
  from the original Phase3 state row.
- Existing classify_generation_changes in
  screener_v33/spot_v4/unified_generation_requalification_v1.py:
  future event rows now retain market_context_id,
  invalidation_research_id, phase3_market_data_as_of
  from the original Generation state row.

The classifier change ONLY adds existing source-row
fields when a lifecycle/geometry event already fires.
No fabricated IDs, timestamps or Stage, no change
to event signatures, no new event on snapshot rotation
alone, and missing source values stay null. No migration
or rewrite of old Oct10 events.

QA:
- 4/4 new event provenance pure-function tests PASS.
- 632/632 selected SMC L1/L2, L3.1-L3.6, Phase3,
  Generation, S7 strict, S8 P0.12B source regression PASS
  (6472 warnings; this is NOT full repo test suite).
- Against 71 real current Phase3 owner source rows,
  event projection was 71/71 source-field exact parity.
- Against 71 real current Generation owner rows,
  event projection was 71/71 source-field exact parity.
  Both were pure, in-memory calls; nothing appended
  to active runtime event logs.

## Important limitations and release gates

Future event metadata will improve exact owner lineage
only when corresponding existing lifecycle event fires.
It is NOT a per-1H Stage recorder and cannot
reconstruct the original historic Stage archive.
It does not persist or promote 14 Pattern/L3 states,
modify strategy, READY/PAPER, Telegram, BE, LIVE,
market sources or current running Spot runtime.
Operator-reported disabled BOTTRADEFUTURE untouched.

For real forward L3 naturally observed Stage transitions,
the existing owner pipeline needs a reviewed, contained
research-only Stage snapshot persistence policy bound to
exact owner causal joins; not a second scheduler.
Any active shared producer/state cutover still requires
applicable S7/S8, SHA, rollback, PAPER-only release gates.
P0.12B previous backup/isolated restore PASS remains valid.

FINAL_STATUS=PASS_OWNER_EVENT_PROVENANCE_SOURCE_PATCH
HISTORICAL_STAGE_ARCHIVE=NOT_AVAILABLE
HISTORICAL_STAGE_TRANSITIONS_ATTESTED=0
LIVE_OWNER_PHASE3_PROVENANCE_PARITY=71_OF_71
LIVE_OWNER_GENERATION_PROVENANCE_PARITY=71_OF_71
TESTS_SELECTED=632_PASS
S8_CUTOVER_AUTHORIZED=FALSE
STAGE_CARRYOVER_AUTHORIZED=FALSE
PRODUCTION_DEPLOYMENT=NONE
LIVE_ORDER_CHANGE=NO
NEXT=CONTROLLED_PAPER_RESEARCH_ONLY_STAGE_OWNER_RECORD_POLICY
ROLLBACK=REVERT_THIS_SOURCE_ONLY_CHANGE_BEFORE_DEPLOYMENT
