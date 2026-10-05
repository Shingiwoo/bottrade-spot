# Spot V4 — Sector Rotation Intelligence V1

Status: **DOCUMENTED FUTURE PLAN / RESEARCH ONLY / NOT IMPLEMENTED**

Date: **2026-10-03**

Project: `Shingiwoo/bottrade-spot`

Related:
- `docs/plans/SPOT_V4_P5_BOUNDED_MARKET_INTELLIGENCE_V1_20261002.md`
- `docs/plans/SPOT_V4_ASSET_INTELLIGENCE_CONTEXT_V1_20261003.md`
- `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

## 1. Purpose

This plan modernizes the older trading workflow:

```text
Top Gainer
-> identify active ecosystem / sector
-> compare market cap
-> compare volume
-> inspect chart
-> choose a coin that has not moved as far
-> define exit
```

into a causal 2026 research model for BOTTRADE-SPOT.

The useful idea is retained:

> **Detect capital rotation cross-sectionally, identify leaders, then detect whether a structurally valid follower still has capturable remaining move.**

The unsafe shortcut is rejected:

```text
leader pumps
-> smaller-cap coin has not pumped yet
-> BUY
```

Sector Rotation Intelligence V1 is therefore an **evidence layer**, not a signal engine.

## 2. Ownership boundary

The intended boundary is:

```text
BINANCE / PUBLIC MARKET DATA
        |
        v
P5 BOUNDED MI / CROSS-SECTION
        |
        +--> movers
        +--> breadth
        +--> participation
        +--> sector / ecosystem grouping
        +--> leader / follower telemetry
        |
        v
SECTOR_ROTATION_INTELLIGENCE_V1
research evidence only
decision_authority = NONE
        |
        v
BOTTRADE-SPOT / BS
        |
        +--> remaining-move analysis
        +--> relative strength
        +--> causal structure
        +--> anti-chase
        +--> entry / invalidation
        +--> target / exit
        |
        v
