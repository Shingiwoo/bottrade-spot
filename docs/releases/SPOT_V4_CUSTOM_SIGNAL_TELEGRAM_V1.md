# Spot V4 — Custom Signal Telegram + Lifecycle V1

Status: **PRODUCTION ACTIVE / FINAL PASS**

Date: **2026-10-03**

Scope: **P7 ALERT-3**

## Operator requirement

All manual signals/alerts created in Candidate Workspace use the same Telegram BS group but a dedicated forum topic named **Custom Signal**.

Custom Signal state, outcome evaluation, and summary remain separate from Signal Dev.

Telegram is an **event-delivery channel**, not an alert-registration channel.

Creating or arming an alert produces no Telegram message. The first Telegram `sendMessage` occurs only after the server confirms the alert event:

~~~text
PRICE / MOVE / BS_ENTRY
ARMED -> no Telegram
TRIGGERED -> first sendMessage

CUSTOM_PLAN
ARMED -> no Telegram
OPEN -> first sendMessage
TP1 .. TP10 / INVALID / TARGETS_REACHED -> editMessageText on the same message

CANCELLED / EXPIRED before any trigger -> no Telegram
~~~

Legacy pre-trigger messages created by the earlier ARMED-on-create behavior are removed with `deleteMessage` when encountered, without changing the underlying lifecycle/audit record.

Live Monitor exposes recent Custom Signal notifications.

## Architecture

~~~text
Candidate Workspace
    |
    | PRICE / MOVE / BS_ENTRY / CUSTOM_PLAN
    v
POST /api/v2/custom-signal/manual-event
    |
    v
durable intake
research/spot_v4_custom_signal_v1/intake
    |
    v
spot-v4-custom-signal-v1.timer (60s)
    |
    +--> server-side condition evaluation
    +--> Custom Plan 1m TP/SL lifecycle
    +--> Telegram topic: Custom Signal
    +--> evaluation/latest.json
    +--> latest_feed.json
                |
                v
GET /api/v2/custom-signal/feed
                |
                v
Live Monitor · Custom Signal Notifications
~~~

The presentation service never receives the Telegram bot token. It only receives bounded write access to the dedicated intake directory.

## Telegram routing

The topic provisioner reuses only the Signal Dev chat_id.

It does not reuse the Signal Dev message_thread_id.

It creates a new forum topic:

~~~text
topic_name = Custom Signal
signal_dev_topic_reused = false
signal_dev_evaluation_mixed = false
~~~

Official Telegram Bot API contracts checked before implementation:

- createForumTopic
- sendMessage with message_thread_id
- editMessageText

A forum topic requires a forum supergroup and topic-management permission for the bot.

## Manual alert classes

All manual alert classes are enrolled:

~~~text
PRICE
MOVE
BS_ENTRY
CUSTOM_PLAN
~~~

Simple PRICE/MOVE/BS_ENTRY alerts are notification-only after trigger because they do not contain explicit TP/SL geometry.

CUSTOM_PLAN contains explicit user-supplied side, entry zone, conditions, invalidation, TP1..TP10 and expiry. Only Custom Plan enters full TP/SL lifecycle tracking.

No target or stop is synthesized for simple alerts.

## Durable evaluation

Before trigger the server evaluates manual alerts independently of the browser tab.

Custom Plan conditions supported:

~~~text
PRICE_IN_ZONE
PRICE_ABOVE
PRICE_BELOW
CANDLE_CLOSE_ABOVE
CANDLE_CLOSE_BELOW
MOVE_UP_PCT
MOVE_DOWN_PCT
HH_CONFIRMED
HL_CONFIRMED
LH_CONFIRMED
LL_CONFIRMED
BS_STATUS_IN
~~~

Existing BOTTRADE backend endpoints remain the source for market, BS-state, candle and presentation-structure evidence.

After Custom Plan trigger:

- fill price is the observed trigger price;
- lifecycle uses Binance Spot public 1m klines;
- LONG and SHORT are supported;
- only fully closed 1m bars are consumed;
- if TP and SL occur inside the same 1m bar, resolution is conservative SL-first;
- MFE/MAE are tracked.

The current Binance public market-data contract was rechecked before implementation; GET /api/v3/klines remains the kline source used by this evaluation tracker.

## Telegram message lifecycle

