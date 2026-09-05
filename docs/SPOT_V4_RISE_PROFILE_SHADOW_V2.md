# Spot V4 Rise Profile Shadow V2

## Purpose

V2 is a research-only companion to Rise Profile Shadow V1. V1 stays active and unchanged as the control cohort. V2 may only reclassify rows where V1 returns `NO_EDGE_UNCLASSIFIED`.

## Forensic basis

The first V1 false-negative forensic found 30 historical detections that later reached at least +4% while V1 classified them as NO_EDGE. The cohort was not homogeneous:

- 7 deep reset / reversal-ignition candidates;
- 7 deeper pullback candidates;
- 7 rows with incomplete point-in-time macro/RS evidence;
- 3 persistent-structure / weak-RS rows;
- 3 other threshold misses;
- 2 sub-threshold relative-strength rows;
- 1 existing Strategy Matrix match (`MEDIUM_MOMENTUM`) with no V1 Rise Profile mapping.

The +20 fixtures also split into different rise paths. ATM/MARSCOIN behaved like immediate reset-to-ignition moves, while ANKR/DCR behaved like delayed ignition after an early discovery phase.

## V2 additions

### `REVERSAL_IGNITION`

Research hypothesis for deep reset/capitulation states where trend/momentum indicators are intentionally weak at discovery.

Entry model recommendation is not direct entry:

`MICRO_RECLAIM_BOS_SHALLOW_RETEST`

The profile identifies the thesis type only. A later causal reclaim/BOS geometry is still required before any future execution promotion.

### `DELAYED_IGNITION`

Research hypothesis for detections that are early, below prior highs, have positive but sub-threshold HTF relative strength, and later may develop acceleration.

Entry model:

`PERSISTENT_WATCH_ACCELERATION_RECLAIM_BOS_NEW_GEOMETRY`

This profile must remain persistent and must not use the discovery price as an automatic entry.

### `DATA_INCOMPLETE`

This is a decision state, not a rise profile. Missing point-in-time EMA/RS context is frozen as missing. V2 does not wait for a later macro row and pretend the later data existed at detection time.

Entry model:

`NO_SIGNAL_DATA_INCOMPLETE`

## Existing-profile bridges

V2 also tests narrowly scoped false-negative bridges without changing V1:

- `MEDIUM_MOMENTUM` mapping hole -> `FAST_EXPLOSIVE / MEDIUM_MOMENTUM_DIRECT_MAP`;
- persistent EMA structure with positive HTF return but RS4H 1.5..<3 -> `CONTINUATION_TREND` subtype;
- clean short-horizon structure with RS just below 3 -> `FAST_EXPLOSIVE` subtype;
- deeper constructive pullback geometry -> `PULLBACK_EXPANSION` subtype.

These are research hypotheses, not production thresholds.

## Causality contract

- V1 valid profiles are preserved unchanged.
- Only V1 NO_EDGE rows may be reclassified.
- Selection uses point-in-time fields only.
- MFE/MAE/outcome/up_hits are evaluation-only.
- Forward registration is immutable.
- Missing context is frozen as `DATA_INCOMPLETE`; no later backfill is used for selection.
- No market fetch.
- No READY, strategy, paper, Telegram, or live-order mutation.
- V1 output/state is not modified.

## Forward evaluation

V2 has its own activation watermark and registration directory. Historical rows are descriptive only. Promotion decisions require forward evidence and comparison against the simultaneously running V1 control.
