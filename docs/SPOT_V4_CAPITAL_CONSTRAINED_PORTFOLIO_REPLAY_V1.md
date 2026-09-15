# SPOT V4 Capital-Constrained Portfolio Replay V1

**Status:** `HISTORICAL / HOLD / NOT PROMOTED`

**Documentation impact:** `DOC_IMPACT=DOC_ONLY`

**Repository baseline:** `main@6d176814ebb5f6dc3ec96239780a916347843221`

**Date:** 2026-09-15

**Scope:** frozen Spot historical replay only. No runtime, READY, PAPER execution, Telegram, BE, strategy, or Live mutation.

**Potential reuse:** this document may be used later as a research reference for a Futures project, but the numerical results are Spot-specific and MUST NOT be copied into Futures as validated expectancy or sizing without a separate Futures replay.

---

## 1. Purpose

This document freezes the latest portfolio-capital findings from the previously agreed historical strategy cohort.

The main questions are:

```text
1. How many signals were generated per day/week?
2. If capital is limited, how many of those signals can actually be funded?
3. How does exit management change cash recycling?
4. What is the realized win rate of the trades that were actually funded?
5. How much profit is produced for starting capital $300 / $600 / $1,000 / $2,000 / $5,000?
6. What happens when max_positions=4 is enforced?
7. Why quality/ranking is required before giving capital to every structurally-valid setup?
```

This replay intentionally uses the older frozen strategy cohort and does not regenerate entries from the current runtime strategy.

---

## 2. Frozen cohort

The exact cohort is:

```text
BASELINE = 902
QUALIFIED RE-ENTRY = 24
TOTAL ATTEMPTS = 926
```

Baseline composition:

```text
INITIAL      = 364
CONTINUATION = 538
```

The 24 re-entry attempts use the previously frozen structural recovery contract:

```text
baseline generation stops
→ thesis remains structurally alive
→ structural liquidity sweep
→ reclaim
→ 15M acceptance
→ meaningful BOS
→ retest
→ causal 5M execution
→ fresh generation / fresh plan
```

Frozen re-entry qualifier:

```text
risk >= 1%
risk <= 4%
retest -> entry <= 120 minutes
```

No current runtime signal generation is used in this capital replay.

---

## 3. Evaluation period and time zone

The frozen cohort covers ten observed calendar days:

```text
2026-09-04 through 2026-09-13
Timezone for reporting = WIB / UTC+7
```

This matters because the `30-day` values later in this document are only linear run-rate illustrations from ten observed days.

They are **NOT** a one-month historical backtest.

---

## 4. Signal frequency

### 4.1 Daily signal count

| Date WIB | Total | Initial | Continuation | Re-entry |
|---|---:|---:|---:|---:|
| 2026-09-04 | 50 | 23 | 26 | 1 |
| 2026-09-05 | 94 | 23 | 68 | 3 |
| 2026-09-06 | 68 | 15 | 48 | 5 |
| 2026-09-07 | 54 | 20 | 33 | 1 |
| 2026-09-08 | 65 | 27 | 35 | 3 |
| 2026-09-09 | 74 | 33 | 39 | 2 |
| 2026-09-10 | 81 | 50 | 30 | 1 |
| 2026-09-11 | 147 | 43 | 102 | 2 |
| 2026-09-12 | 160 | 72 | 85 | 3 |
| 2026-09-13 | 133 | 58 | 72 | 3 |
| **TOTAL** | **926** | **364** | **538** | **24** |

Observed frequency:

```text
average = 92.6 signals/day
minimum = 50 signals/day
maximum = 160 signals/day
```

Mechanical run-rate only:

```text
7-day equivalent  ≈ 648.2 signals
30-day equivalent ≈ 2,778 signals
```

These values describe opportunity generation, not the number that should be traded.

### 4.2 Weekly split

| Week starting | Observed days | Total | Initial | Continuation | Re-entry |
|---|---|---:|---:|---:|---:|
| 2026-08-31 | Sep-04..Sep-06 | 212 | 61 | 142 | 9 |
| 2026-09-07 | Sep-07..Sep-13 | 714 | 303 | 396 | 15 |

The second week shows materially higher opportunity congestion.

---