One Custom Signal episode owns one Telegram message.

First delivery:

~~~text
sendMessage
chat_id = same BS Telegram group
message_thread_id = Custom Signal topic
~~~

Material lifecycle update:

~~~text
editMessageText
same chat_id
same message_id
~~~

No separate lifecycle update message is created.

Presentation explicitly states:

~~~text
Sumber: Candidate Workspace · Manual Alert
Topic: Custom Signal
Evaluasi: TERPISAH dari Signal Dev
Decision Authority: NONE
Execution Effect: NONE
~~~

## Evaluation isolation

Custom Signal writes only under:

~~~text
research/spot_v4_custom_signal_v1/
~~~

including signals, telegram mapping, events, evaluation/latest.json, latest_feed.json and latest_summary.json.

Invariant:

~~~text
signal_dev_mixed = false
~~~

Signal Dev outcome rows are never imported into Custom Signal evaluation.

## Live Monitor

New panel:

~~~text
Custom Signal Notifications
~~~

It shows public id, symbol, alert type, lifecycle state, rule and update time.

The browser polls the read-only feed every 10 seconds. Material feed changes also use the existing in-page toast.

## Security and authority

~~~text
decision_authority = NONE
execution_effect = NONE
canonical_bs_mutation = false
canonical_signal_dev_mutation = false
be_mutation = false
live_order_change = false
~~~

Manual event POST is same-origin guarded and strictly validated.

Fresh Rotation web service receives only:

~~~text
ReadWritePaths=.../spot_v4_custom_signal_v1/intake
~~~

Telegram credentials stay in the tracker/root service environment and are never returned to the browser.

## Validation

~~~text
Focused Custom Signal tests = 10 PASS
P7 scoped regression = 94/94 PASS
candidate-workspace.js node --check = PASS
app.js node --check = PASS
Python py_compile = PASS
git diff --check = PASS
~~~

Synthetic lifecycle fixtures passed for LONG and SHORT TP progression and conservative same-bar SL-first.

Telegram fake-transport contract passed:

~~~text
first = sendMessage to Custom Signal thread
next lifecycle = editMessageText
message_id preserved
~~~

Isolated end-to-end preview:

~~~text
manual-event POST = PASS
durable tracker = PASS
Custom Signal live feed = PASS
signal_dev_mixed = NO
cross-origin POST = HTTP 403 PASS
Chromium Live panel = PASS
Candidate Workspace alert3 bundle = PASS
page runtime errors = 0
~~~

## Deployment artifacts

~~~text
scripts/spot_v4_custom_signal_tracker_v1.py
scripts/spot_v4_custom_signal_topic_setup_v1.py
deploy/spot-v4-custom-signal-v1.service
deploy/spot-v4-custom-signal-v1.timer
deploy/spot-v4-custom-signal-web-write.conf
~~~

Production cutover completed at exact SHA `c102f0e82dc90b5240a355f9240f2f1bd80648b6`.


## Production activation preparation — 2026-10-03

Root-required production cutover is prepared but **not yet claimed active**.

~~~text
ALERT3_SOURCE_COMMIT = 2996e9058ec81257058722b640a989a055a6fbfd
DEPLOY_SHA = c102f0e82dc90b5240a355f9240f2f1bd80648b6
PREDEPLOY_PRESENTATION = febf84d2f496ab49d75760943e415c13f5471cd4
critical source manifest = 11/11 PASS
Python py_compile = PASS
candidate-workspace.js node --check = PASS
app.js node --check = PASS
runtime custom-signal feed before cutover = HTTP 404
custom-signal systemd units before cutover = NOT FOUND
~~~

Prepared exact-SHA activation script:

~~~bash
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/scripts/activate_p7_alert3_c102f0e8.sh
~~~

The installer is fail-closed. It aborts if the production presentation has moved since preflight, preserves the current P6 Account UI/API, creates a separate **Custom Signal** forum topic, installs the 60-second tracker, verifies Signal Dev route isolation, and rolls the presentation back automatically if acceptance fails.

Do **not** change this release status to production-active until runtime verification proves:

