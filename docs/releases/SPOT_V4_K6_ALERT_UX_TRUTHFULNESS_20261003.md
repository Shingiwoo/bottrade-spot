# Spot V4 — K6 Alert UX Truthfulness

Status: **PRODUCTION RUNTIME CUTOVER PASS**  
Date: **2026-10-03**

## Objective

Make P7 alert presentation reflect the actual production architecture:

```text
P7 server evaluator = durable truth
Web = presentation / optional browser notification
Telegram = event-only delivery
ARMED = no Telegram send
```

K6 does not create a new evaluator, scheduler, timer, Telegram topic, or trade authority.

## Server feed truth

The existing `spot-v4-custom-signal-v1` tracker now keeps ARMED notification alerts
visible in `latest_feed.json` before their first trigger.

Feed schema advances to `1.2.0` and exposes:

```text
last_eval_result
last_eval_at
telegram.action
source

delivery_contract
├─ server_evaluated = true
├─ web_feed_delivery = true
├─ telegram_event_only = true
└─ armed_telegram_send = false
```

This allows the UI to show a durable server-evaluation state instead of implying
that an alert only exists in browser local storage.

## Live Monitor

The Live alert table now separates:

```text
SERVER EVAL
WEB
TELEGRAM
```

Examples:

```text
WAIT_BLOCKER_CLEAR | VISIBLE | EVENT ONLY · WAIT
BLOCKER_CLEARED    | VISIBLE | SENT
```

ARMED server alerts are visible even when `trigger_count = 0`.

The top event banner remains reserved for actual triggered/signal events; merely
arming an alert does not create a fake event banner.

K5 Primary-4 alert buttons are rehydrated from the server feed. A page refresh can
therefore restore `SERVER ARMED` from durable P7 state rather than relying only
on the in-memory browser map.

## Candidate Workspace wording

Stale wording was replaced:

```text
P7 · BROWSER LOCAL ALERTS
        ↓
P7 · SERVER EVALUATED ALERTS

BROWSER LOCAL STORAGE
        ↓
LOCAL UI CACHE · SERVER MIRROR
```

The workspace now states explicitly:

- browser state is UI cache;
- P7 server is the durable evaluator;
- Web Notification is optional browser delivery;
- Telegram is sent only after an actual trigger event;
- none of these surfaces create BS or BE authority.

## Validation

```text
NODE_CHECK=PASS
PY_COMPILE=PASS
K1-K6_FOCUSED_ASSERTIONS=40/40_PASS
ARMED_SERVER_FEED_VISIBLE=PASS
DELIVERY_CONTRACT=PASS
ARMED_TELEGRAM_SEND=NO
SERVER_FEED_REHYDRATION=PASS
STALE_BROWSER_LOCAL_WORDING_REMOVED=PASS
```

## Safety

```text
SECOND_ALERT_ENGINE=NO
NEW_TIMER=NO
NEW_SCHEDULER=NO
NEW_TELEGRAM_TOPIC=NO
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

This completes K6. K8 production acceptance remains the final closeout gate for
the K1–K6 implementation sequence.

## Production runtime acceptance

```text
DEPLOY_SHA=ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
OLD_PRESENTATION=edeb7b543bff13f6ac56672bb99abd8d4459b7ea
OLD_CUSTOM_SIGNAL=edeb7b543bff13f6ac56672bb99abd8d4459b7ea
CURRENT_PRESENTATION=ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
CURRENT_CUSTOM_SIGNAL=ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
WEB_RELEASE_HASH_PARITY=40/40_PASS
CUSTOM_SIGNAL_HASH_PARITY=2/2_PASS
HTTP_INDEX=200
HTTP_K6_APP_JS=200
K6_STATIC_RUNTIME=PASS
HTTP_LIVE_ROOT=200
POSTDEPLOY_ROWS=88
POSTDEPLOY_SELECTED=4
POSTDEPLOY_OMITTED_WITHOUT_REASON=0
K6_RECONCILIATION_ONLY=PASS
K6_EXACT_IDENTITY=PASS
K6_TRACKER_EVALUATION=WAIT_BLOCKER_CLEAR
K6_ARMED_SERVER_FEED_VISIBLE=PASS
K6_DELIVERY_CONTRACT=PASS
K6_TELEGRAM_ARM_SEND=NO
K6_LIVE_FEED_SCHEMA=1.2.0
K6_LIVE_DELIVERY_CONTRACT=PASS
CUSTOM_SIGNAL_TIMER=active
CUSTOM_SIGNAL_TIMER_RESTART=NO
NEW_TIMER=NO
NEW_SCHEDULER=NO
NEW_ALERT_ENGINE=NO
NEW_TELEGRAM_TOPIC=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_K6_ALERT_UX_RUNTIME_CUTOVER
```

Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_K6_ALERT_UX-ceaf74ab-20261003T221023Z/deploy.receipt.txt`.

