# G0 — Canonical Governance V1

Change ID: `G0_CANONICAL_GOVERNANCE_V1`
Plan: `G0.1 → G0.5`
Type: **GOVERNANCE / NO TRADING-BEHAVIOR CHANGE**
Final status: **PASS_G0_COMPLETE**

## Scope completed

- G0.1 sector/authority + runtime-component inventory.
- G0.2 canonical system/invariant/data/change-control + sector contracts.
- G0.3 top-level documentation refactored to navigation/state-only.
- G0.4 machine-readable canonical registry.
- G0.5 fail-closed anti-drift CI + PR change manifest.

## Merge provenance

```text
BASE_MAIN_SHA             = a66d8864778e7d862bcf86a77b6b28904a6497e9
IMPLEMENTATION_PR         = 131
IMPLEMENTATION_HEAD_SHA   = 72f3259eeb0ef86ea79422f4b2c61738ba3a7252
IMPLEMENTATION_MERGE_SHA  = 908271ffc9d8723381871316243a4afa2cdebf15

CANONICAL_GOVERNANCE_CI_RUN = 35418930396
CANONICAL_GOVERNANCE_CI     = PASS
DOCUMENTATION_SYNC_CI_RUN    = 35418930380
DOCUMENTATION_SYNC_CI        = PASS
```

The Canonical Governance CI verified:

```text
ONE_CANONICAL_OWNER_PER_SECTOR=PASS
CANONICAL_CONTRACT_VALID=PASS
SECTOR_DEPENDENCY_VALID=PASS
CONTRACT_VERSION_COMPATIBILITY=PASS
RESEARCH_CANNOT_WRITE_READY=PASS
LIVE_ORDER_HARD_BLOCK=PASS
BS_BE_BOUNDARY=PASS
CRYPTO_ONLY_GATE_PRESENT=PASS
NO_UNDECLARED_CROSS_SECTOR_CHANGE=PASS
CANONICAL_DOC_UPDATE_REQUIRED=PASS
CANONICAL_GOVERNANCE=PASS
```

## Safety declaration

```text
STRATEGY_CHANGE=NO
READY_CHANGE=NO
TELEGRAM_BEHAVIOR_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
LIVE_ORDER_CHANGE=NO
BE_AUTHORITY_CHANGE=NO
COHORT_RESET=NO
SERVICE_RESTART=NO
RUNTIME_DEPLOY=NO
```

Active V4 RC1 paper runtime was intentionally untouched.

## Runtime closeout verification

Read-only SentinelX verification on `vmi3305168`:

```text
POST_MERGE_RUNTIME_CHECK_UTC = 2026-09-19T03:35:36Z
SPOT_V4_TIMER_COUNT          = 21
VERIFY_RC1_PRESENT           = YES
DISCOVERY_RC1_PRESENT        = YES
RUNTIME_G0_MUTATION          = NONE
```

The timer count is recorded as inventory evidence, not as an acceptance target. Component retirement/merging belongs to P0, not G0.

## Baseline

Governance work started from Git `a66d8864778e7d862bcf86a77b6b28904a6497e9`.
Initial runtime inventory was observed read-only on `vmi3305168` at 2026-09-19T03:28:36Z.

## External exchange contract check

G0 preserves the separation between BS planning and exchange execution. Binance Spot exposes symbol/exchange trading constraints through current exchange metadata and filters; those mechanics belong at the execution boundary and must not become BS thesis authority.

## Evidence state preserved

- P2 preregistered forward cohort was not reset, backfilled or rewritten.
- P2/P3 promotion semantics were not changed.
- Existing research/shadow evidence remains evidence, not canonical authority.
- No runtime research component was stopped or restarted during G0.

## Next authorized work

P0 may now audit, merge or retire redundant runtime research components under the new sector registry and change-control contract.

G0 is closed.
