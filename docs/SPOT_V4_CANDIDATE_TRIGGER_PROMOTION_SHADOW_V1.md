# Spot V4 Candidate → Trigger / Promotion Shadow V1

## Scope

Research-only bounded fast-path review. This module does **not** produce canonical READY, mutate strategy, alter room minimum, weaken anti-chase, open paper orders, or affect live orders.

The V1 fixture set is intentionally narrow:

- `SCUSDT`: positive promotion-timing miss fixture.
- `FFUSDT`: negative control.
- `SCRUSDT`: negative control.
- `IOSTUSDT`: readiness false-negative / requalification fixture.

## Causal decision rule

Selection uses only contemporaneous fields:

1. valid causal geometry must already exist;
2. execution readiness `<4` → `WAIT_READINESS_REQUALIFICATION`;
3. readiness `>=4` without trigger stage → `WAIT_TRIGGER_STAGE`;
4. any hard room/structure/support/risk/anti-chase blocker → `HOLD_HARD_BLOCKER`;
5. clean trigger-stage candidate with readiness `>=5` → `PROMOTION_REVIEW_SHADOW`;
6. clean trigger-stage candidate with readiness `4` → `HOLD_CONFIRMATION_SHADOW`.

`PROMOTION_REVIEW_SHADOW` is a research label only. `canonical_ready_allowed=false` and `execution_effect=NONE` are invariant.

## Why readiness=5 is review-only rather than READY

The strict-causal 2026-09-09 cohort had four geometry-window cases:

| Symbol | Readiness | Forward max | V1 action |
|---|---:|---:|---|
| SCUSDT | 5 | +8.87% | `PROMOTION_REVIEW_SHADOW` |
| FFUSDT | 4 | +0.1387% | `HOLD_CONFIRMATION_SHADOW` |
| SCRUSDT | 4 | +1.5267% | `HOLD_CONFIRMATION_SHADOW` |
| IOSTUSDT | 3 | +16.7074% | `WAIT_READINESS_REQUALIFICATION` |

This is useful discrimination evidence but too small to justify production promotion. In particular, IOST demonstrates that profitable outcomes can exist below readiness 4, so the V1 rule is not an assertion that readiness score alone predicts outcome. It is only a safe bounded review fast-path hypothesis.

## Outcome firewall

Forward return is allowed only in `audit_fixture()` output. `classify_candidate()` never reads outcome values. Targeted replay verifies that changing the same fixture's `forward_max_pct` from 0% to 100% does not change its selection decision.

## Hard blocker preservation

The V1 fast-path is disabled when any blocker indicates invalid/insufficient room, stale/missing fresh structure, missing continuation acceptance, support revalidation, support maturity, risk geometry, stop safety, or anti-chase revalidation.

This preserves the existing 4% room minimum and late-entry safety semantics.

## Targeted validation

Targeted runtime-equivalent replay on 2026-09-09:

- `SCUSDT` → `PROMOTION_REVIEW_SHADOW`: PASS
- `FFUSDT` → `HOLD_CONFIRMATION_SHADOW`: PASS
- `SCRUSDT` → `HOLD_CONFIRMATION_SHADOW`: PASS
- `IOSTUSDT` → `WAIT_READINESS_REQUALIFICATION`: PASS
- readiness 5 + room blocker → `HOLD_HARD_BLOCKER`: PASS
- outcome independence: PASS

Do not represent this as full repository pytest coverage.

## Safety invariants

- `CANONICAL_READY_ALLOWED=NO`
- `STRATEGY_CHANGE=NO`
- `READY_POLICY_CHANGE=NO`
- `EXECUTION_READINESS_THRESHOLD_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `PAPER_EXECUTION_CHANGE=NO`
- `LIVE_ORDER_CHANGE=NO`
