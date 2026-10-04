# Spot V4 — Parent Repair Exposure Audit V1 — Session 1 checkpoint

Status: **STOPPED_TIMEBOX_NO_RESULT**
Date: **2026-10-04**

## Frozen methodology

Pre-audit Git SHA:

`e8a4b81122dd8197a14512d0e701f6d0cde0165f`

The audit remained outcome-blind.

Frozen population/sampling:

- 209 plan-bearing symbols;
- 107 symbols with <10m pre-decision window recorded as structurally unable to satisfy the two-consecutive-5M stable-plan requirement;
- 102 eligible symbols with >=10m pre-decision window;
- deterministic stratified audit cohort = 48 symbols;
- estimated pre-decision closed-5M cutoffs across the cohort = 3,225.

No TP1/SL/MFE/MAE/PnL/win-rate data is computed by the audit.

## Execution status

The first full audit attempt used 3 workers on the 6-CPU VPS.

Observed behavior:

- process remained healthy and CPU-bound;
- no fetch/runtime failure was observed;
- no final result file was produced before the project session timebox;
- the process was explicitly terminated;
- no partial worker result is accepted as evidence;
- no cohort, metric, state definition, or cadence was changed after audit start.

Final process state:

```text
AUDIT_STATUS       = STOPPED_TIMEBOX_NO_RESULT
PROCESS_ACTIVE     = NO
RESULT_FILE        = NOT_CREATED
PARTIAL_EVIDENCE   = REJECTED
OUTCOME_DATA_READ  = NO
CANONICAL_MUTATION = NO
RUNTIME_DEPLOYMENT = NO
```

## Next-session constraint

Resume from the exact preregistration above.

The next session may only make **semantics-preserving execution optimizations** before rerunning the audit. Examples include caching/reusing causal Trendline20 timelines or other computation reuse that does not alter:

- the 48-symbol frozen cohort;
- the stable-plan definition;
- parent-repair state definitions;
- pre-decision 5M causal scan;
- post-decision 15M state-only cadence;
- outcome-blind restrictions.

Any execution optimization must be committed and pushed before rerunning the audit.
