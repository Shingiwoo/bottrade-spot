# Canonical Data Contracts

Status: **CANONICAL_ACTIVE**
Version: **1.0.0**

## Identity

Canonical decision artifacts must preserve, when applicable:

```text
symbol
opportunity_id
detection_id
lineage_id
generation_id
signal_id
plan_snapshot_id
decision_at
observed_at
```

Identity fields are not interchangeable. A fresh generation must not reuse a prior generation identity merely because symbol/lineage is the same.

## Contract provenance

Every canonical READY/BS plan must be able to identify the active contract tuple:

```text
universe_contract
discovery_contract
opportunity_contract
market_context_contract
lane_strategy_contract
profile_contract
entry_contract
qualification_contract
target_exit_contract
ready_plan_contract
```

## Point-in-time rule

Decision inputs must satisfy:

```text
source_event_at <= decision_at
source_bar_close_time <= observed_at
outcome_fields NOT READ by decision path
```

Incomplete/stale provenance fails closed or waits according to the owning sector contract; it must not be silently reconstructed from future data.

## Immutable BS plan minimum

```json
{
  "signal_id": "...",
  "opportunity_id": "...",
  "generation_id": "...",
  "symbol": "...",
  "side": "BUY",
  "lane": "...",
  "strategy": "...",
  "profile": "...",
  "entry_plan": {},
  "invalidation": {},
  "targets": [],
  "exit_profile": "...",
  "qualification": {},
  "market_context": {},
  "contract_versions": {},
  "decision_at": "...",
  "immutable": true
}
```

BE may append execution facts; it may not rewrite these BS decision fields.