CANONICAL READY
```

Rules:

- MI/cross-sectional code may detect and describe rotation.
- It may not create BUY/WAIT/SKIP authority.
- It may not select an executable entry.
- It may not set SL, TP, exit profile, capital priority or READY.
- BS owns the trading interpretation.
- BE remains execution only.
- Legacy MI services remain inactive.

## 3. Audit of the older method

### 3.1 Top Gainer

2026 treatment:

```text
TOP GAINER = ACTIVITY SENSOR
TOP GAINER != BUY LIST
```

A mover is useful because it can reveal where activity has started, but it is not proof that:
- the move will continue;
- the whole sector is rotating;
- laggards will catch up;
- the mover itself remains entryable.

### 3.2 Sector / ecosystem grouping

Retain and strengthen.

Instead of:

```text
2 related coins green
-> sector bullish
```

measure:

```text
eligible member count
positive-member ratio
member median return
member upper-quartile return
member rVol participation
multi-window alignment
leader concentration
```

The system must distinguish broad participation from one or two isolated pumps.

### 3.3 Market cap

Retain as metadata, not as a direct opportunity score.

Use:

```text
market_cap
+ FDV
+ float
+ unlock / supply overhang
+ real liquidity
+ historical volatility
```

A small market cap may allow larger percentage moves, but it may also imply poor depth, larger spread, slippage and manipulation risk.

### 3.4 Volume / Market Cap

Retain only as an **activity / turnover proxy**.

Do not interpret:

```text
high volume / market cap
= bullish demand
```

Instead combine:

```text
turnover
+ rVol
+ price response
+ trade participation
+ depth
+ spread
+ slippage
```

High volume with upper wicks, failed price progress or deteriorating depth may be distribution rather than accumulation.

### 3.5 "Coin has not moved yet"

This is the most important semantic repair.

```text
NOT_MOVED_YET
!= EARLY_FOLLOWER
```

Possible states:

```text
EARLY_FOLLOWER
LAGGARD
FAILED_PARTICIPANT
NOT_LINKED
```

A coin is not promoted merely because a related leader already moved.

### 3.6 Candle / technical confirmation

Retain as mandatory downstream BS reasoning.

Sector evidence may discover a candidate, but BS must still evaluate:

```text
HTF context
1H setup state
15M structural transition
5M execution refinement
room
anti-chase
risk
```

### 3.7 Exit plan

Retain, but replace universal fixed-target assumptions with:

```text
expected remaining move
-> target map
-> horizon
-> exit profile
```

Sector leadership does not justify a fixed percentage target by itself.

## 4. Core research questions

Sector Rotation Intelligence should answer only descriptive/analytical questions:

```text
1. Is current movement broad or narrow?
2. Is there an identifiable sector / ecosystem cluster?
3. Is the move led by one asset or multiple leaders?
4. Is participation expanding or decaying?
5. Which coins are genuine improving followers?
6. Which coins are merely weak laggards?
7. Has the rotation become mature / exhausted?
8. How much cross-sectional evidence existed before the BS decision?
```

It must not answer:

```text
BUY this coin now
SELL this coin
set entry here
set SL here
set TP here
grant READY
```

## 5. Proposed rotation states

Initial research taxonomy:

```text
NO_ROTATION
EARLY_ROTATION
BROAD_ROTATION
NARROW_ROTATION
ISOLATED_LEADER
FOLLOWER_CATCHUP
MATURE_ROTATION
EXHAUSTED_ROTATION
MIXED_OR_UNRESOLVED
```

These are research labels only.

### NO_ROTATION

No coherent group participation beyond normal cross-sectional noise.

### EARLY_ROTATION

A small but growing set of related assets begins to outperform with improving participation.

### BROAD_ROTATION

A large share of eligible members participates and the sector median confirms the move.

### NARROW_ROTATION

Several leaders move, but broad sector participation is limited.

### ISOLATED_LEADER

One dominant mover exists without sufficient related participation.

### FOLLOWER_CATCHUP

A previously non-leading member begins to improve structurally and relatively after the group move has already started.

### MATURE_ROTATION

Participation remains strong, but leaders and median members are already substantially extended.

### EXHAUSTED_ROTATION

Participation deteriorates, leadership narrows, price progress stalls, or distribution/reversal evidence increases.

## 6. Leader identification

Do not define a leader using raw gain alone.

Suggested research evidence:

```text
return_15m
return_1h
return_4h
return_24h

rank_1h
rank_4h
rank_24h

rvol_15m
rvol_1h

taker_imbalance_5m
taker_imbalance_15m
taker_imbalance_1h
flow_acceleration
normalized_flow_rank

coin_vs_btc_rs
coin_vs_sector_median_rs

price_progress_efficiency
distance_from_recent_base
anti_chase_state

liquidity_quality
```

A leader may be classified as:

```text
EARLY_LEADER
CONFIRMED_LEADER
MATURE_LEADER
VERTICAL_LEADER
FAILED_LEADER
```

These classifications remain non-authoritative.

## 7. Follower classification

The key research distinction is:

```text
EARLY FOLLOWER
vs
LAGGARD
```

Suggested follower evidence:

```text
sector_rotation_state
leader_strength
sector_breadth
sector_median_return

follower_return_15m
follower_return_1h
follower_return_4h

follower_vs_btc_rs
follower_vs_sector_rs
rs_slope

rvol_change
taker_imbalance_5m
taker_imbalance_15m
taker_imbalance_1h
flow_acceleration
flow_persistence
normalized_flow_rank_change
price_structure_state
distance_to_resistance
distance_from_base
anti_chase_state
liquidity_quality
```

Initial labels:

```text
EARLY_FOLLOWER_CANDIDATE
IMPROVING_FOLLOWER
CONFIRMED_FOLLOWER
PASSIVE_LAGGARD
WEAK_LAGGARD
FAILED_PARTICIPANT
UNRESOLVED
```

A follower candidate requires evidence of **improvement**, not merely a lower return than the leader.

## 8. Sector breadth and participation

Suggested per-sector snapshot:

```text
sector_id
taxonomy_source
snapshot_at

eligible_members
observed_members

