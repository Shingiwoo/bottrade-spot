# Spot V4 Initial Detection Latency + Causal 15M Structure V1

Status: observability/research only. No trading authority change.

## Problem evidence

The first post-cutover cohort contained 77 delivered initial-detection
episodes. Most were near-real-time, but a material minority waited behind
the per-cycle queue and some were delivered hours after first_discovered_at.
A separate issue was that the notifier state preserved detection price/time
but did not preserve a point-in-time 15m structure snapshot, so a later chart
observation could not be compared causally across the whole cohort.

## Delivery correction

- default provider-send cap: 15 per RC1.1 cycle (previously 5);
- fresh-first selection under sustained bursts;
- default maximum delivery age: 900 seconds;
- an unsent episode older than the age limit is recorded as
  SUPPRESSED_STALE_BEFORE_PROVIDER and never sent as a misleading late alert;
- symbol+episode at-most-once provider-attempt semantics are unchanged.

Environment controls:

```text
SPOT_V4_INITIAL_DETECTION_MAX_SENDS_PER_CYCLE=15
SPOT_V4_INITIAL_DETECTION_MAX_DELIVERY_AGE_SECONDS=900
```

## Causal 15M snapshot

For every post-cutover episode the observer may record an internal snapshot
keyed by symbol+episode_id. Binance Spot 15m klines are requested with an
endTime anchored to first_discovered_at, then filtered again so only rows with
close_time < first_discovered_at are admitted.

Existing screener_v33.smc confirmed_pivots() and structure_events() own the
CHoCH/BOS semantics. The notifier does not invent a second structure model.

Snapshot fields include:

- swing_sequence / swing_sequence_labels (HH/LH/HL/LL);
- last confirmed high/low;
- SMC bias;
- last structure event;
- causal bullish CHoCH and BOS-after-CHoCH when already closed;
- EMA20 relation;
- latest closed-candle volume and 20-bar volume ratio;
- last_closed_at and exact causal cutoff rule.

Historical Telegram messages are never backfilled. Internal structure
snapshots for existing post-cutover episodes may be reconstructed in bounded
batches because the API query itself is anchored to the immutable detection
timestamp.

```text
SPOT_V4_INITIAL_DETECTION_MAX_SNAPSHOTS_PER_CYCLE=8
SPOT_V4_INITIAL_DETECTION_SNAPSHOT_MAX_ATTEMPTS=3
```

## Safety

```text
DISCOVERY_CHANGE        = NO
STRATEGY_CHANGE         = NO
ENTRY_PLANNER_CHANGE    = NO
READY_POLICY_CHANGE     = NO
RISK_CHANGE             = NO
ROOM_CHANGE             = NO
SMC_DEFINITION_CHANGE   = NO
PEMANTAUAN_AWAL_CHANGE  = NO
SIAP_ENTRY_CHANGE       = NO
LIVE_ORDER_CHANGE       = NO
```