~~~text
presentation/current = DEPLOY_SHA release
/api/v2/custom-signal/feed = HTTP 200
signal_dev_mixed = false
decision_authority = NONE
execution_effect = NONE
Custom Signal topic != Signal Dev topic
spot-v4-custom-signal-v1.timer = active + enabled
spot-v4-custom-signal-v1.service Result = success
/account = HTTP 200
/api/v2/account/performance = HTTP 200
~~~


## Production closeout — 2026-10-03

~~~text
FINAL_STATUS = PASS_P7_ALERT3_PRODUCTION_CUTOVER
DEPLOY_SHA = c102f0e82dc90b5240a355f9240f2f1bd80648b6
SOURCE_COMMIT_ALERT3 = 2996e9058ec81257058722b640a989a055a6fbfd
PREVIOUS_PRESENTATION = febf84d2f496ab49d75760943e415c13f5471cd4
CURRENT_PRESENTATION = c102f0e82dc90b5240a355f9240f2f1bd80648b6
Custom Signal timer = active + enabled
Custom Signal oneshot Result = success
Custom Signal feed = HTTP 200
Account UI = HTTP 200
Account API = HTTP 200
Candidate Workspace = HTTP 200
signal_dev_mixed = false
decision_authority = NONE
execution_effect = NONE
browser Binance connections = 0
live order change = NO
~~~

Production created a dedicated Telegram forum topic named **Custom Signal** in the same BS group without reusing the Signal Dev topic. The root cutover acceptance passed route isolation and preserved the Signal Dev route.

Independent post-cutover VPS verification confirmed:

~~~text
presentation/current exact SHA = PASS
custom_signal/current exact SHA = PASS
critical source/runtime parity = 8/8 PASS
spot-v4-custom-signal-v1.timer = active / enabled
tracker timer cadence = approximately 60 seconds
spot-v4-custom-signal-v1.service Result = success
service ActiveState after run = inactive (expected for Type=oneshot)
custom signal feed invariants = PASS
P6 Account surfaces preserved = PASS
BOTTRADE_SPOT_OPS_LOGGER status = PASS / rc=0
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_ALERT3-c102f0e8-20261003T040004Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-alert3-custom-signal-prod-20261003T040004.767787Z-1024315
canonical/frix log sha256 = a7212c6fd4d801ee7b9e0a68608c709d41e026ecde689964e58f44ac35e37669
~~~

P7 is now **COMPLETE**. Any future Custom Signal changes start as a new scoped phase; they must not mutate canonical BS/READY/PAPER/BE/LIVE authority by implication.


## Live Monitor triggered-alert semantics — 2026-10-03

The Live Monitor page remains the only operator page for alert-result visibility; no new page is introduced.

~~~text
ARMED = managed in Candidate Workspace, not promoted into Live notifications
TRIGGERED PRICE/MOVE = Live event labeled ALERT
TRIGGERED BS_ENTRY = Live event labeled SIGNAL · BS ENTRY
CUSTOM_PLAN OPEN/TP/INVALID/TARGETS_REACHED = Live event labeled SIGNAL · CUSTOM
CANCELLED / EXPIRED = not treated as executed Live notifications
~~~

Live Monitor renders a persistent latest-event banner plus a bounded triggered-event table. The browser polls the existing server feed; when the latest executed event changes, the page toast remains visible for 5 seconds. This is presentation-only and preserves `decision_authority=NONE`, `execution_effect=NONE`, Signal Dev isolation, and all canonical BS/BE boundaries.


## Live Monitor production closeout — 2026-10-03

~~~text
FINAL_STATUS = PASS_P7_LIVE_ALERT_UI_CUTOVER
DEPLOY_SHA = e4d65fdcb4b2c2bb4d031805bb4c331103978db5
PREVIOUS_PRESENTATION = c102f0e82dc90b5240a355f9240f2f1bd80648b6
CURRENT_PRESENTATION = e4d65fdcb4b2c2bb4d031805bb4c331103978db5
NO_NEW_PAGE = YES
ARMED_ON_LIVE = NO
PRICE/MOVE trigger = ALERT
BS_ENTRY trigger = SIGNAL_BS_ENTRY
CUSTOM_PLAN lifecycle = SIGNAL_CUSTOM
latest-event banner = enabled
in-page toast = 5 seconds
Custom Signal feed = HTTP 200
Account UI/API = HTTP 200
Custom Signal timer = active + enabled
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent post-cutover verification confirmed exact source/runtime parity for `index.html`, `app.js`, `app.css`, `app.py`, and `custom_signal_store.py`. The Live Monitor, health, Account UI/API, Candidate Workspace, and Custom Signal feed all returned HTTP 200. Current feed rows at verification time were two `ARMED` Custom Plans and one `CANCELLED` Custom Plan; all three are intentionally hidden from the Live triggered-event surface until an executable event state is reached.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_LIVE_ALERT-e4d65fdc-20261003T042259Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-live-alert-ui-20261003T042259.472393Z-1031914
canonical/frix log sha256 = ce1c65a785c0324cc200e4d37b4fed278445b901f3843cdf351daddf1702d4b0
~~~