Post-cutover verification on 2026-10-04 confirmed both runtime symlinks still point
to the exact K6 merge SHA, Live and Custom Signal feed return HTTP 200, feed schema
remains 1.2.0, the delivery contract remains server-evaluated/Web-visible/
Telegram-event-only, and Primary-4 omission guard remains zero.


## Candidate Workspace active-list pruning — 2026-10-04

The Candidate Workspace alert list is an **active queue**, not a history store.

~~~text
ARMED waiting alert -> visible
repeat simple alert after trigger -> remains visible while server state remains active
one-shot TRIGGERED -> removed from local active cache
CUSTOM_PLAN after first trigger -> removed from local active cache; lifecycle moves to Live/Telegram
CANCELLED -> removed after server CANCEL is queued successfully
EXPIRED -> removed automatically
INVALID / TARGETS_REACHED -> never accumulate in the local waiting list; server evidence remains durable
~~~

Local cleanup does not delete server evidence. The P7 server evaluator remains authoritative and Telegram remains event-only. A cancel that fails to synchronize is restored to ARMED locally with `CANCEL_SYNC_FAILED` so the UI does not falsely imply cancellation.


## Candidate Active Alert Queue production closeout — 2026-10-04

~~~text
FINAL_STATUS = PASS_P7_ACTIVE_ALERT_PRUNE_CUTOVER
DEPLOY_SHA = 7f8f5db762dcd6085da2e088f60a20db55269093
PREVIOUS_PRESENTATION = ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
CURRENT_PRESENTATION = 7f8f5db762dcd6085da2e088f60a20db55269093
ACTIVE_ALERTS_ONLY = YES
EXPIRED_LOCAL_CACHE = PRUNED
CANCELLED_LOCAL_CACHE = PRUNED_AFTER_SERVER_ACK
ONE_SHOT_TRIGGERED_LOCAL_CACHE = PRUNED
CUSTOM_PLAN_AFTER_TRIGGER_LOCAL_CACHE = PRUNED
SERVER_EVIDENCE_DELETE = NO
TELEGRAM_EVENT_ONLY = PRESERVED
Custom Signal timer = active + enabled
Tracker Result = success
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent post-cutover verification confirmed Live, health, Account UI/API, Candidate Workspace, and Custom Signal feed all return HTTP 200. Runtime UI markers and source parity for `candidate-workspace.js` and `candidate.html` passed. The runtime active-queue predicate passed 7/7 semantic fixtures.

The first cutover attempt failed safely because the deploy diff guard compared Python runtime bytecode under `__pycache__`. Rollback restored the previous presentation successfully. The retry guard was corrected to ignore `__pycache__`, `.pyc`, and `.pyo` artefacts while remaining fail-closed on source changes; only the two intended Candidate Workspace source files changed.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_ACTIVE_ALERT_PRUNE-7f8f5db7-20261003T225943Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-active-alert-prune-20261003T225943.815729Z-1421546
canonical/frix log sha256 = 6eb4f342b5ae302c435af97da3b66e53985258df92712153dc541b3c708f225f
~~~


## K6 vs Custom presentation distinction — 2026-10-04

Live Monitor continues to use the same P7 server feed and unchanged evaluator semantics. The presentation now makes alert ownership explicit without splitting the system:

~~~text
K6      = BS_CONDITION / LIVE_FUNNEL_ONE_CLICK_ALERT
CUSTOM  = Candidate Workspace manual alert / CUSTOM_PLAN / PRICE / MOVE / BS_ENTRY
~~~

The Live table exposes this as `Source / Type`, and the detail modal includes a `Source` field. K6 ARMED rows remain visible while valid; no trigger, expiry, Telegram, BS, READY, BE, or execution behavior changes.

The detail dialog also has a single scroll owner: the outer `dialog` clips overflow and the inner detail shell owns vertical scrolling. This removes the nested double-scroll presentation bug.


## K6 / Custom distinction production closeout — 2026-10-04

~~~text
FINAL_STATUS = PASS_P7_K6_CUSTOM_LABEL_CUTOVER
DEPLOY_SHA = fb37efdd8f70f3461e4ffdb475cbced0371eea9c
PREVIOUS_PRESENTATION = 7f8f5db762dcd6085da2e088f60a20db55269093
CURRENT_PRESENTATION = fb37efdd8f70f3461e4ffdb475cbced0371eea9c
K6_CUSTOM_DISTINCTION = YES
K6_ARMED_VISIBILITY = PRESERVED
CUSTOM_LIFECYCLE = PRESERVED
MODAL_SCROLL_OWNER = INNER_SHELL_ONLY
EVALUATOR_CHANGE = NO
TRIGGER_CHANGE = NO
EXPIRY_CHANGE = NO
TELEGRAM_CHANGE = NO
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent production verification confirmed HTTP 200 for Live, health, Account UI/API, Custom Signal feed, and Candidate Workspace. Runtime source parity passed for `index.html`, `app.js`, and `app.css`. The Live feed classified the current sample as:

