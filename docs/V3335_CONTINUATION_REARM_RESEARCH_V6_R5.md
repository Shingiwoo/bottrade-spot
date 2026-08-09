# Coin Screener v3.3.35 — Continuation Rearm V6 R5

## Purpose

V6 R4 replayed the intended twelve historical high-mover controls but the persisted V1 macro report contained anchors for only eight symbols. The observed R4 run reported four missing controls:

- BICOUSDT
- HEIUSDT
- HFTUSDT
- SYNUSDT

R5 completes only that gap. It does **not** rerun the eight controls already present in the persisted R4 report.

## Input policy

R5 consumes a persisted R4 report from:

`research/continuation_rearm_v6_r4/report_*.json`

For symbols listed as missing by R4, R5 scans the existing `shadow_acceptance_v3335` evidence through the V1 point-in-time snapshot reader and selects the earliest available `snapshot_as_of` for each missing symbol.

Fallback anchor source:

`EARLIEST_SHADOW_SNAPSHOT`

The fallback keeps these provenance fields:

- snapshot timestamp
- MAIN/PUMP source
- historical status
- historical mode
- price
- 24h change where available
- source run directory

## Anchor-quality caveat

A V1 macro promotion anchor and an earliest shadow snapshot are not equivalent evidence.

A shadow fallback is still point-in-time and does not use future candles, but it may be later than the true macro high-mover origin. Therefore R5 reports:

- `ANCHOR_SOURCE_COUNTS`
- `MIXED_ANCHOR_PROVENANCE`
- per-symbol `anchor_quality`

Twelve available symbols do not imply homogeneous anchor quality.

## Replay policy

Missing symbols are replayed with the exact same normalized research geometry used by R4:

- source lane: `MAIN`
- mode: `PRE_PUMP_STRUCTURE_ARMED`
- risk caps unchanged
- room threshold unchanged
- SMC threshold unchanged
- chase threshold unchanged
- RR threshold unchanged
- full-horizon generation scan

R4 rows are read from disk and retained unchanged. Only missing symbols are fetched/replayed. This is also the R5 memory policy:

`PERSISTED_R4_PLUS_MISSING_SYMBOL_REPLAY_ONLY`

## Cohort recomputation

After fallback rows are added, R5 recomputes the R3 attribution metrics over the combined rows:

- READY generation count
- READY symbol count
- TP1_FIRST / STOP_FIRST
- canonical TP1 rate
- +4% milestone outcome
- risk filters
- support-age filters
- support-distance filters
- compact geometry
- balanced reacceleration

All rule sweeps remain descriptive research. A rule must not become a production gate merely because its small cohort rate is high.

## Safety contract

R5 is read-only.

It does not change:

- core strategy
- READY creation
- risk caps
- room gate
- SMC gate
- chase gate
- RR minimum
- production generation cap
- lifecycle state
- Telegram state
- executor

Expected compact marker:

`PRODUCTION_GATE_CHANGE=NO`

## Decision use

R5 is intended to answer two separate questions:

1. Can all twelve historical high-mover controls be represented by point-in-time evidence?
2. After the denominator is enlarged, do quality-reset characteristics such as fresh support age continue to improve TP1 rate without collapsing coverage?

If fallback anchors are unavailable for some controls, the cohort remains incomplete and the missing symbols must stay explicit rather than being silently removed from the denominator.
