# SPOT V4 — LIVE MONITOR V2 / EXTERNAL INTELLIGENCE SHADOW V1

Date: 2026-10-01
Status: SOURCE COMPLETE / PREDEPLOY
Visual baseline requested by operator: 5a8907318a2727ef17b099c8f922559d763fded4
Integration rule: additive only; do not roll back the active presentation or canonical BS runtime.

## Purpose

Live Monitor V2 is a separate, simple page for observing external market-intelligence events and comparing them with existing Sonar / FAST-strength timing.

Route: /live-v2

Read-only API: /api/v2/external-intel

Producer: SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1

The page answers only: what external source detected, which coin, event family, when, whether internal Sonar / FAST had a nearby event, and whether external appeared before or after that event.

## Sources in Shadow V1

Configured public Telegram feeds:

- WhaleSniper20 — whale-flow activity
- WhaleBot Pumps — mover / price-volume-OI-funding context
- WhaleBot Rektd — liquidation
- CoinTrendz Pump Detector — mover
- CoinTrendz Whale Hunter — whale flow
- CoinTrendz Margin Sniper — liquidation
- CoinTrendz Wall Monitor — orderbook-wall source health
- NerdAI / NerdBot — smart-money/on-chain only when the public message itself contains qualifying evidence

The collector reads public Telegram HTML. It does not log in, join private groups, send Telegram messages, or use trading credentials.

NO_MESSAGES and NO_RELEVANT_EVENTS remain explicit. Missing evidence is never backfilled or fabricated.

## Event normalization

Normalized families:

- WHALE_BUY_ACTIVITY
- WHALE_SELL_ACTIVITY
- PUMP
- DUMP
- LONG_LIQUIDATION
- SHORT_LIQUIDATION
- BUY_WALL
- SELL_WALL
- SMART_MONEY_ONCHAIN

Each row persists source/message provenance, timestamps, symbol, event type/direction, exchange/market type when present, and parsable numerical evidence such as move %, OI change, funding, volume, bid/ask depth, or notional.

## Internal timing correlation

Existing persisted event ledgers are used only for observational timing comparison:

- Unified Attention Sonar events
- FAST Strength Ingress events

Correlation window: plus/minus 6 hours.

Positive lead_lag_seconds means the external timestamp is before the nearest internal event.
Negative lead_lag_seconds means the internal event timestamp is before the external event.

This is not causal proof and not an entry score.

## Page design

The page intentionally keeps a small operator surface:

1. five compact KPIs
2. External Radar cards
3. Source Health
4. short Correlation legend and safety boundary
5. Recent External Events table

No raw producer topology, large research dump, or canonical gate tree is placed on Live Monitor V2.

The page uses a frozen CSS copy from visual baseline 5a8907318a2727ef17b099c8f922559d763fded4 so later root-page styling does not make Live Monitor V2 visually complex.

## Runtime cadence

Collector cadence: existing Unified BS cycle (every 5 minutes) as a fail-open research sidecar.
No new scheduler or timer is added.
Browser refresh: every 60 seconds.
Browser code does not fetch Telegram, Binance, or another external provider.

## Safety

MODE = RESEARCH_SHADOW
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false

External intelligence is evidence only. Existing Binance/raw/internal evidence remains the authority for later human/assistant reasoning.
