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
RELEASE                = G0_CANONICAL_GOVERNANCE_V1
CHANGE_TYPE            = DOCUMENTATION_GOVERNANCE
TRADING_BEHAVIOR_CHANGE= NO
STRATEGY_CHANGE        = NO
READY_CHANGE           = NO
TELEGRAM_BEHAVIOR_CHANGE= NO
PAPER_EXECUTION_CHANGE = NO
LIVE_ORDER_CHANGE      = NO
BE_AUTHORITY_CHANGE    = NO
COHORT_RESET           = NO
RUNTIME_DEPLOY_REQUIRED= NO
```

G0 creates a single canonical contract tree, sector registry, machine-readable registry and anti-drift CI. It does not deploy or mutate the active trading runtime.

## Evidence state preserved

- P2 preregistered forward cohort remains frozen and is not reset by G0.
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
