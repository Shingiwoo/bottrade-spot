# Spot V4 Candidate → Trigger / Promotion Shadow V1

## Scope

Research-only bounded fast-path review. This module does **not** produce canonical READY, mutate strategy, alter room minimum, weaken anti-chase, open paper orders, or affect live orders.

Fixture set:
- `SCUSDT`: positive promotion-timing miss.
- `FFUSDT`: negative control.
- `SCRUSDT`: negative control.
- `IOSTUSDT`: readiness requalification fixture.

## Causal rule

1. Geometry invalid → `NO_SHADOW`.
2. Execution readiness `<4` → `WAIT_READINESS_REQUALIFICATION`.
3. Readiness `>=4` without trigger-stage → `WAIT_TRIGGER_STAGE`.
4. Any hard room/structure/support/risk/anti-chase blocker → `HOLD_HARD_BLOCKER`.
5. Clean trigger-stage + readiness `>=5` → `PROMOTION_REVIEW_SHADOW`.
6. Clean trigger-stage + readiness `4` → `HOLD_CONFIRMATION_SHADOW`.

`PROMOTION_REVIEW_SHADOW` is review-only: `canonical_ready_allowed=false`, `execution_effect=NONE`.

## Bounded evidence

| Symbol | Readiness | Forward max (audit only) | V1 action |
|---|---:|---:|---|
| SCUSDT | 5 | +8.87% | `PROMOTION_REVIEW_SHADOW` |
| FFUSDT | 4 | +0.1387% | `HOLD_CONFIRMATION_SHADOW` |
| SCRUSDT | 4 | +1.5267% | `HOLD_CONFIRMATION_SHADOW` |
| IOSTUSDT | 3 | +16.7074% | `WAIT_READINESS_REQUALIFICATION` |

Outcome is never read by `classify_candidate`; it is audit-only. The sample is intentionally too small to justify production promotion or threshold changes.

## Safety invariants

- `CANONICAL_READY_ALLOWED=NO`
- `STRATEGY_CHANGE=NO`
- `READY_POLICY_CHANGE=NO`
- `EXECUTION_READINESS_THRESHOLD_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `PAPER_EXECUTION_CHANGE=NO`
- `LIVE_ORDER_CHANGE=NO`
