# BOTTRADE-SPOT System Contract

Status: **CANONICAL_ACTIVE**
Version: **1.0.0**

## Boundary

```text
DISCOVERY
→ OPPORTUNITY
→ MARKET CONTEXT
→ LANE
→ STRATEGY FAMILY
→ PROFILE
→ CAUSAL STRUCTURE
→ ENTRY PLAN
→ FINAL QUALIFICATION
→ TARGET / EXIT PROFILE
→ CANONICAL READY
→ IMMUTABLE BS PLAN
→ BOTTRADE-EXECUTE
```

BS decides **what may be traded and the complete immutable trade plan**.
BE decides **how an already-approved BS plan is executed at the exchange**.

## Dependency graph

```text
DISCOVERY
   ↓
OPPORTUNITY
   ├──────────────┐
   ↓              ↓
MARKET_CONTEXT  CAUSAL_STRUCTURE
   └──────┬───────┘
          ↓
         LANE
          ↓
       STRATEGY
          ↓
        PROFILE
          ↓
         ENTRY
          ↓
    QUALIFICATION
       ├────┴────┐
       ↓         ↓
     TARGET     EXIT
       └────┬────┘
            ↓
          READY
            ↓
        BS_PLAN
       ├────┴────┐
       ↓         ↓
   TELEGRAM    BE_HANDOFF
```

## Authority

One sector has one active decision authority. A module may implement more than one sector during migration, but two active modules may not make the same sector decision.

Research/shadow output is evidence, not authority.

## Promotion

A rule becomes canonical only after evidence, explicit promotion, contract update, replacement/supersession of the old rule, compatibility regression, reviewed exact SHA and—when runtime-affecting—runtime parity plus deployment receipt.

Software PASS is not evidence of trading profitability.
