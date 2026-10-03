# Spot V4 — K5 One-Click Blocker Alert

Status: **PRODUCTION RUNTIME CUTOVER PASS**  
Date: **2026-10-03**

## Objective

Turn the K4 normalized BLOCKER / NEXT state into a one-click durable server alert
without creating a second alert engine.

K5 reuses the production P7 path:

```text
Live Primary-4 card
  ↓ ARM ALERT
/api/v2/custom-signal/manual-event
  ↓
research/spot_v4_custom_signal_v1/intake
  ↓
spot-v4-custom-signal-v1.timer
  ↓ existing spot_v4_custom_signal_tracker_v1.py
  ↓
latest_feed.json
  +
existing Custom Signal Telegram topic
```

No new scheduler, timer, Telegram topic, or parallel evaluator is introduced.

## Proven evidence gap

Existing P7 notification-only conditions before K5 were:

```text
PRICE
MOVE
BS_ENTRY = Canonical READY only
```

`CUSTOM_PLAN` supports richer structure conditions but requires a full
user-supplied entry/invalidation/target plan and therefore is not a valid
representation of a simple current-BS blocker alert.

That leaves a real unsupported gap for:

```text
RETEST READY
RECLAIM CONFIRMED
CHASE RESET
BREAKOUT CONFIRMED
15M HL CONFIRMED
ROOM REOPENED
FLOW RECOVERY
RS RECOVERY
REQUALIFICATION
```

K5 fills only that gap by adding one alert type to the existing P7 intake/tracker:

```text
alert_type = BS_CONDITION
condition  = BLOCKER_CLEARED
```

## Immutable opportunity identity

Every K5 blocker alert carries:

```text
symbol
opportunity_id
expected_blocker_code
expected_next_condition
preset
target_dispositions
```

The P7 tracker requests an exact reconciliation snapshot by
`symbol + opportunity_id`.

Triggering fails closed when:

- reconciliation is stale;
- exact opportunity identity no longer matches;
- the armed blocker remains current;
- the blocker changed but the current disposition is not an allowed
  requalification state.

A blocker change is therefore a **call to re-evaluate**, not BUY authority.

## Reconciliation-only snapshot

K5 extends the existing candidate alert snapshot with:

```text
/api/v2/candidate-alert-snapshot/{symbol}
  ?opportunity_id=UO-...
  &reconciliation_only=true
```

For this mode:

- no Binance price request is made;
- no market-mover universe refresh is made;
- exact K4 reconciliation evidence is returned;
- market price is explicitly marked `SKIPPED_RECONCILIATION_ONLY`.

This prevents blocker alerts from depending on irrelevant external price
requests.

## One-click presets

Current K4 blocker mapping includes:

| K4 normalized blocker | K5 preset |
|---|---|
| CHASE_EXTENDED | CHASE RESET |
| WAIT_RETEST | RETEST READY |
| WAIT_RECLAIM | RECLAIM CONFIRMED |
| WAIT_BOS | BREAKOUT CONFIRMED |
| WAIT_15M_HL | 15M HL CONFIRMED |
| NO_ROOM | ROOM REOPENED |
| FLOW_WEAK | FLOW RECOVERY |
| RS_WEAK | RS RECOVERY |
| WAIT_REQUALIFICATION | REQUALIFICATION |
| WAIT_GEOMETRY | BLOCKER CLEARED |
| STALE_EVIDENCE | FRESH BS REVALIDATION |
| CURRENT_INVALID | REQUALIFICATION |
| CANONICAL_PLAN_INCOMPLETE | BLOCKER CLEARED |

Rows with `NO_CANONICAL_ENTRY_BLOCKER` or
`NO_SPECIFIC_BLOCKER_EXPOSED` do not expose an unsafe one-click alert.

## Telegram semantics

Creating/arming the K5 alert remains Telegram-silent.

Existing P7 event-only behavior is preserved:

```text
ARMED
  → Telegram NOOP

actual BLOCKER_CLEARED event
  → Telegram requalification notification
```

A triggered K5 message includes:

- previous blocker;
- trigger preset;
- exact opportunity;
- current disposition;
- current blocker;
- current NEXT;
- Canonical READY yes/no.

It remains explicitly:

```text
Decision Authority = NONE
Execution Effect   = NONE
```

## Validation

```text
NODE_CHECK=PASS
PY_COMPILE=PASS
K1-K5_FOCUSED_ASSERTIONS=34/34_PASS

K5_CANARY_HTTP_API=200
K5_CANARY_RECON_ONLY_MS≈6.4
K5_CANARY_EXACT_IDENTITY=PASS
K5_CANARY_EVALUATION=WAIT_BLOCKER_CLEAR
K5_CANARY=PASS
```

The canary intentionally used a blocker that was still active. The tracker
correctly did **not** trigger.

Unit coverage separately proves:

- same blocker → WAIT;
- blocker cleared into allowed disposition → TRIGGER;
- stale reconciliation → fail closed;
- opportunity mismatch → fail closed;
- invalid disposition → fail closed;
- ARMED → no Telegram;
- repeat UPSERT identity is stable;
- triggered Telegram explains the requalification.

## Safety

```text
SECOND_ALERT_ENGINE=NO
NEW_TIMER=NO
NEW_SCHEDULER=NO
NEW_TELEGRAM_TOPIC=NO
NEW_MARKET_FETCH=NO
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

K6 remains responsible for cleaning stale browser-local wording and presenting
server evaluation / Web / Telegram delivery state consistently throughout the UI.

## Production runtime acceptance

```text
DEPLOY_SHA=edeb7b543bff13f6ac56672bb99abd8d4459b7ea
OLD_PRESENTATION=36a97971a7bb627fad41b37cb204c92eba256a32
OLD_CUSTOM_SIGNAL=2c310808c18d5b93e1951c4e8a464c2b961758ae
CURRENT_PRESENTATION=edeb7b543bff13f6ac56672bb99abd8d4459b7ea
CURRENT_CUSTOM_SIGNAL=edeb7b543bff13f6ac56672bb99abd8d4459b7ea
WEB_RELEASE_HASH_PARITY=40/40_PASS
CUSTOM_SIGNAL_HASH_PARITY=2/2_PASS
HTTP_INDEX=200
HTTP_K5_APP_JS=200
K5_STATIC_RUNTIME=PASS
HTTP_LIVE_ROOT=200
POSTDEPLOY_ROWS=84
POSTDEPLOY_SELECTED=4
POSTDEPLOY_OMITTED_WITHOUT_REASON=0
K5_RECONCILIATION_ONLY=PASS
K5_EXACT_IDENTITY=PASS
K5_TRACKER_EVALUATION=WAIT_BLOCKER_CLEAR
K5_TELEGRAM_ARM_SEND=NO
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
FINAL_STATUS=PASS_K5_ONE_CLICK_ALERT_RUNTIME_CUTOVER
```

Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_K5_ONE_CLICK_ALERT-edeb7b54-20261003T141740Z/deploy.receipt.txt`.

Post-cutover verification confirmed both Web and Custom Signal runtime symlinks point
to the exact K5 merge SHA. A read-only exact-identity evaluation against the live
Primary-4 remained fail-closed at `WAIT_BLOCKER_CLEAR`; arming itself remained
Telegram-silent.