## 5. Position sizing contract used by the capital simulation

Fixed notional per accepted attempt:

```text
NORMAL / BASELINE ENTRY = $300
QUALIFIED RE-ENTRY      = $140
```

This means starting capital does not change per-trade notional in this test.

For example:

```text
starting capital $600
→ at most two fresh $300 baseline positions can be opened immediately
→ partial exits / stops release cash
→ released cash can fund later opportunities
```

The simulator is chronological. Capital cannot be reused until an actual replay exit event releases it.

---

## 6. Full exit-management contract

The capital replay compares three baseline allocation models while keeping the same entry timestamps and structural stops.

### 6.1 TP1 / TP2 levels

```text
TP1 = +4% from actual entry
TP2 = +8% from actual entry
```

TP1 is a target distance, not the old incorrectly-coupled `resistance room >=4%` concept.

### 6.2 60 / 20 / 20

```text
60% closes at TP1 +4%
20% closes at TP2 +8%
20% remains runner
```

Runner behavior in this capital benchmark:

```text
TP2 reached
→ runner stop moves to entry / breakeven
→ if BE is not touched, runner remains until 24h horizon
```

### 6.3 50 / 20 / 30

```text
50% closes at TP1 +4%
20% closes at TP2 +8%
30% remains runner
```

Runner uses the same benchmark BE-after-TP2 rule.

### 6.4 30 / 30 / 40

```text
30% closes at TP1 +4%
30% closes at TP2 +8%
40% remains runner
```

Runner again uses benchmark BE-after-TP2 for this portfolio replay.

### 6.5 Re-entry exit

Qualified re-entry is kept separate:

```text
RE-ENTRY = 100% TP1 exit
TP1      = +4%
```

Historical re-entry evidence previously favored full TP1 more than giving that small sample a large runner.

### 6.6 24h horizon behavior

If a trade has not fully exited by TP/SL/BE within 24 hours:

```text
remaining fraction closes at the last available 5M close inside the 24h horizon
```

For a runner that already reached TP2, the BE floor is preserved, so a surviving horizon runner cannot be booked below entry under this benchmark.

### 6.7 Conservative same-bar ordering

If the same 5M candle touches a stop and a target whose intrabar order cannot be known:

```text
STOP is assumed first
```

This is intentionally conservative.

---

## 7. How realized return is calculated

A partial-exit trade is evaluated by weighting each realized leg by its fraction of the original notional.

General form:

```text
trade return %
= sum(exit_fraction × leg_return_pct)
```

Example: 60/20/20 reaches TP1 and TP2, then runner exits at BE:

```text
(0.60 × +4%)
+ (0.20 × +8%)
+ (0.20 ×  0%)
= +4.00%
```

Example: 60/20/20 reaches TP1, then the remaining 40% stops at -3% before TP2:

```text
(0.60 × +4%)
+ (0.40 × -3%)
= +1.20%
```

Therefore a trade can be economically positive even when the remainder later stops.

This is why `TP1 hit rate` and `realized trade win rate` are different metrics.

---

## 8. Win-rate definition used in the simulation

### 8.1 Gross realized win

An **accepted trade** is classified only after the complete exit policy has produced its final realized return.

```text
WIN  = final gross realized PnL > 0
LOSS = final gross realized PnL < 0
FLAT = final gross realized PnL = 0
```

Primary reported win rate:

```text
WIN_RATE_ALL
= WIN / ACCEPTED × 100%
```

When flat trades exist, a second decisive form can be used:

```text
DECISIVE_WIN_RATE
= WIN / (WIN + LOSS) × 100%
```

Flat trades are excluded only from the decisive denominator.

### 8.2 Fee-adjusted win

The existing sensitivity model deducts:

```text
0.10% entry
+0.10% weighted exit
=0.20 percentage points per accepted attempt
```

For win/loss classification under that sensitivity:

```text
FEE_ADJUSTED_RETURN = GROSS_RETURN - 0.20 percentage points

FEE_WIN  = FEE_ADJUSTED_RETURN > 0
FEE_LOSS = FEE_ADJUSTED_RETURN < 0
```

This is only a sensitivity model. It is not a claim about the actual account fee tier.

