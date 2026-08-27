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
