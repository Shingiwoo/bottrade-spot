# Spot V4 Entry Plan Quality P0 Replay V2

Status: **RESEARCH EVIDENCE / HISTORICAL ACCEPTANCE FAIL / NO CANONICAL PROMOTION**

## Objective

P0 tests one narrow execution defect without changing Strategy Matrix qualification:

```text
confirmation price != execution price

5M structure permission
        ↓
1M precision structure
        ↓
causal next-open execution
        ↓
execution invalidation
```

The BS/BE boundary is unchanged. BS owns qualification and the complete trade
plan. BE receives no new strategy authority.

## Operator fixture: COTIUSDT 2026-09-17

The operator supplied TradingView 15M/5M/1M charts and the Pine
`HH & LL Scalper (v6) + Toggles` source. The Pine default is:

```text
Left Bars  = 5
Right Bars = 5
```

It labels confirmed pivot highs/lows and then applies a ZigZag-like filtering
layer before classifying HH/HL/LL/LH.

### SMC parity result

The existing `screener_v33.smc.confirmed_pivots()` primitive is not defective.
When configured with the same `5/5` pivot width, COTI major pivot locations
closely align with the operator indicator. Exact label-by-label parity is not
claimed because the Pine script applies additional alternating/zigzag filters.

The active Spot structure configuration is intentionally faster:

```text
5M internal execution = 2 / 2
15M setup structure   = 3 / 2
operator overlay      = 5 / 5
```

Therefore the repair does **not** replace the current SMC core globally.
The architectural interpretation is:

```text
2/2 or 3/2 = timely micro/setup structure
5/5        = slower confirmed structural overlay
```

### COTI chronology

The first canonical continuation signal was:

```text
decision      2026-09-17T15:09:59.999Z
entry         0.02015
invalid       0.0194210983
outcome       STOP_FIRST
MFE           +1.6873%
MAE           -3.6228%
```

The market subsequently formed:

```text
16:44Z  structural/liquidity low ≈ 0.01941
17:14Z  5M bullish CHoCH, level 0.02004
17:39Z  5M bullish BOS,   level 0.02022
18:05Z  second signal decision
```

The second canonical signal was:

```text
entry         0.02046
invalid       0.02040
outcome       TP7_HIT
MFE           +30.7429%
MAE           0.0%
```

COTI therefore demonstrates that the first invalidation sat essentially on the
liquidity-resolution low. The useful distinction is:

```text
setup / thesis invalidation
!=
post-resolution execution invalidation
```

### 1M precision structure

Using the slower 1M 5/5 structural overlay, the relevant causal sequence before
the second decision included:

```text
16:40Z low 0.01941
16:53Z HL  0.01952
17:03Z HL  0.01962
17:14Z HH  0.02022
17:22Z HL  0.02007  (confirmed 17:27Z)
17:59Z HH  0.02073  (confirmed 18:04Z)
```

The latest 1M 5/5 HL already known before the second decision was therefore
`0.02007`, not the much deeper `0.01941` sweep low.

## V2 causal contract

V2 tests two research routes.

### Route A — resolved at signal decision

```text
native 5M CHoCH
→ native 5M BOS
→ sequence remains fresh at decision
→ confirmed 1M 5/5 HL already known
→ entry only on first 1M open after decision
→ execution invalid below 1M HL + ATR buffer
```

### Route B — early signal / unresolved generation

```text
signal decision
→ NO immediate fill
→ wait for fresh post-decision 5M CHoCH
→ fresh 5M BOS
→ confirmed 1M 5/5 HL
→ first causal 1M open after BOS
→ execution invalid below 1M HL + ATR buffer
```

Backdating is a hard error.

## COTI fixture result under V2

First COTI signal is repaired causally:

```text
baseline entry            0.02015
baseline outcome          STOP_FIRST

successor route           PENDING_FRESH_5M_WITH_1M_HL
precision HL              0.02007
precision HL confirmed    17:27:59.999Z
successor entry           17:40Z @ 0.02026
execution invalid         0.0200542857
execution risk            1.0154%
successor outcome         TP1_FIRST
MFE                       +32.0336%
MAE                       -0.0987%
```

The later COTI winner is preserved:

```text
baseline                  TP1_FIRST / ultimately TP7
successor route           RESOLVED_NATIVE_5M_WITH_1M_HL
precision HL              0.02007
successor entry           18:06Z @ 0.02046
execution invalid         0.0200478571
execution risk            2.0144%
successor outcome         TP1_FIRST
MFE                       +30.7429%
MAE                       -0.0978%
```

This makes COTI a positive fixture for the architecture, not proof of a universal
entry rule.

## Full crypto-only replay

Frozen window:

