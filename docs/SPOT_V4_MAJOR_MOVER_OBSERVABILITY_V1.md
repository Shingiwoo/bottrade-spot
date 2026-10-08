# Spot V4 Major Mover Observability V1

Status: research-only observability.

## Objective

Persist why a Major Mover candidate entered or left the ephemeral shortlist.

This change does not alter:

- WATCH / ARMED / READY policy;
- candidate generation;
- `evaluate()` scoring;
- `shortlist()` eligibility or ordering;
- `market_prefilter()` ordering;
- +50% / +100% thresholds;
- canonical ranking;
- entry / SL / TP / execution;
- Market Intelligence.

## Runtime evidence

The Major Mover research state gains:

- `shortlist_history.jsonl`
- `drop_history.jsonl`

`shortlist_history.jsonl` is one append-only `SHORTLIST_CYCLE` record per
Major Mover run.

`drop_history.jsonl` is one append-only `SHORTLIST_DROP` record whenever an
identity `(symbol, generation_id)` was present in the immediately previous
shortlist but is absent from the current shortlist.

## Primary drop reasons

- `GENERATION_REPLACED`
- `STATE_BLOCKED`
- `STATE_STALE`
- `STATE_NOT_ACTIVE`
- `CANDIDATE_NOT_PRESENT`
- `CACHE_MISSING`
- `CACHE_ERROR`
- `MARKET_TICKER_MISSING`
- `MARKET_PRICE_INVALID`
- `MARKET_LIQUIDITY_BELOW_MIN`
- `RANK_DISPLACED_PREFILTER`
- `FRESHNESS_EXPIRED`
- `CHASE_HIGH`
- `FLOW_BELOW_MIN`
- `P50_BELOW_ELIGIBILITY`
- `P100_BELOW_ELIGIBILITY`
- `RANK_DISPLACED_TOP_N`
- `NOT_ANALYZED`

Generation replacement is evaluated before state because Spot lifecycle may
replace a WATCH/ARMED generation with a new BLOCKED generation. The secondary
reason preserves that lifecycle context.

## Telegram

The current editable Major Mover message remains the presentation surface.

A candidate that leaves the immediately previous shortlist may appear in a
compact `BARU KELUAR DARI SHORTLIST` section with its reason and action.

Candidates are not sticky. A candidate that is BLOCKED, stale, high-chase,
weak-score, or displaced still leaves the active shortlist.

## Failure semantics

Observability persistence does not mutate the Spot engine. A JSONL write error
is surfaced in `latest_summary.json` through:

- `observability_history_ok`
- `observability_history_error`

The canonical Spot READY and execution paths remain unchanged.

## 2026-10-08 — C1 bounded Capital Rotation admission

Major-Mover derivatives context keeps MAX_SYMBOLS=6 and remains the single
bounded derivatives collector. Up to 3 slots may come from a fresh prior-cycle
Capital Rotation snapshot; remaining capacity stays with native Sonar/Micro.

Eligible Capital Rotation states are IGNITION_READY, HYPER_ARMED,
SECOND_LEG_WATCH, and PRE_HYPER_WATCH. Missing, future, or older-than-900s
Capital Rotation input restores the previous native selector.

No derivatives query is issued for the full 390-symbol rotation universe.

Latest Binance USD-M documentation confirms openInterestHist and
takerlongshortRatio as IP weight 0 and premiumIndex as IP weight 1 when a
symbol is supplied. Current docs also mark top-trader account/position ratio
endpoints as requiring X-MBX-APIKEY. C1 does not change authentication handling;
the bounded VPS dry-run completed all six symbols with zero fetch errors.

## 2026-10-08 — C3 two-sample flow sequence preservation

Schema:

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1 1.1.0 -> 1.2.0
~~~

No endpoint or request count is added.

Existing calls already use:

~~~text
globalLongShortAccountRatio period=1h limit=2
topLongShortAccountRatio    period=1h limit=2
topLongShortPositionRatio   period=1h limit=2
takerlongshortRatio         period=1h limit=2
~~~

C3 now retains previous-sample information:

~~~text
global_long_short_ratio_previous
global_long_short_ratio_delta

top_account_long_short_ratio_previous
top_account_long_short_ratio_delta

top_position_long_short_ratio_previous
top_position_long_short_ratio_delta

taker_buy_sell_ratio_previous
taker_ratio_persistence
taker_sequence_state
taker_sequence_status
taker_sequence_sample_count
taker_latest_timestamp
taker_previous_timestamp
~~~

One taker print is explicitly not persistence.

Official Binance USD-M market-data documentation was rechecked on 2026-10-08.
The taker endpoint supports period=1h, default 30 / max 500, latest 30 days and
IP weight 0. Current top-trader account and position ratio documentation marks
X-MBX-APIKEY as required. C3 does not alter authentication or endpoint usage.
