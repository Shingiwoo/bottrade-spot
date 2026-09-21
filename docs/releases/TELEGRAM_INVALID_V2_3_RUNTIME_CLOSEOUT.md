# Telegram INVALID V2.3 Runtime Closeout

Date: 2026-09-21

## Final status

```text
STATUS        = ACTIVE_DEPLOYED_VALIDATED
REPOSITORY    = Shingiwoo/bottrade-spot
INVALID_PR    = 179
RETRY_PR      = 180
SOURCE_SHA    = 8efca6abe294b14ee976c55286de8218ef244442
```

## Public INVALID contract

```text
🔥SIGNAL ID BS#NNNNNN
━━━━━━━━━━━━━━━━━━
🛑 PAPER TRADE CLOSED — INVALID
Symbol: $BASE/USDT
Side: LONG — SPOT
Strategy: <strategy>
Lane: <lane>
Entry: <entry>
Waktu: <entry WIB>
SL: <sl> ❌ <invalid WIB>
━━━━━━━━━━━━━━━━━━
Status: ❌ INVALID / CLOSED
Mode: PAPER TRADE
```

INVALID cards intentionally omit TP rows and unreached-target commentary.

## Verification

```text
targeted INVALID tests = 46/46 PASS
retry tests            = 12/12 PASS
docs/wrapper tests     = 22/22 PASS
full repository        = 1638/1638 PASS
runtime parity         = PASS
dispatcher error_count = 0
retry error_count      = 0
timer                   = ACTIVE
```

Real data acceptance:

```text
Public ID  = BS#400435
Canonical  = MSP-b61ff3431fa7404ab8c6072b
Symbol     = FTTUSDT
State      = INVALID
Message ID = 17056
```

The real-data renderer confirmed no TP rows, no duplicate separator, and no
public MSP identifier.

## Pre-cutover retry hardening

Four historical 17–18 Sep rows had been stamped with the V3 contract while
still lacking immutable decision snapshots. They now fail closed as legacy
NOOP only when their decision time is pre-cutover (or their mapping is still
legacy). Post-cutover V3-native missing snapshots remain hard errors.

No causal evidence is reconstructed retrospectively.

## Trading boundary

```text
STRATEGY_CHANGE      = NO
READY_CHANGE         = NO
ENTRY_CHANGE         = NO
TARGET_POLICY_CHANGE = NO
INVALIDATION_CHANGE  = NO
BE_CHANGE            = NO
LIVE_ORDER_CHANGE    = NO
```

Runtime receipt:

`/mnt/spot/ext/tmp/spot_v4_telegram_invalid_v2_3_8efca6a.deploy.receipt.json`
