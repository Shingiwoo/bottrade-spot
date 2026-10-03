# Spot V4 Weekly Macro — MACRO-M3 Reaction Snapshot V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: fb37efdd8f70f3461e4ffdb475cbced0371eea9c

## Scope

Implemented:
- causal checkpoints T-24H/T-4H/T-1H/T-30M/T0/T+5M/T+15M/T+1H/T+4H;
- reuse adapter for existing SOP_ANALYSIS_DATA_PACKET_V2 BTC evidence;
- OI/funding/taker/spot RVOL/positioning preservation;
- explicit US2Y/US10Y/DXY/oil evidence with provenance/freshness;
- hard look-ahead rejection;
- priced-in classification with explicit policy thresholds;
- reaction timing classification;
- catalyst accepted/failed/absorbed/conflict states;
- immutable reaction snapshot publication.

Not implemented:
- CURRENT_MACRO_CONTEXT;
- Unified Market Context schema integration;
- Live UI or alert reuse;
- revision/reforecast persistence;
- accuracy audit;
- new timer/service.

## Source recheck

Binance official documentation was rechecked before implementation. Existing
project collectors already use public Spot and USD-M Futures market-data
endpoints for BTC klines, funding/mark price, OI, long/short positioning and
taker flow. M3 therefore consolidates/reuses that packet instead of adding a
second collector.

Federal Reserve/FRED public series remain appropriate provenance sources for
US2Y/US10Y and daily macro-market series where available. M3 does not bind to
the Federal Reserve Build-Your-Package feature because DDP retirement is
already announced.

## Authority

decision_authority=NONE
ready_effect=NONE
execution_effect=NONE

## Predeploy evidence

PY_COMPILE=PASS
M3_TARGETED_TESTS=16/16 PASS
LOOKAHEAD_REJECTION=PASS
SOP_PACKET_REUSE=PASS
PRICED_IN_POLICY_DRIVEN=PASS
REACTION_TIMING=PASS
CATALYST_STATE=PASS
IMMUTABLE_PUBLICATION=PASS
