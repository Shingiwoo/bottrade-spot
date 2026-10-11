# Chat C — Four-Coin Natural T0 Causal Market Replay (Source-only Research, 2026-10-11)

**Scope**: actual 10 October 2026 LUMIA, STRK, MBL and CHIP
event timepoints; retrieved full historical Binance Spot
Klines and existing canonical SMC / Phase3 indicator functions;
one-shot manual read-only research utility ONLY. This is
**NOT a fully verified eight-stage lifecycle replay, entry
signal, realized trading result, live stage persistence,
or release permission.**

Parent Git source: Chat C Draft PR #1119 head
91bfa83bb363f1dcb3ff55546ca3f3e7280aac28.
The new audited artifact is intended as a stacked Draft PR.
Chat B alone owns S8 production reconciliation and release.
S7 frozen strict and S8 security/writer freeze remain NO-GO.

## A. Selection method (PRE-outcome / deterministic)

At fixed audit cutoff 2026-10-11T12:45:00Z, take the
**earliest exact-symbol Unified Opportunity change-event**
with event timestamp on/after 2026-10-10T00:00:00Z.
This selection uses only Opportunity event chronology and
does not rank on future 24H/TP1/MFE or Top Gainers screenshots.
STRK/CHIP are SOURCE_PROVENANCE_CHANGED, **NOT**
OPPORTUNITY_CREATED, so those two times cannot be
claimed to be fresh discovery or entry time.
MBL/LUMIA are OPPORTUNITY_CREATED; this does not itself
make them READY or profitable.

| Coin | Frozen event T0 UTC | Owner event | Opportunity ID |
|---|---|---|---|
| STRKUSDT | 2026-10-10 00:05:19.550654 | SOURCE_PROVENANCE_CHANGED | UO-9908ee7fca1e81d552e4 |
| MBLUSDT | 2026-10-10 08:58:52.925566 | OPPORTUNITY_CREATED | UO-d590173412b33ec8c531 |
| CHIPUSDT | 2026-10-10 05:15:52.699852 | SOURCE_PROVENANCE_CHANGED | UO-60378c9681b3e216841a |
| LUMIAUSDT | 2026-10-10 03:58:32.398669 | OPPORTUNITY_CREATED | UO-a1e25f419270fc31a34e |

Local event data:
  /home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_unified_opportunity_v1/events.jsonl.

**Critical boundary**: at each T0 above, there was
NO same-Opportunity Phase2, Phase3 or Generation
change-event timestamped <= T0 in the inspected archive.
This is unsurprising because those owners run downstream.
The first matching Phase2 / Phase3 / Generation event
occurs AFTER the selected T0:

| Coin | Phase2 first after T0 (UTC) | Phase3 first after T0 | Generation first after T0 |
|---|---|---|---|
| STRK | 00:05:20.478565 | 00:05:29.710496 | 00:05:45.147377 |
| MBL | 08:58:53.967512 | 08:59:04.083773 | 08:59:20.887895 |
| CHIP | 05:15:53.397727 | 05:16:04.820170 | 05:16:20.931950 |
| LUMIA | 03:58:33.228759 | 03:58:43.328092 | 03:58:58.600551 |

**Never** read these later downstream events into the
earlier frozen Opportunity T0. A separately approved
decision-ready replay would choose the actual downstream
decision timestamp as its OWN later as-of and verify
exact source model, market_context_id, no-lookahead,
Generation lineage, remaining room, anti-chase and
all intervening structure at that time.

## B. Real Spot market data and causal construction

One-shot manual QA utility:
  tests/research/spot_v4_l3_four_coin_natural_t0_preflight_v1.py

Derived compact JSON receipt:
  docs/operations/data/CHAT_C_L3_FOUR_COIN_NATURAL_T0_PREFLIGHT_20261011.json

Receipt SHA256:
  dc4576a6783755f0dbd0bd58726edf62573c78fc7ccf63d0e5c13229a41bd9ed

Utility uses official Binance Spot public REST Klines
(data-api.binance.vision/api/v3/klines) with no credentials,
no trading endpoints, and NO persistent production writes.
At each **specific** Opportunity T0, fetch with finite
preceding lookback and discard every bar whose close_time
is GREATER than that exact event T0 (including a partially
open bar returned by the Binance API). Timeframes:
5m 48h lookback, 15m 120h, 1h 336h, 4h 720h,
1d 2160h. BTC 15m and 1h fetched separately at
the SAME symbol T0 for relative strength comparison.
Every saved result uses exchange UTC close timestamps.
All four coin T0 have verified nonfuture 5m/15m/1h/
4h/1d records and no gaps within the finite
retrieved pre-T0 windows, as indicated in the receipt.
Typical bar counts: 575 closed 5m, 479 closed 15m,
335 closed 1h, 179 closed 4h and 89 closed 1d;
BTC 15m/1h 479/335 respectively.