positive_ratio_15m
positive_ratio_1h
positive_ratio_4h
positive_ratio_24h

median_return_15m
median_return_1h
median_return_4h
median_return_24h

p75_return_1h
p75_return_4h

rvol_participation_ratio
high_momentum_member_count
leader_count
follower_candidate_count

alignment_state
breadth_state
participation_state
```

The taxonomy must preserve source provenance because one asset may belong to more than one ecosystem/category.

## 9. Cross-sectional leader concentration

Broad rotation and isolated leadership must be separated.

Suggested metrics:

```text
top1_share_of_positive_move
top3_share_of_positive_move
leader_count
sector_positive_count
sector_median_return
sector_dispersion
```

Example interpretation:

```text
top 1-2 assets explain most of the positive move
+ weak median
+ weak breadth
-> ISOLATED / NARROW

many members positive
+ positive median
+ multiple rVol expansions
-> BROAD PARTICIPATION
```

No fixed threshold is canonical at this stage.

## 9A. Spot taker-flow rotation evidence

Sector Rotation may consume a bounded normalized overlay derived from
`BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1`.

This is **aggressor-flow evidence**, not proof of literal net capital transfer.

Required distinction:

```text
raw taker_delta_quote_usdt
= useful observability

normalized taker_imbalance_pct
+ quote volume / RVOL
+ liquidity class
= safer cross-symbol comparison
```

Do not rank rotation by raw USDT delta alone. Large-cap/liquid symbols naturally
print much larger notional flow than thin symbols.

Suggested cross-sectional fields:

```text
taker_imbalance_5m
taker_imbalance_15m
taker_imbalance_30m
taker_imbalance_1h

flow_acceleration
flow_persistence
flow_reversal_state

imbalance_percentile
acceleration_percentile
rvol_percentile
liquidity_bucket

normalized_flow_rank
flow_rank_change
```

Research objective:

```text
price has not consumed the move
+
RS is improving
+
taker aggression is rotating positive
+
volume participation is increasing
+
structure remains valid
+
room remains available
```

may define an **EARLY_FOLLOWER research hypothesis**, but never an automatic
entry.

Example causal transition to study:

```text
1h sell aggression
-> 30m sell aggression decelerates
-> 15m turns positive
-> 5m buy aggression expands
-> RS slope improves
-> micro structure reclaims
```

The valid conclusion at the evidence layer is:

```text
TURNING_BUY_AGGRESSION
```

not:

```text
SELLER EXHAUSTED = FACT
BUY NOW
```

Seller exhaustion remains a BS reasoning hypothesis requiring structure, price
response, RS and room confirmation.

Initial flow states remain research-only:

```text
STRONG_BUY_AGGRESSION
BUY_AGGRESSION
TURNING_BUY_AGGRESSION
NEUTRAL
TURNING_SELL_AGGRESSION
SELL_AGGRESSION
STRONG_SELL_AGGRESSION
```

No threshold is promoted in this documentation PR.

## 10. Market regime interaction

Sector rotation cannot be evaluated independently from the broader market.

Research context should preserve:

```text
BTC regime
BTC volatility
BTC return
USDT.D telemetry
market breadth
global cross-sectional state
sector vs market median
```

A sector may appear strong because:
- the entire alt market is rising;
- it is genuinely outperforming a flat market;
- it is resisting a risk-off market;
- one asset is pumping on isolated catalyst.

These must remain distinguishable.

## 11. Remaining-move boundary

Sector Rotation Intelligence must not estimate executable targets itself.

It may provide contextual evidence such as:

```text
leader_extension
sector_extension
follower_extension
sector_rotation_age
participation_acceleration
participation_decay
distance_from_sector_base
```

BS Expected Move / Move-Horizon research may then consume the evidence.

Boundary:

```text
SECTOR ROTATION
= "what is rotating and how mature is it?"

EXPECTED MOVE
= "how much move remains causally plausible?"

ENTRY
= "is there a valid location now?"
```

These must not collapse into one score.

## 12. Relationship to Asset Intelligence V1

The two plans are complementary.

```text
ASSET_INTELLIGENCE
asset-specific evidence:
project
tokenomics
float / unlock
liquidity
catalyst
flow
security
metadata