~~~text
CS#000011 ARKUSDT  -> K6     / BS_CONDITION / ARMED
CS#000008 ADXUSDT  -> CUSTOM / CUSTOM_PLAN  / TP1_HIT
CS#000007 STXUSDT  -> CUSTOM / CUSTOM_PLAN  / TP1_HIT
~~~

The detail modal now exposes `Source = K6|CUSTOM` and uses one vertical scroll owner only; the outer dialog clips overflow while the inner shell scrolls.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_K6_CUSTOM_LABEL-fb37efdd-20261003T233043Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-k6-custom-label-20261003T233043.724324Z-1433439
canonical/frix log sha256 = d2a3dde6badd42e75660b2d14c5014f82054a86dcc65a8048a6c74fbbda697ad
~~~


## K6 identity supersession + compact Live table — 2026-10-04

A K6 blocker alert is bound to an exact `opportunity_id`. If that exact identity becomes stale/missing while a fresh current reconciliation for the same symbol exists with a different non-empty opportunity id, the old K6 alert is terminalized as:

~~~text
state = SUPERSEDED
tracker_state = OPPORTUNITY_IDENTITY_SUPERSEDED
last_eval_result = OPPORTUNITY_IDENTITY_SUPERSEDED
superseded_by_opportunity_id = <current fresh opportunity>
~~~

This is not a trading INVALID signal. It is an identity/lifecycle terminal state. The old row leaves the active Live feed while durable evidence remains on disk. A pre-trigger supersession sends no Telegram. If a real trigger message already exists, the existing message may be edited to reflect the terminal state; a missing prior Telegram mapping never causes a new supersession-only send.

The Live table is reduced to six operator-facing columns:

~~~text
Alert | Coin | State | Server Eval | Telegram | Update
~~~

Long rule/blocker detail remains available in the click-through modal. The Live event banner now describes the last actual event rather than combining a previous trigger rule with a current re-armed state. K6 modal detail includes exact opportunity/blocker/next evidence.


## K6 superseded identity + compact Live production closeout — 2026-10-04

~~~text
FINAL_STATUS = PASS_P7_K6_SUPERSEDED_COMPACT_LIVE_CUTOVER
DEPLOY_SHA = 1275ae8355685e323587f45508fb8a345393a3c1
PREVIOUS_PRESENTATION = fb37efdd8f70f3461e4ffdb475cbced0371eea9c
CURRENT_PRESENTATION = 1275ae8355685e323587f45508fb8a345393a3c1
PREVIOUS_CUSTOM_SIGNAL = ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
CURRENT_CUSTOM_SIGNAL = 1275ae8355685e323587f45508fb8a345393a3c1
K6_SUPERSEDED_TERMINAL = YES
ARK_CS000011_ACTIVE_FEED = NO
COMPACT_LIVE_COLUMNS = 6
LONG_RULE_IN_TABLE = NO
BANNER_LAST_EVENT_SEMANTICS = YES
SERVER_EVIDENCE_DELETE = NO
TELEGRAM_SUPERSESSION_NEW_SEND = NO
Custom Signal timer = active + enabled
Tracker Result = success
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent production verification confirmed HTTP 200 for Live, health, Account UI/API, Custom Signal feed, and Candidate Workspace. Runtime source parity passed 5/5 for the three presentation files and two Custom Signal files.

ARKUSDT `CS#000011` transitioned from its old repeated exact identity to a terminal identity-lifecycle state:

~~~text
state = SUPERSEDED
tracker_state = OPPORTUNITY_IDENTITY_SUPERSEDED
last_eval_result = OPPORTUNITY_IDENTITY_SUPERSEDED
superseded_by_opportunity_id = UO-1dfefd3fd97646dfa620
~~~

The old K6 row is no longer present in the active Live feed. Durable evidence remains on disk; this is not a trading INVALID decision and does not mutate Canonical READY, PAPER, BE, or LIVE orders.

The Live alert table is now compact:

~~~text
Alert | Coin | State | Server Eval | Telegram | Update
~~~

Long rule text remains available only in the click-through detail modal. The top banner now summarizes the last actual event instead of combining a historical trigger rule with the current re-armed state.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_K6_SUPERSEDED-1275ae83-20261003T235125Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-k6-superseded-compact-live-20261003T235125.461344Z-1442942
canonical/frix log sha256 = 2f02716066ec36b4383ccc6757559d55b5f6b5e6c8504eaa19f0d8d839752629
~~~