**Implementation reuse**, no reinterpreted proprietary
pattern labels: screener_v33/smc.py::
alternating_swing_chain and structure_events for
right-confirmed pivots, BOS and CHoCH, using confirmed
events in 15m/1h/4h only up through respective T0
cutoff. For momentum and flow use existing
unified_invalidation_research_v1::_momentum_snapshot
for 5m/15m (RSI14, EMA13, MACD) and _flow_snapshot
for Kline-derived 1h/prior3h rVol and taker quote
ratio. Relative-strength 15m/1h is the latest
closed-bar coin return less aligned BTC return,
not a backfilled future high or a fixed 24h winner
label. The 5m/15m/1h candles have unequal latest
close timestamps by design; alignment is explicit.

**Important limits**: historical public Klines were
retrieved AFTER the T0 event, then truncated to
the past. This is a valid as-of market evidence
reconstruction, but does not certify that the exact
producer packet was present on the VPS at T0.
USDT.D historical as-of source packets, complete
immutable intervening structure event history,
past READY identity and Generation persistence
have NOT been verified. Outcomes and the
operator screenshot gains were not inputs.

## C. Actual observed market state at frozen T0

| Coin | Last closed 5m UTC | RSI14 15m | RSI14 5m | rVol 1h/prior3h | Taker-buy quote ratio 1h | Last observed 1h structure event | Last 4h event |
|---|---|---:|---:|---:|---:|---|---|
| STRK | 00:04:59.999 | 81.55 | 82.52 | 1.267 | 46.46% | Bearish CHoCH (Oct 9 20:59) | Bullish CHoCH |
| MBL | 08:54:59.999 | 52.00 | 43.48 | 2.290 | 29.42% | Bullish BOS (Oct 10 00:59) | Bearish BOS |
| CHIP | 05:14:59.999 | 52.27 | 46.48 | 0.486 | 43.25% | Bullish CHoCH (Oct 9 21:59) | Bearish CHoCH |
| LUMIA | 03:54:59.999 | 61.76 | 30.77 | 0.749 | 79.15% | Bullish CHoCH (Oct 10 00:59) | Bearish CHoCH |

All timestamps in this table are UTC on 10 October
unless another date is expressly shown. These are
last observed right-confirmed STRUCTURE EVENTS
within a finite recent prehistory, not automatically
the current market regime, and **none is a new
L3-stage transition event on the T0 candle**.
For example, STRK's RSI overbought and prior 1h
bearish CHoCH do not justify a bullish chase.
MBL's large quote rVol but taker-buy <30% and 4h
bearish BOS do not prove safe ignition. CHIP's
weak rVol and LUMIA's mixed 5m/15m RSI show why
stage-first, RS/flow and anti-chase from SOP V2.1
plus V2.2 timing must be evaluated together.

## D. Tests, blockers, disposition

New offline negative/no-lookahead tests:
  tests/test_spot_v4_l3_four_coin_natural_t0_asof_v1.py.
10/10 PASS: closed versus open 5m, injected
future price/volume contamination, future adverse
pivot/BOS bar ignored, 5m gap warning, 4 named
coin scopes, script import has NO network, and
manual execution guard. Existing selected
L1–L3/Market Context/Native HTF/Generation/SMC/
S8 regressions with this test: **718/718 PASS**
(5270 warnings, full repository suite NOT run).
No paid GitHub Actions.

Natural market data at the specified frozen T0
is SOURCE_AVAILABLE **4/4**. The Stage 1–8
history is NOT reconstructed from the 24H gains:
Stage L3.5 and L3.6 still require independently
attested SAME-episode previous stage and EXACT
Phase2→Phase3→Generation snapshot lineage,
including complete events between snapshots,
negative false-reclaim and invalidation controls.
Since these are unverified or later than the
selected Opportunity T0, **zero** market-data
replays are permitted to become valid stage
carryover or READY decisions.

NATURAL_MARKET_ASOF_REPLAY=4_OF_4_PASS
NATURAL_HISTORICAL_PRICE_AND_FLOW=4_OF_4_AVAILABLE
NATURAL_FULL_EIGHT_STAGE_T0_REPLAY=0_OF_4_UNPROVEN
T0_PHASE2_PHASE3_GENERATION_COMPLETED=0_OF_4_AT_SELECTED_EARLIEST_OPPORTUNITY_EVENT
PREVIOUS_STAGE_PROVENANCE=UNAVAILABLE
USDTD_HISTORICAL_ASOF=NOT_VERIFIED
STAGE_CARRYOVER_AUTHORIZED=FALSE
STAGE_TRANSITION_APPLIED=FALSE
CANONICAL_READY_MUTATION=NO
PAPER_BE_LIVE_MUTATION=NO
MAIN_MERGE=NO
PRODUCTION_DEPLOYMENT=NONE

**Next <=20-minute Chat C session** (must be independently
approved): freeze a post-T0 decision point per coin
when the corresponding Phase3/Generation cycle
has completed, reconstruct the exact market
cutoff there, and perform strict episode/snapshot
join and full between-snapshot structure history
negative controls. No writer or READY permission.
