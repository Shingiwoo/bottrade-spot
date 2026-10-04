# Spot V4 — Normal Timing Exposure Audit V1 — Session 1 checkpoint

Status: **STOPPED_TIMEBOX_NO_RESULT**
Date: **2026-10-04**

## Frozen provenance

Preregistration SHA:

`cd7c8e7165ca18c4b2524b72a0185a66cce7d296`

Execution implementation SHA:

`a49c7b257e240c09b409e5a72312addf3328e8f8`

Targeted tests before execution:

```text
16/16 PASS
```

## Authority reconciliation

SOP Analisis Crypto v2.1 default:

```text
1H  = setup authority
15M = primary entry
5M  = execution
```

Current Spot V4 canonical Git contract:

```text
1H  = macro / secondary context
15M = structural owner / entry permission
5M  = execution refinement
1H  = not a default hard blocker
```

The audit therefore measures both states rather than collapsing them:

```text
PRIMARY_READY_15M5M
= normal parent clear
+ 15M supportive/non-adverse
+ 5M supportive/non-adverse
+ 1H observed but not required

ALIGNED_IDEAL
= PRIMARY_READY_15M5M
+ 1H supportive/non-adverse
```

## Frozen decision rule

A future predictive holdout is justified only if:

```text
PRIMARY_READY_15M5M appears in >=8 stable-plan symbols

AND

>=4 symbols show material 1H-wait latency
(>=15 minutes later 1H alignment or no 1H alignment before baseline)
```

No outcome data is read by this audit.

## Session 1 execution

The audit reused:

- the same frozen 48-symbol stratified cohort;
- 48/48 frozen frame cache;
- validated first stable-plan timestamps from Parent Repair Exposure Audit V1;
- causal Trendline state cache;
- closed-5M scan from first stable-plan timestamp to canonical baseline decision.

The process remained healthy and CPU-bound but did not create a final result file inside the project session timebox.

It was explicitly stopped.

```text
SESSION_STATUS       = STOPPED_TIMEBOX_NO_RESULT
PROCESS_ACTIVE       = NO
RESULT_FILE          = NOT_CREATED
PARTIAL_EVIDENCE     = REJECTED
OUTCOME_DATA_READ    = NO
CANONICAL_MUTATION   = NO
RUNTIME_DEPLOYMENT   = NO
```

## Next-session constraint

Do not change:

- state definitions;
- 48-symbol cohort;
- stable-plan anchors;
- closed-5M cadence;
- preregistered decision threshold;
- outcome-blind restrictions.

The next permitted change is execution-only: add per-symbol checkpoint/resume or parallel symbol computation with exact state parity so a timebox stop does not discard completed state scans.
