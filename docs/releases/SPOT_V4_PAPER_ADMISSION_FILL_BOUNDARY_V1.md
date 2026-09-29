# Spot V4 PAPER Admission Fill Boundary V1

Date: 2026-09-29

Status: IMPLEMENTATION / PREDEPLOY

## Incident

CRVUSDT Signal Dev BS#900000668 was admitted and sent to Telegram at
2026-09-29T03:21:49Z, while the immutable Canonical READY plan had been created
at 2026-09-28T22:35:41Z.

The PAPER lifecycle catch-up anchored to READY/decision time instead of PAPER
admission time. It therefore created a paper fill at 2026-09-28T22:36:00Z and
credited TP1 at 2026-09-28T23:19:00Z, both before the Telegram admission.

Consequently the Web UI correctly excluded CRV from Open PAPER Positions because
its economic position had already been classified CLOSED_TP1 by the time the
signal was sent.

Read-only audit of 549 Signal Dev records found 209 fills earlier than admission
at sub-minute granularity. Only two material delays exceeded five minutes:
CRVUSDT (~285.82 minutes) and NMRUSDT (~57.80 minutes).

## Repair

1. New Canonical Signal Dev PAPER records carry execution_eligible_at=admitted_at.
2. Canonical lifecycle ignores every 1m bar earlier than execution_eligible_at.
3. Runner catch-up starts from execution_eligible_at/admitted_at, never an older READY timestamp.
4. Fill provenance becomes FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_PAPER_ADMISSION.
5. FAST Strength-First admission fails closed when current Sonar decision price
   is already at/above immutable TP1 or at/below structural invalidation.

## Explicitly unchanged

- Canonical BS plan / immutable geometry
- Sonar bounded capacity = 6
- RS / flow / anti-chase rules
- MEDIUM / SWING behavior
- Web presentation filter semantics
- BE
- LIVE orders

## Historical CRV record

The existing CRV record is retained as historical evidence and is not rewritten.
The repair is forward-only.

## Binance boundary

This repair changes only local PAPER timing/admission semantics. No Binance
endpoint, account request, order behavior, request weight, BE logic, or LIVE
execution changes. Official Binance Spot REST documentation was rechecked before
implementation.

## R1 natural-cycle correction

The first natural cycle after the initial runtime cutover exposed 8
LIFECYCLE_GAP_EXCEEDS_SAFE_CATCHUP errors on already-filled historical
observation records. The cause was using admitted_at as the settlement anchor
for both unfilled and already-filled records.

R1 narrows the rule:

- unfilled signal: execution_eligible_at/admitted_at is the earliest anchor;
- already-filled signal: continue incrementally from observed_at (fallback
  fill_at/decision_at), preserving prior lifecycle behavior.

This keeps the CRV causality repair while avoiding replaying old filled
observation records from their original admission timestamp.

## Runtime deployment closeout

### Implementation PR #477

```text
PR = 477
MERGE_SHA = 1d5b2077d601236fd9edba77f89df480e00d91ab
RUNTIME_BLOB_PARITY = 3/3 PASS
PY_COMPILE = PASS
SERVICE_RESTART = NO
WEB_RESTART = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
HISTORICAL_SIGNAL_REWRITE = NO
FORWARD_ONLY = YES
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PAPER_ADMISSION_FILL_BOUNDARY-1d5b2077-20260929T0416Z/
deploy.receipt.txt
```

### R1 PR #478

The first natural cycle after #477 exposed 8
`LIFECYCLE_GAP_EXCEEDS_SAFE_CATCHUP` errors on already-filled observation
records. R1 corrected the settlement anchor as documented above.

```text
PR = 478
MERGE_SHA = 8fe7bec41f5855ed4513c01e9e79df63dbe5c91b
RUNTIME_BLOB_PARITY = 1/1 PASS
PY_COMPILE = PASS
SERVICE_RESTART = NO
WEB_RESTART = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

R1 receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PAPER_ADMISSION_FILL_BOUNDARY_R1-8fe7bec4-20260929T0418Z/
deploy.receipt.txt
```

### Natural scheduler acceptance after R1

```text
EVALUATED_AT = 2026-09-29T04:18:48.129254Z
STATUS = PASS_WITH_BLOCKED_ROWS
ADMITTED_COUNT = 0
REJECTED_COUNT = 183
LIFECYCLE_ERROR_COUNT = 0
ACTIVE_POSITION_COUNT = 0
```

The high rejected count remains admission filtering and is not a lifecycle
failure. The R1 acceptance criterion was specifically that the eight
catch-up-gap lifecycle errors disappear; this passed.

## Final status

```text
FINAL_STATUS = PASS_PAPER_ADMISSION_FILL_BOUNDARY_V1_R1
CRV_ROOT_CAUSE = CONFIRMED
WEB_FILTER_BUG = NO
FORWARD_PRE_ADMISSION_FILL = BLOCKED
STALE_PLAN_PAST_TP1_OR_INVALIDATION = BLOCKED_FAST_GATE
FILLED_OBSERVATION_INCREMENTAL_SETTLEMENT = RESTORED
HISTORICAL_CRV_REWRITE = NO
```
