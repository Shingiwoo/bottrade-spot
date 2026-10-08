# Custom Alert → Focused Position manual link V1

**Scope:** Spot V4 Candidate Workspace Custom Plan to an existing manually registered Focused Position.

## Contract

- `BTCUSDT` WATCH_ONLY remains a market sensor. A WATCH_ONLY registry record is **not** an owned position, has no TP/SL, and cannot link to an alert as a holder.
- User imports, validates and arms a `SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1`. Browser and tracker may mark a plan `OPEN` and populate `entry_filled_at`, but **those are simulator/tracker values, not evidence of a Binance fill**.
- User executes any BUY manually outside the application, then independently creates an `ACTIVE_MANUAL_POSITION` with **actual** entry price and time in Focused Positions. No automatic position creation.
- On the Focused row, click **↗** to review candidate triggered CUSTOM_PLAN alerts for that symbol. Confirm the matching alert and that you already bought manually. A durable sidecar stores the alert–position lineage.
- Current WATCH_ONLY BTC observer status and macro snapshot at alert trigger are displayed, both strictly **advisory**. Coin structure/RS/taker/room and fresh BTC market condition must be checked separately before any *new* entry. A historical snapshot never authorizes a new BUY.
- A persisted link must never alter position quantity, entry, target ladder, registry, BE ledger, canonical READY, paper, or exchange order. Duplicate link is idempotent; one alert cannot be linked to another position and vice versa.

## Endpoints

- `GET /api/v2/custom-signal/focused-candidates/{focused_position_id}` — candidate Custom Plan alerts that were triggered. Shows `btc_gate_at_trigger`, `btc_watch_current`, and `REVIEW_REQUIRED`. No BUY authority.
- `POST /api/v2/custom-signal/focused-link` — requires same-origin request, `focused_position_id`, `custom_alert_id`, and explicit `confirmed_manual_entry:true`; fails closed otherwise. Returns `LINKED` or `ALREADY_LINKED`.
- `GET /api/v2/focused-positions` — optionally annotates an active holder with `manual_custom_signal_link`; the existing monitoring logic remains unchanged.

Sidecar at `spot_v4_focused_position_intelligence_v1/manual_signal_links_v1.json` is an independent, atomically written audit document. It carries `broker_fill_verified=false`, `be_position_reconciled=false`, `order_submission_allowed=false`, `execution_effect=NONE`, `be_mutation=false`.

## Important limitations

- This iteration does **not** revalidate the full coin structure/RS/taker/OI/room at live trigger time. It warns on historical macro BTC risk, checks the current Focused BTC watch sensor when fresh, and requires a human review.
- The Focused registry still does **not** have a verified exchange fill or partial-sell ledger. BE must not execute TP/SL from the sidecar and must not infer position-owned quantity from account wallet total.
- Future automatic exits require read-only BE preflight, reconciliation of manually opened positions, atomic quantity reservations, testnet regression, kill switch and explicit separate authorization.

## Safety acceptance

- WATCH_ONLY cannot be linked as an actual holder.
- No signal `OPEN` state or tracker `entry_filled_at` can create an actual position.
- Same-symbol and immutable identity checks, idempotent duplicate handling, and atomic sidecar persist.
- Current BTC observer must be fresh or `DATA_STALE`; degraded BTC produces `WAIT_BTC`, not an entry signal.
- All endpoints have `execution_effect=NONE`, `be_mutation=false`, `live_order_change=false`.

**Deployment:** Git-first through a presentation-only exact-SHA release, with snapshots and rollback. No BE or trading scheduler restart.
