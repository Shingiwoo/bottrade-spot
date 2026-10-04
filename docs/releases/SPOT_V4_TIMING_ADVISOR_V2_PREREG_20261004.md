# Spot V4 — Timing Advisor V2 Stable Plan — preregistration

Status: **RESEARCH-ONLY / PRE-OUTCOME**

V2 corrects two architectural problems identified before this fresh holdout is scored:

1. Timing advice must not regenerate stop/target geometry.
2. A live advisor cannot choose the best support window using future cutoffs.

## Canonical boundary

BS remains owner of setup eligibility and plan validity.

Timing Advisor V2 has no authority to reject a candidate, create READY, rank expected profit, alter risk/targets, notify Telegram, or execute through BE.

Canonical timing hierarchy remains:

- 1H setup authority;
- 15M primary entry structure/timing;
- 5M execution precision.

`INSIDE_ACTIVE_RESISTANCE` remains the canonical structural S/R hard block. Finite resistance-room distance remains diagnostic.

## Stable plan identity

At every closed-5M cutoff, existing BS causal plan generation may be evaluated only to determine whether a canonical-valid plan identity exists.

Identity fingerprint:

```text
strategy
lane
support_zone_id
invalid_source
support_tier
tp1_source
```

The fingerprint must be identical for **two consecutive closed-5M cutoffs**.

At the second matching cutoff, V2 freezes:

```text
entry_zone
invalid_below
tp1
```

After freezing, current causal plan generation may only verify **identity continuity**. Its new geometry is never substituted into the frozen plan.

If identity changes or canonical validity fails before timing advice, the frozen plan is discarded and stability detection restarts.

## Fully causal timing selection

V1 selected the highest support score over the whole historical window. That is not live-causal.

V2 instead uses:

```text
stable plan exists
+ current price inside frozen entry zone
+ canonical S/R hard block clear
+ anti-chase clear
+ frozen stop < current price < frozen TP1
+ timing support index >= 1
= FIRST ELIGIBLE SUPPORTIVE WINDOW
```

The first such window is the advisory. There is no later best-window search.

Timing support weights remain unchanged from the previously preregistered telemetry:

- parent EARLY_VALIDATED: +1
- positive Trendline20 evidence: +1
- unresolved lower Trendline20 break: -1
- TV Swing HiLo20 R1 room >= 4%: +1

This remains timing support only, not a quality score.

## Fresh holdout

All 30 symbols with previously seen outcomes are excluded.

Fresh V2 holdout:

```text
BERAUSDT
BATUSDT
IDUSDT
AXLUSDT
ZAMAUSDT
SYNUSDT
1INCHUSDT
AUSDT
AAOIBUSDT
AEVOUSDT
DOTUSDT
QKCUSDT
```

No V2 rule may be changed after holdout outcome becomes available.