### 8.3 TP1 hit rate is NOT the portfolio win rate

Do not calculate portfolio win rate as:

```text
number that touched TP1 / total signals
```

That metric answers a different question.

The capital replay win rate answers:

```text
Of the opportunities that the simulated account could actually fund,
how many finished economically positive after the complete exit policy?
```

---

## 9. Capital simulation mechanics

Chronological event ordering:

```text
1. process partial/final exits at timestamp T
2. return released cash to available balance
3. evaluate entries arriving at timestamp T
4. accept only when enough cash is available
5. otherwise mark signal SKIPPED_CASH
```

Primary deterministic tie handling:

```text
same timestamp entries
→ deterministic symbol/id order
```

Because multiple signals often arrive simultaneously, a second sensitivity test randomizes same-timestamp ordering for 200 runs.

Important detail:

```text
fees are NOT deducted from cash available for subsequent entries
```

The capacity simulation recycles gross proceeds, while fee impact is reported separately as sensitivity. Therefore capital capacity is slightly optimistic relative to an account where fees immediately reduce available cash.

Slippage and historical order-book execution are not modeled.

---

## 10. All-signal capital requirement

To fund all 926 attempts under the fixed $300 / $140 sizing:

| Baseline exit | Minimum initial cash with recycling | Peak committed principal | Peak open positions |
|---|---:|---:|---:|
| 60/20/20 | **$28,047.75** | $28,540 | 115 |
| 50/20/30 | $28,913.10 | $29,380 | 115 |
| 30/30/40 | **$30,255.04** | **$30,760** | 115 |

The 60/20/20 model needs less starting cash because 60% is released at TP1, allowing faster recycling.

The 30/30/40 model retains more capital for the runner and therefore has the largest capital requirement.

### Peak congestion

For 30/30/40, the peak occurred around:

```text
2026-09-12 18:49 WIB
open lots             = 115
peak principal         = $30,760
baseline               = 113
re-entry               = 2
INITIAL baseline       = 50
CONTINUATION baseline  = 63
unique symbols         = 108
```

The largest same-timestamp entry batch was:

```text
2026-09-11 20:54 WIB
15 signals
all 15 = CONTINUATION
```

If all were baseline-sized at $300, that single batch alone would require $4,500 of fresh capital.

---

## 11. Capital-constrained results: full exit-policy comparison

The table below uses no max-position cap, so only available cash limits acceptance.

`Gross WR` is the realized win rate after the complete exit policy.

`Fee WR` repeats the classification after the 0.20 percentage-point fee sensitivity.

| Exit | Start | Accepted | Coverage | Win/Loss/Flat | Gross WR | Fee WR | Gross PnL | Fee-sensitive PnL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 60/20/20 | $300 | 25 | 2.70% | 13/12/0 | 52.00% | 52.00% | +$27.88 | +$17.04 |
| 60/20/20 | $600 | 69 | 7.45% | 33/36/0 | 47.83% | 47.83% | +$148.24 | +$111.64 |
| 60/20/20 | $1,000 | 117 | 12.63% | 50/67/0 | 42.74% | 42.74% | +$229.94 | +$163.90 |
| 60/20/20 | $2,000 | 215 | 23.22% | 83/132/0 | 38.60% | 38.60% | +$257.12 | +$131.32 |
| 60/20/20 | $5,000 | 519 | 56.05% | 180/338/1 | 34.68% | 34.68% | +$545.85 | +$240.85 |
| 50/20/30 | $300 | 27 | 2.92% | 13/14/0 | 48.15% | 48.15% | +$24.08 | +$13.00 |
| 50/20/30 | $600 | 66 | 7.13% | 34/32/0 | **51.52%** | **51.52%** | **+$195.49** | **+$161.33** |
| 50/20/30 | $1,000 | 121 | 13.07% | 50/71/0 | 41.32% | 41.32% | +$203.25 | +$135.77 |
| 50/20/30 | $2,000 | 214 | 23.11% | 86/128/0 | 40.19% | 40.19% | **+$297.52** | **+$173.60** |
| 50/20/30 | $5,000 | 490 | 52.92% | 171/318/1 | 34.90% | 34.69% | +$531.39 | **+$243.15** |
| 30/30/40 | $300 | 24 | 2.59% | 12/12/0 | 50.00% | 50.00% | **+$29.16** | **+$19.56** |
| 30/30/40 | $600 | 63 | 6.80% | 25/38/0 | 39.68% | 39.68% | +$121.71 | +$88.71 |
| 30/30/40 | $1,000 | 103 | 11.12% | 38/65/0 | 36.89% | 35.92% | +$193.78 | +$135.82 |
| 30/30/40 | $2,000 | 200 | 21.60% | 63/137/0 | 31.50% | 30.50% | +$177.71 | +$62.19 |
| 30/30/40 | $5,000 | 464 | 50.11% | 137/327/0 | 29.53% | 28.45% | +$385.94 | +$112.34 |

