# Spot V4 Initial Detection Price-Time Provenance V1 — Deployment Evidence

Date: 2026-09-12

## Source

- PR: #39
- Merge SHA: `014ac327a2b50378c0bf802f0ce64fa1730f73c9`
- Runtime: `/home/coin_screener_v4_0_0_rc1_1/app`

## Root cause confirmed

`checkpoint_price` is owned by the forward-audit checkpoint registration, while `first_discovered_at` may be written later when the symbol first enters discovery. The old Telegram formatter paired those different moments. This could display a valid historical checkpoint price beside a later timestamp that did not correspond to that price on the Binance candle.

## Deployed fix

The tracker now freezes the immutable discovery event facts in the same update cycle:

```text
first_discovered_at
first_discovered_price
first_discovered_change_24h_pct
```

`DETEKSI AWAL` schema `1.3.0` uses only those discovery-time fields for presentation and delivery provenance. `checkpoint_at/checkpoint_price/checkpoint_change_24h_pct` remain denominator/audit fields and are no longer presented as detection-time facts.

## Exact runtime parity

```text
screener_v33/forward_high_mover.py
Git blob     = 23019a99fbac4172dbe5b03dff0602e7bee9ebd7
Runtime blob = 23019a99fbac4172dbe5b03dff0602e7bee9ebd7
PARITY        = PASS

screener_v33/spot_v4/telegram_initial_detection_v1.py
Git blob     = fb0a5096f485a5067be8753b984f7dee0b476fa1
Runtime blob = fb0a5096f485a5067be8753b984f7dee0b476fa1
PARITY        = PASS
```

## Runtime reproduction

A bounded temp-state reproduction verified the exact failure mode and repair:

```text
checkpoint cycle 00:01 UTC
checkpoint_price = 1.0

first discovery cycle 00:05 UTC
first_discovered_at              = 2026-09-12T00:05:00+00:00
first_discovered_price           = 1.1
first_discovered_change_24h_pct  = 3.5
```

The notifier rendered:

```text
Harga : 1.1
Waktu : 12-09-2026 07:05:00 WIB
Perubahan 24H : +3.50%
```

The prior checkpoint price `1.0` was not used as detection price.

## Bytecode validation

After source deployment, stale `.pyc` files for the two changed modules were detected and removed. The modules were recompiled with the runtime virtualenv. Fresh import validation returned:

```text
NOTIFIER_SCHEMA=1.3.0
BYTECODE_REFRESH=PASS
RUNTIME_PROVENANCE_TEST=PASS
```

No service restart was required because the relevant jobs are invoked as fresh scheduled processes.

## Binance semantics

The discovery price remains the Spot ticker `lastPrice` observed by the scanner in the exact first-discovery cycle. Forensic candle comparison should treat the event timestamp as an intra-candle timestamp: the event price should be evaluated against the candle interval/high-low context rather than assumed to equal the candle close.

## Safety invariants

```text
DISCOVERY_CHANGE       = NO
STRATEGY_CHANGE        = NO
ENTRY_PLANNER_CHANGE   = NO
READY_POLICY_CHANGE    = NO
RISK_CHANGE            = NO
ROOM_CHANGE            = NO
TELEGRAM_ROUTING_CHANGE= NO
LIVE_ORDER_CHANGE      = NO
SERVICE_RESTART        = NO
```

## VPS receipt

`/mnt/spot/ext/tmp/spot_v4_detection_price_time_provenance_014ac32.deploy.receipt.txt`
