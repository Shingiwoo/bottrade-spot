# Spot V4 Telegram Signal Lifecycle V2

## Scope

Presentation/delivery-only patch on top of `SPOT_V4_MULTI_STRATEGY_PAPER_LIFECYCLE_V1`.
It does not modify strategy qualification, READY ownership, entry/risk geometry,
frozen TP ladders, paper settlement, Strategy Matrix, or live-order safety.

## Approved lifecycle

One `signal_id` owns at most two Telegram messages in the existing Spot route:

1. **Signal Entry**
   - sent once when a new admitted paper signal is created after V2 activation;
   - stored as `entry_message_id`;
   - immutable for fill-only transitions and TP1..TP10;
   - **INVALID is the only lifecycle event allowed to edit this message**;
   - INVALID preserves the exact original Entry presentation, including strategy,
     entry, stop, targets, trigger timeframe/source, and trigger timestamp.

2. **Update Signal**
   - TP1 creates the message and stores `update_message_id`;
   - TP2..TP10 edit only this same message;
   - no separate message per TP;
   - if INVALID occurs after an Update Signal already exists, that Update is
     closed too so it cannot remain visually `RUNNER ACTIVE`.

If INVALID occurs before TP1, V2 edits Signal Entry and does not create an
additional Update message merely for INVALID.

## Continuation canonical adoption

`CONTINUATION_V4` never sends a duplicate Entry from Multi-Strategy. It adopts
the exact canonical `HM_SMC_CONFIRMED` message by `generation_id + symbol +
family`, retains the public `V4R1-*` ID, and stores the original canonical text
for later INVALID terminalization.

## Telegram route

No new Telegram topic or hidden strategy-specific route is introduced. Explicit
Multi-Strategy route variables remain supported for compatibility, but when they
are absent V2 reuses the canonical `HM_SMC_CONFIRMED` token/chat/thread. This is
the same user-facing Spot `SIAP ENTRY` route.

A configured Telegram delivery that has neither an explicit route nor the
canonical fallback fails observably with `TELEGRAM_ROUTE_NOT_CONFIGURED`.
Delivery acknowledgement is persisted so missed TP/INVALID delivery can be
retried without changing paper settlement.

## Fail-closed identity

Telegram mapping is keyed by exact `signal_id`, never symbol-only. If INVALID
arrives without an exact `entry_message_id`, the patch fails closed; it never
edits the latest message or a same-symbol message by guess. An already-terminal
signal that never had an Entry mapping is not retroactively presented as a new
Entry.

Legacy V1 mapping `{message_id: ...}` may be interpreted only as the same
signal's `entry_message_id`. It is never inferred as `update_message_id`.

## No-backfill cutover

Deployment creates `telegram_lifecycle_v2_activation.json`. A non-Continuation
signal without an existing exact Telegram mapping and with `decision_at <
cutover_at` is not sent retroactively. Existing exact mappings may continue to
receive valid future TP/INVALID edits. Continuation may adopt an already-existing
canonical Entry because that does not create a duplicate message.

## Timestamp rule

**Every date/time rendered to Telegram is Asia/Jakarta / WIB.** This includes:

- `Trigger closed` in Signal Entry;
- TP first-hit timestamps in Update Signal;
- `Invalid at` in Signal Entry and Update Signal;
- any other user-facing lifecycle timestamp added later.

Within 24 hours of fill, TP/INVALID lifecycle timestamps may display WIB time
only. After 24 hours, date + WIB time is displayed. `Trigger closed` uses an
explicit date + time + `WIB` because it is part of the frozen entry context.

Internal logs, JSON evidence, decision timestamps, and runtime source data keep
their existing/default timezone semantics. The presentation conversion must not
mutate those values.

## Safety

- `LIVE_ORDER_CHANGE=NO`
- `STRATEGY_CHANGE=NO`
- `READY_CHANGE=NO`
- `TARGET_CHANGE=NO`
- `PAPER_SETTLEMENT_CHANGE=NO`
- `STRATEGY_MATRIX_CHANGE=NO`
- `NEW_TELEGRAM_TOPIC=NO`
- `CANONICAL_ROUTE_REUSED=YES`
- `TELEGRAM_TIMESTAMP_TIMEZONE=Asia/Jakarta`
- `LOG_TIMEZONE_CHANGED=NO`