## Live active-notification modal semantics — 2026-10-03

The existing Live Monitor remains the only alert-result page.

~~~text
initial ARMED = hidden
CANCELLED / EXPIRED = hidden
deleted from Candidate Workspace = hidden from Live feed
PRICE / MOVE / BS_ENTRY after trigger = active notification until deleted/cancelled where applicable
CUSTOM_PLAN OPEN / TPx = active signal notification
CUSTOM_PLAN INVALID / TARGETS_REACHED = terminal and not retained as active Live row
~~~

Candidate Workspace deletion now sends a bounded `DELETE` intake event. The tracker preserves the underlying lifecycle record and audit evidence, marks it `presentation_hidden=true`, and excludes it from the Live feed; deletion therefore does not silently terminate Custom Plan tracking.

Each Live notification row is clickable and opens an in-page modal with human-readable fields (not raw JSON): identity, status, rule, prices, timestamps, trigger count, and—when applicable—side, timeframe, entry zone, invalidation, TP progress, MFE/MAE, targets, note, and conditions.

Authority remains unchanged: `decision_authority=NONE`, `execution_effect=NONE`, no canonical BS/Signal Dev/BE/LIVE mutation.


## Live active-notification modal production closeout — 2026-10-03

~~~text
FINAL_STATUS = PASS_P7_LIVE_ACTIVE_MODAL_CUTOVER
DEPLOY_SHA = 2c310808c18d5b93e1951c4e8a464c2b961758ae
CURRENT_PRESENTATION = 2c310808c18d5b93e1951c4e8a464c2b961758ae
CURRENT_CUSTOM_SIGNAL = 2c310808c18d5b93e1951c4e8a464c2b961758ae
LIVE_ONLY_ACTIVE_NOTIFICATIONS = YES
CANCELLED_ON_LIVE = NO
EXPIRED_ON_LIVE = NO
DELETED_ON_LIVE = NO
DELETE_STOPS_TRACKING = NO
ROW_CLICK_DETAIL_MODAL = YES
DETAIL_RAW_JSON = NO
CUSTOM_SIGNAL_FEED_SCHEMA = 1.1.0
Custom Signal timer = active + enabled
tracker Result = success
Account UI/API = HTTP 200
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent post-cutover verification confirmed HTTP 200 for Live Monitor, health, Account UI/API, Candidate Workspace, and the Custom Signal feed. Runtime source parity passed for eight critical files across presentation and Custom Signal runtime.

At verification time the active-only feed was intentionally empty. Existing pre-trigger `ARMED` and terminal `CANCELLED` rows were excluded from the Live surface as designed. New active notifications will appear only after a trigger or an active Custom Plan lifecycle state is reached.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_LIVE_MODAL-2c310808-20261003T043614Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-live-active-modal-20261003T043615.005089Z-1036984
canonical/frix log sha256 = d9e5378b155f8157687c663552b430d963f58f990ca918d5ef3386bf0e3c9d6e
~~~


## Telegram event-only delivery correction — 2026-10-03

The prior production behavior incorrectly sent the first Telegram message when a manual alert was merely `ARMED`. This contradicted the operator requirement that Telegram notify an actual alert event.

Correct contract:

~~~text
registration/ARMED = durable server state only; no Telegram
pre-trigger CANCELLED/EXPIRED = no Telegram
PRICE/MOVE/BS_ENTRY trigger = first Telegram event message
CUSTOM_PLAN trigger -> OPEN = first Telegram event message
post-trigger lifecycle = edit the same Telegram message
legacy pre-trigger Telegram message = deleteMessage cleanup only
~~~

