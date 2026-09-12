# Spot V4 Initial Detection Elliott Wave Profile V1 — Deployment Evidence

Date: 2026-09-12

## Source

- merged source SHA: `c8b2b43ddd0a4697f8d9cb9b9f259d0c32430d01`
- runtime root: `/home/coin_screener_v4_0_0_rc1_1/app`
- mode: research / shadow / observability only

## Exact runtime parity

```text
initial_detection_elliott_wave_profile_v1.py
Git blob    = f730f052f77ab81d1f699669b7d0f9d4825dcae9
Runtime blob= f730f052f77ab81d1f699669b7d0f9d4825dcae9
PARITY      = PASS

initial_detection_structure_snapshot_v1.py
Git blob    = 85ac26151f116cb1cd04fc3dff288064642b1866
Runtime blob= 85ac26151f116cb1cd04fc3dff288064642b1866
PARITY      = PASS
```

Both files passed Python compile validation. Snapshot schema is `1.1.0` and embeds an `elliott_wave` research object.

## Read-only runtime validation

BIGTIME causal snapshot at its immutable detection timestamp:

```text
capture_status    = OK
elliott_stage     = EW_W3_CANDIDATE
structure_profile = BULLISH_FLIP_HH_HL
fib_0383          = 0.00677999
fib_0500          = 0.006725
authority         = RESEARCH_SHADOW_ONLY
ready_mutation    = false
live_order_change = false
```

ALICE causal snapshot:

```text
capture_status    = OK
elliott_stage     = EW_W1_RECLAIM
structure_profile = EARLY_RECLAIM_GENERIC
authority         = RESEARCH_SHADOW_ONLY
```

A HOOD lookup in the bounded validation set returned capture failure from public market-data retrieval and was not converted into synthetic evidence.

## Deployment receipt

```text
/mnt/spot/ext/tmp/spot_v4_initial_detection_elliott_wave_c8b2b43.deploy.receipt.txt
```

## Safety invariants

```text
EXECUTION_EFFECT=NONE
DISCOVERY_CHANGE=NO
STRATEGY_CHANGE=NO
ENTRY_PLANNER_CHANGE=NO
READY_POLICY_CHANGE=NO
RISK_CHANGE=NO
ROOM_CHANGE=NO
SMC_DEFINITION_CHANGE=NO
TELEGRAM_FORMAT_CHANGE=NO
PEMANTAUAN_AWAL_CHANGE=NO
SIAP_ENTRY_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

The Elliott layer is metadata for forward/replay evaluation only. It cannot create READY, bypass Entry Planner qualification, change risk/room policy, or submit orders.
