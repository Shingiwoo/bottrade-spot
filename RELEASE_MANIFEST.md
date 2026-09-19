# BOTTRADE-SPOT Release Manifest

This file records **release/operational state only**. It is not a trading-rule authority.

Canonical rule definitions: [docs/canonical/](docs/canonical/README.md)

## Current operational baseline

```text
STRATEGY_VERSION = 4.0.0-rc1-paper
ACTIVE_RUNTIME   = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE   = PAPER_ONLY
LIVE_TRADING     = false
BLOCK_LIVE_ORDER = true
CANONICAL_READY_OWNER = V4 RC1 PAPER PATH
```

## Governance release

```text
RELEASE                  = G0_CANONICAL_GOVERNANCE_V1
FINAL_STATUS             = PASS_G0_COMPLETE
IMPLEMENTATION_PR        = 131
IMPLEMENTATION_MERGE_SHA = 908271ffc9d8723381871316243a4afa2cdebf15
CANONICAL_GOVERNANCE_CI  = PASS
DOCUMENTATION_SYNC_CI    = PASS

CHANGE_TYPE               = DOCUMENTATION_GOVERNANCE
TRADING_BEHAVIOR_CHANGE   = NO
STRATEGY_CHANGE           = NO
READY_CHANGE              = NO
TELEGRAM_BEHAVIOR_CHANGE  = NO
PAPER_EXECUTION_CHANGE    = NO
LIVE_ORDER_CHANGE         = NO
BE_AUTHORITY_CHANGE       = NO
COHORT_RESET              = NO
RUNTIME_DEPLOY_REQUIRED   = NO
RUNTIME_G0_MUTATION       = NONE
```

G0 establishes the single canonical contract tree, sector registry, machine-readable registry, PR change manifest and fail-closed anti-drift CI. The active V4 RC1 paper runtime was not deployed or mutated.

## Evidence state preserved

- P2 preregistered forward cohort remains frozen and was not reset by G0.
- Existing research/shadow data remains evidence, not authority.
- Runtime component retirement is deferred to P0 after G0.

## Deployment semantics

A future runtime-affecting release must record:

```text
REVIEWED_GIT_SHA
DEPLOYED_GIT_SHA
RUNTIME_HASH_PARITY
DEPLOYMENT_RECEIPT
ROLLBACK_TARGET
COHORT/WATERMARK IMPACT
```

Never infer deployment from repository HEAD.

## History

Chronology remains in `CHANGELOG.md` and feature/release documents. The full pre-G0 manifest is preserved in Git history; see `docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md`.

Detailed G0 closeout: `docs/releases/G0_CANONICAL_GOVERNANCE_V1.md`.
