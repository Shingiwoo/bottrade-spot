# Spot V4 — K6 Alert UX Truthfulness

Status: **IMPLEMENTED IN SOURCE / PREDEPLOY VALIDATED**  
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
