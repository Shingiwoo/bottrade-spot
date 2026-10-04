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


## Canonical S/R snapshot cache

Session 2 profiling isolated the remaining hot path:

```text
extract_support_resistance ~= 0.288 sec/cutoff
structural_trade_reference ~= 0.003 sec/cutoff
anti_chase ~= 0.001 sec/cutoff
```

The audit now caches **zone construction only**, not final S/R selection.

For each configured S/R timeframe, `build_zones_for_frame()` is cached by the last causally available candle index. At every 5M cutoff, `recompute_support_resistance()` is still executed using the current 5M entry reference.

This preserves dynamic nearest-zone / room / invalidation behavior while avoiding repeated pivot/zone reconstruction for unchanged HTF candle sets.

The cache also preserves the canonical input boundary from `base._causal_plan()` exactly:

```text
S/R frame inputs = 15M + 1H + 4H only
```

Even if runtime CONFIG lists another S/R timeframe such as 5M, it is represented as the same empty input that canonical `_causal_plan()` provides.

Parity evidence before commit:

- synthetic snapshot parity includes both null and non-null canonical plans;
- real cached-frame parity: 38 cutoffs across OPG/THE/AXL/LSK;
- all compared cached snapshots exactly equal `v3._snapshot()`;
- OPG 60-cutoff benchmark improved from ~18.3s to ~4.8s (~3.8x).

No canonical source file is modified by this optimization.


## Per-symbol checkpoint / resume

The audit now persists each completed outcome-blind symbol row immediately after the worker future completes.

Checkpoint provenance:

```text
audit_definition_sha
checkpoint_semantics_version
symbol
frame_sha256 per timeframe
row_sha256
```

A checkpoint is reused only when every provenance field matches the current frozen replay inputs.

Invalid JSON, audit-SHA mismatch, semantics-version mismatch, symbol mismatch, frame-SHA mismatch, row-SHA mismatch, or outcome-blind guard failure causes the row to be recomputed.

Checkpoint files are local replay artifacts outside Git.

Important evidence rule:

- persisted partial rows are **work checkpoints only**;
- they are never summarized or interpreted as audit evidence;
- final result JSON is prohibited until all 48 frozen symbols are present;
- final semantic result hash excludes execution/checkpoint metadata.

This optimization changes persistence/resume behavior only.
