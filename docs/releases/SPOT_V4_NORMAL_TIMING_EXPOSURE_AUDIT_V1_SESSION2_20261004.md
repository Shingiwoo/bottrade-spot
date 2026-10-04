# Spot V4 — Normal Timing Exposure Audit V1 — Session 2 checkpoint

Status: **RESUME_PROGRESS_47_OF_48 / STOPPED_TIMEBOX_NO_FINAL_RESULT**
Date: **2026-10-04**

## Frozen provenance

Preregistration SHA:

`cd7c8e7165ca18c4b2524b72a0185a66cce7d296`

Initial audit implementation SHA:

`a49c7b257e240c09b409e5a72312addf3328e8f8`

Per-symbol parallel/checkpoint execution SHA:

`5915b31038df456fa701d90ed6d5c5c9adb35fac`

## Session 2 execution optimization

Execution-only changes:

- max 3 independent symbol workers;
- atomic per-symbol checkpoint persistence;
- checkpoint validation against preregistration SHA;
- per-timeframe frame SHA256 provenance;
- Parent Repair anchor-row SHA256;
- Normal Timing row SHA256;
- outcome-blind guard.

No state definition, cohort, stable-plan anchor, cadence, decision threshold, or outcome-blind rule changed.

Regression suite before rerun:

```text
19/19 PASS
```

## Rerun progress

The frozen audit started with an empty Normal Timing checkpoint directory.

At project timebox stop:

```text
PROCESS_ACTIVE       = NO
FINAL_RESULT_FILE    = NOT_CREATED
CHECKPOINT_ROW_FILES = 47
CHECKPOINT_HIT       = 47
CHECKPOINT_MISS      = 1
MISSING_SYMBOL       = AUDIOUSDT
PARTIAL_EVIDENCE     = REJECTED
OUTCOME_DATA_READ    = NO
CANONICAL_MUTATION   = NO
RUNTIME_DEPLOYMENT   = NO
```

All 47 persisted rows were revalidated after process stop.

## Evidence rule

The 47 rows remain execution checkpoints only.

No exposure count, latency statistic, symbol ranking, or trading conclusion may be computed until all 48 frozen rows are present and the final atomic result is written.

## Next session

Resume the exact same command and checkpoint directory.

Expected start state:

```text
RESUME_VALID_ROWS = 47
ROWS_TO_COMPUTE   = 1
MISSING_SYMBOL    = AUDIOUSDT
```

No code, methodology, threshold, or strategy change is required before final resume.
