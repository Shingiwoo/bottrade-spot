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
