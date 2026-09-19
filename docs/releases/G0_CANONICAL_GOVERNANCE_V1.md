# G0 — Canonical Governance V1

Change ID: `G0_CANONICAL_GOVERNANCE_V1`
Plan: `G0.1 → G0.5`
Type: **GOVERNANCE / NO TRADING-BEHAVIOR CHANGE**

## Scope completed

- G0.1 sector/authority + runtime-component inventory.
- G0.2 canonical system/invariant/data/change-control + sector contracts.
- G0.3 top-level documentation refactored to navigation/state-only.
- G0.4 machine-readable canonical registry.
- G0.5 fail-closed anti-drift CI + PR change manifest.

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

Active V4 RC1 paper runtime is intentionally untouched.

## Baseline

Governance work started from Git `a66d8864778e7d862bcf86a77b6b28904a6497e9`.
Runtime inventory was observed read-only on `vmi3305168` at 2026-09-19T03:28:36Z.

## External exchange contract check

G0 preserves the separation between BS planning and exchange execution. Binance Spot exposes current trading rules/filters through exchange metadata; those execution constraints belong at the execution boundary and must not be hard-coded as BS thesis authority.

## Next authorized work

P0 may audit/retire redundant runtime research components after G0 closes. P2/P3 evidence rules remain frozen and unchanged by this release.
