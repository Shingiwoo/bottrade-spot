# SPOT V4 Market Mover Resilience Coverage Fallback V1

Date: 2026-09-28
Status: research/presentation coverage fix
Canonical behavior change: NO
Decision authority: NONE
Execution effect: NONE

## Problem

BTC-resilience badges were only sourced from `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1`, whose primary contexts are keyed to Unified Opportunity rows. A Market Mover can therefore be a genuine counter-market leader while having no badge when it is not currently a Unified Opportunity. This was observed on MARSCOINUSDT and 牛来USDT; AUDIOUSDT did show a badge because AUDIO was inside Unified Opportunity.

## Root cause

The classifier was not wrong. Coverage was incomplete at the presentation boundary:

- Market Movers universe: rolling Binance market-mover telemetry
- Unified Market Context universe: Unified Opportunity only
- Web badge index: Unified Market Context only

Therefore Market Movers outside Unified Opportunity had no resilience row to attach.

## Fix

`spot_v4_unified_market_context_v1.py` now writes a supplemental, research-only model:

`SPOT_V4_MARKET_MOVER_RESILIENCE_CONTEXT_V1`

The fallback:
- reads only the already-produced Market Movers Top-10 rows across 1H/4H/24H gainers and losers
- deduplicates symbols
- skips symbols already owned by Unified Market Context
- reuses the already-produced BTC and USDT.D context
- uses Market Mover rolling 1H return for the non-Unified symbol
- applies the same `SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2` classifier
- applies the same bounded resilience-memory/hysteresis contract
- rejects Market Mover snapshots older than 15 minutes
- performs zero additional Binance/network requests
- remains fail-open and presentation/ranking only

The Web adapter merges this supplemental index only for symbols absent from the primary Unified Market Context index. Primary Unified context always wins.

## Fixture proof

Controlled runtime probe classified both currently missing-badge examples as:

- MARSCOINUSDT: `COUNTER_MARKET_LEADER`, score 100, `CONFIRMED_WITH_1H`
- 牛来USDT: `COUNTER_MARKET_LEADER`, score 100, `CONFIRMED_WITH_1H`

AUDIOUSDT was correctly skipped by the fallback because its primary Unified Market Context already exists.

## Safety

- no Unified Opportunity mutation
- no Canonical READY mutation
- no Paper/Telegram/BE/live-order mutation
- hard_gate = false
- decision_authority = NONE
- used_for_decision = false
- execution_effect = NONE

## Validation

- targeted regression: 23/23 PASS
- Python compile: PASS
- JavaScript syntax: PASS
- current-runtime controlled fallback probe: PASS
- fallback contexts generated without network requests: PASS