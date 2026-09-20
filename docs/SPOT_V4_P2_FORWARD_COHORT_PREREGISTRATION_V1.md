> **EVALUATED — 2026-09-20:** cohort finalized legally at `2026-09-20T00:53:37Z` with 28 decisive rows. Corrected frozen profile result is 2/5 TP1 and 2/3 positive controls retained. P2 forward validation fails. See `docs/SPOT_V4_P2_TARGET_GEOMETRY_CORRECTION_AND_INVALIDATION_V1.md`.

# Spot V4 — P2.2 Independent Forward Cohort Preregistration V1

Status: **EVALUATED / P2 FORWARD VALIDATION FAIL**

Date: 2026-09-18

Baseline:

```text
main@a296816dd28e08cc4dced58804d3c451d6dfa05d
```

## 1. Why forward evidence is required

The current `CONTINUATION_V4 / 4.0.0-rc1-paper` canonical signal ledger starts
on 2026-09-02.

Existing evidence has already consumed:

```text
2026-09-02T00:00:00Z .. 2026-09-07T00:00:00Z
→ independent historical holdout

2026-09-07T00:00:00Z .. 2026-09-18T00:00:00Z
→ P2 development / characterization
```

A metadata-only scan of the research/VPS archive found no separate
`CONTINUATION_V4` rows before 2026-09-02.

Therefore there is no additional untouched historical cohort with the same
contract available locally.

The next valid evidence source is the post-development forward window.

## 2. Frozen cohort selector

Machine-readable preregistration:

```text
research/fixtures/spot_v4_p2_forward_cohort_prereg_v1.json
```

Frozen selector:

```text
strategy_id      = CONTINUATION_V4
strategy_version = 4.0.0-rc1-paper
decision_at      >= 2026-09-18T00:00:00Z
decision_at      <  2026-09-19T00:00:00Z
crypto-only      = canonical is_excluded_spot_symbol()
baseline rule    = decisive-only, pre-registered
```

This window begins exactly where the development window ended, so it does not
overlap development or the consumed independent holdout.

## 3. Preregistration was created before outcome inspection

At preregistration time:

```text
matching metadata rows seen = 15
outcome fields read          = NO
```

The metadata snapshot contains only:

```text
signal_id
symbol
decision_at
```

It does not contain:

```text
state
highest_tp_hit
baseline outcome
successor outcome
profile outcome
```

Preregistration semantic SHA256:

```text
c7614c6e9482dc781a66196a408ba0feefdb8fc8a5caf94cd58133a4fade598c
```

## 4. Evaluation time gate

The cohort window closes at:

```text
2026-09-19T00:00:00Z
```

The profile uses a 24h outcome horizon, therefore the earliest legal evaluation
time is:

```text
2026-09-20T00:00:00Z
```

Before that timestamp the finalizer must fail:

```text
PREREGISTRATION_EVALUATION_NOT_OPEN
```

The time gate is checked before signal outcome fields are opened.

A CLI smoke test used a nonexistent signal directory before the gate and still
failed on the time gate first:

```text
FAIL_CLOSED_BEFORE_OUTCOME_READ = PASS
```

## 5. Frozen profile

No P2 profile rule changes are permitted.

```text
PROFILE
CONFIRMED_HL_BOS_CONTINUATION

PROFILE-SPECIFIC BLOCKER
POST_PUMP_RETRACE
```

Frozen classifier SHA256:

```text
f95aa50285932bbe551e2d2c7a4c4049539303333dc839e36d76ef9fd1831511
```

The blocker remains profile-specific, not global.

## 6. Frozen replay stack

Forward evidence must use:

```text
Candidate V4 recovered reproducer
55d4e2348457067973cc4bc32a32bab38d730003caba72dc6735af499029c1b6

Manifest Runner V2
9ed177ef2bcc7525ae4def713144ebea666a9632497d12b61303802df042bc53

Closed-candle guard
7e1f7da6e200a9a509170641e75290d6f874362533b6b016ae0ca89557e3316f
```

Mandatory:

```text
explicit replay_observed_at
complete 24h horizon
close_time <= replay_observed_at
```

## 7. Finalizer contract

Research helper:

```text
research/spot_v4_p2_forward_cohort_finalize_v1.py
```

Before `evaluation_not_before`:

```text
fail closed
→ no signal outcome read
→ no manifest output
```

At or after the gate:

```text
apply frozen selector
→ canonical crypto-only gate
→ freeze pre-registered decisive baseline label
→ write immutable manifest
→ successor/profile outcome remains uninspected
```

Only after that manifest exists may Manifest Runner V2 and the frozen P2 V2
classifier be used.

## 8. Acceptance remains unchanged

Previous independent evidence:

```text
routed = 3
TP1    = 3 / 3
```

Frozen cumulative gate:

```text
minimum cumulative independent routed = 5
minimum additional routed required    = 2
minimum successor TP1 rate            = 80%
minimum positive-control retention    = 80%
```

Do not lower N=5 if this cohort routes fewer than two cases.

Do not add a blocker after seeing this cohort.

## 9. Validation

```text
P2.2 preregistration tests     = PASS
Replay integrity tests         = PASS
Candidate V4 recovery tests    = PASS
P2 V2 classifier tests         = PASS

targeted total                 = 20 / 20 PASS
fail-closed CLI smoke          = PASS
git diff --check               = PASS
```

## 10. Shadow/runtime policy

No new shadow, timer, cron or service is created.

The existing canonical signal ledger is sufficient for cohort membership.

```text
NEW_SHADOW_SERVICE          = NO
RUNTIME_MUTATION            = NO
STRATEGY_MUTATION           = NO
READY_MUTATION              = NO
TELEGRAM_MUTATION           = NO
PAPER_EXECUTION_MUTATION    = NO
LIVE_ORDER_CHANGE           = NO
BE_AUTHORITY_CHANGE         = NO
SERVICE_RESTART             = NO
```

## 11. Status boundary

Current status after this checkpoint:

```text
P2.1_REPLAY_INTEGRITY           = PASS
P2.2_FORWARD_COHORT             = PREREGISTERED_WAIT_HORIZON
OUTCOME_INSPECTED               = NO
EARLIEST_EVALUATION             = 2026-09-20T00:00:00Z

P2_HOLDOUT_STATUS               = HOLD_SAMPLE
P3_IMPLEMENTATION_ALLOWED       = NO
PRODUCTION_PROMOTION            = NO
```

This is a complete preregistration checkpoint, not an unfinished replay run.
