# SPOT V4 Telegram Initial Detection V1

Status: **presentation / observability only**

## Objective

Publish a separate Telegram forum-topic notification from the first immutable
Spot V4 discovery checkpoint, without changing the existing
`🚀 PEMANTAUAN AWAL` behavior.

The purpose is to expose the price/time at which the monitoring system first
registered the opportunity, rather than waiting until structure/lifecycle has
matured and the coin may already have moved materially.

## Runtime contract

```text
forward_high_mover_v4.json
        |
        +--> read-only tracker poll
        |       |
        |       +--> one-shot 🔎 DETEKSI AWAL
        |
        +--> existing V4 lifecycle
                |
                +--> 🚀 PEMANTAUAN AWAL
                +--> 🔥 SIAP ENTRY only when canonical READY
```

The notifier is called independently by the existing RC1.1 cadence. It does not
consume or alter the canonical Telegram stage queue.

`🔎 DETEKSI AWAL` is an auxiliary observability topic. It is not a trading
authority and does not replace `🚀 PEMANTAUAN AWAL`.

## Immutable source fields

The notifier reads the existing forward observation only:

```text
symbol
checkpoint_price
first_discovered_at
checkpoint_change_24h_pct
```

`first_discovered_at` is the detection timestamp. Telegram send time is not used
as a substitute. User display is converted to `Asia/Jakarta` with seconds.

Example:

```text
🔎 DETEKSI AWAL

$THETA/USDT

Harga : 0.1753
Waktu : 11-09-2026 07:17:00 WIB

Perubahan 24H : +2.80%
Status        : PEMANTAUAN

⚠️ Belum signal entry.
```

## Anti-spam contract

The anti-spam identity is durable and episode-scoped:

```text
key = symbol + episode_id
```

Rules:

1. one provider send attempt per symbol per opportunity episode;
2. repeated polls of the same episode are `DEDUPLICATED`;
3. later price, structure, room, score, WATCH/ARMED and READY changes do not
   create another detection message;
4. a genuinely new episode may create exactly one new detection notification;
5. provider send is marked as attempted before the network call, so an ambiguous
   timeout cannot generate repeated automatic sends;
6. provider failures after an attempted send are `FAILED_NO_AUTO_RETRY`;
7. a missing route is not considered a provider attempt and may recover after
   configuration is fixed;
8. `🚀 PEMANTAUAN AWAL` keeps its existing one-message/edit/dedupe behavior.

This is intentionally an at-most-once notification policy. Avoiding Telegram
spam is prioritized over automatic retries after an ambiguous provider failure.

## No-backfill cutover

First activation never sends existing tracker rows.

```text
first notifier run
    -> persist cutover_at = current UTC time
    -> BOOTSTRAP_NO_BACKFILL
    -> send 0 historical notifications
```

Only observations whose `first_discovered_at > cutover_at` become eligible.
This prevents deployment from flooding the topic with historical/current active
opportunities.

State is isolated at:

```text
<runtime>/paper/telegram_initial_detection_v1.json
```

It does not modify `telegram_delivery_v4.json`.

## Routing

Preferred explicit route:

```text
TELEGRAM_CHAT_HM_INITIAL_DETECTION
TELEGRAM_THREAD_HM_INITIAL_DETECTION
```

Compatibility aliases:

```text
TELEGRAM_HM_INITIAL_DETECTION_CHAT_ID
TELEGRAM_HM_INITIAL_DETECTION_THREAD_ID
```

If no dedicated chat is configured, the existing generic Spot Telegram chat is
used. If no thread ID is configured, V1 may create the forum topic
`🔎 DETEKSI AWAL` once and persist the returned thread ID in isolated notifier
state.

Automatic topic creation can be disabled with:

```text
SPOT_V4_INITIAL_DETECTION_AUTO_CREATE_TOPIC=false
```

Feature switch:

```text
SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED=true
```

Default new-episode cap per RC1.1 cycle:

```text
SPOT_V4_INITIAL_DETECTION_MAX_SENDS_PER_CYCLE=5
```

The cap does not cause repeated delivery of already attempted episodes.

## Failure isolation

The notifier is wrapped fail-open from the RC1.1 owner. Any notifier exception
must not suppress, delay, mutate, or replace the canonical paths:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
```

No new timer/cron/service is required; the existing RC1.1 cadence polls the
tracker before the paper-owner cycle proceeds.

## Safety declaration

```text
DISCOVERY_CHANGE         = NO
STRATEGY_CHANGE          = NO
ENTRY_PLANNER_CHANGE     = NO
READY_POLICY_CHANGE      = NO
RISK_CHANGE              = NO
ROOM_CHANGE              = NO
SMC_CHANGE               = NO
ANTI_CHASE_CHANGE        = NO
PEMANTAUAN_AWAL_CHANGE   = NO
SIAP_ENTRY_CHANGE        = NO
PAPER_SETTLEMENT_CHANGE  = NO
LIVE_ORDER_CHANGE        = NO
```

## Binance data semantics

This feature introduces no Binance endpoint and no market-data sampling change.
It reads the Spot V4 point-in-time tracker already produced from Binance public
market data. Source timestamps remain source facts; presentation only converts
them to WIB.

## Required release gates

Before activation:

1. formatter preserves immutable detection price/time;
2. initial activation sends zero historical notifications;
3. repeated poll of the same episode sends zero additional messages;
4. an ambiguous provider failure is not auto-retried;
5. a new post-cutover episode can send exactly one message;
6. existing `PEMANTAUAN AWAL`/READY tests remain green;
7. exact reviewed Git SHA is deployed;
8. runtime source/hash parity is recorded;
9. deployment receipt explicitly records `PEMANTAUAN_AWAL_CHANGE=NO` and
   `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_ACTIVE_CANARY_HOOK_V1 — 2026-09-11

The live RC1.1 cron enters through `spot_v4_paper_rearm_rc1_1_canary_v1.py`, which calls `RC11.BASE.main()` directly. The initial-detection notifier is therefore invoked explicitly and fail-open from that active wrapper before the existing paper-owner cycle. This is an observability routing correction only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`. Anti-spam remains `BOOTSTRAP_NO_BACKFILL` plus at-most-one provider attempt per `symbol + episode_id`.


### INITIAL_DETECTION_DECIMAL_PRICE_V1 — 2026-09-11

`🔎 DETEKSI AWAL` now renders immutable `checkpoint_price` as plain fixed-point decimal text and never scientific notation. Micro-priced symbols such as PEPE/SHIB therefore display `0.00000334` / `0.0000051` instead of `3.34e-06` / `5.1e-06`. The formatter change is presentation-only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ANTI_SPAM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_LATENCY_STRUCTURE_V1 — 2026-09-12

Initial detection delivery now prioritizes fresh episodes, defaults to 15 sends/cycle, and suppresses never-sent episodes older than 900s instead of emitting hours-late alerts. A separate internal causal 15m snapshot is recorded per `symbol+episode_id` using Binance Spot klines strictly closed before `first_discovered_at`, with existing `screener_v33.smc` owning pivot/CHoCH/BOS semantics. Historical Telegram messages are not backfilled. `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.
