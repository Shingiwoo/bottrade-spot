# Spot V4 — Asset Intelligence Context V1

Status: **DOCUMENTED FUTURE PLAN / RESEARCH ONLY / NOT IMPLEMENTED**

Date: **2026-10-03**

Project: `Shingiwoo/bottrade-spot`

## 1. Purpose

This plan modernizes the legacy "17 Fundamental Checklist" concept into a 2026-compatible evidence layer for BOTTRADE-SPOT (BS).

The intended role is not to create a second trading engine and not to revive the legacy Market Intelligence stack. The goal is to provide BS with structured, causal evidence about asset quality, tokenomics, liquidity, catalysts, flows, security and market metadata so BS can reason more completely about:

```text
Is this asset structurally tradable?
Is the apparent move supported by real liquidity and supply conditions?
Is there a fresh catalyst or only an already-priced narrative?
Is the coin showing genuine relative leadership or only broad-market beta?
Does the expected remaining move remain realistic after supply/liquidity/catalyst risk?
```

BS remains the owner of the trading interpretation and complete immutable trade plan.

## 2. Project boundary

The ownership boundary is frozen as:

```text
PUBLIC / EXTERNAL SOURCES
        |
        v
OPTIONAL BOUNDED MI / PROVIDER LAYER
collect / normalize / timestamp evidence
decision_authority = NONE
        |
        v
BOTTRADE-SPOT / BS
interpret evidence for trading relevance
        |
        v
Opportunity -> Market Context -> Asset Intelligence annotation
-> Move/Horizon -> Lane/Strategy/Profile research
-> Entry -> Qualification -> Target/Exit -> Canonical READY
        |
        v
BOTTRADE-EXECUTE / BE
exchange execution only
```

Rules:

- MI/provider code may collect or normalize evidence.
- MI/provider code may not decide BUY / WAIT / SKIP, mutate ranking authority, grant READY, set entry, SL, TP or exit policy.
- BS owns the semantic interpretation of asset intelligence.
- BE remains outside this plan and may not reinterpret asset intelligence into a different trade thesis.
- The disabled legacy MI stack must not be reactivated merely to implement this plan.

This is consistent with the current P5 bounded-MI contract: bounded MI is read-only, exact-identity, and has no decision/ranking authority.

## 3. Why the old 17-point checklist needs modernization

The old checklist remains useful as a DYOR framework, but several old heuristics are no longer safe as direct trading rules.

| Legacy item | 2026 treatment | Target evidence |
|---|---|---|
| Ranking | metadata only | rank / category / venue visibility |
| Market cap | keep, expand | market cap + FDV + float + unlock |
| Utility | keep | product/use case + adoption + development |
| Exchange listings | revise | venue quality + actual liquidity, not listing count |
| Historical candles | keep | regime response + drawdown/recovery + RS |
| News | keep | source authority + freshness + market reaction |
| Whale activity | revise | labeled entity + flow type; transfer != buy |
| Upcoming events | keep | catalyst type + freshness + priced-in state |
| Volume inflow/outflow | expand | rVol + depth + spread + slippage + flow |
| BTC candle | keep | BTC regime/context |
| ETH candle | contextual | ETH or sector benchmark according to asset |
| BTC dominance | context only | BTC.D + total/breadth/stablecoin context |
| Extra tools/sites | provider-neutral | source-class + freshness + fallback state |
| Historical breakout | keep | MTF structure + room + liquidity |
| X / Telegram / communities | discovery only | verify against authoritative sources |
| Supply | upgrade to high priority | float + FDV + unlock + emission + concentration |
| Website/project source | keep, expand | official docs + development + governance + security |

Hard prohibition:

```text
legacy heuristic
!= direct BUY gate
!= direct READY gate
```

## 4. Target data domains

### 4.1 PROJECT_QUALITY

Suggested fields:

```text
project_status
official_source
use_case_summary
development_activity_status
product_adoption_status
governance_status
team_transparency_status
source_observed_at
```

### 4.2 TOKENOMICS

Suggested fields:

```text
market_cap
fdv
circulating_supply
total_supply
max_supply
market_cap_to_fdv
estimated_free_float
unlock_7d_pct
unlock_30d_pct
unlock_90d_pct
emission_status
holder_concentration_status
tokenomics_source_at
```

