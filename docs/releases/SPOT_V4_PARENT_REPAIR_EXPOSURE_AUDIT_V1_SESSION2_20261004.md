# Spot V4 — Parent Repair Exposure Audit V1 — Session 2 checkpoint

Status: **STOPPED_TIMEBOX_NO_RESULT**
Date: **2026-10-04**

## Frozen provenance

Original audit definition SHA:

`e8a4b81122dd8197a14512d0e701f6d0cde0165f`

Semantics-preserving execution optimization SHA:

`9ed5315ae208f666903e15843c6baa9f092c927f`

The optimization changed execution only:

- cached Trendline20 state by last causally available candle index;
- persisted exact historical frame objects outside Git for replay reuse;
- kept the semantic result hash independent of CACHE/FETCH execution metadata.

Parity tests verified that cached MTF stacks exactly equal the original V4 stack for the same cutoff.

## Session 2 execution

Frame cache:

```text
FROZEN_AUDIT_SYMBOLS = 48
FRAME_CACHE_FILES    = 48
FETCH_FAILURES       = 0 during cache population
```

The optimized audit was rerun from the frozen cohort with:

- 3 compute workers;
- 48/48 historical frame cache available;
- causal Trendline stack cache active;
- unchanged pre-decision 5M cadence;
- unchanged post-decision 15M state-only cadence;
- unchanged outcome-blind restrictions.

The process remained healthy and CPU-bound but did not produce the final atomic result file before the project session timebox.

The process was explicitly stopped.

```text
SESSION_STATUS      = STOPPED_TIMEBOX_NO_RESULT
PROCESS_ACTIVE      = NO
RESULT_FILE         = NOT_CREATED
FRAME_CACHE         = COMPLETE_48_OF_48
PARTIAL_EVIDENCE    = REJECTED
OUTCOME_DATA_READ   = NO
CANONICAL_MUTATION  = NO
RUNTIME_DEPLOYMENT  = NO
```

## Next-session constraint

Do not change audit semantics.

The next session should continue from execution SHA `9ed5315ae208f666903e15843c6baa9f092c927f` and reuse the complete 48-symbol frame cache.

Further optimization may only be computation reuse that preserves exact parity, especially around repeated canonical-plan snapshot calculation across consecutive 5M cutoffs.

Do not change:

- cohort or strata;
- stable-plan definition;
- parent-repair state definition;
- actionable exposure definition;
- 5M/15M cadence;
- post-decision horizon;
- outcome-blind restrictions.
