# Spot V4 — Macro Target Tick Ceiling V1

Status: **DEPLOYED / RUNTIME HASH PARITY PASS / NATURAL CYCLE PASS**

Date: 2026-09-20

Base:

```text
main@4a58292bd90bf471a687448506d5995e8a3ceca4
```

## Problem

P2 V3.2 found:

```text
MACRO_SCALP_V1 owner plans = 209
TARGET_GEOMETRY_DEFECT     = 206
```

The defect was decomposed by execution-policy version:

```text
policy 1.0.0 = 43 legacy rows
policy 2.0.0 = 3 transitional rows
policy 2.1.0 = 163 current-policy rows
```

The 206 V3.2 target defects reconcile exactly as:

```text
43  policy-1.0 legacy raw target mismatch
3   policy-2.0 raw target mismatch
160 policy-2.1 tick-floor normalization mismatch
---
206
```

## Root cause

Current policy 2.1 already constructs raw Macro TP1 as:

```text
required_edge = max(4%, 2R)
```

All 163 frozen policy-2.1 raw plans satisfy that contract.

The adapter then normalized the canonical TP1 with the generic LONG target rule:

```text
TARGET -> ROUND_FLOOR
```

For a minimum target this is semantically wrong. Flooring a valid 4% raw target
can move the exchange-grid price below the already-approved minimum edge.

Frozen evidence:

```text
current policy rows          = 163
raw contract PASS            = 163/163
TARGET_FLOOR contract PASS   =   3/163
TP1_MIN_CEIL contract PASS   = 163/163

entry unchanged              = 163/163
stop unchanged               = 163/163
target delta <= 1 tick       = 163/163
```

The maximum observed correction was one tick, equal to about 0.335571% of entry
for the coarsest low-priced fixture.

## Binance contract

Binance Spot `PRICE_FILTER` requires order prices to be valid on the symbol's
`tickSize` grid. It does not prescribe application-side floor rounding for a
SELL target.

Therefore two separate requirements apply:

```text
exchange validity:
  target lies on tick grid

BS target integrity:
  canonical minimum TP1 does not fall below the approved minimum edge
```

## Repair

Only the Macro canonical minimum TP1 changes normalization role:

```text
ENTRY          -> nearest tick
STOP           -> floor tick
TP1 minimum    -> ceil tick
later targets  -> floor tick
```

The new role is:

```text
TARGET_MINIMUM
→ ROUND_CEILING
```

This preserves a one-sided lower-bound contract.

The raw policy remains unchanged:

```text
min TP1 edge = 4%
min RR       = 2R
max risk     = 2%
room distance = observational
inside active resistance = hard block
```

A one-tick exchange-grid overshoot above the raw 4% construction is allowed
because the 4% value is a minimum tradable edge and later targets may already
be higher. This does not relax entry, risk, stop, anti-chase or resistance
semantics.

## Version reconciliation

The active policy source already declared:

```text
policy_version   = 2.1.0
strategy_version = 1.2.1-paper
```

but the Strategy Registry and adapter emitted `1.2.0-paper`.

This repair aligns future signals to:

```text
MACRO_SCALP_V1@1.2.1-paper
```

Dedup remains safe because the immutable store deduplicates on:

```text
strategy_id | symbol | source_identity
```

not strategy version.

Therefore a version bump cannot republish an old `detection_id` as a new signal.

## Historical immutability

No historical signal is rewritten.

```text
policy 1.0.0 rows = 43
policy 2.0.0 rows = 3
legacy rows total = 46
```

Those rows remain historical evidence under their original contracts.

The repair scope is:

```text
FUTURE_MACRO_SCALP_POLICY_2_1_SIGNAL_FORMATION_ONLY
```

## Research evidence

Artifact:

```text
research/fixtures/spot_v4_macro_target_geometry_reconciliation_v1.json
```

Dataset SHA:

```text
3f8c36ec7854f4e89d21d4394cd8bc1713ed5efa82b665aa7dcb1b042030426b
```

