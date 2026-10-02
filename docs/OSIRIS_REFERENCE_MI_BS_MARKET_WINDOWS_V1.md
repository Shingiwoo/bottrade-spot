# Osiris Reference, MI/BS Ownership and Dynamic Market Windows V1

Status: **RESEARCH / DESIGN REFERENCE / NO CANONICAL BEHAVIOR CHANGE**
Date: **2026-10-02**

## 1. Purpose

This document freezes the current design understanding before any implementation
that is inspired by the operator-provided Osiris screenshots.

The screenshots are used as a **product/intelligence reference**, not as a
source of trading authority and not as a specification to clone.

The objective is to answer four questions before the next repair:

1. what Market Intelligence (MI) already owns and must not be duplicated;
2. what is genuinely missing in MI;
3. what belongs to Bottrade Spot (BS) because it is a trading decision;
4. how the historical WIB activity windows should be used without turning them
   into fixed trading hours.

Canonical trading semantics remain owned by docs/canonical/.

## 2. Non-negotiable boundary

~~~text
MARKET INTELLIGENCE (MI)
= source-normalized market evidence / sensors / research intelligence

BOTTRADE-SPOT (BS)
= decides whether the market is tradable
= decides which coin is worth trading
= decides when/how the trade plan is valid
= creates the complete immutable trade plan

BOTTRADE-EXECUTE (BE)
= executes an already-approved immutable BS plan

WEB UI
= read-only operator presentation
~~~

This document does not promote MI to READY authority and does not change any
current canonical sector.

## 3. Osiris reference extracted from operator screenshots

### 3.1 Screener reference

Observed screener modes include:

~~~text
Trend
Surge
Volatility
Volume
Trades
Funding Rate
BTC Correlation
~~~

Observed per-coin context includes:

~~~text
Volume 1H / 24H
NATR 1M / 5M
Delta 5M / 1H
BTC correlation
Funding rate
local / global trend
listing age
multi-timeframe structural levels
15m / 1h / 4h / 1d / weekly/daily extrema
~~~

Design lesson: a trader should not need to open many charts merely to understand
trend, volatility, room, flow and relative context.

### 3.2 Density reference

Observed density rows expose:

~~~text
side
wall price
distance from price
size/notional
strength
lifetime
exchange
~~~

Observed filtering dimensions include side, minimum notional, distance,
lifetime and relative strength.

Design lesson: a useful order-book wall is not a single snapshot. Its
**persistence, replenishment, depletion, cancellation and interaction with
executed flow** matter.

### 3.3 Market-state reference

Observed market overview concepts include:

~~~text
BTC price/change
24h futures volume
advancers/decliners
average market change
momentum
breadth
funding
buy pressure
volatility
BTC / ETH / Others futures-volume share
top gainers / losers
volume leaders
most volatile
funding extremes
trade surge
unusual volume
buy-pressure leaders
~~~

The reference demonstrates the value of compressing many evidence families into
an operator-readable market state. The Osiris score/weights/thresholds are **not**
adopted.

## 4. Current ownership and gap matrix

| Capability | Current state | Target owner | Action |
|---|---|---|---|
| Trade-level aggressor/taker flow | EXISTING M1 | MI | REUSE |
| Short-window CVD | EXISTING M1 | MI | REUSE |
| Trade/notional velocity | EXISTING M1 | MI | REUSE |
| Top/depth imbalance + microprice | EXISTING M1 | MI | REUSE |
| Bid/ask depletion evidence | EXISTING M1/M5 | MI | REUSE |
| Cross-venue Spot flow/lead-lag | EXISTING M2 | MI | REUSE |
| Spot/Perp, OI, funding, basis, liquidation | EXISTING M3 | MI | REUSE |
| Smart-money labeled research | EXISTING M4 | MI | REUSE |
| Early Pump / continuation / exhaustion fusion | EXISTING M5 | MI | REUSE |
| BTC/coin/RS causal market context | EXISTING | BS Market Context | KEEP |
| Volatility/ATR/structure/room | EXISTING | BS | KEEP |
| Market Movers 1H/4H/24H | EXISTING observational | BS Discovery/Web | KEEP |
| Whole-market breadth/participation | MISSING | MI | BUILD/VALIDATE |
| Persistent density/wall lifecycle | MISSING | MI | BUILD/VALIDATE |
| Cross-sectional market rankings from MI evidence | PARTIAL / NOT UNIFIED | MI | UNIFY |
| Shared macro-event/risk-window evidence | NOT FORMALIZED | MI evidence plane | RESEARCH |
| MI -> exact BS opportunity/generation bridge | NOT PROMOTED | MI + BS boundary | BUILD READ-ONLY |
| Dynamic market-window decision | MISSING | BS | RESEARCH THEN PROMOTE |
| Market-state trading interpretation | PARTIAL | BS | RESEARCH |
| Coin-worth-trading ranking | PARTIAL / evolving | BS | IMPROVE |
| Entry/retest/chase/invalidation/targets | EXISTING | BS | KEEP/IMPROVE |
| Market-state/operator decision panel | PARTIAL | BS Web UI | PRESENTATION ONLY |
| Exchange execution | OUT OF SCOPE | BE | NO CHANGE |