The gate is based on server-owned trigger evidence (`trigger_count > 0` plus `triggered_at`), not browser notification state. Telegram remains isolated from Signal Dev and preserves `decision_authority=NONE`, `execution_effect=NONE`, and no BE/LIVE mutation.

Telegram Bot API contracts were rechecked before this correction: `sendMessage`, `editMessageText`, and `deleteMessage`.


## Custom Plan post-trigger lifecycle timeout — 2026-10-05

Custom Plan alert expiry remains a **pre-trigger** validity window. After a plan triggers and becomes an active signal, a separate progress-based lifecycle policy prevents stale TP runners from accumulating indefinitely:

~~~text
after any TP hit:
  24h without a higher TP
  -> TIMEOUT_AFTER_TP
  -> CLOSED_TIMEOUT_AFTER_TP

from first trigger:
  absolute 72h hard cap
  -> MAX_HOLD_REACHED
  -> CLOSED_MAX_HOLD_REACHED
~~~

Every higher TP resets the 24-hour inactivity clock. The 72-hour hard cap is measured from `triggered_at` and remains absolute even if a TP occurs late.

The timeout is evaluated causally against closed 1m lifecycle bars. A candle strictly after the deadline cannot create a later TP/SL outcome. If a TP is reached on the exact deadline candle, that progress resets the inactivity clock. Existing same-bar TP/SL conservatism remains SL-first.

Both timeout states are terminal presentation states:

- removed from the active Live feed;
- durable signal/evidence record retained;
- not classified as trading `INVALID`;
- no BS / Canonical READY / PAPER / BE / LIVE-order mutation;
- Telegram edits the existing real-event message when available;
- no timeout-only Telegram message is created when no prior real-event message exists.

Default policy evidence is stored on new Custom Plan records as `post_tp_inactivity_hours=24` and `max_hold_hours=72`; existing records use the same defaults when fields are absent.


## Custom Plan post-trigger timeout production closeout — 2026-10-05

~~~text
FINAL_STATUS = PASS_P7_CUSTOM_POST_TP_TIMEOUT_CUTOVER
DEPLOY_SHA = 2d39b324c0f08174435c08b86bede7d0ad57e8e4
PREVIOUS_CUSTOM_SIGNAL = 2a88fec1b6ac917894eff4cc309777bcb1251a17
CURRENT_CUSTOM_SIGNAL = 2d39b324c0f08174435c08b86bede7d0ad57e8e4
POST_TP_INACTIVITY_HOURS = 24
MAX_HOLD_HOURS = 72
ADX_STATE = TIMEOUT_AFTER_TP
ADX_ACTIVE_FEED = NO
AERO_ACTIVE = YES
STX_ACTIVE = YES
PRETRIGGER_EXPIRY_CHANGE = NO
SERVER_EVIDENCE_DELETE = NO
TIMEOUT_CLASSIFIED_AS_INVALID = NO
TIMEOUT_TELEGRAM_NEW_SEND_WITHOUT_PRIOR = NO
Custom Signal timer = active + enabled
Tracker Result = success
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
~~~

Independent post-cutover verification confirmed:

~~~text
ADXUSDT  CS#000008 -> TIMEOUT_AFTER_TP / CLOSED_TIMEOUT_AFTER_TP
AEROUSDT CS#000013 -> TP1_HIT / OPEN_AFTER_TP
STXUSDT  CS#000007 -> TP2_HIT / OPEN_AFTER_TP
active feed symbols = STXUSDT,AEROUSDT
tracker/source runtime parity = 2/2 PASS
health/feed HTTP = 200
~~~

The ADX Telegram lifecycle was updated by editing the existing event message (`EDIT_EVENT_NOTIFICATION`). No new timeout-only message was created. AERO and STX remain active because their post-TP inactivity deadlines have not elapsed.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_CUSTOM_TIMEOUT-2d39b324-20261005T063912Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-custom-post-tp-timeout-20261005T063912.782833Z-2149998
canonical/frix log sha256 = 4e16f35806c290766f949b16f053f07e5862eba4086be769230316b4c4ae8ee6
~~~

## Active Alert Queue server rehydrate + ARMED Custom edit — 2026-10-05

Candidate Workspace Active Alert Queue is no longer allowed to depend on browser localStorage as its only list source.

