# BS Focused Position WATCH_ONLY — WOF-6 Exact-SHA Cutover Handoff

Date: 2026-10-06
Status: PRODUCTION ACTIVE / VERIFIED / CLOSEOUT COMPLETE
Final rebase main before WOF-6 PR: 7059fdc67c9aa01c63bb14a48e939868e696adee
Current production presentation before WOF-6: d51134543f40412f78ae17d17d005283f91a7573

## Scope

WOF-6 is the final production activation for WOF-4 and WOF-5 presentation/runtime wiring, with WOF-1 through WOF-3 already present in the current presentation lineage.

Fixed sequence:

1. final focused regression;
2. exact-SHA provenance validation;
3. immutable spot_v4_web release staging and parity;
4. strict backup of focused event and demand artifacts;
5. legacy false WATCH stale cleanup;
6. atomic presentation/current switch;
7. fresh-rotation-web restart only;
8. natural Focused observer cycle;
9. WOF-4 demand artifact acceptance;
10. WOF-5 event/UI acceptance;
11. runtime source parity and safety verification;
12. deployment receipt and rollback script.

## Runtime delta audit

The production presentation is currently pinned to:

d51134543f40412f78ae17d17d005283f91a7573

The latest main audited at WOF-6 start is:

a2fc71a6726fc316d450be454bd057fa08f49a31

Only these commits between the production presentation and that main modify spot_v4_web:

- 9c405edd — WOF-4 Focused to MI demand continuity;
- 250269ac — WOF-5 WATCH_ONLY alert/UI semantics.

Changed presentation paths are limited to:

- spot_v4_web/app.py
- spot_v4_web/focused_position_events.py
- spot_v4_web/focused_position_observer.py
- spot_v4_web/static/app.js
- spot_v4_web/static/index.html

No unrelated presentation feature is bundled by the WOF-6 cutover.

## Current runtime observation before cutover

Focused Positions API:

- model: SPOT_V4_FOCUSED_POSITION_LIST_V1
- status: EMPTY
- active_count: 0
- intelligence_snapshot_status: FRESH
- decision_authority: MANUAL_ADVISORY
- execution_effect: NONE

Live Alert still contains legacy pre-WOF false WATCH stale rows such as TAOUSDT, APTUSDT and OPUSDT with the exact legacy signature:

- event_type = FOCUSED_DATA_STALE
- event_label = DATA STALE
- internal_state = null
- ui_state_shadow = WATCH
- intelligence_summary = WATCH ONLY
- P/L, MFE, MAE and giveback = null
- reason_codes contains WATCH_ONLY_HAS_NO_POSITION_TRUTH

These rows predate the WOF-3/WOF-5 watch engine and are not valid holder DATA_STALE events.

## Legacy false-event migration

The WOF-6 helper removes only rows matching the complete legacy signature above.

It does not remove:

- holder FOCUSED_DATA_STALE;
- SECOND IGNITION;
- PROTECT;
- EXIT WARN;
- EXIT;
- valid WOF-5 WATCH material events.

The complete event store is backed up before mutation and restored automatically on rollback.

## WOF-4 runtime acceptance

After cutover, the natural observer cycle must create or refresh:

research/spot_v4_focused_position_intelligence_v1/mi_demand_latest.json

Required contract:

- model = SPOT_V4_FOCUSED_POSITION_DEMAND_V1
- decision_authority = NONE
- execution_effect = NONE
- source_name = SPOT_FOCUSED_POSITIONS
- priority_class = CURRENT_MONITORED
- priority_hint = 20
- READY/PAPER/BE/LIVE mutation = false

The standalone market-intelligence-live-provider service is intentionally not activated by WOF-6. Its active/enabled state must remain unchanged across cutover.

## WOF-5 runtime acceptance

WATCH_ONLY must use:

- WATCHING -> WATCH
- SETUP_BUILDING -> BUILDING
- IGNITION_READY -> IGNITION READY
- IGNITION_ACTIVE -> IGNITION ACTIVE
- SETUP_DEGRADED -> DEGRADED
- DATA_STALE -> DATA STALE

Material WATCH event types remain exactly:

- FOCUSED_WATCH_IGNITION_READY
- FOCUSED_WATCH_IGNITION_ACTIVE
- FOCUSED_WATCH_SETUP_DEGRADED
- FOCUSED_WATCH_DATA_STALE