SECTOR_ROTATION_INTELLIGENCE
cross-sectional evidence:
breadth
participation
leader
follower
relative rotation
maturity
```

Combined research topology:

```text
P5 BOUNDED MI
        |
        +--> MARKET BREADTH / CROSS-SECTION
        |
        +--> SECTOR ROTATION INTELLIGENCE
        |      leader -> follower evidence
        |
        +--> ASSET INTELLIGENCE
               asset-specific evidence
                |
                v
          BS RESEARCH CONTEXT
                |
                v
       MOVE / HORIZON ANALYSIS
                |
                v
       STRATEGY / PROFILE RESEARCH
                |
                v
       ENTRY / QUALIFICATION RESEARCH
```

Neither research layer receives READY authority from this documentation.

## 13. Proposed research output contract

Initial output should be an annotation namespace only:

```text
research_annotations.sector_rotation_v1 = {
  identity,
  taxonomy,
  market_cross_section,
  sector_snapshot,
  rotation_state,
  leaders,
  follower_candidates,
  breadth,
  participation,
  maturity,
  completeness,
  source_provenance,
  observed_at
}
```

Suggested identity:

```text
opportunity_id
market_context_id
symbol
cross_section_snapshot_id
sector_snapshot_id
observed_at
```

When frozen for a generation:

```text
generation_id
decision_at
```

## 14. Causality rules

Required:

```text
source_bar_close <= observed_at
rotation_snapshot_at <= decision_at
future outcome read = false
future mover rank read = false
future sector membership mutation = false
```

Forbidden:

```text
historical symbol-only join
retroactive "best sector" assignment from future performance
leader label created from future max return
follower label created only because it later pumped
future volume used to validate current participation
```

Research labels must be reconstructable from evidence available at the snapshot time.

## 15. Reuse-first resource policy

Future implementation must begin by reusing current P5 evidence.

Current P5 already provides:
- 1h / 4h / 24h cross-sectional changes;
- market breadth;
- gainer rank;
- percentile;
- market median;
- coin-minus-market median;
- exact BS identity overlay.

Therefore:

```text
NEW MARKET REQUEST
= forbidden by default

