# SPOT V4 — Phase 9E.0 Telegram Legacy Cleanup V1

**Status:** DEPLOYED / ACCEPTED / COMPLETE  
**Date:** 2026-09-23

## Purpose

Phase 9E.0 retires the pre-canonical Telegram observability topics and resets
Signal Dev to a clean canonical topic without changing BS decisions, Canonical
READY, Signal Dev lifecycle semantics, BE, or live orders.

The legacy public surfaces are:

```text
🔎 Deteksi Awal
🚀 Pemantauan Awal
legacy Signal Dev topic/history
```

The retained canonical public surface is:

```text
Unified BS
  → Canonical READY
  → Canonical Signal Dev / PAPER
  → explicit Signal Dev forum topic
```

## Runtime audit before implementation

The VPS audit showed:

```text
Canonical Signal Dev route        = explicit chat + explicit thread
General fallback                  = false
Deteksi Awal active scheduler     = none
Pemantauan Awal active scheduler  = none
Spot V4 cron references           = 0
legacy Signal Dev mapping rows    = 128
canonical Signal Dev mapping file = absent at audit time
```

Historical MTF lifecycle journals still referenced:

```text
EXISTING_DETEKSI_AWAL
EXISTING_PEMANTAUAN_AWAL
```

Therefore topic deletion alone is insufficient; the legacy sender source must
also fail closed so a manual/accidental invocation cannot recreate delivery
expectations against deleted topics.

## Source retirement

Phase 9E.0 permanently retires the legacy Telegram sender routes:

```text
spot_v4_mtf_early_w3_telegram_v1.py
  DETEKSI AWAL route → fail closed

spot_v4_mtf_lifecycle_telegram_v2.py
  DETEKSI / PEMANTAUAN routes → fail closed
  lifecycle observer → disabled for Telegram delivery

screener_v33/high_mover_telegram.py
  HM_EARLY_WATCH / PEMANTAUAN AWAL route → fail closed
```

Other route families are not force-retired by this change.

## Clean-slate Signal Dev cutover

The one-time cleanup tool is:

```text
scripts/spot_v4_phase9e0_telegram_legacy_cleanup_v1.py
```

The controlled root cutover sequence is:

1. stop the Canonical Signal Dev timer/service for the short route migration;
2. archive the current canonical Signal Dev route and legacy Signal Dev mapping;
3. load Telegram credentials from root-readable environment files without
   logging tokens;
4. verify a bot administrator has both topic-management and message-deletion
   permissions;
5. verify the destination chat is a forum;
6. create a new `Signal Dev` topic;
7. send one silent canonical route-health message into the new topic;
8. atomically update the canonical Signal Dev route to the new thread;
9. delete `Deteksi Awal`;
10. delete `Pemantauan Awal`;
11. delete the old Signal Dev topic, which removes its historical messages;
12. run one Canonical Signal Dev cycle against the new route;
13. re-enable the canonical Signal Dev timer;
14. verify Unified BS and BE boundaries are unchanged;
15. write deployment receipt and archive evidence.

Telegram Bot API behavior was rechecked against the current official
documentation before implementation:

- `createForumTopic` requires topic-management rights;
- `deleteForumTopic` deletes the topic together with all messages and requires
  message-deletion rights in a supergroup;
- ordinary `deleteMessage` has age/other limitations and is not suitable for
  clearing the complete old topic history.

## Topic IDs / secrets

Topic IDs are treated as runtime deployment inputs and are not embedded in
public presentation output. Bot tokens are never written to Git, receipts, or
logs.

The root cleanup script verifies the current canonical Signal Dev thread before
mutation and fails closed on mismatch.

## Validation

Pre-deploy validation:

```text
Python compile                              = PASS
Legacy cleanup tests                        = 3/3 PASS
MTF legacy retirement tests                 = 7/7 PASS
Explicit route retirement tests             = 3/3 PASS
Canonical Signal Dev tests                  = 6/6 PASS
Telegram presentation tests                 = 5/5 PASS
TOTAL RELATED TESTS                         = 24/24 PASS
```

