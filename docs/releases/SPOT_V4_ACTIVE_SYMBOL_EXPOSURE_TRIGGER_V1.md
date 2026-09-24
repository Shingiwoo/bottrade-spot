# Spot V4 Active Symbol Exposure Trigger V1

Status: **DEPLOYED**
Date: 2026-09-24

## Problem

Signal Dev consumed every new immutable Canonical READY identity as a new PAPER
position. Deduplication was by signal_id, so a new opportunity/generation for
the same symbol could open while an earlier PAPER position on that symbol was
still economically active.

Runtime audit before this change found concurrent same-symbol admissions even
when the prior signal had not reached TP1 and had not invalidated.

## Contract

For the current canonical exit policy FULL_TP1_V1, allocation is 100% at TP1,
runner is false, and trailing is false.

Signal lifecycle is split into two concepts:

- position lifecycle: READY -> OPEN -> CLOSED_TP1 | CLOSED_INVALID | CLOSED
- observation lifecycle: READY -> OPEN -> TP1_HIT -> TP2_HIT -> ... -> TARGETS_REACHED

TP2+ remain immutable post-entry observation milestones. They do not imply that
capital remains exposed after TP1 under FULL_TP1_V1.

## Active-symbol guard

When Signal Dev receives a new Canonical READY row:

- no active PAPER position for symbol -> admit as a new PAPER position;
- active PAPER position for symbol -> consume as SIGNAL_DEV_TRIGGER_ONLY;
- attach trigger identity/count to the existing position owner;
- additional_capital = 0;
- do not create a second PAPER position;
- do not send a second Signal Dev entry card.

The trigger preserves trigger signal/opportunity/generation identity, plan hash,
owner identity, entry references, and trigger-vs-owner entry delta.

A trigger-only READY is consumed once. It may not later become a stale delayed
entry after the owner closes. A later trade requires a fresh generation/plan.

## Migration behavior

Existing historical concurrent PAPER signals are not rewritten or force-closed.
The guard applies forward. If legacy duplicate active positions already exist,
the earliest active admission is selected as trigger owner until its position
is economically closed.

## Boundaries

Canonical READY mutation = NO.
Entry/SL/TP mutation = NO.
Strategy/Profile mutation = NO.
BE mutation = NO.
LIVE order change = NO.

BE remains disconnected from Unified READY. A future BE cutover must implement
its own hard exchange/account exposure check in addition to this PAPER guard.

## Validation

Targeted Signal Dev tests cover baseline/post-activation admission, immutable
plan hash, canonical geometry, same-bar invalidation, Telegram route
preservation, FULL_TP1 position-close with continuing TP2+ observation, and
same-symbol trigger-only zero-additional-capital behavior.


## Runtime closeout

Deployed exact Git SHA:

a59852a2cb9388c3369b0474e64cc76edcdf43f3

Runtime source parity passed for both the Signal Dev core module and runner.
No service/timer restart was required. BE and LIVE-order behavior were unchanged.

Natural post-deploy acceptance:

- evaluated_at: 2026-09-24T06:40:49.115072Z
- status: PASS
- schema_version: 1.2.0
- lifecycle_error_count: 0
- active economic PAPER positions: 40
- observation-active signals: 66
- trigger_count at acceptance boundary: 0

The 40 vs 66 split is expected: FULL_TP1 positions are economically closed at
TP1 while later target observation continues. Forward natural trigger-only
evidence remains to be collected when a later same-symbol READY arrives while
an owner position is still active.

Deployment receipt:

/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deploy_active_symbol_exposure_trigger_v1_20260924T063903Z/deploy.receipt.txt
