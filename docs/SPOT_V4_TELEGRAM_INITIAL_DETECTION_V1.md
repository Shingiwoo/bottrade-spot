# SPOT V4 Telegram Initial Detection V1

Status: **presentation / observability only**

## Objective

Publish a separate Telegram forum-topic notification at the first immutable
opportunity checkpoint already produced by Spot V4 monitoring, without changing
the existing `🚀 PEMANTAUAN AWAL` behavior.

This closes an observability gap where a coin can already move materially before
the later monitoring message shows a mature structure state.

## Contract

```text
SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1

PEMANTAUAN AWAL discovery checkpoint
        |
        +--> one-shot 🔎 DETEKSI AWAL
        |
        +--> existing 🚀 PEMANTAUAN AWAL lifecycle
                 |
                 +--> WATCH / ARMED updates
                 |
                 +--> 🔥 SIAP ENTRY only when canonical READY
```

`🔎 DETEKSI AWAL` is an auxiliary observability topic. It is not a trading
authority and it does not replace any canonical Telegram topic.

## Immutable source fields

The notifier reads only the existing forward observation:

```text
symbol
checkpoint_price
first_discovered_at | checkpoint_at
checkpoint_change_24h_pct
```

The notification time is the market detection timestamp rendered in
`Asia/Jakarta`, not Telegram send time.

Example:

```text
🔎 DETEKSI AWAL

$THETA/USDT

Harga : 0.1753
Waktu : 11-09-2026 07:17:00 WIB

Perubahan 24H : +2.80%
Status        : PEMANTAUAN

Belum signal entry.
Opportunity baru masuk PEMANTAUAN AWAL.
```

## Anti-spam / deduplication

The anti-spam identity is durable and episode-scoped:

```text
key = symbol + episode_id
```

Rules:

1. one `DETEKSI AWAL` message per symbol per opportunity episode;
2. repeated scanner cycles for the same episode are `DEDUPLICATED` and send no
   new message;
3. `V4_WATCH -> V4_ARMED` within the same episode sends no second detection
   message;
4. current-price, structure, room, score and lifecycle changes do not mutate the
   immutable detection message;
5. a genuinely new episode may create one new detection message;
6. READY-only events never create a detection notification;
7. the canonical `PEMANTAUAN AWAL` one-message/edit/dedupe behavior is unchanged.

State is stored separately at:

```text
<runtime>/paper/telegram_initial_detection_v1.json
```

This prevents detection delivery history from changing the canonical
`telegram_delivery_v4.json` semantics.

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
`🔎 DETEKSI AWAL` once and persist the returned thread ID in its isolated state.
Set this to disable automatic topic creation:

```text
SPOT_V4_INITIAL_DETECTION_AUTO_CREATE_TOPIC=false
```

Feature switch:

```text
SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED=true
```

Default per-cycle send cap:

```text
SPOT_V4_INITIAL_DETECTION_MAX_SENDS_PER_CYCLE=10
```

The cap only limits newly unseen episodes. Existing episodes remain deduplicated.

## Failure isolation

Initial-detection delivery is fail-open with respect to canonical Telegram
monitoring. Any route, topic-creation, provider or formatting failure is captured
as retryable observability evidence and must not suppress, delay or mutate:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
```

The RC1.1 wrapper calls this notifier independently before invoking the existing
lossless canonical stage queue. Exceptions are contained and attached to the
cycle result under `initial_detection`.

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

This feature does not introduce a new Binance endpoint or alter market-data
sampling. It uses Spot V4's already-frozen point-in-time observation. Binance
API timestamps remain source market/event timestamps; presentation converts the
stored timestamp to WIB without replacing it with Telegram delivery time.

## Required release gates

Before activation:

1. formatter preserves immutable detection price/time;
2. repeat scan of the same episode sends exactly zero additional messages;
3. WATCH -> ARMED in the same episode sends zero additional detection messages;
4. a new episode may send exactly one new detection message;
5. READY alone sends no detection message;
6. missing route is retryable and does not mark an episode sent;
7. existing Telegram presentation tests remain green;
8. exact reviewed Git SHA is deployed;
9. runtime source/hash parity is recorded;
10. deployment receipt explicitly records `PEMANTAUAN_AWAL_CHANGE=NO` and
    `LIVE_ORDER_CHANGE=NO`.
