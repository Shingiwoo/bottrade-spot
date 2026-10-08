# BOTTRADE Spot V4 — DQ1B quiet-window time-span integrity hardening

Date: 2026-10-08 WIB. Source-only; one PR; no archive producer,
scheduler, READY/PAPER/Telegram/BE/LIVE changes.

Base Git main: `c698aa23a8e2978c284a4ec011e7d0d8d1d527ef`.
Related: #1008 quiet-window read-only observer (merged), #1004
capacity evidence, #1003 WAIT_RESOURCE, #996 receipt isolation,
#995 resource gate, #993 bounded D1 source. All remain in force.
SOP Library: `SOP-ANALISIS-CRYPTO-v2.1.md`.

## Defect found

`summarize(samples, duration=900, interval=30)` originally treated
the **requested** 900-second duration and >=2 reported timer
transitions as proof of a complete observation, without verifying that
the sample UTC timestamps actually covered 900 seconds.
As a result, **3 samples covering ~60 seconds could receive
`OBSERVATION_COMPLETE_REVIEW_REQUIRED`** if two timer transitions
were included. This is not permission to trade or execute a producer,
but it mislabels the evidence quality before a human operator review.

## Fix

New `actual_coverage(samples, duration, interval)` checks:

- Full requested 900-second observation, not an implied duration.
- Actual timezone-aware UTC sample timestamps; missing, invalid
  or timezone-naive timestamps fail closed.
- Expected number of samples at the requested cadence:
  `floor(duration/interval)+1` (31 for 900s/30s).
- Strictly increasing UTC times, with no large gaps
  (`gap <= interval*1.5+3s`).
- Total actual sample span at least
  `duration - min(10s, interval*0.25)`; for 900s/30s that
  requires at least **892.5s**.
- Existing upstream completeness: timer and service readable;
  load and CPU PSI available at all samples.
- Existing requirement of at least two observed timer transitions.

Only when all prerequisites hold can the result be
`OBSERVATION_COMPLETE_REVIEW_REQUIRED`; it still has
`quiet_window_authorized=false` and
`producer_execution_authorized=false`. Otherwise it remains
`INSUFFICIENT_EVIDENCE` or `INCOMPLETE_OBSERVABILITY`.
The JSON now includes `actual_time_coverage` with
`complete`, `elapsed_seconds`, `max_gap_seconds`,
`required_samples`, and a precise `reason`.

**No safety guard was relaxed.** The existing DQ1B launch
`MAX_LOAD1=1.5`, memory >=3GiB, disk >=120GiB, exact Git SHA,
max 10 symbols, one worker, and explicit owner approval remain
unmodified. A complete read-only observation is **not** approval
to launch backfill. No timer pause or service restart is introduced.

## Regression receipt

Before documentation: source commit
`d746cde250410b2d08a3ff77c1fed3ec3597e4fa`.
Temporary SentinelX source checkout:

- 11/11 observer tests PASS: verified true 31-point 900s fixture,
  reject 3-point fake duration, missing/naive timestamp, stale time
  gaps/reversed order, short probes, unsupported systemd unit,
  missing telemetry, unchanged decision authority.
- 7/7 capacity audit tests PASS.
- 16/16 bounded DQ1B wrapper tests PASS.
- 8/8 owner operator script tests PASS.
- Total **42/42 PASS**, Python compile PASS.
- Full repository regression not run.
- Actual archive producer: NOT RUN. Archive writes: NONE.
- Runtime deployment: NONE. LIVE/READY/PAPER/Telegram/BE unchanged.

## Observer evidence collection and interpretation

A read-only 900s/30s collection was initiated in the same session
using the exact merged observer source SHA from #1008
`c37ca2b31ef98f3e021c385c1ed5f824afa9791a`.
The collector writes only to an isolated temporary observation
file and cleans it after producing a bounded summary. A
short or interrupted run must never be recorded as complete.

The final operator evidence needs:
sample count, timestamp span, max gap, fraction of load1<=1.5,
range CPU PSI avg60, number of timer transitions, last service result,
and source SHA of the read-only observer. Report these separately
from the new code's tests and from actual D1 archive state. Observed
load1<=1.5 at a sampled instant is **not** continuous safety.

## Next

Review an actual multi-cycle observation, not the requested duration
alone. Determine whether a protected quiet window exists without
interrupting Unified BS. Any prospective D1 recovery must be a
**separately approved root operator action**, use the exact reviewed
source from #996/#1003, immediately pass existing resource guards
before running, and verify four-symbol UTC closed D1 continuity and
unaltered global control receipts. T10 390-cohort coverage and
E4/E5B runtime cutover remain later separate tasks.

Rollback source: revert this PR; no production service/data rollback.


## Single-symbol bounded operator alternative (2026-10-08)

Full H14 read-only evidence showed 30/31 load1 samples >1.5 across three Unified BS timer transitions, hence no proven quiet window for the 10-minute four-symbol batch. A separate source-only proposal `scripts/spot_v4_capital_rotation_dq1b_one_symbol_microbatch_20261008.sh` uses the **same unchanged 1.5 DQ1B fail-closed resource guard**, adds an idle-healthy Unified BS timer slice check, and bounds one authorized symbol to 60 seconds under CPU/IO low priority. This is **not an automatic bypass or approval**, may fail to find any qualifying window, and is not executed by the Git PR. Details: `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_ONE_SYMBOL_MICROBATCH_20261008.md`. No archive writes or runtime changes during preparation.
