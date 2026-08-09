# Spot Continuation Rearm Research V6 R2

## Status

Research only. Read only. No production READY, executor, Telegram, lifecycle,
risk-cap, room, SMC, or anti-chase changes.

Base methodology: `SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6`.
R2 hardening: full-horizon generation coverage and post-STOP rearm attribution.

## Why R2 exists

The first TUT V6 R1 replay produced:

- baseline entry `0.02879`, baseline risk `7.981521%`;
- 12 detected generations with `--max-generations 12`;
- 2 `strategy_ready_executable_shadow` generations;
- both ordered outcomes `STOP_FIRST`;
- TUT first shadow READY at `0.03002`, risk `3.755228%`, room open;
- maximum RSS about 97 MB.

The exact equality `generation_count == max_generations` exposed a research
coverage defect: V6/R1 stopped scanning the timeline after the first N breakout
candidates.  A multi-day leader can consume that cap early, before later
base/HL/BOS continuation generations form.

R2 therefore scans the complete bounded replay horizon.  The CLI
`--max-generations` value is retained only as a comparison marker: R2 reports
whether the old first-N cap would have truncated a lineage.  Production
`PRE_PUMP_REARM_MAX_GENERATIONS` is not changed.

## Additional R2 diagnostics

For every lineage R2 adds:

- full-horizon generation count;
- first/last detected generation timestamps;
- whether the legacy requested cap would have truncated the lineage;
- STOP_FIRST READY -> first later READY pairing;
- eligible execution-support alternatives sorted by risk;
- selected support risk vs minimum eligible support risk.

Alternative support risk is diagnostic only.  R2 does **not** reselect support
using future outcome data.

## Input-scope correction

V6 consumes persisted V5 trigger contexts and selects the earliest baseline per
V5 macro episode.  The first full V6 run contained only three macro lineages.
That is **not** the complete 12-symbol high-mover control cohort.

R2 explicitly reports:

```text
V6_R2_INPUT_SCOPE=V5_EARLIEST_BASELINE_PER_MACRO_ONLY
V6_R2_COMPLETE_HIGH_MOVER_COHORT=FALSE
```

A broader high-mover cohort replay must be implemented separately from V5 input
expansion.  It should not be silently mixed into this methodology correction.

## Required gates

```text
compile = PASS
targeted V6 R1 + R2 = PASS
full pytest -W error::DeprecationWarning = PASS
core runtime source unchanged = YES
main shadow restarted = NO
acceptance clock reset = NO
```

## TUT replay command

Run from the Git checkout while the active runtime remains untouched:

```bash
TARGET="/home/coin_screener_v3_3_35_package"
GIT="/home/bottrade-spot-sync"
PY="$TARGET/.venv/bin/python"
OUT="$TARGET/research/continuation_rearm_v6_r2"
mkdir -p "$OUT"
V5_REPORT="$(ls -1t "$TARGET"/research/continuation_rearm_v5/report_*.json | head -1)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

MALLOC_ARENA_MAX=2 \
OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 \
/usr/bin/time -v \
"$PY" "$GIT/scripts/spot_continuation_rearm_research_v6_r2.py" \
  --target "$TARGET" \
  --symbols TUTUSDT \
  --v5-report "$V5_REPORT" \
  --replay-horizon-hours 96 \
  --max-generations 12 \
  --extension-cap-pct 600 \
  --json-out "$OUT/tut_${STAMP}.json" \
  2>&1 | tee "$OUT/tut_${STAMP}.log"
```

`--max-generations 12` intentionally remains in the command so R2 can prove
whether R1 would have truncated the TUT lineage.  R2 itself scans beyond 12.

## Key R2 verdict fields

```text
V6_R2_LEGACY_CAP_TRUNCATING_LINEAGE_COUNT
V6_R2_POST_STOP_PAIR_COUNT
V6_R2_POST_STOP_LATER_READY_COUNT
V6_R2_READY_WITH_LOWER_RISK_ALTERNATIVE_COUNT

TUT_V6_R2_FULL_HORIZON_GENERATION_COUNT
TUT_V6_R2_LEGACY_CAP_WOULD_TRUNCATE
TUT_V6_R2_LAST_GENERATION_AT
TUT_V6_R2_POST_STOP_LATER_READY_COUNT
TUT_V6_R2_READY_GEN={...}
```

The key decision is not whether TUT later rose.  The key question is whether a
**later fresh generation after a stopped plan** becomes executable under the
unchanged risk, room, chase, SMC, and trigger contracts.

## Production decision rule

Do not patch core from R1 results.

A future narrow production rearm patch requires both:

1. point-in-time later-generation executability under unchanged gates; and
2. cohort evidence showing acceptable ordered outcomes, not a TUT-only rescue.

If TUT produces later READY generations but they remain predominantly
`STOP_FIRST`, production behavior remains unchanged.
