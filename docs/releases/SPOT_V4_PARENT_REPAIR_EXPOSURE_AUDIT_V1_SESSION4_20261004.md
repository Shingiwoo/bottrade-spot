# Spot V4 — Parent Repair Exposure Audit V1 — Session 4 checkpoint

Status: **CHECKPOINT_RESUME_WORKING / STOPPED_TIMEBOX_NO_FINAL_RESULT**
Date: **2026-10-04**

## Frozen provenance

Audit definition SHA:

`e8a4b81122dd8197a14512d0e701f6d0cde0165f`

Trendline/frame cache SHA:

`9ed5315ae208f666903e15843c6baa9f092c927f`

Canonical S/R snapshot cache SHA:

`3bd440b209ea7666e4b6da2a096486b0a0dcd23f`

Per-symbol checkpoint/resume implementation SHA:

`31c300ddc850e556d7551d126814c2e47f5d3d36`

## What changed in Session 4

The audit now persists each completed symbol row atomically outside Git.

Checkpoint provenance is validated against:

- frozen audit-definition SHA;
- checkpoint semantics version;
- symbol;
- per-timeframe frame SHA256;
- row SHA256;
- outcome-blind guard.

Invalid or stale checkpoints are never trusted; they are recomputed.

Final audit JSON remains prohibited until all 48 frozen symbols are present.

## Rerun progress

The frozen audit was rerun with:

- frame cache = 48/48;
- 3 workers;
- Trendline causal cache;
- canonical S/R snapshot cache;
- per-symbol checkpoint directory enabled;
- unchanged 5M pre-decision cadence;
- unchanged 15M post-decision state-only cadence;
- unchanged outcome-blind rules.

At the project timebox stop:

```text
PROCESS_ACTIVE       = NO
FINAL_RESULT_FILE    = NOT_CREATED
CHECKPOINT_ROW_FILES = 20
CHECKPOINT_HIT       = 20
CHECKPOINT_MISS      = 28
PARTIAL_EVIDENCE     = REJECTED
OUTCOME_DATA_READ    = NO
CANONICAL_MUTATION   = NO
RUNTIME_DEPLOYMENT   = NO
```

One additional row completed during orderly termination, so the persisted total is 20/48.

All 20 persisted rows were revalidated against the current frozen frame provenance and checkpoint semantics after process stop.

## Evidence rule

The 20 rows are **execution checkpoints only**.

Their contents are not summarized, ranked, or interpreted as audit evidence.

The only acceptable audit evidence remains the final 48/48 atomic result.

## Next session

Resume the same audit using the existing checkpoint directory.

Expected start state:

```text
RESUME_VALID_ROWS = 20
ROWS_TO_COMPUTE   = 28
```

No further methodological or strategy change is required before resume.