The main portfolio lesson is that the allocation with the best equal-notional per-signal result is not necessarily the best under limited capital.

Cash recycling changes which later opportunities can be funded.

---

## 12. Why win rate falls as capital grows

The declining win rate at larger capital does not imply the sizing itself causes losing trades.

It reflects selection:

```text
small account
→ only a small subset can be funded

larger account
→ more marginal opportunities are also funded
→ gross win rate falls
```

For example under 30/30/40:

```text
$300  : 24 accepted, 12 wins / 12 losses = 50.00%
$600  : 63 accepted, 25 wins / 38 losses = 39.68%
$1,000: 103 accepted, 38 wins / 65 losses = 36.89%
$2,000: 200 accepted, 63 wins / 137 losses = 31.50%
$5,000: 464 accepted, 137 wins / 327 losses = 29.53%
```

This is direct evidence that more available capital should not automatically mean more trades.

It strengthens the need for BS-side setup quality, regime quality, ranking, and capital priority.

---

## 13. Primary daily report: 30/30/40 + re-entry TP1_100

Trade PnL is attributed to the entry date for reporting. Capital availability itself still uses real partial-exit timestamps.

| Date WIB | Signals generated | $300 gross | $600 gross | $1,000 gross | $2,000 gross | $5,000 gross |
|---|---:|---:|---:|---:|---:|---:|
| Sep-04 | 50 | -$8.57 | +$14.55 | +$84.71 | +$121.54 | +$160.91 |
| Sep-05 | 94 | +$13.75 | +$39.31 | +$36.31 | +$59.67 | +$174.82 |
| Sep-06 | 68 | -$2.15 | -$35.21 | -$25.72 | -$40.17 | +$38.75 |
| Sep-07 | 54 | +$3.12 | -$15.01 | +$4.73 | +$41.98 | +$12.09 |
| Sep-08 | 65 | -$12.74 | +$51.15 | +$45.87 | +$29.94 | +$59.48 |
| Sep-09 | 74 | +$8.99 | +$29.08 | +$70.04 | +$32.18 | -$31.47 |
| Sep-10 | 81 | -$2.59 | -$11.17 | -$17.51 | -$74.02 | -$90.29 |
| Sep-11 | 147 | +$4.97 | +$23.24 | -$17.16 | +$4.85 | -$12.27 |
| Sep-12 | 160 | +$2.85 | +$9.46 | +$24.07 | +$39.01 | +$63.67 |
| Sep-13 | 133 | +$21.54 | +$16.32 | -$11.55 | -$37.28 | +$10.26 |

A larger account sometimes produces a worse day because it funds more weak setups.

Sep-10 is a clear example:

```text
81 opportunities generated
$300 gross PnL  = -$2.59
$600 gross PnL  = -$11.17
$1,000 gross PnL= -$17.51
$2,000 gross PnL= -$74.02
$5,000 gross PnL= -$90.29
```

---

## 14. Primary weekly report: 30/30/40

### Week 1: Sep-04 through Sep-06

| Start capital | Accepted | Gross PnL | Fee-sensitive PnL | Gross win rate |
|---:|---:|---:|---:|---:|
| $300 | 8 | +$3.03 | +$0.47 | 50.00% |
| $600 | 17 | +$18.64 | +$10.68 | 35.29% |
| $1,000 | 27 | +$95.30 | +$80.70 | 40.74% |
| $2,000 | 50 | +$141.03 | +$112.95 | 36.00% |
| $5,000 | 120 | +$374.48 | +$304.72 | 38.33% |

