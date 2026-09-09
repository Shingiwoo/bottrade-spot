# Spot V4 Candidate Trigger Promotion Forward Observer V1

## Purpose

Prospective research-only observer over completed Spot V4 discovery runs. It converts point-in-time discovery facts into `SPOT_V4_CANDIDATE_TRIGGER_PROMOTION_SHADOW_V1` inputs and persists decisions to a dedicated evidence stream.

It does **not** mutate canonical READY, candidate ownership, Telegram, paper execution, strategy thresholds, room minimum, anti-chase, or live order state.

## Inputs

For each new `discovery/run_*` directory, the observer reads in priority order:

1. `hasil_screener_v3_3.json`
2. `hasil_screener_blocked_trade_plan_v3_3.json`
3. `hasil_screener_blocked_v3_3.json`

Duplicate symbols within one run are evaluated once, using the highest-priority source.

Geometry requires contemporaneously:

- `pre_pump_structure.eligible=true`
- SMC ready-direction gate pass
- mature support gate pass
- room gate pass

The observer then applies the existing bounded classifier:

- readiness `<4` → `WAIT_READINESS_REQUALIFICATION`
- readiness `4` → `HOLD_CONFIRMATION_SHADOW`
- readiness `>=5` + trigger stage + no hard blocker → `PROMOTION_REVIEW_SHADOW`
- hard room/structure/support/risk/stop/anti-chase blockers → hold

`PROMOTION_REVIEW_SHADOW` is review/evidence only and is never canonical READY.

## Prospective state

Recommended runtime state directory:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_candidate_trigger_promotion_forward_observer_v1/`

Files:

- `cursor.json` — last processed discovery run
- `events.jsonl` — append-only prospective decisions
- `latest.json` — latest run summary

The cursor allows an hourly sidecar invocation to consume all intervening discovery runs without requiring the observer to execute every 15-minute producer cycle.

## Safety invariants

- `CANONICAL_READY_MUTATION=NO`
- `EXECUTION_MUTATION=NO`
- `STRATEGY_CHANGE=NO`
- `READY_POLICY_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `LIVE_ORDER_CHANGE=NO`
