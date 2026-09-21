# Telegram Presentation V2.4 Runtime Closeout

Date: 2026-09-21

## Source

```text
Repository = Shingiwoo/bottrade-spot
PR         = #182
Merge SHA  = a4ade7c6ae53a49e12efebdd22552f0dbd29a4f1
Model      = TELEGRAM_PRESENTATION_V2_4
```

## Contract

TP hit:

```text
TP1: 0.00855 (+4.00%)
✅ 22:00 WIB
```

Price display is entry-aware and presentation-only:

```text
Entry 147.47
raw TP 157.572846568
Telegram TP 157.57

Entry 0.02782
raw SL  0.02758691 -> 0.02759
raw TP1 0.02893456 -> 0.02893
raw TP2 0.0300871  -> 0.03009
```

Percent labels remain unchanged.

## Validation

```text
Targeted             = 33/33 PASS
Full repository      = 1641/1641 PASS
Docs/governance      = 22/22 PASS
Runtime source parity= PASS
Dispatcher error_count=0
Retry error_count    = 0
Timer                = ACTIVE
```

Runtime receipt:

`/mnt/spot/ext/tmp/spot_v4_telegram_v2_4_a4ade7c.deploy.receipt.json`

## Trading boundary

No canonical entry, SL, target, target-hit, invalidation, READY, strategy, BE,
paper settlement, or LIVE-order behavior changed.
