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

## Controlled deployment closeout

DEPLOY_SHA=34be28318548dcd1b69d190aec52a52571db1cc2
SOURCE_HASH_PARITY=2/2 PASS
PY_COMPILE=PASS
REACTION_SNAPSHOT_ISOLATED_SMOKE=PASS
SOP_PACKET_REUSE_SMOKE=PASS
PRODUCTION_REACTION_SNAPSHOT_MUTATION=NO
PRODUCTION_REACTION_FILES_BEFORE=0
PRODUCTION_REACTION_FILES_AFTER=0
PRODUCTION_BASELINE_ACTIVE=NO
LEGACY_MACRO_SHADOW_ACTIVE=NO
PRESENTATION_SYMLINK_UNCHANGED=YES
CUSTOM_SIGNAL_SYMLINK_UNCHANGED=YES
UNIFIED_BS_TIMER=ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER=ACTIVE_ENABLED
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
NEW_BINANCE_COLLECTOR=NO
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO
DECISION_AUTHORITY=NONE
READY_EFFECT=NONE
EXECUTION_EFFECT=NONE
FINAL_STATUS=PASS_MACRO_M3_CONTROLLED_DEPLOY

Runtime receipt:
research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M3-34be28318548dcd1b69d190aec52a52571db1cc2-20261003T233532Z/deploy.receipt.txt

No real production reaction snapshot was created during deployment. Smoke
validation used only an isolated temporary event/packet/state root.

## 2026-10-25 — W43 reaction publication gate: BLOCKED, no retrospective M3

- Weekly M1 pointer is valid `MW-2026-W43-PRE_RELEASE-OPERATOR-v2`. Four W43 M2 actual events are officially verified; e.g., 2026-10-23 UMich final state `MES-1481bfa22228babc623672c8`.
- Current `latest_reaction_snapshot.json` remains **W41**, `FED-FOMC-MINUTES-2026-10-07`, checkpoint `T+4H`, observed 2026-10-08T01:46:00Z. Active M7 revision is likewise W41 and must not be represented as a W43 revision.
- Manual input inventory at the research root contains W43 forecast and partial cross-market evidence on 19 Oct, but no matching timestamped W43 event checkpoint pair of `SOP_ANALYSIS_DATA_PACKET_V2` and source-traceable US2Y/US10Y/DXY/oil data for the T0/T+5M/T+15M/T+1H/T+4H windows. W43 `SPOT_V4_MACRO_REACTION_AUTO=false`, `SPOT_V4_MACRO_AUTO_PUBLISH=false`, `SPOT_V4_MACRO_WEEKLY_AUTO=false`. M9F is intentionally `PLAN_ONLY_NOT_ACTIVATED`, without production writer/timer. Its `MISSED_NO_CAUSAL_SNAPSHOT` gate rejects windows that expired.
- Running today's BTC price against W43 release timestamps would create hindsight/lookahead and false causal attributions. **No M3 W43 snapshot or M7 forecast revision was backfilled, fabricated, timestamp-rewritten, or published.** M4 `REACTION_PENDING_FOR_EVENT` is an accurate warning and remains observation-only with authority `NONE`.
- **BLOCKED:** requires original, provenance-verified event-time source evidence and owner-authorized, existing-only reaction publication for a future valid checkpoint. Historic W43 elapsed windows cannot be legitimately reconstructed from today's market data. No new system, service, G1B, or READY/PAPER/BE/LIVE scope was created.

