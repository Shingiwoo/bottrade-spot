# SPOT V4 Entry Planner + Persistent Setup Episode Shadow V1

## Status

Research-only shadow. `execution_effect=NONE`.

This layer separates **strategy/thesis detection** from **entry execution** for Strategy Matrix V1. It does not mutate READY, Telegram, paper execution, production strategy behavior, or live orders.

## Core invariants

1. `STRATEGY != MODE != ENTRY POLICY`.
2. A Strategy Matrix detection is not automatically a new signal generation.
3. Repeated detections of the same strategy hypothesis may remain in one persistent setup episode.
4. Deduplication is never symbol-only.
5. Entry planning uses point-in-time evidence only.
6. Detection MFE/MAE is forbidden from plan selection and geometry.
7. First runtime activation creates a forward watermark and performs **no historical backfill**.
8. Missing causal geometry fails closed as `EVIDENCE_MISSING`; invalidation or targets are never fabricated.

## Components

- `screener_v33/spot_v4/persistent_setup_episode.py`
  - stable setup episode identity;
  - repeated-generation membership;
  - explicit terminal reasons;
  - one frozen entry plan per active episode, with explicit replacement accounting.

- `screener_v33/spot_v4/entry_planner_shadow.py`
  - matrix-cell -> entry-policy mapping;
  - point-in-time timestamp guard;
  - frozen entry reference;
  - separate execution invalidation and thesis invalidation;
  - target passthrough from an existing causal provider only.

- `screener_v33/spot_v4/entry_planner_outcome.py`
  - forward-only point-snapshot fill proxy;
  - fill latency/slippage;
  - planner MFE/MAE after fill;
  - paired detection MFE/MAE attached only after selection.

- `scripts/spot_v4_entry_planner_persistent_episode_shadow_v1.py`
  - forward activation watermark;
  - exact detection-id Macro join;
  - direct Strategy Matrix evaluation from point-in-time registrations;
  - episode persistence;
  - plan attempts and forward outcome updates.

## Entry policy mapping V1

Supported mappings are intentionally narrow:

- `FAST_MOMENTUM -> CURRENT_PRICE`
- `FAST_BREAKOUT -> PENDING_RETEST`
- `MEDIUM_BREAKOUT -> PENDING_RETEST`
- `SWING_BREAKOUT -> PENDING_RETEST`
- `MEDIUM_PULLBACK -> PENDING_PULLBACK`
- `SWING_PULLBACK -> PENDING_PULLBACK`
- `SWING_REVERSAL_RECLAIM -> RECLAIM`

Cells without an execution policy supported by the handoff remain `EVIDENCE_MISSING`.

## Causal geometry boundary

The current Early Entry registration contains causal EMA/high-distance features, allowing exact reconstruction of references such as EMA13 and previous 1H/4H highs.

It does **not** contain a complete detection-time structural invalidation + target ladder. Target Intelligence V2.1 data currently persisted in the paper/accepted-generation path is not automatically joined because that could mix generations and introduce lookahead.

Therefore V1 accepts an optional exact-detection causal geometry provider. If no exact provider exists for a detection:

- the episode/candidate may still be recorded;
- the plan attempt is persisted;
- `entry_plan_state=EVIDENCE_MISSING`;
- the episode does not freeze that incomplete plan as executable shadow geometry;
- a later compatible generation may create a complete replacement candidate when valid causal geometry exists.

## Activation and no-backfill contract

On the first invocation the runner writes:

- `activation.json`
- `latest_summary.json`

with `status=ACTIVATED_NO_BACKFILL`.

No registration whose detection timestamp is at or before `activation_watermark_at` is admitted to the planner cohort. Historical fixtures remain research references only and cannot be silently converted into forward evidence.

## Runtime output

Default output root:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_planner_persistent_episode_shadow_v1`

Subdirectories/files:

- `activation.json`
- `latest_summary.json`
- `episodes/EP-*.json`
- `plan_attempts/*.json`
- `plans/EPL-*.json` (complete frozen plans only)
- `outcomes/EPL-*.json`

## Forward observation semantics

Only `current_price` and its observation timestamp (`last_settled_at` / equivalent) are passed to the fill state machine. MFE/MAE and hit fields from Early Entry `current/` records are not used for selection or fill determination.

Detection MFE/MAE may be attached after selection for paired reporting only.

## Safety contract

Always false/no:

- `production_mutation`
- `strategy_mutation`
- `ready_mutation`
- `telegram_mutation`
- `paper_mutation`
- `live_order_change`
- `market_fetch`
- `selection_uses_outcome`
- `historical_backfill`

The shadow can be promoted only after forward evidence demonstrates useful entry timing and persistence behavior without lookahead or cohort contamination.
