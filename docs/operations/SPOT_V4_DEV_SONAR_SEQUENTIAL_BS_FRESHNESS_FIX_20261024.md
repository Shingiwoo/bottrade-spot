# Development Sonar sequential BS provenance correction — 2026-10-24 WIB

## Actual failure

VPS recorded two OnSuccess invocations of spot-v4-dev-sonar-fresh.service skipped by ExecCondition DEV_SONAR_SOURCE_FRESHNESS_HOLD despite BS market data success and a healthy Web. Original preflight demanded Fresh Rotation and Unified Opportunity timestamps within 120 seconds; the actual serial pipeline produced these around 178 seconds apart. The complete BS run also executes further analysis stages before OnSuccess, making previous 600-second age cap too strict.

## Scoped repair

Require exact model SPOT_V4_UNIFIED_OPPORTUNITY_V1, execution_effect NONE, an opportunities list, timezone-aware timestamps, Fresh Rotation time not after Unified Opportunity time, at most 600s stage gap and at most 1800s evidence age. Old, future, reversed and invalid inputs remain rejected. Do not forge timestamps, overwrite historical source or bypass the root flock. Existing Sonar service remains no-Internet and only triggers after BS success.

Seven narrow offline tests PASS; actual live BS source pair qualified by new preflight. Deploy only new Git-pinned preflight module in immutable root-owned release. Verify actual writer exit0 and at least a second advancing output before claiming recurring Sonar PASS. Production governor and Micro UID980 remain separate tasks.
