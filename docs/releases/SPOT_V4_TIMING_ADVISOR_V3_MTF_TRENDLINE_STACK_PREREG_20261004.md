# Spot V4 — Timing Advisor V3 MTF Trendline Stack — preregistration

Status: **RESEARCH-ONLY / PRE-OUTCOME**

## Purpose

V3 keeps the stable-plan boundary from V2 and changes only execution-window maturity reasoning.

The hypothesis is that Trendline20 should be interpreted as a **hierarchical multi-timeframe stack**, not as one synthetic line and not as a flat additive score.

```text
12H -> macro/intermediate parent boundary
4H  -> structural parent trend
1H  -> setup transition
15M -> entry acceptance
5M  -> execution
```

This remains subordinate to canonical BS. Timing Advisor may advise *when* to execute an already-valid stable plan; it may not decide *what* to trade.

## Canonical boundary

Unchanged:

- BS owns setup qualification and plan identity;
- 1H remains setup authority;
- 15M remains primary entry structure/timing;
- 5M remains execution precision;
- `INSIDE_ACTIVE_RESISTANCE` remains the canonical S/R hard block;
- finite resistance-room distance is not reintroduced as a universal hard gate;
- stable plan geometry is frozen and cannot be replaced by V3.

## Per-timeframe Trendline20 state

Each timeframe is computed independently from its own causal closed candles using the existing Trendline20 Close Body reference.

For LONG timing:

```text
ADVERSE
= lower break confirmed
+ lower reclaim NOT confirmed

REPAIRED
= lower break confirmed
+ lower reclaim confirmed

SUPPORTIVE
= upper break confirmed
OR upper retest hold
OR lower reclaim confirmed
```

The stack preserves each timeframe's identity. No trendlines are geometrically merged.

Raw trendline slope is stored as price-per-millisecond by the reference implementation. V3 additionally reports normalized `slope_pct_per_hour` for cross-timeframe inspection. Normalized slope is **telemetry only** and is not a V3 gate.

## Maturity hierarchy

Parent:

- 4H is required for early timing advice;
- 12H is used when available;
- unresolved lower break on either available 12H or 4H => `WAIT_HTF_ADVERSE`;
- 12H unavailable does not automatically block if 4H is available and non-adverse.

Entry/execution:

- 15M must be supportive and non-adverse;
- 5M must be supportive and non-adverse.

Classification:

```text
4H unavailable
=> WAIT_PARENT_UNAVAILABLE

12H/4H unresolved lower-break
=> WAIT_HTF_ADVERSE

15M or 5M not ready
=> WAIT_LTF_NOT_READY

parent clear/repaired
+ 15M ready
+ 5M ready
+ 1H supportive and non-adverse
=> IDEAL

parent clear/repaired
+ 15M ready
+ 5M ready
+ 1H unavailable/adverse/not supportive
=> EARLY
```

Only `EARLY` or `IDEAL` can produce timing advice.

The first causal eligible maturity state after stable-plan formation is used. There is no hindsight selection of the best later window.

## Stable-plan and execution requirements

Before V3 may advise:

1. canonical-valid plan fingerprint must repeat on two consecutive closed-5M cutoffs;
2. entry zone, invalidation, and TP1 are frozen at stabilization;
3. plan fingerprint must remain continuous;
4. current price must remain inside the frozen entry zone;
5. canonical S/R hard block must remain clear;
6. canonical anti-chase must remain clear;
7. frozen stop < current price < frozen TP1.

If no mature window appears before the frozen canonical decision, the original canonical plan is returned unchanged.

## Fresh holdout

All 42 research symbols whose outcomes were already exposed in earlier MTF/Timing-Advisor experiments are excluded.

Fresh deterministic holdout:

```text
FILUSDT
ENJUSDT
PROVEUSDT
0GUSDT
OPENUSDT
CELRUSDT
ASRUSDT
APEUSDT
ZKUSDT
METISUSDT
MANTRAUSDT
MINAUSDT
```

No V3 rule may be changed after this holdout outcome becomes available.
