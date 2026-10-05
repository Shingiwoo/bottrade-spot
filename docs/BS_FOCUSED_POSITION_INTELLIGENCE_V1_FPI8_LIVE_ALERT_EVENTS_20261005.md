# BOTTRADE-SPOT — FPI-8 Focused Events → Live Alert

Date: **2026-10-05**
Change ID: **SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT_V1**
Scope: **Focused Position SHADOW event projection into existing Web Live Alert only**

## Objective

FPI-8 projects only material Focused Position state transitions into the existing **Live Alert / Signal Notifications** surface. This is presentation union only; it does not create Canonical Signal, Signal Dev, READY authority, Telegram delivery, BE instruction, or exchange execution.

## Material event taxonomy

- `SECOND_IGNITION_ACTIVE` → `SECOND IGNITION`
- `PROFIT_PROTECTION` → `PROTECT`
- `HOLD_DEGRADED` / `EXIT_WARNING` family → `EXIT WARN`
- `INVALID` → `EXIT`
- `DATA_STALE`, or a stale compact observer snapshot → `DATA STALE`

All projected rows carry the exact badge `FOCUSED POSITION · MANUAL`. They must not be labelled Canonical Signal.

## Transition semantics

- First observation is baseline-only and emits no event.
- Repeated cycles in the same material family do not emit duplicates.
- `HOLD_DEGRADED -> EXIT_WARNING` stays one `EXIT WARN` family.
- Leaving a material state and later re-entering it can emit a new event.
- Event history is bounded to 100 rows.
- Observer-snapshot staleness may synthesize a stable UI-only `DATA STALE` row.

This prevents deployment from generating false alerts for a state that was already active before FPI-8.

## Runtime flow

Existing FPI 60s Web observer → compact SHADOW snapshot → material-transition projector → bounded `live_alert_events.json` → existing `/api/v2/custom-signal/feed` presentation union → Live Alert UI.

No new systemd timer, scheduler, market collector, or browser Binance connection is introduced.

## UI contract

- Source/badge: `FOCUSED POSITION · MANUAL`
- Telegram column: `UI ONLY`
- Event labels: `SECOND IGNITION`, `PROTECT`, `EXIT WARN`, `EXIT`, `DATA STALE`
- Detail exposes Focused Position id, previous/current state, SHADOW UI state, confidence, return/MFE/MAE, summary and reason codes.
- Existing Live Alert refresh loop is reused.

## Authority and safety invariants

- `SHADOW_ONLY=YES`
- `AUTOMATIC_PROMOTION=NO`
- `DECISION_AUTHORITY=NONE_CANONICAL`
- `EXECUTION_EFFECT=NONE`
- `CANONICAL_SIGNAL=NO`
- `SIGNAL_DEV_SIGNAL=NO`
- `TELEGRAM_DELIVERY=NO`
- `BROWSER_BINANCE_CONNECTIONS=0`
- `READY_MUTATION=NO`
- `PAPER_MUTATION=NO`
- `CANONICAL_TELEGRAM_MUTATION=NO`
- `BE_MUTATION=NO`
- `LIVE_ORDER_CHANGE=NO`

The existing Custom Signal feed retains top-level `decision_authority=NONE`, `execution_effect=NONE`, and `signal_dev_mixed=false`; FPI events are only unioned into presentation rows.

## SOP alignment

Aligned with `SOP-ANALISIS-CRYPTO-v2.1.md`: healthy pullback alone is not an exit; second ignition/protection/exit remain outputs of the existing multi-evidence FPI SHADOW state engine. FPI-8 adds no single-indicator exit rule.

## Binance boundary

Latest Binance developer documentation was rechecked before this change. FPI-8 does not add or modify an exchange API request, WebSocket stream, order endpoint, authentication path, or browser-side Binance connection; existing backend FPI evidence is reused.

## Source validation contract

- Python compile and JS syntax must pass.
- FPI-8 material transition and endpoint-union tests must pass.
- FPI-6B / FPI-7 regression must pass.
- Documentation Sync and Canonical Governance must pass.
- Exact-SHA deploy helper syntax and preflight must pass.

At baseline `4beceb8047cd1ea551ae12305821a82a2cad4e51`, five unrelated stale assertions already fail: one expects Custom Signal feed schema `1.1.0` while main emits `1.2.0`; four expect older asset cache-busters. The same five failures reproduce on a clean detached baseline and are not FPI-8 regressions.

## Deployment

Deploy only an exact merged current-main SHA with `deploy/fpi8_focused_events_live_alert/cutover.sh`. The helper verifies stage/release/runtime parity, first observer cycle, baseline event-store safety, Live Alert union metadata, all safety boundaries, and performs automatic runtime plus event-store rollback on failure.

## Deferred

Focused Position Telegram delivery and automatic BE/exchange execution remain outside FPI V1.

## Deploy provenance guard V2 — 2026-10-05

Two initial FPI-8 cutover attempts stopped before runtime mutation because unrelated `main` activity advanced the branch between merge and operator execution:

- deploy SHA `2ff6930417013314c9a0cbc787e4a415b9ee6d19` was superseded by A2 research work;
- deploy SHA `c9fa4b224c8fd52da2a0dcc645d54afa3710afd9` was superseded by A2 documentation closeout.

In both cases `SOURCE_NOT_CURRENT_MAIN` fired before presentation release creation/cutover. Production remained at FPI-7 SHA `896042be666256096234769a5b7615f75bbe8331`; `live_alert_events.json` remained absent.

FPI-8 cutover provenance V2 preserves exact-SHA deployment while removing this false block. The deployment SHA is accepted only when:

1. it is an ancestor of current `origin/main`;
2. the complete `spot_v4_web` Git tree is identical between deploy SHA and current main;
3. `deploy/fpi8_focused_events_live_alert/cutover.sh` is identical;
4. `deploy/fpi8_focused_events_live_alert/provenance_guard.py` is identical;
5. the local cutover/helper files still hash exactly to the requested deploy SHA.

If the requested SHA equals current main, it passes directly as `SOURCE_MAIN_RELATION=EXACT_CURRENT_MAIN`. If main advanced only outside deployment scope, it passes as `SOURCE_MAIN_RELATION=ANCESTOR_DEPLOY_SCOPE_IDENTICAL`. Any runtime/deploy-scope divergence fails closed.

This remains consistent with the repository Git-first invariant: production is activated from an immutable reviewed exact SHA with runtime parity and receipt. It does not permit deployment from an unmerged/divergent SHA.
