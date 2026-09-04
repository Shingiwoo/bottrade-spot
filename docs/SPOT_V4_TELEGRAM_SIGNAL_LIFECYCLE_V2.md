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
   - **INVALID is the only lifecycle event allowed to edit this message**.

2. **Update Signal**
   - TP1 creates the message and stores `update_message_id`;
   - TP2..TP10 edit only this same message;
   - no separate message per TP;
   - if INVALID occurs after an Update Signal already exists, that Update is
     closed too so it cannot remain visually `RUNNER ACTIVE`.

If INVALID occurs before TP1, V2 edits Signal Entry and does not create an
additional Update message merely for INVALID.

## Fail-closed identity

Telegram mapping is keyed by exact `signal_id`, never symbol-only. If INVALID
arrives without an exact `entry_message_id`, the patch fails closed with
`ENTRY_MESSAGE_ID_MISSING_FOR_INVALID`; it never edits the latest message or a
same-symbol message by guess.

Legacy V1 mapping `{message_id: ...}` may be interpreted only as the same
signal's `entry_message_id`. It is never inferred as `update_message_id`.

## No-backfill cutover

Deployment creates `telegram_lifecycle_v2_activation.json`. A signal without an
existing exact Telegram mapping and with `decision_at < cutover_at` is not sent
retroactively. Existing exact mappings may continue to receive valid future
TP/INVALID edits.

## Timestamp rule

Within 24 hours of fill, lifecycle hit timestamps display WIB time only. After
24 hours, date + WIB time is displayed.

## Safety

- `LIVE_ORDER_CHANGE=NO`
- `STRATEGY_CHANGE=NO`
- `READY_CHANGE=NO`
- `TARGET_CHANGE=NO`
- `PAPER_SETTLEMENT_CHANGE=NO`
- `STRATEGY_MATRIX_CHANGE=NO`
- `TELEGRAM_ROUTE_CHANGE=NO`
- `NEW_TELEGRAM_TOPIC=NO`