Missing provider data must remain explicit `UNAVAILABLE`; it must never be silently converted to zero.

### 4.3 LIQUIDITY_MICROSTRUCTURE

Suggested fields:

```text
quote_volume_1h
quote_volume_24h
rvol_5m
rvol_15m
rvol_1h
best_bid
best_ask
spread_bps
depth_bid_0_5pct
depth_ask_0_5pct
depth_bid_1pct
depth_ask_1pct
depth_bid_2pct
depth_ask_2pct
estimated_slippage_small
estimated_slippage_normal
liquidity_balance_status
```

Volume alone is not sufficient evidence of executable liquidity.

### 4.4 CATALYST

Suggested fields:

```text
catalyst_type
headline
source_class
published_at
event_at
freshness_status
expected_token_impact
priced_in_status
market_reaction_status
verification_status
```

A catalyst may be positive, neutral, priced-in, or sell-the-news. `CATALYST_EXISTS` must never imply `BUY`.

### 4.5 FLOW

The first implementation must distinguish two different evidence classes:

```text
A) BINANCE-NATIVE SPOT TAKER FLOW
   = market-order aggressor imbalance inferred from Spot kline/trade data

B) EXTERNAL / ENTITY FLOW
   = exchange-wallet / treasury / bridge / labeled-entity movement
```

These are not semantically interchangeable.

#### 4.5.1 Binance-native Spot taker-flow evidence

Current BS/runtime already carries Binance Spot kline fields including quote
volume and taker-buy quote volume. The existing codebase also has a kline-based
CVD proxy and taker-buy ratios. Therefore the default implementation is
**reuse-first** and must not create a second provider loop.

Canonical research model name:

```text
BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1
```

Important semantic boundary:

```text
taker delta / buy ratio
!= literal capital inflow or outflow
!= net new money entering/leaving an asset
```

A Spot trade always has a buyer and seller. This evidence measures which side
is the aggressor / liquidity taker. UI copy may use a trader-friendly
"Capital Flow Radar" label, but stored research fields and BS reasoning must use
*taker flow*, *aggression* or *imbalance* terminology.

Per-window fields should be derived from **closed bars only**:

```text
5m
15m
30m
1h
```

Preferred reuse path:

```text
existing closed 5m Binance Spot bars
-> 5m  = 1 bar
-> 15m = 3 bars
-> 30m = 6 bars
-> 1h  = 12 bars
```

Do not add separate 15m/30m/1h network requests when the same causal window can
be derived safely from the existing 5m source.

Suggested per-window schema:

```text
taker_buy_quote_usdt
taker_sell_quote_usdt
taker_delta_quote_usdt
taker_buy_ratio
taker_imbalance_pct
quote_volume_usdt
rvol
bar_count
window_start_at
window_end_at
```

Definitions:

```text
taker_sell_quote
= quote_volume - taker_buy_quote

taker_delta_quote
= taker_buy_quote - taker_sell_quote
= 2 * taker_buy_quote - quote_volume

taker_buy_ratio
= taker_buy_quote / quote_volume

taker_imbalance_pct
= 2 * taker_buy_ratio - 1
```

Raw USDT delta must be retained for observability, but **must not be the primary
cross-symbol ranking value** because symbol liquidity differs materially.

Add transition evidence:

```text
imbalance_5m_vs_15m
imbalance_15m_vs_30m
imbalance_30m_vs_1h
delta_slope
buy_ratio_slope
volume_acceleration
rvol_acceleration
positive_flow_bars
negative_flow_bars
flow_sign_changes
price_vs_flow_divergence
rs_vs_flow_divergence
```

Research-only state taxonomy:

```text
STRONG_BUY_AGGRESSION
BUY_AGGRESSION
TURNING_BUY_AGGRESSION
NEUTRAL
TURNING_SELL_AGGRESSION
SELL_AGGRESSION
STRONG_SELL_AGGRESSION
```

Thresholds are intentionally **not frozen in this documentation PR**. They must
be learned/reviewed from historical distribution plus forward evidence by
liquidity/regime bucket. A single buy-ratio threshold must not become an
automatic BUY/SELL rule.

Minimum provenance:

```text
source = BINANCE_SPOT_KLINE
proxy_type = KLINE_TAKER_FLOW
source_snapshot_id
source_bar_close
observed_at
decision_at
closed_bar_only = true
future_data_read = false
```