```text
2026-09-07T00:00:00Z
through
2026-09-18T00:00:00Z
```

After current crypto-only exclusions and incomplete outcomes:

```text
replay rows                99
integrity PASS             99
integrity FAIL              0
legacy excluded rows       14
incomplete rows             9

STOP_FIRST defects         76
TP1_FIRST controls         23

defects closed             39 / 76 = 51.32%
positive controls retained  4 / 23 = 17.39%

successor executable       23
successor no-trade         76
successor TP1_FIRST         8
successor STOP_FIRST       14
```

Acceptance is therefore **FAIL**:

```text
minimum defect closure             80%
actual defect closure              51.32%

minimum winner retention           80%
actual winner retention            17.39%

promotion                          FORBIDDEN
```

## Strategy-family evidence

The same policy behaves materially differently by current strategy owner:

```text
CONTINUATION_V4
  total              57
  STOP_FIRST         44
  closed             28  (63.64%)
  TP1_FIRST controls 13
  retained            2  (15.38%)

MACRO_SCALP_V1
  total              42
  STOP_FIRST         32
  closed             11  (34.38%)
  TP1_FIRST controls 10
  retained            2  (20.00%)
```

This is evidence against one universal P0 execution profile.

## HH/HL discrimination check

A separate point-in-time check tested whether a bullish 1M HH/HL staircase alone
could distinguish winners.

```text
TP1_FIRST controls with recent HH+HL staircase ≈ 34.8%
STOP_FIRST defects with recent HH+HL staircase ≈ 43.4%

TP1_FIRST with >=3 bullish labels in last 4 ≈ 47.8%
STOP_FIRST with >=3 bullish labels in last 4 ≈ 55.3%
```

Therefore HH/HL is valid **structure information**, but is not by itself a
quality or entry gate. Entry still requires location, liquidity resolution,
freshness, room/risk, and strategy-specific execution semantics.

## Decision

P0 V2 is retained as reproducible negative/fixture evidence.

Do not:

- modify `screener_v33.smc` globally to 5/5;
- make 1M HH/HL a standalone READY gate;
- promote the V2 successor policy;
- mutate Strategy Matrix, canonical READY, Telegram, paper execution, live
  execution, or BE authority;
- start Profile-Specific Exit on the assumption that entry quality is solved.

The next repair must be **profile-specific entry policy**, not another universal
threshold:

```text
CONTINUATION_V4
  persistent opportunity / generation freshness
  + structural regeneration
  + execution location

MACRO_SCALP_V1
  preserve valid low-latency winner path
  + use 1M precision only where it improves invalidation geometry
  + do not force a delayed fresh-generation wait universally
```

## Binance market data boundary

Rechecked 2026-09-18 against the current official `binance/binance-spot-api-docs` repository. `rest-api.md` still defines `GET /api/v3/klines` and supports `1m`, `3m`, `5m`, `15m`, and `30m` minute intervals. The market-data-only FAQ also lists `/api/v3/klines` as public data not requiring API-key authentication.

Replay uses only this public Binance Spot kline data through the existing `BinancePublicClient`. No private account endpoint and no order endpoint is used. The replay consumes 1M and 5M closed candles and preserves point-in-time causality.

## Safety

```text
EXECUTION_EFFECT          = NONE
READY_ALLOWED             = false
CANONICAL_READY_ELIGIBLE  = false
STRATEGY_MUTATION         = false
READY_MUTATION            = false
PAPER_EXECUTION_MUTATION  = false
TELEGRAM_MUTATION         = false
LIVE_ORDER_CHANGE         = false
BE_AUTHORITY_CHANGE       = NO
SELECTION_USES_OUTCOME    = false
ENTRY_BACKDATING_ALLOWED  = false
```


## Replay Integrity Hardening V1 — 2026-09-18

P0 V2 now uses the canonical closed-candle replay guard.

```text
replay_observed_at = frozen once

decision + 24h > replay_observed_at
→ OUTCOME_HORIZON_INCOMPLETE
→ integrity FAIL
→ no outcome replay request
```

Every replay kline request is capped to `replay_observed_at`, and returned
bars with `close_time > replay_observed_at` are removed.

This fixes a replay-integrity issue discovered during P2 generator recovery; it
does not alter the P0 strategy hypothesis or improve its historical acceptance
metrics retroactively.

Fully elapsed historical smoke after the repair:

```text
rows            = 102
integrity PASS  = 102
integrity FAIL  = 0
snapshot        = 3a7217d51f3d25d268d8a88298027f5b789a2cb3eddd742cdd06c09b3171c7f4
```

See `docs/SPOT_V4_REPLAY_INTEGRITY_HARDENING_V1.md`.