The existing Custom Signal feed now exposes an additional presentation mirror:

```text
active_alerts
active_alert_count
alert_states
```

This mirror is read from durable server signal records. Candidate Workspace rehydrates from it on page load, when the Alerts modal is opened, and periodically. Browser localStorage remains only a UI cache. If localStorage is empty/reset or a different browser session is used, still-ARMED server alerts are restored to the queue.

The operational limits remain:

```text
ALERT_MAX_ROWS = 50
ALERT_MAX_ARMED = 20
ALERT_MAX_ACTIVE_SYMBOLS = 8
```

These limits reject additional ARM requests; they do not delete existing alerts.

### Custom Plan edit contract

Only `CUSTOM_PLAN` rows satisfying both conditions are editable:

```text
state = ARMED
trigger_count = 0
```

The Active Alert Queue shows a pencil control for those rows. The edit modal supports a normal field form plus Advanced JSON. Conditions are preserved by the form path; complex condition edits can be applied through the strict JSON path.

Saving an edit:

1. re-runs the same strict Custom Plan validation;
2. refreshes market/chart inputs and rejects stale sources;
3. rejects a plan whose full trigger condition is already true;
4. resets the pre-trigger arm timestamp and expiry window;
5. queues server action `EDIT`;
6. preserves the existing custom signal id/public signal id;
7. increments `edit_revision` after server consumption.

The server performs the same guard independently and rejects edit after any trigger. Editing does not create a Telegram event because no trading event has happened yet.

Authority remains:

```text
decision_authority = NONE
execution_effect = NONE
canonical READY mutation = NO
BE mutation = NO
LIVE order mutation = NO
```


## Active Alert rehydrate + ARMED Custom edit production closeout — 2026-10-05

~~~text
FINAL_STATUS = PASS_P7_ACTIVE_ALERT_REHYDRATE_EDIT_CUTOVER
DEPLOY_SHA = c30027a2e92dd1c42b69c1cc61bd1834aed1c553
PREVIOUS_PRESENTATION = 446ded907496182d0254d53de6c0e850b3a484d7
CURRENT_PRESENTATION = c30027a2e92dd1c42b69c1cc61bd1834aed1c553
PREVIOUS_CUSTOM_SIGNAL = 2d39b324c0f08174435c08b86bede7d0ad57e8e4
CURRENT_CUSTOM_SIGNAL = c30027a2e92dd1c42b69c1cc61bd1834aed1c553
ACTIVE_ALERT_SERVER_REHYDRATE = YES
LOCALSTORAGE_ONLY_LIST = NO
CUSTOM_PLAN_EDIT = ARMED_UNTRIGGERED_ONLY
CUSTOM_PLAN_EDIT_FORM = YES
CUSTOM_PLAN_EDIT_JSON = YES
EDIT_PRESERVES_PUBLIC_ID = YES
ALERT_MAX_ROWS = 50
ALERT_MAX_ARMED = 20
ALERT_MAX_ACTIVE_SYMBOLS = 8
LIMIT_DELETE_EXISTING_ALERTS = NO
decision_authority = NONE
execution_effect = NONE
LIVE order change = NO
Custom Signal timer = active + enabled
Tracker result = success
~~~

Independent production verification confirmed HTTP 200 for health, Custom Signal feed, and Candidate Workspace. Runtime source parity passed 6/6 across the four presentation files plus the two Custom Signal files.

The durable server mirror exposed four active Custom Plans at audit time:

~~~text
CS#000033 SAGAUSDT  ARMED editable=true
CS#000030 BEAMXUSDT ARMED editable=true
CS#000029 FLOKIUSDT ARMED editable=true
CS#000028 GRTUSDT   ARMED editable=true
~~~

The Candidate Workspace now restores still-ARMED manual alerts from the server instead of relying on localStorage as the only list source. Pencil editing is present only for ARMED, never-triggered Custom Plans; the server independently enforces the same guard.

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_ACTIVE_ALERT_EDIT-c30027a2-20261005T073038Z/deploy.receipt.txt
~~~

Canonical ops run:

~~~text
p7-active-alert-rehydrate-edit-20261005T073038.470471Z-2169392
canonical/frix log sha256 = f3750a032c267c36c58dde654c8d7c3715ece1ccab05c24ab0b86e4d7d837579
~~~
