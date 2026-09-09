# Spot V4 Persistent Opportunity Forward Acceptance V1

Status: **research-only / forward-only evaluator / no automatic promotion**

This evaluator reads only the settled and open candidates produced by:

`SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2`

It never mutates canonical READY, Strategy Matrix ownership, paper state, Telegram routing, or live-order behavior.

## Outcome denominator

Each V1.2 candidate is settled from closed 1m bars, bounded to 24 hours, into one of:

- `TARGET4_FIRST` — +4% from the shadow entry occurs before structural invalidation.
- `STOP_FIRST` — frozen structural invalidation occurs first.
- `AMBIGUOUS_TARGET_STOP_SAME_1M` — both are touched in the same 1m bar; never counted as a win or a loss.
- `HORIZON_24H` — neither target nor stop occurs within 24 hours; never counted as decisive.
- `OPEN` — not terminal yet.

The +4% target is a research proxy. It is **not** canonical TP1.

## Forward-integrity gate

The evaluator fails closed with `INTEGRITY_FAIL` if any of the following is detected:

- candidate entry precedes the activation watermark;
- historical backfill is enabled;
- `selection_uses_outcome` is true;
- candidate source Git SHA differs from the activation source SHA;
- any READY / strategy / paper / Telegram / live-order mutation flag is true;
- invalid entry / target / structural invalidation geometry;
- risk exceeds the frozen risk cap;
- malformed or unknown terminal state.

## Automatic status states

The evaluator may emit only:

- `WAIT_SAMPLE`
- `REVIEW`
- `PROMOTION_CANDIDATE`
- `INTEGRITY_FAIL`

`PROMOTION_CANDIDATE` is **not** an automatic promotion action. Human/review-gated production work remains mandatory.

## Sample gates

Early review becomes meaningful only after:

```text
terminal outcomes >= 10
decisive outcomes >= 8
unique symbols    >= 8
```

A `PROMOTION_CANDIDATE` requires at minimum:

```text
terminal outcomes >= 30
decisive outcomes >= 20
unique symbols    >= 15
```

and all quality gates below must pass:

```text
TARGET4_FIRST / decisive >= 65%
STOP_FIRST / terminal    <= 25%
HORIZON_24H / terminal   <= 25%
AMBIGUOUS / terminal     <= 10%
forward integrity        = PASS
```

These are acceptance thresholds for this research candidate, not permanent Strategy Matrix parameters.

## ROOM analysis

ROOM remains soft context only for the V1.2 research shadow. The evaluator records separately how many `TARGET4_FIRST` and `STOP_FIRST` outcomes occurred while `room_state=BLOCKED`.

That statistic is descriptive only and cannot independently promote the strategy.

## Additional telemetry

The evaluator records:

- candidate and unique-symbol counts;
- terminal/decisive/open state counts;
- risk distribution;
- terminal MFE/MAE distribution;
- terminal decision latency;
- ROOM-state distribution;
- integrity errors;
- all individual acceptance checks.

## Safety

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
AUTOMATIC_PROMOTION=NO
```