## 5. MI responsibilities

MI should answer **what is happening in the market**, not whether BS must trade.

### 5.1 Reuse — do not rebuild

M1-M5 remain the source for:

~~~text
executed flow
order-book pressure
cross-venue confirmation
Spot/Perp context
OI/funding/basis/liquidation
labeled smart-money evidence
early-pump / continuation / exhaustion evidence
~~~

### 5.2 GAP-MI-A — whole-market breadth / participation

Required research fields include:

~~~text
eligible_universe_size
advancers
decliners
pct_positive_15m / 1h / 4h / 24h
median_return_by_window
return_quantiles
pct_outperforming_BTC
breadth_acceleration
volume_expansion_share
aggressive_buy_dominance_share
rotation_concentration
sector/theme participation when causally available
market-wide expansion / exhaustion state
~~~

MI should expose evidence; BS decides its trading meaning.

### 5.3 GAP-MI-B — persistent density / wall lifecycle

Candidate evidence model:

~~~text
wall_id
exchange
symbol
side
price_band
first_seen_at
last_seen_at
age_seconds
distance_bps
initial_notional
current_notional
peak_notional
relative_strength_vs_local_book
replenishment_count
depletion_rate
cancel_rate
consumption_rate
absorption_state
persistence_score
spoof_suspicion
~~~

Resting liquidity must never be interpreted as executed capital flow by itself.

Future implementation must follow current official exchange stream/local-book
semantics and resource bounds. It must not copy a third-party implementation.

### 5.4 GAP-MI-C — cross-sectional intelligence views

Existing per-asset evidence should be reusable to generate causal rankings such
as:

~~~text
trade-surge leaders
unusual-volume leaders
buy-pressure leaders
funding extremes
volatility leaders
cross-venue agreement leaders
flow deterioration / exhaustion leaders
~~~

These are evidence/ranking products, not BUY/SELL signals.

### 5.5 GAP-MI-D — macro-event / risk-window evidence

Macro does not belong in a fixed clock rule.

If formalized, MI may provide source-neutral evidence such as:

~~~text
event type
scheduled_at
importance
pre_event_window
post_event_window
event_status
data freshness/source
~~~

MI must not decide that a CPI/FOMC/NFP window is automatically tradable or
untradable. BS owns that interpretation.

## 6. BS responsibilities

BS must answer:

~~~text
MARKET LAYAK?
KAPAN WINDOW TERBAIK?
COIN MANA?
ENTRY SEKARANG / TUNGGU / SKIP?
BERAPA EXPECTED MOVE?
BERAPA REALISTIC CAPTURE?
DI MANA INVALIDATION DAN TARGET?
~~~

### 6.1 Dynamic market-window decision

BS must not encode:

~~~text
bullish BTC = morning
bearish BTC = night
07:00 = trade
21:00 = trade
~~~

The intended research model is:

~~~text
HISTORICAL SESSION PRIOR
        +
MACRO EVENT / RISK ENVIRONMENT
        +
BTC + TOTAL MARKET REGIME
        +
MARKET BREADTH / PARTICIPATION
        +
FLOW / BUY PRESSURE / VOLATILITY
        +
ALT ROTATION
        +
COIN RELATIVE STRENGTH
        ↓
DYNAMIC MARKET WINDOW
        ↓