Fixture SHA before closeout:

```text
5a19d4170e9fb33442014a7e98bdeedad899ee82974753ffb6ba4f7c27f2877b
```

## Validation before merge

Targeted suite:

```text
43/43 PASS
```

Broad related regression:

```text
113/113 PASS
```

The broad suite covers MSP lifecycle, Macro qualification, TP1/room decoupling,
dynamic target ladder, crypto-only notification guard, SOP Analysis Packet,
V3.1 causal freeze, V3.2 failure decomposition and global full-plan audit.

## Safety boundary

```text
CONTINUATION_V4_CHANGE       = NO
ENTRY_CHANGE                 = NO
STOP_CHANGE                  = NO
RISK_CAP_CHANGE              = NO
ROOM_POLICY_CHANGE           = NO
ANTI_CHASE_CHANGE            = NO
PROFILE_CHANGE               = NO
HISTORICAL_SIGNAL_REWRITE    = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
```

Runtime deployment is not claimed by this document until merged-main bytes are
deployed and verified.


## Deployment closeout — 2026-09-20

Code PR:

```text
PR     = #152
MERGE  = 80aef864256ddc87399c9ff0414669d1d7ca4a28
```

Controlled deploy copied only the merged-main
`screener_v33/spot_v4/multi_strategy_paper.py` bytes into the active PAPER
runtime.

```text
PRE_RUNTIME_SHA =
95150bbc4fff7963df8da97803b70dd8c1e387a9fbaea61330c68026e551f2c9

MERGED_SOURCE_SHA =
a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0

POST_RUNTIME_SHA =
a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0

RUNTIME_HASH_PARITY = PASS
```

Pre-deploy backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_macro_target_tick_ceiling_v1/
multi_strategy_paper.py.pre-20260920T031046Z

SHA256 =
95150bbc4fff7963df8da97803b70dd8c1e387a9fbaea61330c68026e551f2c9
```

No service or timer restart was performed.

The active systemd owner is a one-shot runner triggered every minute. The first
verified natural cycle that started after deployment:

```text
deploy_at             = 2026-09-20T03:10:46Z
natural_cycle_start   = 2026-09-20T03:12:24Z
natural_cycle_exit    = 2026-09-20T03:12:56Z
exit_status           = 0
result                = success
summary_observed_at   = 2026-09-20T03:12:24.794121Z
errors                = 0
signal_count          = 373
created Macro         = 0
created Continuation  = 0
```

No new Macro signal was emitted in that verification cycle because its current
eligible observer rows were stale. This is not a failed acceptance condition:
the runner loaded the deployed source on a post-deploy invocation and completed
without errors.

Runtime smoke confirms:

```text
MACRO_REGISTRY_VERSION        = 1.2.1-paper
MACRO_POLICY_VERSION          = 2.1.0
MACRO_POLICY_STRATEGY_VERSION = 1.2.1-paper

TARGET_MINIMUM(0.048256, tick=0.0001) = 0.0483
later TARGET(0.048256, tick=0.0001)   = 0.0482
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_macro_target_tick_ceiling_v1/deploy.receipt.txt

SHA256 =
3f9d714af6e9719c0ad3975f3df2ea65b36c2c6665236ebdc91d33eb2749b979
```

After deployment, `origin/main` advanced only through ZigZag research
documentation/fixtures. The Macro owner source was unchanged and current-main
to runtime parity remained:

```text
a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0
```

Final deployment boundaries:

```text
SERVICE_RESTART          = NO
TIMER_RESTART            = NO
HISTORICAL_SIGNAL_REWRITE= NO
CONTINUATION_CHANGE      = NO
ENTRY_CHANGE             = NO
STOP_CHANGE              = NO
RISK_CAP_CHANGE          = NO
ROOM_POLICY_CHANGE       = NO
ANTI_CHASE_CHANGE        = NO
BE_CHANGE                = NO
LIVE_ORDER_CHANGE        = NO
```