The point-in-time invariant remains:

```text
source_bar_close <= observed_at <= decision_at
```

#### 4.5.2 External / entity flow

Suggested fields remain:

```text
spot_volume_acceleration
exchange_flow_status
entity_flow_status
entity_class
flow_direction
flow_confidence
flow_observed_at
```

Large transfers must be classified before interpretation. Exchange wallet,
custodian, market maker, treasury, bridge, vesting and ordinary whale wallets
are not semantically equivalent.

### 4.6 SECURITY_RISK

Suggested fields:

```text
known_exploit_status
audit_status
admin_key_risk
upgradeability_risk
bridge_exposure
contract_concentration_risk
security_source_at
```

### 4.7 MARKET_METADATA

Suggested fields:

```text
binance_spot_status
listing_age
trading_status
venue_coverage
sector
ecosystem
narrative_tags
```

## 5. Source authority and validation

Source priority for this plan:

```text
PRIMARY_EXCHANGE
  Binance Spot public market data

PRIMARY_PROJECT
  official project documentation / announcements / governance

PRIMARY_CHAIN
  chain/explorer or authoritative on-chain source

VERIFIED_PROVIDER
  vetted tokenomics / unlock / market-data provider

SECONDARY_AGGREGATOR
  cross-check / metadata

DISCOVERY_SOCIAL
  X / Telegram / community discovery only
```

Rules:

1. Binance market data is preferred for listed Spot price, trade, kline, ticker and order-book evidence.
2. Public project/catalyst evidence must preserve original source URL and timestamp.
3. Social evidence may trigger research lookup but cannot become source-of-truth by itself.
4. If evidence cannot be verified, record `UNAVAILABLE` or `REQUIRES_EXTERNAL_VERIFICATION`.
5. Do not backfill a point-in-time decision with later news, later tokenomics state or future market data.

Official Binance references rechecked for this plan:

- Spot REST Market API: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`
- Spot WebSocket market streams: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~`
- Binance ongoing token evaluation criteria: `https://www.binance.com/en/blog/ecosystem/717718105701397707`
- Binance market-maker/liquidity guidance (2026): `https://www.binance.com/en/blog/education/3378047125698186214`

Relevant current Binance facts for implementation:

- public Spot endpoints include order book, trades, aggregate trades, klines, rolling-window stats, 24h ticker and book ticker;
- Spot kline payloads expose quote volume plus taker-buy base/quote volume, which is sufficient for a bounded kline-based taker-aggression proxy;
- aggregate trades can provide more granular aggressor-side validation, but are not required for the first bounded flow implementation;
- endpoint request weights vary and must be budgeted;
- Binance's published token-evaluation framework includes development, market activity, tokenomics/supply, liquidity/order-book health, security, team integrity/transparency and compliance;
- Binance's 2026 market-maker guidance explicitly distinguishes real liquidity/depth from raw volume.

## 6. Alignment with SOP-ANALISIS-CRYPTO-v2.1

`SOP-ANALISIS-CRYPTO-v2.1.md` remains an analysis SOP, not BS canonical authority.

This plan intentionally follows these SOP principles:

```text
SOP determines DATA REQUIREMENTS
-> data packet presents evidence
-> reasoning produces conclusion
```

Specifically:

- fundamental/catalyst evidence is required context but cannot turn technical FAIL into BUY;
- fresh catalyst must be distinguished from stale/priced-in information;
- liquidity/room and market regime remain explicit constraints;
- packet/evidence must not become an independent decision engine.

Therefore Asset Intelligence should first exist as structured evidence/annotation and not as a hidden hard gate.

## 7. Identity, causality and data contract

Initial research overlay identity should reuse the current exact P5 boundary:

```text
opportunity_id
+ market_context_id
+ symbol
```

When evidence is frozen for an exact generation/decision, also preserve:

```text
generation_id
decision_at
asset_intelligence_observed_at
source_event_at
source_snapshot_id
source_freshness_status
```

Forbidden joins:

```text
historical symbol-only join
nearest-time retrospective join
future catalyst join
future unlock/supply state substituted for old state
outcome-driven feature reconstruction
```

Point-in-time invariant:

```text
source_event_at <= asset_intelligence_observed_at <= decision_at
```

for any feature that is claimed to be available to the decision path.

## 8. Initial research output contract