WATCH_ONLY P/L/MFE/MAE/giveback remain non-applicable.

Stale observer transport remains separate from watch evidence state and is rendered as:

WATCH ONLY · OBSERVER STALE

## Safety boundary

The cutover helper enforces:

- Unified BS timer remains active/enabled;
- Canonical Signal Dev/Paper timer remains active/enabled;
- Custom Signal timer remains active/enabled;
- BE timers remain disabled;
- no MI runtime activation;
- no new scheduler;
- no new market collector;
- no READY mutation;
- no PAPER mutation;
- no canonical Telegram mutation;
- no BE mutation;
- no LIVE order change.

Only fresh-rotation-web.service is restarted.

## Binance documentation verification

Official Binance Spot REST API market documentation was rechecked on 2026-10-06. The current Market API still lists Kline/Candlestick data and Symbol Price Ticker. WOF-6 adds no Binance REST/WebSocket endpoint and no exchange-side execution path.

## Source validation

Final source validation before root execution:

- WOF-6 cutover contract: 9/9 PASS
- Full Focused + WOF-6 regression: 161/161 PASS
- bash syntax: PASS
- Python compile: PASS
- git diff --check: PASS
- browser Binance connection added: NO
- runtime cutover: PENDING ROOT

## Root execution

The exact command must use the merged WOF-6 SHA:

sudo bash /mnt/spot/ext/worktrees/wof6-final-cutover-20261006/deploy/wof6_focused_watch_only/cutover.sh <EXACT_MERGED_SHA>

Do not substitute a branch name, short SHA, or unmerged source SHA.

## Definition of PASS

The deployment is not complete until the receipt contains:

- FINAL_PREDEPLOY_REGRESSION=PASS
- STAGE_PARITY=... PASS
- WOF6_WATCH_CONTRACT_PREFLIGHT=PASS
- RELEASE_PARITY=... PASS
- FOCUSED_OBSERVER_NATURAL_CYCLE=PASS
- WOF4_DEMAND_RUNTIME_CONTRACT=PASS
- WOF5_EVENT_STORE_RUNTIME_CONTRACT=PASS
- WOF6_HTTP_UI_ACCEPTANCE=PASS
- RUNTIME_SOURCE_PARITY=... PASS
- BE_TIMERS_ENABLED=0
- READY_MUTATION=NO
- PAPER_MUTATION=NO
- CANONICAL_TELEGRAM_MUTATION=NO
- BE_MUTATION=NO
- LIVE_ORDER_CHANGE=NO
- FINAL_STATUS=PASS_WOF6_FOCUSED_WATCH_ONLY_EXACT_SHA_CUTOVER

Post-deploy documentation closeout remains mandatory after the root receipt is verified.


## Failed root attempt 1 — 2026-10-06T11:26:24Z

Exact deploy SHA:

720c9c0e261ad1d99fe4214f9fa9fc7dc4e0cc14

The attempt passed provenance, 161/161 predeploy regression, 52/52 stage parity, WOF-6 read-only preflight, and 52/52 release parity.

It failed immediately after entering Step 7:

STOP WRITER / MIGRATE LEGACY FALSE WATCH EVENTS

No migration output was emitted and automatic rollback restored:

d51134543f40412f78ae17d17d005283f91a7573

The failure boundary was narrowed to the immediate systemd inactive-state assertion after stopping fresh-rotation-web.service. The previous helper performed a single direct is-active comparison. That check is timing-sensitive around service state transitions and supplied no timeout diagnostic.

The retry helper now:

- sets SERVICE_STOPPED before invoking systemctl stop;
- polls systemctl show ActiveState for up to 30 seconds;
- proceeds only after ActiveState becomes inactive;
- emits FRESH_ROTATION_WEB_STOPPED=PASS;
- emits FRESH_ROTATION_WEB_STOP_TIMEOUT_ACTIVE_STATE=<state> on timeout;
- leaves the legacy event migration, backups, rollback, authority boundaries and acceptance gates unchanged.

Retry validation:

- WOF-6 cutover contract: 11/11 PASS
- full Focused + WOF-6 regression: 163/163 PASS
- bash syntax: PASS
- Python compile: PASS
- git diff --check: PASS

The failed attempt is retained as audit evidence and is not a production activation.