ACTIVE / SELECTIVE / WAIT / AVOID
~~~

Clock time is one feature. It is not the authority.

### 6.2 Market-state interpretation

MI can expose normalized evidence, but BS owns the trading interpretation:

~~~text
MARKET_SUPPORTIVE
MARKET_SELECTIVE
MARKET_FRAGMENTED
MARKET_RISK_OFF
EVENT_WAIT
POST_EVENT_EXPANSION
~~~

Names above are research placeholders until validated. No new canonical enum is
created by this document.

### 6.3 Opportunity decision

BS combines market state with coin-specific evidence:

~~~text
market state
+ lane/horizon
+ causal structure
+ relative strength
+ flow
+ room
+ anti-chase
+ expected move
+ entry geometry
→ worth trading / wait / skip
~~~

MI evidence can improve quality/timing, but it cannot bypass BS structure and
risk.

## 7. Historical WIB market-window evidence

### 7.1 Source and method

Runtime source:

~~~text
/home/coin_screener_v4_0_0_rc1_1/state/forward_high_mover_v4.jsonl
~~~

Audit snapshot contained:

~~~text
resolved rows      = 259,420
checkpoint range   = 2026-08-13 through 2026-09-30
~~~

One pump can create repeated checkpoint rows. The audit therefore:

1. deduplicated exact symbol + first_4pct_at;
2. grouped same-symbol +4% events into a 24-hour episode;
3. used the episode first_4pct_at as a proxy for when the move became
   materially visible;
4. converted timestamps to WIB.

This is **movement timing evidence**, not signal performance and not an exact
bottom/start-of-pump timestamp.

### 7.2 Full-trade-era slice: 17 September onward

There were 1,741 deduplicated +4% episodes in the audited slice.

| WIB bucket | +4% episodes | later peak >=8% | later peak >=10% | later peak >=20% |
|---|---:|---:|---:|---:|
| 00-02 | 7.1% | 8.6% | 8.4% | 10.7% |
| 03-05 | 6.0% | 5.6% | 5.3% | 6.0% |
| 06-08 | 13.3% | 15.2% | 15.1% | 15.3% |
| 09-11 | 10.2% | 10.7% | 10.7% | 8.0% |
| 12-14 | 12.8% | 16.2% | 16.5% | 17.3% |
| 15-17 | 14.7% | 11.7% | 10.4% | 10.7% |
| 18-20 | 17.2% | 13.2% | 14.6% | 16.7% |
| 21-23 | 18.7% | 18.8% | 19.0% | 15.3% |

For episodes that later reached >=10%, the most common individual WIB hours
were:

~~~text
07:00 -> 53
23:00 -> 48
21:00 -> 42
12:00 -> 36
20:00 -> 33
14:00 -> 30
19:00 -> 30
~~~

### 7.3 Historical session priors

The following are useful **candidate activity windows**:

~~~text
WINDOW A = 06:00-08:59 WIB
WINDOW B = 12:00-14:59 WIB
WINDOW C = 18:00-20:59 WIB
WINDOW D = 21:00-23:59 WIB
~~~

They are not fixed trading sessions.

The broader 13-August to 30-September audit showed a stronger evening
concentration. For later >=10% movers, approximately 27.0% first crossed the
+4% proxy during 21-23 WIB and 14.0% during 18-20 WIB. The more recent
17-September slice was more distributed, with meaningful morning and midday
clusters as well.

This change across samples is itself evidence against a static clock rule.

## 8. Macro and regime override

The following statement is explicitly rejected as a system rule:

~~~text
BTC bullish -> trade morning
BTC bearish -> trade night
~~~

Macro events, risk appetite, liquidity and session participation can shift when
the useful expansion begins.

Examples to test, not assume:

~~~text
normal day + supportive BTC
→ morning expansion may be usable

major US macro event later that day
→ morning may be discovery-only
→ execution may shift until after the event

risk-off / volatility shock
→ clock prior is secondary
→ wait for stabilization/reclaim

post-event directional expansion
→ evening/night continuation can dominate
~~~

BS must learn/validate these interactions from causal data.

## 9. Web UI target view

Web UI remains read-only. A future compact decision view may expose:

~~~text
MARKET NOW
- market participation / breadth
- BTC/regime
- alt rotation
- trade surge
- buy pressure
- volatility
- macro risk window