### Week 2: Sep-07 through Sep-13

| Start capital | Accepted | Gross PnL | Fee-sensitive PnL | Gross win rate |
|---:|---:|---:|---:|---:|
| $300 | 16 | +$26.13 | +$19.09 | 50.00% |
| $600 | 46 | +$103.07 | +$78.03 | 41.30% |
| $1,000 | 76 | +$98.48 | +$55.12 | 35.53% |
| $2,000 | 150 | +$36.68 | **-$50.76** | 30.00% |
| $5,000 | 344 | +$11.47 | **-$192.37** | 26.45% |

The second week is the clearest portfolio-quality warning:

```text
more capital
→ more marginal setups accepted
→ fee-adjusted PnL can deteriorate materially
```

---

## 15. Average funded trades and PnL per observed day

Primary 30/30/40 result:

| Start capital | Accepted/day | Gross/day | Fee-sensitive/day |
|---:|---:|---:|---:|
| $300 | 2.4 | +$2.92 | +$1.96 |
| $600 | 6.3 | +$12.17 | +$8.87 |
| $1,000 | 10.3 | +$19.38 | +$13.58 |
| $2,000 | 20.0 | +$17.77 | +$6.22 |
| $5,000 | 46.4 | +$38.59 | +$11.23 |

The market generated 92.6 frozen opportunities/day on average, but an account should not attempt to fund all 92.6 merely because capital is available.

---

## 16. 7-day and 30-day run-rate illustration

These values are linear extrapolations from the ten observed days and must never be presented as a one-month backtest or guaranteed monthly return.

### 16.1 60/20/20

| Capital | 7d gross | 30d gross | 30d fee-sensitive |
|---:|---:|---:|---:|
| $300 | +$19.51 | +$83.63 | +$51.11 |
| $600 | +$103.77 | +$444.71 | +$334.91 |
| $1,000 | +$160.96 | +$689.81 | +$491.69 |
| $2,000 | +$179.98 | +$771.36 | +$393.96 |
| $5,000 | +$382.09 | +$1,637.54 | +$722.54 |

### 16.2 50/20/30

| Capital | 7d gross | 30d gross | 30d fee-sensitive |
|---:|---:|---:|---:|
| $300 | +$16.86 | +$72.24 | +$39.00 |
| $600 | +$136.84 | +$586.46 | +$483.98 |
| $1,000 | +$142.27 | +$609.74 | +$407.30 |
| $2,000 | +$208.26 | +$892.56 | +$520.80 |
| $5,000 | +$371.98 | +$1,594.18 | +$729.46 |

### 16.3 30/30/40

| Capital | 7d gross | 30d gross | 30d fee-sensitive |
|---:|---:|---:|---:|
| $300 | +$20.41 | +$87.48 | +$58.68 |
| $600 | +$85.20 | +$365.13 | +$266.13 |
| $1,000 | +$135.65 | +$581.35 | +$407.47 |
| $2,000 | +$124.40 | +$533.13 | +$186.57 |
| $5,000 | +$270.16 | +$1,157.83 | +$337.03 |

Do not choose an exit policy from these run-rate values alone. They are path-dependent because each exit policy releases cash at different times, which changes the set of later trades that can be funded.

---

## 17. Max-positions constraint

The replay was also evaluated with:

```text
MAX_POSITIONS = 4
```

This creates a hard portfolio bottleneck independent of available cash.

Under 30/30/40:

| Capital | Accepted without slot cap | Accepted with max 4 |
|---:|---:|---:|
| $300 | 24 | 24 |
| $600 | 63 | 63 |
| $1,000 | 103 | 103 |
| $2,000 | 200 | ~102 |
| $5,000 | 464 | ~102 |

Once cash is sufficient to keep four positions occupied, adding capital no longer materially improves opportunity capture.

Because historical peak concurrency was 115, a four-position portfolio cannot take all signals regardless of account size.

The correct response is not to increase the limit to 115 automatically. It is to improve selection and ranking.

---

## 18. Same-timestamp selection sensitivity

When cash is limited, multiple simultaneous signals compete for the same capital.

