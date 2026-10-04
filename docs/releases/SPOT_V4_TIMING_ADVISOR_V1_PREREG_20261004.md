# Spot V4 — Timing Advisor V1 — preregistration

Status: **RESEARCH-ONLY / PRE-OUTCOME**
Date: **2026-10-04**

## Purpose

Formalize the useful part of the previous MTF telemetry experiment as a dedicated **Timing Advisor**.

Timing Advisor does **not** decide whether a setup is tradable. Canonical BS remains the owner of trade eligibility and plan validity.

Its only question is:

> Is there an earlier causal window that already satisfies existing canonical BS rules, where MTF/Trendline/Swing-HiLo evidence supports executing the same setup earlier?

## Authority boundary

Unchanged:

- 1H = setup authority
- 15M = primary entry structure/timing
- 5M = execution precision
- canonical structural invalidation / target / RR / anti-chase rules remain owners
- `INSIDE_ACTIVE_RESISTANCE` remains a hard structural S/R block
- finite resistance-room distance remains diagnostic rather than a universal hard 4% gate

Timing Advisor has:

```text
ENTRY_GATE_AUTHORITY = NO
READY_AUTHORITY      = NO
QUALITY_RANKING      = NO
RISK_TARGET_OWNER    = NO
TELEGRAM_AUTHORITY   = NO
BE_AUTHORITY         = NO
RUNTIME_AUTHORITY    = NO
```

## Timing support index

The exact pre-existing telemetry weights are retained without tuning:

- parent EARLY_VALIDATED: +1
- positive Trendline20 evidence: +1
- unresolved lower Trendline20 break: -1
- TV Swing HiLo20 R1 room >= 4%: +1

This is now called **timing support index**, not quality score.

It may choose *when* to advise an earlier canonical-valid window. It may not rank expected profitability and may not reject a candidate.

## Selection

For each frozen candidate:

1. scan closed 5M cutoffs from decision anchor through frozen canonical decision;
2. rebuild the existing canonical plan causally at each cutoff;
3. reject a timing window only if the **existing canonical rules** reject that window;
4. compute Timing Advisor support telemetry;
5. supportive early window = support index >=1;
6. choose highest support index; earliest cutoff breaks ties;
7. when no supported earlier window exists, return the original frozen canonical plan.

Therefore candidate recall must remain 100%.

## Fresh holdout

All 18 symbols already seen in previous experiments are excluded.

New deterministic 12-symbol holdout:

```text
CHIPUSDT
WALUSDT
ARBUSDT
WOOUSDT
BROCCOLI714USDT
AVAXUSDT
FORMUSDT
1000CATUSDT
INTWBUSDT
MUBARAKUSDT
SAGAUSDT
BANKUSDT
```

Selection is outcome-blind:

`sha256("TIMING_ADVISOR_V1_HOLDOUT|" + symbol)`, after excluding prior symbols.

No outcome from this holdout may be used to change the V1 rule before scoring completes.
