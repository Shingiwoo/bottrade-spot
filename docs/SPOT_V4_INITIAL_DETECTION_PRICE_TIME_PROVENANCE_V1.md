# Spot V4 Initial Detection Price-Time Provenance V1

Status: DEPLOYMENT CANDIDATE / OBSERVABILITY FIX / NO TRADING AUTHORITY

## Problem

`checkpoint_price` is frozen when a forward-audit checkpoint row is registered, while `first_discovered_at` may be populated later when the symbol first enters discovery. Pairing those two fields in Telegram can therefore display a historical checkpoint price beside a later discovery timestamp.

## Fix

The forward tracker now freezes `first_discovered_price` and `first_discovered_change_24h_pct` in the same update cycle that first writes `first_discovered_at`. `DETEKSI AWAL` uses only this immutable event pair. It does not fall back to `checkpoint_price` for delivery eligibility or presentation.

Invariant:

```text
first_discovered_at <-> first_discovered_price <-> first_discovered_change_24h_pct
``

`checkpoint_at/checkpoint_price` remain denominator/audit fields and are not reinterpreted as detection-time market facts.

## Binance semantics

The source price remains the Spot ticker `lastPrice` observed by the scanner in the exact discovery cycle. Binance klines are used for forensic validation only; a detection timestamp can fall inside a candle, so candle OHLC bounds are validation context rather than a claim that the event price equals candle close.

## Safety

`DISCOVERY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ENTRY_PLANNER_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `RISK_CHANGE=NO`, `ROOM_CHANGE=NO`, `TELEGRAM_ROUTING_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.
