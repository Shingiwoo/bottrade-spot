# SPOT V4 READY Delivery Queue + Episode-Aware Entry Latency Forensic V1

## Scope

This change addresses one confirmed operational loss mode and one measurement defect without changing trading qualification policy.

### P0 — READY / stage Telegram delivery loss

The live rearm engine persists `latest_states.json` after producing stage-change events. RC1.1 previously passed the current event list to `telegram_presentation.deliver_stage_events()`, which sliced the list by `SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE` before delivery. Events outside that slice were not persisted as pending work. Because unchanged states do not emit another stage-change event on the next cycle, an overflow event could disappear permanently.

The same problem existed when Telegram delivery was disabled for a cycle, and a `DEBOUNCED` result was not safe to consume because the high-mover upsert path records pending material but has no independent timer that later flushes it.

`SPOT_V4_TELEGRAM_LOSSLESS_STAGE_QUEUE_V1` changes the RC1.1 delivery path only:

1. persist every actionable `V4_WATCH`, `V4_ARMED`, and `V4_SHADOW_READY` event before applying the per-cycle budget;
2. snapshot the point-in-time observation used for rendering;
3. prioritize `V4_SHADOW_READY`, then `V4_ARMED`, then `V4_WATCH`;
4. supersede stale undelivered early-family state for the same symbol when a newer early state or READY arrives;
5. consume an item only on `SENT`, `EDITED`, or `DEDUPLICATED`;
6. retain `ERROR` and `DEBOUNCED` for retry;
7. retain pending events while Telegram is disabled;
8. expose queue counts in the paper stream Telegram result.

The queue lives inside the existing runtime-local `paper/telegram_delivery_v4.json` state under `pending_stage_events_v1`. No Telegram credentials or message identifiers are copied into research artifacts.

## Safety invariants

The hotfix does **not** change:

- RC1 strategy version (`4.0.0-rc1-paper`);
- READY qualification math;
- room minimum (kept at 4%);
- risk policy;
- SMC policy;
- anti-chase policy;
- persistent-acceptance math;
- candidate freshness threshold;
- paper ledger semantics;
- live-order eligibility.

The active wrapper remains `4.0.0-rc1.1-paper`; only its stage-delivery implementation is redirected to the lossless queue.

## P1 — episode-aware entry latency forensic

The first ad-hoc forensic joined historical topic/state evidence mostly by symbol. That is invalid when a symbol has multiple high-mover episodes. It produced impossible negative detection-to-READY durations for symbols such as BANANA and GENIUS.

`spot_v4_entry_latency_episode_forensic_v1.py` uses causal episode ownership:

- tracker rows are partitioned by `symbol + first_discovered_at` into the same minute-based episode identity used by the Telegram presentation contract;
- Telegram delivery joins by `material.episode_id`;
- internal stage events join by `trigger_at`, falling back to `observed_at`, only when the timestamp lies inside the episode window;
- stage events that cannot be causally assigned are reported as unmatched;
- negative detection-to-READY durations are rejected and never summarized;
- READY entry slippage is computed only for same-episode detection/READY pairs;
- `V4_READY_STALE_NOT_FROZEN` events report acceptance age but do not change the 12-minute freshness threshold;
- internal READY episodes without a delivered SIAP ENTRY topic are reported explicitly;
- the lossless delivery backlog and pending READY count are reported when the hotfix is active.

## Required validation before runtime deployment

1. exact branch SHA and clean detached worktree;
2. research/production diff restricted to the queue module, RC1.1 wrapper, tests, forensic script and this document;
3. `py_compile` on changed Python files;
4. targeted queue + presentation + RC1.1 + live-rearm + forensic tests;
5. full regression suite;
6. mocked queue stress test with more stage changes than the per-cycle cap;
7. read-only episode forensic against the active RC1.1 runtime;
8. forward/historical replay service status unchanged;
9. no FAIR reset and no active runtime mutation during validation.

Only after those gates pass should the two runtime files (`telegram_delivery_queue.py` and `spot_v4_paper_rearm_rc1_1.py`) be cut over, with backup and an immediate one-cycle verification.