For 30/30/40, 200 randomized same-timestamp ordering runs produced:

| Capital | Accepted min/median/max | Fee-sensitive PnL min | Median | Max |
|---:|---|---:|---:|---:|
| $300 | 21 / 24 / 32 | -$2.57 | +$19.72 | +$126.35 |
| $600 | 45 / 61 / 71 | -$33.96 | +$89.41 | +$217.25 |
| $1,000 | 97 / 110 / 123 | -$18.78 | +$90.49 | +$277.35 |
| $2,000 | 189 / 204 / 215 | -$36.58 | +$140.19 | +$328.39 |
| $5,000 | 457 / 471 / 486 | +$27.59 | +$232.31 | +$361.73 |

This is strong evidence that deterministic admission without quality ranking can make realized portfolio results depend heavily on arbitrary tie ordering.

---

## 19. Exit-management research beyond this capital benchmark

The capital replay deliberately uses the simple BE-after-TP2 benchmark. It does **not** silently inject later structural-runner research.

The broader exit research currently consists of the following stages.

### 19.1 After TP1: breathing room is necessary

Frozen baseline TP1-first cases showed that most eventual TP2 continuations revisit TP1 and many pull substantially below TP1 before continuing.

Therefore:

```text
TP1 hit
→ immediate TP1-lock on the remainder
```

is too aggressive for normal continuation.

Immediate BE after TP1 is less destructive than a TP1 lock but still removes some trades that later reach TP2.

### 19.2 After TP2: normal continuation structural runner

The current research candidate for normal continuation is:

```text
TP1 partial
→ TP2 partial
→ runner floor = BE
→ wait confirmed causal 5M HL
→ wait later bullish 5M BOS
→ from next 5M bar ratchet runner stop below that HL with structural buffer
→ repeat
→ never loosen stop
```

Working candidate name:

```text
5M_HL_BOS_STRUCTURAL_TRAIL_V1
```

Key research conclusion:

```text
HL alone is NOT sufficient permission to tighten.
BOS after the HL is the permission event.
```

Direct 5M HL trailing realized profit earlier but damaged major-mover survival too heavily.

### 19.3 Delayed / major mover

LSK demonstrated that the 5M structural runner can still be too aggressive for a delayed parabolic move.

A separate mechanics candidate is:

```text
MAJOR_MOVER_1H_STRUCTURAL_RUNNER_V1
```

Concept:

```text
TP1 / TP2
→ major-mover / delayed expansion state
→ 5M weakness becomes warning only
→ 15M weakness informs thesis health
→ 1H structure owns runner invalidation
→ confirmed 1H HL + later bullish 1H BOS permits structural ratchet
→ exit only on 1H structural invalidation / profile-specific rule
```

### 19.4 Important blocker: causal selector is not yet valid

The existing Rise Profile labels are not accurate enough to directly route:

```text
normal trade → 5M runner
major mover  → 1H runner
```

The frozen causal validation found that a literal `DELAYED_IGNITION / MAJOR_MOVER_CANDIDATE -> 1H` rule misses important movers, including the relevant LSK generation.

Therefore 1H major-mover mechanics remain a valid research hypothesis, but the causal selector remains unresolved.

Working research direction:

```text
POST_TP2_RUNNER_HORIZON_SELECTOR_V1
```

with longitudinal evidence rather than one static profile snapshot.

---

## 20. Why 30/30/40 is not automatically the final portfolio exit

Equal-notional replay favored 30/30/40 because a larger runner captured more upside.

Capital-constrained replay exposes the opposing effect:

```text
larger runner
→ principal remains committed longer
→ fewer later opportunities can be funded
```

For example at $600 over the observed ten days:

```text
60/20/20
accepted = 69
fee-sensitive PnL = +$111.64

50/20/30
accepted = 66
fee-sensitive PnL = +$161.33

30/30/40
accepted = 63
fee-sensitive PnL = +$88.71
```

Therefore:

```text
best exit per isolated trade
!= automatically best exit for the portfolio
```

Exit allocation must eventually be evaluated together with capital allocator, setup quality, profile-specific exit, and opportunity ranking.

---

## 21. Required BS / BE ownership after this evidence

The evidence strengthens the project boundary:

