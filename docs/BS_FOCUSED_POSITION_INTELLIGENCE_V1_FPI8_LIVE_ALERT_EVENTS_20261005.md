# BOTTRADE-SPOT — FPI-8 Focused Events → Live Alert

Date: **2026-10-05**
Change ID: **SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT_V1**
Scope: **Focused Position SHADOW event projection into existing Web Live Alert only**

## Objective

FPI-8 projects only material Focused Position state transitions into the existing **Live Alert / Signal Notifications** surface. This is presentation union only; it does not create Canonical Signal, Signal Dev, READY authority, Telegram delivery, BE instruction, or exchange execution.

## Material event taxonomy

WOF-5 note (2026-10-06): the taxonomy below remains the ACTIVE_MANUAL_POSITION holder taxonomy. WATCH_ONLY uses its separate WOF-1/WOF-5 material-event vocabulary and no longer receives synthetic holder FOCUSED_DATA_STALE events from stale observer transport.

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

## Failed cutover 7316f845 — root cause and repair

The exact-SHA FPI-8 cutover at `7316f845df4e050b011a876c62bd57a639f37d51` passed provenance, safety, 47/47 stage parity, read-only FPI preflight, immutable release parity, atomic symlink cutover, and the first compact observer freshness check. It then rolled back with `FAILED_RC=1` before `focused-events.after.json` was created.

### Root cause

`focused_observe_once()` atomically writes `intelligence_latest.json` and returns. The observer thread then calls `record_material_events()`, which separately atomically writes `live_alert_events.json`. The cutover acceptance considered a fresh compact snapshot sufficient to immediately require the event store. Therefore the HTTP endpoint could report `FRESH` while the event projector was still completing its first write.

The original rollback sequence had a second race: it removed/restored `live_alert_events.json` before restarting the service. The still-running FPI-8 observer thread could recreate the file after cleanup. That occurred in this failed cutover: production returned to FPI-7, while a root-owned event-store residue remained.

FPI-7 runtime `896042be666256096234769a5b7615f75bbe8331` does not contain `focused_position_events.py`, does not import the event projector, and its JS does not contain `FOCUSED_POSITION_EVENT`; therefore that file is classified as failed-cutover residue, not valid FPI-7 production state.

### Repair

1. Acceptance now waits up to 30 seconds for a readable event projection with model `SPOT_V4_FOCUSED_POSITION_EVENT_PROJECTION_SHADOW_V1`, `shadow_only=true`, `decision_authority=NONE_CANONICAL`, and `execution_effect=NONE` before continuing.
2. Automatic rollback switches the presentation symlink, restarts the Web service to terminate the FPI-8 writer, and only then restores/removes event-store state.
3. The generated manual rollback script uses the same kill-writer-before-cleanup ordering.
4. If an event store exists while the active presentation has no FPI-8 event module, it is preserved in the deployment audit directory, classified as orphan residue, and removed before the new cutover.
5. First-cycle no-false-alert checks remain unchanged: when there is no valid prior FPI-8 event state, `event_count=0` and `new_event_count=0` are still required.

### Validation

Targeted regression including FPI-6/FPI-7/FPI-8 observer, event projection, provenance guard, and new cutover-race contracts: **47/47 PASS**. `bash -n` and `git diff --check` pass.


## Production closeout — 2026-10-05

FPI-8 is now **PRODUCTION_ACTIVE_VERIFIED**.

- exact runtime deploy SHA: `44369fef12d52da51b5fa26046e91b3d6cf751cb`;
- final cutover status: `PASS_FPI8_FOCUSED_EVENTS_LIVE_ALERT_EXACT_SHA_CUTOVER`;
- runtime source parity: 47/47 PASS;
- first event-store baseline: `event_count=0`, `new_event_count=0`;
- focused positions active at cutover: 2;
- Custom Signal / Live Alert schema remains 1.2.0;
- FPI event badge remains `FOCUSED POSITION · MANUAL`;
- Telegram delivery remains disabled;
- READY, PAPER, canonical Telegram, BE, and LIVE order behavior remain unchanged;
- BE timers remain disabled;
- browser static code adds no Binance WebSocket connection.

Independent post-cutover verification confirmed the exact runtime pointer, healthy Web service, fresh compact observer state, non-canonical Live Alert authority, static FPI-8 markers, deployment receipt, and rollback script.

Full closeout: `docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI8_PRODUCTION_CLOSEOUT_20261005.md`.

## Active-registry Live projection filter — 2026-10-07

Focused Position material-event history remains durable evidence, but the Live Alert surface must not project events belonging to a position that is no longer ACTIVE in the Focused Position registry.

Canonical presentation rule:

```text
focused event history
        ↓
current Focused Position registry
        ↓
focused_position_id ACTIVE?
        ├─ YES → eligible for Live Alert projection
        └─ NO  → suppress from Live; retain evidence on disk
```

The active-position registry is the presentation owner for this filter. Observer/intelligence snapshot freshness does not keep a stopped position visible.

`focused_live_alert_feed()` now accepts the active focused-position id set and reports:

```text
stored_event_count
event_count
inactive_event_suppressed_count
active_position_count
active_position_filter_status
```

If the active registry cannot be read, Focused Position event presentation fails closed (`ACTIVE_REGISTRY_UNAVAILABLE_FAIL_CLOSED`) while Custom Signal rows remain independently available. No historical event file is deleted or rewritten by the filter.

Production incident that motivated this guard: SAGAUSDT had already left Focused Positions, while 16 historical `FOCUSED POSITION · MANUAL` events were still being unioned into Live Alert. The correction suppresses those rows from Live without deleting SAGA event evidence.

Authority remains advisory-only:

```text
decision_authority = NONE
execution_effect = NONE
canonical READY mutation = NO
BE mutation = NO
LIVE order mutation = NO
```


## Production closeout — active-registry Live projection filter — 2026-10-07

~~~text
FINAL_STATUS = PASS_FPI_LIVE_ACTIVE_FILTER_CUTOVER
DEPLOY_SHA = d286801223f5b675e6860313fd2c7b71cc8a60ba
PREVIOUS_PRESENTATION = 11938a12ccb51c7bf0016b6d041530f945fd418e
CURRENT_PRESENTATION = d286801223f5b675e6860313fd2c7b71cc8a60ba
FOCUSED_LIVE_FILTER = ACTIVE_REGISTRY
INACTIVE_FOCUSED_EVENTS_VISIBLE = NO
FOCUSED_EVENT_HISTORY_DELETE = NO
REGISTRY_FAILURE_POLICY = FAIL_CLOSED_FOCUSED_ONLY
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent post-cutover verification confirmed:

~~~text
Focused active positions = 0
Focused Live rows = 0
Focused stored events = 17
Focused visible events = 0
Focused suppressed inactive events = 17
active_position_filter_status = ACTIVE_REGISTRY_FRESH
health HTTP = 200
focused positions API HTTP = 200
custom-signal/live feed HTTP = 200
source/runtime parity = 2/2 PASS
fresh-rotation-web = active
Custom Signal timer = active + enabled
~~~

The fix is presentation-only: historical Focused Position events remain durable evidence, while Live Alert now suppresses any event whose `focused_position_id` is no longer present in the current ACTIVE Focused Position registry.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_FPI_LIVE_ACTIVE_FILTER-d2868012-20261007T003936Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
fpi-live-active-position-filter-20261007T003936.611815Z-3125533
canonical/frix log sha256 = 207b21d03747a750dd60035128752de2f0da98f64e503681ed88c7c10ed927ae
~~~
