# Chat C — Natural LUMIA T0, source-episode and Phase2 snapshot lineage forensic

Date: 2026-10-11 UTC. Authoritative research owner: Unified Opportunity /
SMC / Market Context / Phase3 / Generation. Source only; no new runner or
network access. This audit is a time-bounded **READ-ONLY forensic receipt**,
not natural eight-stage replay acceptance, a signal, a trading outcome, or
production integration approval.

## Exact audit scope and source identity

- Git audit source parent: 64ecb2c38a7de05246f53c1fc95d2134f4c57f95
  (Chat C L3.4 Draft PR #1109). Actual upstream main checked on VPS
  at 2026-10-11T12:14:20Z: 4bc19a03ddf2fd87b01d11d67c6381d3d2feb17b.
  Current main includes separate Chat B S8 P0.9 changes and continued
  NO-GO due protected file content attestation. NO main reconciliation,
  integration or runtime cutover by Chat C.
- Forensic symbol: LUMIAUSDT.
- Event time window: 2026-10-10T00:00:00Z inclusive to
  2026-10-11T12:05:48Z inclusive. Owner events.jsonl are append-only
  change-event records, NOT archived full per-bar Market Context packets.
- Owner file roots on connected VPS:
  /home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_unified_opportunity_v1/events.jsonl
  spot_v4_unified_market_context_v1/events.jsonl
  spot_v4_unified_invalidation_research_v1/events.jsonl
  spot_v4_unified_generation_requalification_v1/events.jsonl.
  A row is included only when its top-level symbol is EXACTLY LUMIAUSDT,
  and observed_at (or evaluated_at) is inside the above UTC window.
  Other symbols and later appended events are excluded.

## Real historical owner evidence (not synthetic fixtures)

| Event stream | LUMIA events | Distinct opportunity IDs | Distinct context IDs | Change events |
|---|---:|---:|---:|---|
| Unified Opportunity | 48 | 42 | Not in producer | 34 OPPORTUNITY_CREATED, 14 SOURCE_PROVENANCE_CHANGED |
| Unified Market Context | 116 | 53 | 116 | 53 INITIALIZED, 63 STATE_CHANGED |
| Unified Phase3 Invalidation | 81 | 53 | Not in event payload | 53 INITIALIZED, 28 STATE_CHANGED |
| Unified Generation | 60 | 53 | Not in event payload | 53 INITIALIZED, 6 STATE_CHANGED, 1 FRESH_GENERATION_OPENED |

The counts are event-stream coverage ONLY, NOT counts of all runtime
cycles, all discovered coins, true distinct stable trading setups, or
successful/unsuccessful stage classifications. Some Phase2/3/Generation
events have owner IDs not in Opportunity event records, showing why
event-based reconstruction cannot assume complete episode history.

Observed concrete join break: Opportunity ID
UO-6a0d3dc0719dbcd78531 had nine different
Market Context IDs within 2026-10-11 07:43:44–08:20:18 UTC.
Opportunity ID UO-e30df19f39d5efc5c1fb also had nine
Market Context IDs between 09:05:22–09:45:36 UTC.
The Market Context owner intentionally derives
_snapshot_id(opportunity_id, observed_at). This is expected per-snapshot
identity behavior, not by itself a faulty Phase2 implementation.

The current Unified Opportunity row has NO market_context_id field.
The corresponding latest Market Context/Phase3/Generation rows HAVE
the same current market_context_id, and all reference the same
opportunity_id. L3.3 optional stage projection currently assumes the
context ID is stable across cycles; enforcing it safely blocks otherwise
legitimate same-episode continuity. Deleting that guard without an
explicit current-snapshot join would allow cross-cycle identity
contamination, and is prohibited.

For a latest-only provenance example (NOT T0), the read-only state
snapshot observed at about 2026-10-11T12:05Z had LUMIA Opportunity
UO-1c59aef44680d6447e54, episode_index 94,
first_seen_at 2026-10-10T06:57:27.525416Z;
Phase2 Market Context MC-f905409644f7bb0acbd0;
Phase3 research_disposition ANCHOR_NOT_BELOW_REFERENCE;
Generation WAIT_GEOMETRY / generation_alive=false.
The first observed LUMIA Opportunity change-event within the audit
window is earlier, 2026-10-10T03:58:32Z, with a DIFFERENT episode ID.
Thus 06:57 cannot be claimed to be the unique original first detection
of LUMIA. The latest first_seen_at belongs to that particular episode.

A single LUMIA FRESH_GENERATION_OPENED change event exists at
2026-10-11T09:46:02Z for opportunity
UO-e30df19f39d5efc5c1fb, Generation
UG-43c8a832e99b241acae5, sequence 1. That is NOT evidence
of a qualifying READY entry or of T0 second-leg profitability.

## Archived native price-only path and causal cutoff

One actual public Binance Spot-derived LUMIA 1-minute cached archive:
  /home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_multi_horizon_outcome_dataset_v1/cache/binance_spot_1m/LUMIAUSDT.jsonl.

- Whole file: 21,674 1-minute records; coverage from
  2026-09-26T09:05:00Z through 2026-10-11T10:18:59.999Z.
- Within this audit window: 2,059 consecutive 1-minute candle records
  from 2026-10-10T00:00Z to 2026-10-11T10:18Z, no interior timestamp gaps.
  **The 10:19–12:05 UTC portion is NOT present** in this cache.
- The record has ONLY open_ms, close_ms, high, low, close.
  It does NOT retain open price, base/quote volume, taker buy quote,
  rVol, funding, order book, causal RSI/MACD snapshots or
  BTC/USDT.D historical companion source packets.
- At event-as-of 2026-10-10T03:58:32Z, latest completed candle
  was 03:57, close 0.0831. At candidate latest-episode first_seen
  2026-10-10T06:57:27Z, latest completed candle was 06:56,
  close 0.0879. In particular 06:57 candle close 0.0889
  is NOT valid T0 evidence at 06:57:27; it was not yet closed.
- For separated RETROSPECTIVE OUTCOME ANALYSIS ONLY, compared
  with 0.0879 known just before 06:57:27 and excluding the
  still-open first minute: the following 1h high was 0.1357
  (+54.38%), following 3h high was 0.1394 (+58.59%),
  following 24h high was 0.1833 (+108.53%).
  These are price excursion upper bounds, NOT realized profit,
  BUY/READY evidence, fees/slippage adjusted gain, or a causal
  justification for a stage label.

Exact archive SHA256 at audit:
43f58258fcda73f40d38a9e48e54a10fb7b01bc7fd4caa85dc4d765869e47df9.

For reproducibility, the SHA256 below are each over sorted-key compact
JSON lines of selected LUMIA top-level event fields ONLY
(event, observed_at, evaluated_at, symbol, opportunity_id,
market_context_id, generation_id, generation_seq, lifecycle_state),
in physical file iteration order and bounded by the audit time window;
they are not hashes of the whole appendable source event logs.

- Opportunity subset SHA256:
  e9712076cf7bb86376d2b29a70bf813d96a37ac78086f3a1d2944abdc233d803
- Market Context subset SHA256:
  9e9dd5732f779ce4448829595450520291dd7841da5e79b4dd33af42598a7fd4
- Phase3 Invalidation subset SHA256:
  3ade46277d9b5e31d4e75ac670e24bdfd5c5e591c5ac432ac6aca507f3267736
- Generation subset SHA256:
  4acbec46339d70dc9b43a6d244ec009aaae73fd2c29252c35bbf211aa871e4c2

## Verdict and explicit lineage acceptance design

VERDICT: **PARTIAL NATURAL PRICE AND EPISODE FORENSIC COMPLETE;
FULL CAUSAL EIGHT-STAGE T0 REPLAY IS SOURCE_INSUFFICIENT / NO-GO.**

A safe candidate owner-approved interface would:
1. Preserve **persistent Opportunity episode key**
   (opportunity_id + symbol + episode index/owner lineage) separately
   from per-cycle **snapshot context key** (market_context_id, source
   observed_at and exact BTC/coin cutoffs). Do not mutate upstream IDs.
2. Require one complete, nonfuture, fresh and unique current
   Phase2 packet bound to that Opportunity episode and one
   Phase3 packet bound to the exact SAME current Market Context
   snapshot. If Generation is supplied, verify its Opportunity
   episode, exact current Market Context, started_at, parent/child
   Generation provenance and causal cutoff independently.
3. Allow carryover of L3 prior stage by matching SAME Opportunity
   episode ONLY after independently attesting the prior stage
   source snapshot provenance and current same-episode Phase2
   context; preserve both snapshot IDs in a read-only provenance
   chain, never confuse context rotation with an episode reset.
4. Hard reject changed Opportunity ID, cross-symbol, duplicate
   Opportunity/context candidates, mismatched contemporaneous
   Phase2↔Phase3↔Generation market_context_id, future cutoff,
   mixed older/newer snapshots, stale Generation, opposite
   structure or false reclaim. Missing context means WATCH_UNKNOWN,
   not inherited READY. No automatic BE/Telegram/CANONICAL_READY.
5. Require another owned, immutable actual T0 context/flow packet
   or independently archived public market data with exact
   as-of reconstruction, including closed 5M/15M/1H,
   quote_volume+taker-buy, RSI/MACD, BTC-relative strength,
   USDT.D context, structural pivot confirmation and negative
   failed-reclaim control. Keep later TP/MFE and PnL outcomes
   quarantined until replay classification is frozen.

These are **design requirements, not implemented identity
reconciliation**. Existing exact-context fail-closed behavior
must remain until Chat B/owner review. Do not relabel synthetic
L3.1–L3.4 success as natural T0 PASS or run trading endpoints.

## Existing safety and next work

- Existing L3.4 source tests include actual Phase2
  _snapshot_id() context-rotation negative fixture; NO bypass.
- Chat B retains S8 production ownership. Main P0.9
  protection/content attestation remains NO-GO as observed,
  and separate S7 strict baseline source-manifest is unresolved.
- This audit executes NO runtime writes, no source code changes,
  no cron/systemd/timers, no Binance orders, no new API calls,
  no plugin spending, and no paid CI.
- Next bounded session: source-only identity join design+unit
  tests with valid rotated-context acceptance *and* cross-episode
  rejection; separately expand source-complete natural T0
  replay and failed-reclaim controls. DO NOT CONNECT THE
  JOIN TO PRODUCTION L3.3 UNTIL INDEPENDENT APPROVAL.

NATURAL_PRICE_WINDOW_INSPECTED=YES
PRICE_ARCHIVE_VOLUME_TAKER_AVAILABLE=NO
UNIFIED_OWNER_LUMIA_EVENT_FORENSIC=YES
LUMIA_NATURAL_FULL_EIGHT_STAGE_REPLAY=SOURCE_INSUFFICIENT
L3_3_PHASE2_SNAPSHOT_CONTEXT_CROSS_CYCLE_JOIN=BLOCKED
L3_4_RESEARCH_THRESHOLD_CALIBRATION=NOT_VALIDATED
SOURCE_CODE_CHANGED=NO
MAIN_MERGE=NO
RUNTIME_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO
