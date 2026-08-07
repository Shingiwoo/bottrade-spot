# SMC + Support/Resistance Contract — v3.3.31

## Execution order

```text
candidate admission
→ SMC extraction
→ S&R zone extraction
→ structural entry/invalidation
→ nearest-resistance room
→ trigger revalidation
→ final SMC direction consistency
→ lifecycle claim
```

## Long READY contract

A long READY requires all existing trigger and geometry checks plus:

```text
latest internal structure is not bearish
latest setup structure is not bearish
or a fresh bullish CHoCH→BOS occurred after the bearish event
nearest active resistance room ≥4%
```

## S&R point-in-time contract

- Pivot level is unavailable until all right-confirmation bars have closed.
- Donchian swing is unavailable until direction changes.
- Zone touches are counted as episodes, not candle count.
- The creation/confirmation candle is not counted as a retest.
- Break requires a closed candle outside the zone plus ATR buffer.
- Broken zones are retired.
- A broken zone may create one opposite role-reversal zone.
- A role-reversal zone is not recursively reversed.

## Zone ranking

Zone strength combines:

```text
timeframe weight
unique touch episodes
sweep/reclaim episodes
normalized traded quote volume
role-reversal bonus
age decay
excessive-retest decay
```

## Target policy

The nearest active resistance is authoritative for room assessment.
A distant 1D swing cannot be used to bypass a nearer 5M/15M/1H resistance.

## Invalidation policy

Preferred hierarchy:

```text
confirmed S&R support zone
lower-timeframe structural support
local EMA/swing support
HTF fallback
```

A stop is never accepted solely because it is mathematically tight. It must remain below a confirmed zone with a lower-timeframe ATR noise buffer.
