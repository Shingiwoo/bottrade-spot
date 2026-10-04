# Spot V4 — Timing Advisor V4 Parent Repair Transition — preregistration

Status: **RESEARCH-ONLY / PRE-OUTCOME**

## Research question

V3 showed that independent 12H->4H->1H->15M->5M trendline hierarchy is structurally useful, but the binary rule "any 12H/4H adverse => wait" produced zero early exposure.

V4 does **not** relax parent adversity generally.

It tests one narrow hypothesis:

> When 12H remains adverse, can a formally repaired 4H structural parent plus aligned 1H/15M/5M execution evidence define a safe early timing transition without changing canonical BS authority?

## Unchanged boundaries

- BS remains owner of trade eligibility and plan identity.
- Stable-plan fingerprint still requires two consecutive causal 5M cutoffs.
- Entry zone, invalidation, and TP1 remain frozen.
- V4 cannot replace plan geometry.
- `INSIDE_ACTIVE_RESISTANCE` remains canonical hard S/R block.
- Trendlines remain independent per timeframe.
- No flat score or synthetic merged trendline is introduced.
- Canonical fallback remains authoritative.

## Parent repair transition

For LONG timing:

```text
4H ADVERSE
= lower break confirmed
+ lower reclaim not confirmed

4H FORMALLY REPAIRED
= lower break confirmed
+ lower reclaim confirmed
+ current close above lower trendline
```

The only new early path under macro adversity is:

```text
12H adverse
+ 4H FORMALLY REPAIRED
+ 1H supportive and non-adverse
+ 15M supportive and non-adverse
+ 5M supportive and non-adverse
= EARLY_PARENT_REPAIR
```

A merely bullish/supportive 4H state is **not enough**. Formal lower-trendline reclaim is required.

If 4H itself remains adverse:

```text
WAIT_4H_ADVERSE
```

regardless of lower-timeframe bullishness.

If 12H remains adverse and the complete repair transition is not present:

```text
WAIT_MACRO_ADVERSE
```

## Normal parent-clear paths

When 12H is clear or unavailable and 4H is non-adverse:

```text
15M ready + 5M ready + 1H supportive/non-adverse
=> IDEAL

15M ready + 5M ready + 1H not yet supportive/non-adverse
=> EARLY_LTF_LEADING
```

Only the first causal eligible maturity state after stable-plan formation may generate advice.

## Why this remains an advisor

Parent adversity affects only the ability to **advance execution timing**.

It never changes:

```text
canonical BS candidate validity
canonical READY authority
canonical plan identity
canonical fallback
BE execution authority
```

## Fresh holdout

All 54 symbols whose outcomes were already exposed by previous MTF / Timing Advisor research are excluded.

Fresh V4 holdout:

```text
FLUXUSDT
THEUSDT
INJUSDT
WINUSDT
STRAXUSDT
BABABUSDT
SNDKBUSDT
CETUSUSDT
XTZUSDT
PYTHUSDT
LSKUSDT
XECUSDT
```

Selection is deterministic and outcome-blind.

No V4 rule may change after holdout outcome becomes available.