The first combined pytest attempt treated the six custom Signal Dev
`run_all()` helpers as pytest fixtures. They were then executed through their
intended custom runner and passed 6/6. This is a test-harness distinction, not a
product failure.

## Safety invariants

```text
BS_DECISION_CHANGE              = NO
CANONICAL_READY_CHANGE          = NO
SIGNAL_DEV_PLAN_RECOMPUTE       = NO
BE_CONSUMER_CONNECTED           = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DETEKSI_AWAL_PUBLIC_ROUTE       = RETIRED
PEMANTAUAN_AWAL_PUBLIC_ROUTE    = RETIRED
GENERIC_GENERAL_FALLBACK        = FORBIDDEN

CANONICAL_SIGNAL_DEV_TOPIC      = EXPLICIT_ONLY
```

## Binance boundary

Official Binance documentation was also checked as required by project
procedure. Phase 9E.0 does not change Binance market-data, account, order,
signature, or exchange-execution behavior.

## Deployment acceptance targets

```text
SOURCE_RUNTIME_PARITY              = REQUIRED
TELEGRAM_ADMIN_PERMISSION          = PASS
NEW_SIGNAL_DEV_TOPIC               = CREATED
NEW_SIGNAL_DEV_TEST_MESSAGE        = PASS
CANONICAL_ROUTE_ATOMIC_SWITCH      = PASS
DETEKSI_AWAL                       = DELETED_OR_ALREADY_ABSENT
PEMANTAUAN_AWAL                    = DELETED_OR_ALREADY_ABSENT
OLD_SIGNAL_DEV_TOPIC               = DELETED_OR_ALREADY_ABSENT
LEGACY_MAPPING_ARCHIVE             = PASS
CANONICAL_SIGNAL_DEV_FIRST_CYCLE   = PASS
GENERAL_FALLBACK                   = FORBIDDEN
UNIFIED_BS_TIMER                   = UNCHANGED
BE_TIMERS_ENABLED                  = 0
LIVE_ORDER_CHANGE                  = NO
DEPLOYMENT_RECEIPT                 = REQUIRED
```

Post-deploy evidence must be appended to this document before Phase 9E.0 is
considered complete.


## First root cutover attempt — safe failure

The first root-authorized cutover attempt started at:

```text
20260923T010609Z
SOURCE_SHA=6d565d11ec22022d6024f97d499a5f7907c05a13
```

Preflight confirmed:

```text
CANONICAL_SIGNAL_DEV_ROUTE=PASS
GENERAL_FALLBACK=FORBIDDEN
LEGACY_SCHEDULERS=INACTIVE
BE_TIMERS_ENABLED=0
```

The cutover stopped before any Telegram mutation because the root environment
did not contain either supported `Pemantauan Awal` thread variable:

```text
TELEGRAM_THREAD_HM_EARLY_WATCH
TELEGRAM_HM_EARLY_WATCH_THREAD_ID
```

Observed failure:

```text
RuntimeError: PEMANTAUAN_AWAL_THREAD_ID_MISSING
FINAL_STATUS=FAIL_PHASE9E0_CLEANUP
RC=1
```

The EXIT safety handler restored
`spot-v4-canonical-signal-dev-paper-v1.timer`. Post-failure verification:

```text
Canonical Signal Dev timer = enabled / active
Unified BS timer           = enabled / active
BE enabled timers          = 0
Telegram topic mutation    = NO
```

### Hotfix: authoritative delivery-state inference

The Telegram delivery state
`paper/telegram_delivery_v4.json` stores delivered events with both
`family` and `message_thread_id`. Phase 9E.0 now resolves
`Pemantauan Awal` in this order:

1. explicit environment thread ID, when configured;
2. latest actual `HM_EARLY_WATCH` delivery in
   `telegram_delivery_v4.json`;
3. fail closed if neither source exists.

This avoids hardcoded thread IDs and keeps the cleanup bound to actual runtime
delivery evidence.

Hotfix validation:

```text
Python compile                         = PASS
cleanup/inference tests                = 5/5 PASS
first failed cutover partial mutation  = NO
```


## Second root cutover attempt — safe credential-discovery failure

The second root-authorized retry started at:

