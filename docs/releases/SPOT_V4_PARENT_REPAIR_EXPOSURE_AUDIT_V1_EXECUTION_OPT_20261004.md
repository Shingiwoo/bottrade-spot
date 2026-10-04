# Spot V4 — Parent Repair Exposure Audit V1 — execution optimization

Status: **PRE-RESULT / SEMANTICS-PRESERVING**

The audit definition remains frozen from:

`e8a4b81122dd8197a14512d0e701f6d0cde0165f`

Session 1 showed that the 48-symbol audit remained CPU-bound beyond the project timebox.

This change optimizes execution only.

## Trendline causal-state cache

Previous execution recalculated Trendline20 from the start of each timeframe for every closed-5M audit cutoff.

For 12H/4H/1H/15M, many consecutive 5M cutoffs have exactly the same causally available higher-timeframe candle set.

The optimized implementation keys each timeframe state by:

```text
(timeframe, last causally available candle index)
```

and reuses the already-computed Trendline20 state until a new candle becomes causally available.

The 5M timeframe still advances at each 5M cutoff.

Parity requirement:

> For every cutoff, the cached MTF stack must equal the original V4 `_mtf_stack` result exactly.

A synthetic multi-cutoff parity test enforces this.

## Raw frame cache

Fetched historical Binance frames may be persisted outside Git in the replay cache directory.

The cache stores the exact frame objects and fetch metadata already returned by the existing V3 fetch routine.

It changes only whether historical frames are fetched again; causal windows and candle content are unchanged.

## Frozen semantics

This optimization does not change:

- 48-symbol cohort;
- population/strata;
- two-consecutive-5M stable-plan definition;
- 12H/4H/1H/15M/5M state definitions;
- pre-decision 5M cadence;
- post-decision 15M state-only cadence;
- actionable exposure definition;
- outcome-blind restrictions;
- canonical or runtime behavior.

The optimization must be committed before the audit is rerun.