```text
BS determines WHAT deserves capital and produces the complete plan.
BE determines HOW that frozen plan is executed on the exchange.
```

Target BS responsibilities:

```text
discovery
→ strategy family
→ mode/horizon
→ causal structure owner
→ setup/regime quality
→ entry quality
→ ranking / capital priority
→ entry / SL / targets
→ rise profile
→ exit profile
→ immutable trade plan
```

Target BE responsibilities:

```text
available-balance check
→ order validation / sizing mechanics
→ exchange filters
→ place/cancel/replace
→ partial close
→ BE/structural stop execution exactly as instructed
→ reconciliation / settlement
```

BE must not become the component that decides which coin is strategically better.

---

## 22. Main portfolio conclusion

The account does not need enough capital to trade every structurally-valid signal.

The historical evidence instead says:

```text
~92.6 opportunities/day
→ quality/regime gate
→ rank opportunities
→ allocate capital to the best subset
→ execute only that subset
```

The capital replay shows why:

```text
more capital
→ more opportunities funded
→ lower realized win rate in the unranked frozen set
→ some periods become worse after fees
```

So the next-generation BS should optimize **capital selection quality**, not raw signal count.

---

## 23. Futures research-reference boundary

This document may later be used to design a Futures experiment, especially for:

```text
opportunity congestion
capital allocation
partial-profit recycling
ranking priority
profile-specific exit
portfolio slot pressure
```

But Spot results cannot be transferred numerically to Futures without a dedicated replay.

A Futures replay must separately model at minimum:

```text
leverage
initial/maintenance margin
liquidation / margin exhaustion
mark-price stop semantics where applicable
funding
Futures fee schedule and account tier
long and short directions
position mode / margin mode
slippage and executable depth
exchange quantity / price constraints
concurrent margin utilization
```

Therefore:

```text
Spot evidence = architecture/reference evidence
Spot PnL/win rate = NOT Futures expectancy
```

---

## 24. Reproducibility artifacts

Research directory:

```text
/mnt/spot/ext/replay/frozen_902_capital_v1/
```

Primary portfolio artifact:

```text
capital_constrained_combined_v1.json
SHA256=61a032404f52c6974669e4e15b30f30d58feab10aa6da100c78418e73ad5b97a
```

Daily/weekly/monthly report:

```text
daily_weekly_monthly_report_v1.json
SHA256=dbf91202b1b93f5d70e73e53d2f3a7a360925fecb6857afb73d50e811bfec2aa
```

Detailed realized win-rate report:

```text
winrate_detailed_v1.json
SHA256=70a33e492048d24eb2e872491b7029abec96405b4f9013d68f5a7797a5cab299
```

Frozen row exports:

```text
sep04_06_rows.json
SHA256=203f2e999287512a8f3f7031d27efe441fd24a69cf9af5e5a5e9a83de9282eec

sep07_09_rows.json
SHA256=19be86a0743a229bb5188e630fb4e7f695f76e81b3e4b55dee0ad4532e62c4f6

sep10_13_rows.json
SHA256=e6a7191ac52b24199893541516d2cf66389530f6bdec77d2cf440610fb189236
```

---

## 25. Limitations

This replay does not model:

```text
historical executable order-book depth
slippage
actual account fee tier
fee deduction from subsequent cash capacity
network/API execution latency
partial-fill uncertainty
real exchange rejection
full month of historical data
future unseen market regime
```

It also uses a deterministic default tie order for the headline scenarios. The 200-run tie sensitivity demonstrates that this can materially affect a small account when many signals arrive together.

Historical replay is research evidence only, not forward proof.

---

## 26. Safety declaration

```text
DOC_IMPACT=DOC_ONLY
STRATEGY_CHANGE=NO
READY_POLICY_CHANGE=NO
ENTRY_BEHAVIOR_CHANGE=NO
EXIT_BEHAVIOR_CHANGE=NO
CAPITAL_ALLOCATOR_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
BE_CHANGE=NO
TELEGRAM_CHANGE=NO
COHORT_RESET=NO
RUNTIME_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

This document records research evidence and preserves it for future Spot and possible Futures design work. It does not authorize deployment or trading behavior changes.