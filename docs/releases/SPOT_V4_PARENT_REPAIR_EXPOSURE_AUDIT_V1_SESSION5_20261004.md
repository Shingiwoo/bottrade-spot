# Spot V4 — Parent Repair Exposure Audit V1 — Session 5 checkpoint

Status: **RESUME_PROGRESS_42_OF_48 / STOPPED_TIMEBOX_NO_FINAL_RESULT**
Date: **2026-10-04**

## Frozen provenance

Audit definition SHA:

`e8a4b81122dd8197a14512d0e701f6d0cde0165f`

Trendline/frame cache SHA:

`9ed5315ae208f666903e15843c6baa9f092c927f`

Canonical S/R snapshot cache SHA:

`3bd440b209ea7666e4b6da2a096486b0a0dcd23f`

Per-symbol checkpoint/resume SHA:

`31c300ddc850e556d7551d126814c2e47f5d3d36`

Session 4 checkpoint SHA:

`e78167c3f97ac6df85ab6a5f994a7b4bf6325823`

## Session 5 resume

Start validation:

```text
CHECKPOINT_HIT  = 20
CHECKPOINT_MISS = 28
FRAME_CACHE     = 48/48
```

The same frozen audit was resumed with:

- 3 workers;
- complete 48-symbol frame cache;
- causal Trendline state cache;
- canonical S/R snapshot cache;
- per-symbol atomic checkpoint persistence;
- unchanged pre-decision 5M cadence;
- unchanged post-decision 15M state-only cadence;
- unchanged outcome-blind restrictions.

No partial row content was read or interpreted as evidence.

At the project timebox stop:

```text
PROCESS_ACTIVE       = NO
FINAL_RESULT_FILE    = NOT_CREATED
CHECKPOINT_ROW_FILES = 42
CHECKPOINT_HIT       = 42
CHECKPOINT_MISS      = 6
PARTIAL_EVIDENCE     = REJECTED
OUTCOME_DATA_READ    = NO
CANONICAL_MUTATION   = NO
RUNTIME_DEPLOYMENT   = NO
```

All 42 persisted rows were revalidated after process stop against:

- frozen audit-definition SHA;
- checkpoint semantics version;
- symbol;
- per-timeframe frame SHA256;
- row SHA256;
- outcome-blind guard.

## Evidence rule

The 42 rows remain execution checkpoints only.

No exposure frequency, state distribution, latency statistic, or trading conclusion may be computed until all 48 frozen rows are present and the final atomic result is created.

## Next session

Resume the same command and checkpoint directory.

Expected start state:

```text
RESUME_VALID_ROWS = 42
ROWS_TO_COMPUTE   = 6
```

No methodological, state-machine, strategy, or optimization change is needed before the final resume.