NEW SCHEDULER
= forbidden by default
```

A new data fetch may be proposed only when AI/SR-R0 proves an evidence gap that cannot be filled safely from existing collectors.

## 16. Implementation phases

### SR-R0 — Taxonomy + source/resource audit

- inventory current P5/Fresh Rotation fields;
- inventory ecosystem/sector metadata already available;
- identify missing taxonomy fields;
- freeze provider-neutral taxonomy contract;
- define resource budget;
- no new scheduler.

### SR-R1 — Sector breadth aggregation

- derive member counts and breadth from the current cross-section;
- preserve taxonomy provenance;
- support multi-category membership without duplication errors;
- expose incomplete-coverage state.

### SR-R2 — Leader / follower observational classifier

- freeze point-in-time leader/follower features;
- distinguish early follower from weak laggard;
- no BUY/READY output.

### SR-R2A — Cross-sectional Spot taker-flow transition overlay

- reuse Asset Intelligence / existing BS closed-bar taker-flow evidence;
- derive normalized 5m / 15m / 30m / 1h imbalance and acceleration ranks;
- preserve quote-volume, RVOL and liquidity context so thin symbols cannot win on misleading raw delta;
- freeze exact cross-section snapshot and cutoff before downstream outcome inspection;
- no new scheduler or market request by default;
- output is ranking/telemetry evidence only and cannot mutate BS admission, Entry, Qualification or READY.

### SR-R3 — Rotation lifecycle

- measure transition among EARLY / BROAD / NARROW / MATURE / EXHAUSTED;
- preserve snapshot lineage;
- prohibit future-label leakage.

### SR-R4 — BS research overlay

- attach exact rotation annotation to the BS opportunity/generation;
- keep it outside canonical fields;
- expose source health and completeness.

### SR-R5 — Outcome evaluation

Evaluate whether rotation evidence improves:
- early opportunity recognition;
- false-positive reduction;
- false-negative explanation;
- remaining-move calibration;
- time-to-TP1 / MFE / MAE separation;
- follower selection quality
flow-transition vs non-transition outcome separation
incremental value of flow after controlling for RS / structure / liquidity.

### SR-R6 — Independent holdout / forward validation

Freeze the candidate rule before holdout.

No same-cohort threshold tuning.

### SR-R7 — Promotion review

A separate PR may propose a canonical dependency only if independent evidence supports it.

Promotion is not automatic and must follow `docs/canonical/CHANGE_CONTROL.md`.

## 17. Research evaluation matrix

Minimum evaluation should compare:

```text
ALL BS opportunities
vs
BROAD_ROTATION
vs
NARROW_ROTATION
vs
ISOLATED_LEADER
vs
EARLY_FOLLOWER_CANDIDATE
vs
PASSIVE/WEAK_LAGGARD
```

Outcome measures may include:

```text
TP1-first rate
+4% / +8% / +10% MFE
MAE
time-to-TP1
expected-move calibration error
false-positive rate
false-negative capture
```

Evaluation must preserve the same underlying opportunity identity and avoid cross-layer double counting.

## 18. Explicit non-actions

```text
DO NOT buy Top Gainers automatically
DO NOT equate 2 green sector coins with broad rotation
DO NOT choose the smallest market cap automatically
DO NOT use Volume/MC as bullish proof
DO NOT call kline taker delta literal net capital inflow/outflow
DO NOT rank rotation primarily by raw taker-delta USDT
DO NOT let flow rank become BUY/READY authority
DO NOT classify "not moved yet" as early follower automatically
DO NOT create a new MI trading owner
DO NOT reactivate legacy MI
DO NOT weaken anti-chase
DO NOT bypass causal structure
DO NOT set target from leader return
DO NOT mutate canonical READY
DO NOT mutate PAPER
DO NOT change Telegram
DO NOT change BE
DO NOT change LIVE orders
```

## 19. Documentation-only acceptance

For this PR:

```text
PLAN_DOCUMENTED              = YES
RUNTIME_MUTATION             = NO
CANONICAL_BEHAVIOR_CHANGE    = NO
NEW_SCHEDULER                = NO
NEW_MARKET_REQUEST           = NO
LEGACY_MI_REACTIVATION       = NO
READY_MUTATION               = NO
PAPER_MUTATION               = NO
TELEGRAM_MUTATION            = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
```

## 20. Change-control declaration

```text
CHANGE_ID=SPOT_V4_SECTOR_ROTATION_INTELLIGENCE_V1_PLAN
PLAN=DOCUMENT_2026_SECTOR_ROTATION_LEADER_FOLLOWER_RESEARCH
SECTOR_OWNER=RESEARCH_PLAN / P5_BOUNDED_MI_EXTENSION
CHANGE_TYPE=DOCUMENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=docs/plans only
INDIRECTLY_AFFECTED=future P5/Expected-Move/Strategy/Profile/Entry/Qualification research
EXPLICITLY_UNCHANGED=Discovery, Opportunity, Market Context, Lane, Strategy, Profile, Entry, Qualification, Target/Exit, READY, PAPER, Telegram, BE, LIVE
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=NONE
SCHEMA_VERSION_AFTER=NONE
RESEARCH_EVIDENCE=LEGACY_METHOD_2026_AUDIT + CURRENT_P5_BOUNDED_MI_BOUNDARY
HOLDOUT=NOT_STARTED
FORWARD_VALIDATION=NOT_STARTED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=DELETE_DOCUMENTATION_PLAN
DEPLOY_SHA=NOT_APPLICABLE
RUNTIME_PARITY=NOT_APPLICABLE
DOCUMENTATION_UPDATED=YES
```

## 21. Priority

This is a documented future research workstream.

It does not displace the currently declared active engineering/review task.

When explicitly prioritized, start with:

```text
SR-R0
TAXONOMY + SOURCE / RESOURCE AUDIT
```

before implementing any new classifier, provider or scheduler.
