# SPOT V4 BTC Resilience Persistence / Hysteresis V1

Date: 2026-09-28
Status: research/presentation fix
Canonical behavior change: NO
Decision authority: NONE
Execution effect: NONE

## Problem

The Live Monitor badge for coins that resisted a BTC drawdown could appear during one risk-off snapshot and disappear on the next refresh as soon as BTC stopped falling. The classifier itself was correct: it only labels an active risk-off test. The presentation, however, had no bounded memory of a recently proven resilience event, so useful evidence flickered out immediately.

## Fix

Unified Market Context schema moves from 1.3.0 to 1.4.0 and now carries `SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1` as research-only hysteresis telemetry.

Memory states:
- ACTIVE: a qualifying risk-off test is happening now.
- RECENT_PROVEN: the last qualifying test is retained after pressure clears temporarily.
- INVALIDATED_BY_NEW_PRESSURE: a fresh risk-off test shows the coin no longer holds/outperforms, so the previous badge is removed immediately.
- EXPIRED/NONE: no current usable evidence.

TTL is confirmation-aware:
- EARLY_5M_ONLY: 20 minutes
- TACTICAL_5M_15M: 45 minutes
- PARTIAL_PRESSURE: 30 minutes
- CONFIRMED_WITH_1H: 120 minutes

The memory is keyed by symbol rather than opportunity identity so a source/opportunity refresh does not erase recent market-pressure evidence for the same coin.

## UI

`BTC↓ LEADER`, `BTC↓ STRONG`, and `BTC↓ RS+` continue to represent the three qualifying resilience classes. Current evidence displays normally. Retained evidence adds the `RECENT` suffix and a dashed badge style; the tooltip includes age and TTL.

The Arti Istilah section now has separate definitions for:
- BTC↓ LEADER
- BTC↓ STRONG
- BTC↓ RS+
- ACTIVE (BTC Resilience)
- RECENT (BTC Resilience)

## Safety

This remains ranking/observability telemetry only:
- hard_gate = false
- decision_authority = NONE
- used_for_decision = false
- no Canonical READY mutation
- no Paper/Telegram/BE/live-order mutation
- a new failed risk-off test invalidates stale positive memory immediately

## Validation

- model persistence regression: PASS
- neutral-refresh hysteresis regression: PASS
- new-pressure invalidation regression: PASS
- adapter RECENT badge regression: PASS
- glossary contract regression: PASS
- JavaScript syntax: PASS