```text
20260923T013909Z
SOURCE_SHA=9fb0705bd510c23aed365684ce600411f33410bf
```

Preflight again confirmed:

```text
CANONICAL_SIGNAL_DEV_ROUTE=PASS
GENERAL_FALLBACK=FORBIDDEN
LEGACY_SCHEDULERS=INACTIVE
BE_TIMERS_ENABLED=0
```

The thread-inference hotfix resolved the previous
`PEMANTAUAN_AWAL_THREAD_ID_MISSING` issue. The retry then failed before any
Telegram mutation with:

```text
RuntimeError: TELEGRAM_TOKEN_MISSING
FINAL_STATUS=FAIL_PHASE9E0_CLEANUP
RC=1
```

The safety handler restored the Canonical Signal Dev timer. Verification after
the failure:

```text
Canonical Signal Dev timer = enabled / active
Unified BS timer           = enabled / active
Fresh Rotation Web         = active
BE enabled timers          = 0
Telegram topic mutation    = NO
```

### Root cause

The canonical Signal Dev consumer bootstraps Telegram credentials from three
locations in this order:

```text
/home/coin_screener_v4_0_0_rc1_1/.env
/home/coin_screener_v4_0_0_rc1_1/app/.env
/etc/spot-v4-major-mover-telegram-v1.env
```

The Phase 9E.0 cleanup cutover had only supplied the latter two. The actual
runtime root `.env` is root-owned and therefore was not visible to the
non-root audit, but it is part of the canonical consumer bootstrap contract.

### Credential-bootstrap hotfix

Phase 9E.0 now uses the same canonical environment source order as
`spot_v4_canonical_signal_dev_paper_v1.py`.

The root cutover also performs Telegram credential/admin preflight **before**
pausing the Canonical Signal Dev timer. A future preflight failure therefore
does not interrupt the consumer.

Validation:

```text
Python compile                 = PASS
credential/inference tests     = 6/6 PASS
root cutover shell syntax      = PASS
hardcoded Telegram token       = NO
token logging                  = NO
partial Telegram mutation      = NO
```


## Final production closeout — 2026-09-23

Successful root-authorized cutover:

```text
FINAL_STATUS                    = PASS_PHASE9E0_TELEGRAM_LEGACY_CLEANUP
SOURCE_SHA                      = c5b832d2b74838cd5c7b71f7bb9634c47fd4708b
STARTED_AT                      = 20260923T014825Z

TELEGRAM_PREFLIGHT              = PASS
BOT_ADMIN_STATUS                = administrator
CAN_MANAGE_TOPICS               = true
CAN_DELETE_MESSAGES             = true

DETEKSI_AWAL_THREAD             = 4787
PEMANTAUAN_AWAL_THREAD          = 282
OLD_SIGNAL_DEV_THREAD           = 16642
NEW_SIGNAL_DEV_THREAD           = 18708

DETEKSI_AWAL                    = DELETED
PEMANTAUAN_AWAL                 = DELETED
OLD_SIGNAL_DEV_TOPIC            = DELETED
NEW_SIGNAL_DEV_ROUTE            = PASS

SIGNAL_DEV_FIRST_CYCLE          = PASS
RETROACTIVE_ADMISSION           = false
SIGNAL_DEV_STATUS               = PASS

UNIFIED_BS_TIMER                = ACTIVE
CANONICAL_SIGNAL_DEV_TIMER      = ACTIVE
GENERAL_FALLBACK                = FORBIDDEN
BE_TIMERS_ENABLED               = 0
LIVE_ORDER_CHANGE               = NO
```

Canonical route after cutover:

```text
topic_name   = Signal Dev
thread_id    = 18708
source       = PHASE9E0_CLEAN_SLATE_SIGNAL_DEV_ROUTE
fallback     = false
```

Legacy runtime retirement marker:

```text
/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/
RETIRED_PHASE9E0.json
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9E0_TELEGRAM_CLEANUP-20260923T014825Z/deploy.receipt.txt
```

Archived pre-cutover route and legacy Signal Dev mapping evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9E0_TELEGRAM_CLEANUP-20260923T014825Z/archive
```

Phase 9E.0 is complete.