DYNAMIC TRADE WINDOW
- ACTIVE / SELECTIVE / WAIT / AVOID
- reason/evidence
- next re-evaluation boundary

BEST OPPORTUNITIES
- symbol
- state
- expected move
- realistic capture
- entry action
- room
- flow
- relative strength
~~~

The UI must display BS decisions/evidence; it must not create an independent
decision score.

## 10. Relationship to the IDR 7M/month business objective

The operator objective remains to determine whether approximately IDR 9M-10M
capital can support IDR 7M/month net withdrawable profit.

This document does not assert that the objective is achievable.

Market-state and window work should be justified only if it improves:

~~~text
Web UI first-visible opportunity quality
detection lead time
4/8/10/20% forward-move capture opportunity
MFE / MAE
time-to-threshold
false-positive reduction
entry timing
capital recycling
actual capture efficiency
net realized PnL after costs
monthly target coverage ratio
~~~

Signal count alone is not the primary business KPI.

## 11. Implementation order

### R0 — frozen by this document

~~~text
ownership map
Osiris reference concepts
historical WIB market-window prior
no canonical change
~~~

### R1 — MI breadth/participation

Build and validate whole-market breadth first because it informs every candidate
and directly supports market-state/session interpretation.

### R2 — MI cross-sectional market intelligence

Unify existing M1-M5 evidence into causal market-wide rankings. Reuse existing
collectors/engines; do not create duplicate flow/funding/OI logic.

### R3 — MI persistent density

Implement bounded wall lifecycle with spoof-resistance semantics only after
resource/correctness design is frozen.

### R4 — MI -> BS read-only evidence contract

Attach exact decision-time MI evidence to exact BS
opportunity_id/generation_id.

Initial authority:

~~~text
decision_authority=NONE
changes_admission=false
changes_score=false
ready_mutation=false
be_mutation=false
live_order_change=false
~~~

### R5 — BS Dynamic Market Window Research V1

Historical/replay first, then forward shadow. Compare regime + macro + breadth +
flow + session combinations against the same causal movement outcomes.

Do not tune and validate on the same window.

### R6 — BS decision integration

Only after sufficient independent evidence may BS consider using market-window
state in ranking/qualification. Any authority change requires canonical change
control.

### R7 — Web UI presentation

Expose the validated market state, dynamic window and opportunity reasoning as a
read-only operator view.

## 12. Explicit non-goals

~~~text
DO NOT clone Osiris scoring
DO NOT clone Osiris Fear & Greed value
DO NOT copy undocumented third-party algorithms
DO NOT duplicate M1-M5 inside BS
DO NOT turn WIB clusters into hard schedules
DO NOT make macro event names a blind gate
DO NOT promote MI evidence directly to READY
DO NOT treat peak move as realized/capturable profit
DO NOT use symbol-only historical outcome joins
~~~

## 13. Final status

~~~text
OSIRIS_REFERENCE_CAPTURED = YES
M1_M5_REUSE_REQUIRED = YES
MI_BREADTH_PARTICIPATION = MISSING
MI_PERSISTENT_DENSITY = MISSING
MI_CROSS_SECTIONAL_RANKING = PARTIAL
MI_MACRO_RISK_EVIDENCE = NOT_FORMALIZED
MI_TO_BS_CURRENT_CONTRACT = NOT_PROMOTED

BS_DYNAMIC_MARKET_WINDOW = MISSING
BS_MARKET_STATE_INTERPRETATION = PARTIAL
BS_COIN_SELECTION = EXISTING_BUT_EVOLVING
BS_ENTRY_PLAN = EXISTING
WEB_UI_DECISION_VIEW = PARTIAL_READ_ONLY

WIB_WINDOW_A_06_08 = HISTORICAL_PRIOR
WIB_WINDOW_B_12_14 = HISTORICAL_PRIOR
WIB_WINDOW_C_18_20 = HISTORICAL_PRIOR
WIB_WINDOW_D_21_23 = HISTORICAL_PRIOR
FIXED_SCHEDULE_RULE = FORBIDDEN

RUNTIME_CHANGE = NONE
CANONICAL_BEHAVIOR_CHANGE = NO
READY_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
~~~
