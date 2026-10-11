# Chat C — Reuse Existing BOTTRADE Replay for Post-T0 Owner Decision Audits

2026-10-11 UTC. SOURCE-ONLY. No engine, live pipeline, Stage carryover,
new schedule, order, merger, or production deployment.

## Existing replay owners inspected

- research/spot_v4_h4_historical_causal_replay_v1.py: --dry-run PASS;
  239,520 H3 rows / 23,952 snapshots. Exact H3 manifest timeline is
  2024-01-01T00:59:59.999Z to 2026-09-24T23:59:59.999Z, so this
  particular archive does NOT contain the Oct 10 four-coin natural T0s.
  The default /mnt/bottrade-data directory was not readable by
  the nonroot audit account; no elevation or mutation attempted.
- screener_v33/spot_v4/canonical_generation_full_replay.py and
  incremental_generation_replay.py exist for Generation detection,
  acceptance and fresh qualification. Their input requirements are
  not identical to L3 eight-stage movement lineage; original
  detections/prior state must not be fabricated.
- screener_v33/spot_v4/unified_opportunity_v1.py::
  replay_movement_stages_v1() is the EXISTING dedicated pure Stage
  replay owner and was invoked directly. No new replay engine created.

## Actual post-T0 owner decision times from natural event logs

Selection: frozen original four symbol+Opportunity IDs from PR #1121,
first chronological Phase2 event, followed by Phase3 followed by
Generation for same ID within 2h of original in-window T0.
Use only these original timestamps; do not rank on later
Top Gainers, TP1/MFE or outcome.

| Coin | Post-T0 Generation time (Oct 10 UTC) | Lag | Phase3 research disposition | Generation state |
|---|---|---:|---|---|
| STRK | 00:05:45.147377 | 25.597s | WAIT_RETEST_CANDIDATE | WAIT_RETEST_CANDIDATE |
| MBL | 08:59:20.887895 | 27.962s | DEEPER_STRUCTURAL_ANCHOR_CANDIDATE | GENERATION_ACTIVE_RESEARCH |
| CHIP | 05:16:20.093195 | 27.393s | DEEPER_STRUCTURAL_ANCHOR_CANDIDATE | GENERATION_ACTIVE_RESEARCH |
| LUMIA | 03:58:58.600551 | 26.202s | GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE | GENERATION_ACTIVE_RESEARCH |

All four Market Context change events report context_complete=true
and Phase3 reports geometry_complete=true. The historical Phase3
and Generation change-event rows DO NOT include the exact current
market_context_id, nor do they store a complete as-of source
snapshot, right-confirmed stage observation and intervening
BOS/CHoCH/reclaim history. Do not infer equality from omission.

For each coin, comparison with the frozen T0 receipt from PR #1121
proves NO newer 5M, 15M, 1H, 4H, or 1D candle closed before
that cohort's Generation decision. The same historical
closed-candle market evidence can therefore be reused at
these four narrowly selected decision times WITHOUT new
Binance fetches; this is not universally safe when a
decision spans a bar boundary.

## Existing L3 stage replay result

Invoked actual existing replay_movement_stages_v1() with each
real Opportunity symbol/ID, its known Phase2 current snapshot
ID and its actual Generation decision evaluation time.
No prior Stage existed in the inspected natural owner archives,
and no validated new Stage event facts existed in those logs,
so supplied ZERO invented observations and no fabricated
prior stage.

All four outputs:
stage=UNAVAILABLE; transition_count=0;
recheck=WAIT_CAUSAL_STAGE_FACTS;
ready_mutation=false; paper_mutation=false;
telegram_mutation=false; be_mutation=false; live_order_change=false.

The result describes missing historical Stage evidence,
NOT lack of physical market movement, lack of Generation,
accuracy of old entry timing, or profit outcome.
Generation ACTIVE_RESEARCH is not canonical READY.

Frozen machine-readable receipt:
docs/operations/data/CHAT_C_L3_POST_T0_EXISTING_REPLAY_RECEIPT_20261011.json
SHA256: 1c4b36e00607f58710d218d935bdc0edd2759796048d5762007e755b8f0a7c06

Offline tests:
tests/test_spot_v4_l3_existing_replay_decision_audit_v1.py.
Four symbol cohorts checked for ordered chronology, unchanged
bar close cutoffs, exact source identity and no invented Stage.
Future injected FIRST_RECLAIM events are ignored by the
actual existing replay. No HTTP calls by tests.

## Next bounded source task

Prefer existing owner replay archives and functions, not a
new engine or an additional permanent collector.
For a LATER T1 after a real closed 15M/1H bar, seek original
immutable full Phase2, Phase3, Generation and prior L3
Stage receipts. If not archived, use public OHLCV only
for causal market features, and report Stage
SOURCE_INSUFFICIENT, not a pretend historical
Generation or READY transition.
Retain stage_carryover_authorized=false. Chat B
solely owns merge/deploy reconciliation after S7/S8.

EXISTING_STAGE_REPLAY_REUSED=YES
H4_DRY_RUN=PASS_ARCHIVE_ENDS_SEPTEMBER
FOUR_COIN_DECISION_OWNER_EVENTS=FOUND
NEW_CANDLE_CLOSE_BETWEEN_T0_AND_DECISION=NONE
NATURAL_CONFIRMED_STAGE_TRANSITIONS=0
STAGE_CARRYOVER_AUTHORIZED=FALSE
MAIN_MERGE=NONE
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO
