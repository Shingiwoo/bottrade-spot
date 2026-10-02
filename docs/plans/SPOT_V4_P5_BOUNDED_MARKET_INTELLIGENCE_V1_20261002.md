# Spot V4 — P5 Bounded Market Intelligence Capability V1

Status: **SOURCE READY / RESEARCH ONLY / LEGACY MI NOT REACTIVATED**
Date: **2026-10-02**
Roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

## 1. Purpose

P5 adds the smallest Market Intelligence capability that materially helps BS
answer:

```text
Is market participation broad or narrow?
Is the current opportunity leading or lagging its cross section?
Is the signal an isolated mover or part of wider participation?
```

It does not create a second market-data stack and does not make trading
decisions.

## 2. MI-R0 current source / resource audit

Legacy CQMI artifacts still exist:

```text
spot_v4_candidate_quality_mi_forward_shadow_v1   ~1.6 MB
spot_v4_candidate_quality_mi_forward_shadow_v1_1 ~12 MB
```

Their latest summaries are stale from 2026-09-19.

Service state at audit:

```text
spot-v4-candidate-quality-mi-forward-shadow-v1.service
= inactive / static

spot-v4-candidate-quality-mi-forward-shadow-v1-1.service
= inactive / static

spot-v4-never-ready-forward-outcome-tracker-v1.service
= inactive / static
```

The old `/home/market-intelligence-research` tree occupies about 442 MB, but
most historical MI research is August/early September material. The active
exception is the internal Fresh Rotation snapshot, currently refreshed by
BOTTRADE-SPOT itself.

Host headroom at audit:

```text
RAM total     = 11 GiB
RAM available = 7.8 GiB
/home free    = 223 GiB
```

Resource headroom exists, but that is not a reason to reactivate the legacy
stack. The current BS already owns enough market cross-section data to implement
bounded MI without another provider loop.

Verdict:

```text
MI_CAPABILITY_NEEDED = YES
LEGACY_MI_STACK_REACTIVATION = NO
FULL_MI_REACTIVATION_NOW = NO
```

## 3. Existing active data reused

P5 V1 reads only existing snapshots:

```text
/home/market-intelligence-research/
fresh_rotation_top10_latest.json

/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_unified_opportunity_v1/latest.json

/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_unified_market_context_v1/latest.json
```

Fresh Rotation already contains:

```text
SPOT_V4_MARKET_MOVER_ROTATION_V2
eligible cross section = 265 symbols
windows = 1h / 4h / 24h
source = BINANCE_SPOT_PUBLIC
changes_admission = false
changes_score = false
```

Therefore P5 introduces:

```text
new Binance request = 0
new provider request = 0
new scheduler = 0
new service = 0
```

## 4. MI-R1 breadth / participation

Live dry-run snapshot:

```text
eligible cross-section = 265 symbols

1h:
positive = 81 / 265 = 30.57%
negative = 173 / 265 = 65.28%
median   = -0.357%
>= +1%   = 19
<= -1%   = 49

4h:
positive = 159 / 265 = 60.00%
negative = 103 / 265 = 38.87%
median   = +0.396%
>= +1%   = 90
<= -1%   = 59

24h:
positive = 130 / 265 = 49.06%
negative = 135 / 265 = 50.94%
median   = -0.023%
>= +1%   = 82
<= -1%   = 103
```

Multi-window alignment:

```text
UP on 1h + 4h + 24h   = 48
DOWN on all 3 windows = 57
MIXED                 = 160
```

These are descriptive measurements only. P5 V1 deliberately does not map them
to BUY / WAIT / SKIP or to a Dynamic Market Window.

## 5. MI-R2 cross-sectional intelligence

Current Unified BS opportunity count during dry run:

```text
73
```

Exact current-snapshot overlays:

```text
68 / 73 = 93.15%
```

Each successful overlay contains:

```text
opportunity_id
market_context_id
symbol

1h / 4h / 24h change
gainer rank
cross-section size
gainer percentile
market median change
coin change minus market median
window alignment

existing BS source class
existing macro regime
existing resilience class
existing RS vs BTC
```

This allows future research to distinguish:

```text
coin strength because whole market is strong
vs
coin-specific relative leadership
vs
isolated / narrow participation
```

without giving MI decision authority.

## 6. Five fail-closed overlays

Five current opportunities were not present in the active 265-symbol market
cross-section:

```text
BLURUSDT
CGPTUSDT
GNSUSDT
HOLOUSDT
XVSUSDT
```

P5 does not search old snapshots to fill these rows.

Result:

```text
MI_SYMBOL_NOT_IN_CURRENT_CROSS_SECTION
```

This is deliberate. Missing current evidence remains missing.

## 7. MI-R4 exact MI -> BS contract

P5 exact downstream identity is:

```text
opportunity_id
+
market_context_id
+
symbol
```

The global cross-section is looked up by symbol only **inside the same current
point-in-time MI snapshot** after exact BS identity is established.

Forbidden:

```text
historical symbol-only join
time-window-only join
retrospective nearest-match join
future outcome join
MI-driven canonical ranking
MI-driven READY mutation
```

Freshness boundary:

```text
MI source age at Market Context <= 1800 seconds
```

Outside that bound the overlay fails closed.

## 8. Dynamic Market Window

```text
STATUS = DEFERRED_UNTIL_FORWARD_EVIDENCE
ENABLED = false
```

P5 V1 first establishes stable breadth and cross-sectional measurements.
A market-window classifier must not be invented from a single current snapshot.

## 9. Binance documentation compatibility

Official Binance Spot API documentation was rechecked on 2026-10-02.

The current Spot REST Market API exposes public market endpoints including
aggregate trades, order book, klines/candlesticks, rolling-window statistics,
24-hour ticker statistics, price ticker and book ticker. Request weights vary by
endpoint and depth.

P5 V1 avoids additional rate-limit load because it consumes the BS-owned Fresh
Rotation cross-section already built from Binance Spot public data.

## 10. Implementation

```text
screener_v33/spot_v4/p5_bounded_market_intelligence_v1.py
scripts/spot_v4_p5_bounded_market_intelligence_v1.py
tests/test_spot_v4_p5_bounded_market_intelligence_v1.py
```

Validation:

```text
focused tests = 6 / 6 PASS
py_compile = PASS
live VPS dry run = PASS_P5_BOUNDED_MI
source contract failures = 0
```

## 11. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

Opportunity mutation = false
Market Context mutation = false
Lane mutation = false
Strategy mutation = false
Profile mutation = false
Entry mutation = false
Qualification mutation = false
Target mutation = false
Exit mutation = false
READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false

legacy MI stack reactivated = false
new scheduler = false
new market request = false
Dynamic Market Window = false
```

## 12. P5 checkpoint

```text
P5.1 MI-R0 source/resource audit       = COMPLETE
P5.2 MI-R1 breadth / participation     = READY
P5.3 MI-R2 cross-sectional intelligence = READY
P5.4 MI-R4 exact MI->BS read-only contract = READY
P5.5 Dynamic Market Window             = DEFERRED
persistent density                     = DEFERRED
```