Do not add a canonical sector in `SYSTEM_CONTRACT.md` yet.

First implementation should write only:

```text
research_annotations.asset_intelligence_v1 = {
  identity,
  project_quality,
  tokenomics,
  liquidity_microstructure,
  catalyst,
  flow,
  security_risk,
  market_metadata,
  completeness,
  source_provenance,
  observed_at
}
```

Initial authority:

```text
decision_authority       = NONE
changes_admission        = false
changes_score            = false
changes_lane             = false
changes_strategy         = false
changes_profile          = false
changes_entry            = false
changes_qualification    = false
changes_target_exit      = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
automatic_promotion      = false
```

## 9. Implementation phases

### AI-R0 — Source and resource audit

- inventory data already available inside BS/P5 before adding providers;
- identify which fields can be derived from current Binance/public snapshots;
- freeze provider/resource/rate-limit budget;
- confirm no duplicate market-data owner.

### AI-R1 — Binance-native liquidity microstructure

- derive spread/depth/liquidity fields from bounded public market data;
- prefer reuse of existing snapshots/collectors where sufficient;
- no per-symbol unbounded polling loop;
- validate stale/missing behavior.

### AI-R1A — Binance Spot taker-flow standardization

- inventory and reuse existing `quote_volume`, `taker_buy_quote`, CVD-proxy and taker-ratio sources already present in BS;
- derive 5m / 15m / 30m / 1h windows from the same closed-bar source when possible;
- store raw USDT delta plus normalized imbalance and volume/RVOL context;
- add acceleration, persistence and divergence evidence without assigning BUY/SELL authority;
- expose explicit `KLINE_TAKER_FLOW` provenance so it cannot be confused with trade-level CVD or wallet/entity capital flow;
- add **zero** new scheduler and **zero** new market request by default;
- hand cross-sectional normalized flow evidence to Sector Rotation research rather than creating a competing ranking owner.

### AI-R2 — Tokenomics / project / catalyst normalization

- freeze provider-neutral schemas first;
- attach source class, original timestamp, fetch timestamp and verification status;
- cache slow-changing evidence at a bounded cadence;
- no social-only fact promotion.

### AI-R3 — Exact BS research overlay

- bind Asset Intelligence to exact current BS identity;
- write research annotation only;
- fail closed on missing exact identity;
- expose completeness and source-health telemetry.

### AI-R4 — Outcome and decision-quality evaluation

Measure whether Asset Intelligence improves a defined BS question, for example:

```text
false-positive reduction
false-negative explanation
expected-move calibration
liquidity/executability quality
capture efficiency
risk / MAE separation
catalyst freshness discrimination
spot taker-flow transition separation
flow + RS + structure interaction
cross-sectional normalized-flow usefulness
```

Do not optimize thresholds on the same cohort used to discover the hypothesis.

### AI-R5 — Independent holdout / forward validation

- freeze candidate rule before holdout;
- preserve exact identity and causal snapshots;
- compare against the same underlying BS opportunities;
- no automatic promotion.

### AI-R6 — Promotion review

Only after independent evidence may a separate PR propose either:

```text
A) extension of an existing canonical sector
or
B) a new canonical ASSET_INTELLIGENCE sector
```

That PR must version `SYSTEM_CONTRACT`, `SECTOR_REGISTRY`, `DATA_CONTRACTS`, affected sector contracts and machine registry atomically.

## 10. Acceptance gates

Documentation acceptance for this PR:

```text
plan documented               = required
canonical behavior mutation   = NO
runtime mutation              = NO
legacy MI reactivation        = NO
new scheduler                 = NO
new market request            = NO
READY / PAPER / Telegram      = unchanged
BE / LIVE                     = unchanged
```

Implementation acceptance for future PRs:

```text
exact identity coverage       = measured
source freshness              = explicit
missing evidence              = explicit
rate/resource budget          = frozen
outcome leakage               = zero
symbol-only historical join   = forbidden
provider failure behavior     = tested
canonical authority           = NONE until promotion
```

Evidence maturity must follow `docs/canonical/CHANGE_CONTROL.md`: research -> independent holdout -> forward validation -> promotion candidate. Passing tests alone cannot promote trading semantics.

## 11. Relationship to current P5 Bounded MI

Current P5 already provides:

```text
MI-R1 breadth / participation
MI-R2 cross-sectional intelligence
MI-R4 exact MI -> BS read-only contract
```

