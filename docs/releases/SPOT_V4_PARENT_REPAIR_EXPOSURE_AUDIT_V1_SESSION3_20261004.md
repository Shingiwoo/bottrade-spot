# Spot V4 — Parent Repair Exposure Audit V1 — Session 3 checkpoint

Status: **STOPPED_TIMEBOX_NO_RESULT**
Date: **2026-10-04**

## Frozen provenance

Original audit definition SHA:

`e8a4b81122dd8197a14512d0e701f6d0cde0165f`

Trendline/frame-cache execution SHA:

`9ed5315ae208f666903e15843c6baa9f092c927f`

Canonical S/R snapshot-cache SHA:

`3bd440b209ea7666e4b6da2a096486b0a0dcd23f`

All optimizations were committed before rerun.

## Session 3 optimization

Profiling on OPGUSDT isolated the remaining per-cutoff cost:

```text
extract_support_resistance ~= 0.288 sec/cutoff
structural_trade_reference ~= 0.003 sec/cutoff
anti_chase ~= 0.001 sec/cutoff
```

The audit-local snapshot cache therefore reuses only the expensive causal S/R zone construction:

- `build_zones_for_frame()` cached by timeframe + last causally available candle;
- `recompute_support_resistance()` still runs at every 5M cutoff using the actual current entry reference;
- structural plan builder still runs at every cutoff;
- anti-chase still runs at every cutoff;
- canonical S/R frame exposure remains exactly 15M + 1H + 4H.

No canonical source module was changed.

## Parity evidence

Before commit:

- synthetic snapshot parity covered both null and non-null plan states;
- real snapshot parity PASS on 38 cutoffs across OPG/THE/AXL/LSK;
- cached snapshots exactly equaled `v3._snapshot()`;
- OPG 60-cutoff benchmark improved from ~18.3s to ~4.8s, about 3.8x.

Targeted tests before rerun:

```text
20/20 PASS
```

## Rerun status

The frozen 48-symbol audit was rerun using:

- complete frame cache 48/48;
- Trendline causal cache;
- canonical S/R snapshot cache;
- 3 workers;
- unchanged 5M pre-decision cadence;
- unchanged 15M post-decision state-only cadence;
- unchanged outcome-blind restrictions.

The process remained healthy and CPU-bound but did not produce the final atomic result inside the session timebox.

The process was explicitly stopped.

```text
SESSION_STATUS       = STOPPED_TIMEBOX_NO_RESULT
PROCESS_ACTIVE       = NO
RESULT_FILE          = NOT_CREATED
FRAME_CACHE          = COMPLETE_48_OF_48
PARTIAL_EVIDENCE     = REJECTED
OUTCOME_DATA_READ    = NO
CANONICAL_MUTATION   = NO
RUNTIME_DEPLOYMENT   = NO
```

## Next-session constraint

Do not change audit semantics or the snapshot cache logic already parity-validated.

The remaining operational problem is that the audit only writes one final result after all 48 symbols complete. A timebox stop therefore discards already-computed symbol rows.

The next execution optimization should be **per-symbol outcome-blind checkpoint persistence/resume**:

- persist each completed symbol row locally outside Git;
- key it by frozen audit definition SHA + execution semantic version + frame SHA provenance;
- never interpret partial rows as evidence;
- on rerun, load only parity-valid completed rows and compute missing symbols;
- construct the final result only after all 48 frozen symbols are present.

This changes persistence/resume only and must not alter any state, metric, cadence, cohort, or outcome-blind semantics.
