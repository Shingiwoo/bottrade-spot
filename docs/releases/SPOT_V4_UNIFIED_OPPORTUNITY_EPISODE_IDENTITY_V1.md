# Spot V4 — Unified Opportunity Episode Identity V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23  
**Release:** `SPOT_V4_UNIFIED_OPPORTUNITY_EPISODE_IDENTITY_V1`

## Problem

Unified Opportunity V1.0 persisted only the current union. If a symbol left the
union, its prior identity disappeared from `latest.json`. A later re-entry
could therefore mint a new `opportunity_id` based only on the currently
available source timestamp.

Production history showed this was material:

```text
OPPORTUNITY_CREATED events = 170
OPNUSDT                    = 5 created IDs in several hours
ZKCUSDT                    = 4 created IDs
multiple Fresh-only symbols= repeated identity churn
```

This made opportunity identity too loose and could fragment one continuing
market episode into several downstream identities.

## Contract

```text
opportunity = discovery/thesis episode
generation  = entry attempt inside opportunity
plan        = immutable snapshot of a generation
```

Unified Opportunity does not use downstream TP/SL outcome to mint IDs.

### Episode rules

```text
symbol remains in current union
AND Pure native episode unchanged
-> preserve exact opportunity_id

symbol leaves current union
then reappears within <=24h
AND Pure native episode unchanged
-> preserve exact opportunity_id
-> OPPORTUNITY_REAPPEARED

re-entry gap >24h
-> new opportunity_id
-> episode_index += 1

Pure-BS native first_discovered_at changes
-> new opportunity_id immediately
-> episode_index += 1
```

The 24h boundary is an identity-continuity window only. It is explicitly not a
setup timeout, thesis timeout, READY timeout, or execution timeout.

## Multi-source timestamps

For `source_class=BOTH`, freshness is no longer represented by one ambiguous
timestamp.

```text
opportunity_id_created_at
episode_anchor_at
pure_bs_first_seen_at
fresh_rotation_first_seen_at
last_seen_at
```

`first_seen_at` remains the backward-compatible episode anchor. Consumers that
need Fresh Rotation freshness must use `fresh_rotation_first_seen_at`; Pure BS
maturity uses `pure_bs_first_seen_at`.

## Lineage persistence

Unified Opportunity schema becomes `1.1.0` and carries bounded persisted
identity lineage. A symbol that is absent from the current union remains in the
lineage ledger so a later re-entry can be classified deterministically.

Migration is non-retroactive. Existing current IDs are adopted as-is. Missing
historical lineage from before activation is not reconstructed from future data.

## Predeploy evidence

```text
PYTHON_COMPILE                  = PASS
UNIFIED_OPPORTUNITY_TESTS       = 10/10 PASS
CURRENT_PRODUCTION_REPLAY       = PASS
CURRENT_ID_PARITY               = 70/70
CURRENT_ID_CHURN                = 0
NEW_SCHEMA                      = 1.1.0
SOURCE_SPECIFIC_TIMESTAMP_CHECK = PASS

MODULE_BLOB                     = 313a3de32739ec35e69ae14dbaff54adf5fa8365
RUNNER_BLOB                     = 5cf7db8aa3f90f77bd2fdd24a0c3b796e42845f3
TEST_BLOB                       = be2c37658efdde2918ff003a7ec511d310d8b96b
```

Positive controls cover:

- Fresh-only re-entry within 24h preserves ID.
- Fresh-only re-entry after >24h mints a new episode.
- Pure native episode change mints a new ID after an absence.
- Pure native episode change also mints a new ID without an absence.
- BOTH preserves distinct Pure/Fresh first-seen timestamps.
- Current source-class change preserves exact ID.
- Source staleness still fails closed.

## Safety

```text
decision_authority = NONE
READY mutation     = NO
Paper mutation     = NO
Telegram mutation  = NO
BE mutation        = NO
Live-order change  = NO
```

No exchange-order behavior changes in this release. Binance Spot order/filter
contracts remain outside this identity layer.


## Production activation — 2026-09-23

Implementation PR #247 was squash-merged and deployed at exact SHA:

```text
DEPLOY_SHA                      = def501a4b7331131a6108b4e8055b188afecd49f
MODULE_BLOB                     = 313a3de32739ec35e69ae14dbaff54adf5fa8365
RUNNER_BLOB                     = 5cf7db8aa3f90f77bd2fdd24a0c3b796e42845f3
RUNTIME_BLOB_PARITY             = 2/2 PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
UNIFIED_BS_EXIT                 = 0

CURRENT_UNION                   = 70
CURRENT_CONTINUED               = 69
CURRENT_NEW_EPISODE             = 1
CURRENT_NEW_SYMBOL              = NMRUSDT
CURRENT_NEW_REASON              = FIRST_OBSERVATION
LINEAGE_RECORDS                 = 71
REAPPEARED_PRESERVED            = 0

SOURCE_SPECIFIC_FIRST_SEEN      = COMPLETE
REENTRY_RESET_HOURS             = 24
REENTRY_RESET_IS_TRADING_TIMEOUT= FALSE
RETROACTIVE_HISTORY_REBUILD     = FALSE

CANONICAL_READY_COUNT           = 4
PHASE10C_ELIGIBLE_COHORT        = 84
PHASE10C_CONVERTED_READY        = 0
PHASE10C_AUTOMATIC_PROMOTION    = FALSE
BE_ENABLED_TIMERS               = 0
```

The single newly minted episode in the acceptance cycle was a genuinely new
current-union symbol, `NMRUSDT`, with `identity_reason=FIRST_OBSERVATION`.
The other 69 current opportunities preserved their identities.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_UNIFIED_OPPORTUNITY_IDENTITY-def501a4/deploy.receipt.txt
```

GitHub-hosted Documentation Sync and Canonical Governance again failed before
repository steps became available. Equivalent canonical registry, invariant,
contract-version, documentation, predeploy, and runtime checks passed
independently.