Asset Intelligence V1 should extend capability, not create a competing MI stack.

Target relationship:

```text
P5 BOUNDED MI
  breadth / cross-section
        +
ASSET INTELLIGENCE
  asset-specific project/tokenomics/liquidity/catalyst/flow/security
        |
        v
BS RESEARCH ANNOTATION
        |
        v
Expected Move / Strategy / Profile / Qualification research
```

Legacy MI services remain inactive.

## 12. Explicit non-actions

```text
DO NOT reactivate legacy Market Intelligence stack
DO NOT create a new trading owner
DO NOT add 17 hard gates
DO NOT use rank as a qualification rule
DO NOT use market cap alone as size/quality proxy
DO NOT interpret transfer as whale buy without entity classification
DO NOT label kline taker delta as literal net capital inflow/outflow
DO NOT rank symbols primarily by raw taker-delta USDT without liquidity normalization
DO NOT create a second Spot-flow collector when existing closed-bar evidence is sufficient
DO NOT make BTC.D a standalone altcoin gate
DO NOT let catalyst override causal technical failure
DO NOT allow research annotation to fill canonical fields
DO NOT mutate existing immutable READY plans
DO NOT change BE or LIVE execution
```

## 13. Suggested future schema status values

Every domain should support explicit evidence state:

```text
AVAILABLE
PARTIAL
STALE
UNAVAILABLE
REQUIRES_EXTERNAL_VERIFICATION
NOT_APPLICABLE
```

Suggested top-level completeness:

```text
asset_intelligence_status = COMPLETE | PARTIAL | UNAVAILABLE
```

`PARTIAL` is valid research evidence. It must not be silently upgraded to `COMPLETE` by defaults.

## 14. Change-control declaration for this documentation PR

```text
CHANGE_ID=SPOT_V4_ASSET_INTELLIGENCE_CONTEXT_V1_PLAN
PLAN=DOCUMENT_2026_ASSET_INTELLIGENCE_RESEARCH_BOUNDARY
SECTOR_OWNER=RESEARCH_PLAN / FUTURE_BS_SEMANTIC_OWNER
CHANGE_TYPE=DOCUMENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=docs/plans only
INDIRECTLY_AFFECTED=future P5/Expected-Move/Strategy/Profile/Qualification research planning
EXPLICITLY_UNCHANGED=Discovery, Opportunity, Market Context, Lane, Strategy, Profile, Entry, Qualification, Target/Exit, READY, PAPER, Telegram, BE, LIVE
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=NONE
SCHEMA_VERSION_AFTER=NONE
RESEARCH_EVIDENCE=CONCEPTUAL_2026_SOURCE_REVIEW + SOP_ANALISIS_CRYPTO_V2_1_ALIGNMENT + CURRENT_P5_BOUNDARY
HOLDOUT=NOT_STARTED
FORWARD_VALIDATION=NOT_STARTED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=DELETE_DOCUMENTATION_PLAN
DEPLOY_SHA=NOT_APPLICABLE
RUNTIME_PARITY=NOT_APPLICABLE
DOCUMENTATION_UPDATED=YES
```

## 15. Priority

This plan is a **documented future work item**. It does not replace the current roadmap's active engineering/review task merely by being merged.

Work may start only after an explicit priority decision, and the first execution session must begin with `AI-R0` source/resource audit rather than coding a new provider stack.

## 16. Complementary workstream — Sector Rotation Intelligence V1

Asset Intelligence is asset-specific. Cross-sectional capital rotation is a separate evidence problem and is documented at:

`docs/plans/SPOT_V4_SECTOR_ROTATION_INTELLIGENCE_V1_20261003.md`

Boundary:

```text
ASSET_INTELLIGENCE
= project / tokenomics / liquidity / catalyst / asset-level taker flow / entity flow / security

SECTOR_ROTATION_INTELLIGENCE
= breadth / participation / leader / follower / normalized cross-sectional taker-flow transition / rotation maturity
```

They may converge as BS research context, but neither becomes a BUY/READY owner merely by being present.

The Sector Rotation plan specifically rejects the shortcut:

```text
leader pumps
+ smaller-cap related coin has not moved
= BUY follower
```

A follower must show causal improvement in relative strength, participation and structure; otherwise it remains a laggard or unresolved candidate.

