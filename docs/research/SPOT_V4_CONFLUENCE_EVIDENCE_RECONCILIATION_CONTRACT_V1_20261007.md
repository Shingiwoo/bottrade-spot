# Spot V4 — Confluence Evidence Reconciliation Contract V1

Status: **SESSION 2 COMPLETE / RESEARCH SHADOW CONTRACT / NO RUNTIME MUTATION**  
Date: **2026-10-07**  
Parent plan: `SPOT_V4_CONFLUENCE_THESIS_LAYER_IMPLEMENTATION_PLAN_V1_20261006.md`

## 1. Session objective

Session 2 freezes the evidence-reconciliation schema and ownership semantics
before Trendline or MACD integration begins.

This session intentionally does **not** implement:

- Trendline20 adapter;
- MACD multi-timeframe calculation;
- thesis resolver;
- READY/qualification changes;
- PAPER/Telegram/BE changes;
- runtime deployment.

Current latest `main` checked at session start:

```text
08231c1babeaf0f65cdc1a2edecec804cac355c8
Merge PR #948 — Global Taxonomy V2 T2/T3 Batch 50
```

Compared with the Session-1 baseline `ced6dfc...`, current main was 16 commits
ahead. The changed files were Global Taxonomy Batch 50 evidence/deploy/docs plus
CHANGELOG/RELEASE_MANIFEST; no Session-2 confluence contract path was changed.

The current Library SOP is `SOP-ANALISIS-CRYPTO-v2.1.md`, CANONICAL/LATEST,
updated 7 October 2026. Its technical contract remains multi-timeframe and
evidence-based; it does not authorize an "all indicators green" vote.

## 2. Contract implementation

Schema owner:

```text
screener_v33/spot_v4/confluence_evidence_contract_v1.py
```

Model:

```text
SPOT_V4_CONFLUENCE_EVIDENCE_RECONCILIATION_CONTRACT_V1
schema_version = 1.0.0
decision_authority = RESEARCH_SHADOW_ONLY
execution_effect = NONE
shadow_only = true
```

The module is a contract/validation layer only. It does not fetch market data,
compute indicators, resolve a thesis, or write any trading state.

## 3. Exact identity contract

Required exact identity fields are:

```text
opportunity_id
generation_id
market_context_id
symbol
lane
side
```

This matches current canonical admission identity rather than inventing a new
join key.

Stronger identities are preserved when their current producer exposes them:

```text
generation_instance_id
entry_plan_id
parent_thesis_id
lane_entry_timing_id
```

They are **not fabricated** when absent.

This is deliberate. Current canonical data contracts use the exact
`opportunity_id + generation_id + market_context_id` family for current
MEDIUM/SWING admission, while `generation_instance_id` is the stronger
bridge-level identity used to prevent lifecycle-reset reuse. Session 2 does not
replace either owner.

## 4. Evidence item schema

Every evidence item must identify:

```text
evidence_name
source_owner
source_model
source_schema_version
timeframe
source_event_at
observed_at
state
role
freshness_status
causal_boundary_verified
future_source_read
outcome_source_read
reason
value
```

`source_event_at` is required for every asserted state. `UNAVAILABLE` evidence
may lack a source-event timestamp, because the absence itself is the evidence.

Hard causal guards:

```text
source_event_at <= observed_at

future_source_read = false
outcome_source_read = false

causal_boundary_verified = false
-> state must be UNAVAILABLE
```

Therefore a noncausal/future value cannot assert `CONFIRM`,
`CONTRADICT`, `NEUTRAL`, or `DEVELOPING`.

## 5. Frozen evidence states

Allowed states are exactly:

```text
CONFIRM
CONTRADICT
NEUTRAL
DEVELOPING
UNAVAILABLE
```

Mandatory semantic distinctions:

```text
UNAVAILABLE != CONTRADICT
NEUTRAL     != CONFIRM
DEVELOPING  != CONFIRM
```

No score or vote field is part of this contract.

## 6. Frozen evidence roles

Allowed roles are exactly:

```text
HARD_REQUIREMENT
CONFIRMATION
CONTEXT_RISK_MODIFIER
```

Role answers **how evidence may affect the later resolver**. It does not itself
make a trading decision.

## 7. Blocker semantics

Contract-level blocking semantics are frozen as follows.

| Evidence condition | Effect |
|---|---|
| fresh `HARD_REQUIREMENT` + `CONTRADICT` | `BLOCKING_CONTRADICTION` |
| unavailable `HARD_REQUIREMENT` | `BLOCKING_MISSING_REQUIRED_EVIDENCE` |
| stale `HARD_REQUIREMENT` | `BLOCKING_STALE_REQUIRED_EVIDENCE` |
| `CONFIRMATION` + `CONTRADICT` | `NON_BLOCKING_CONTRADICTION` |
| `CONTEXT_RISK_MODIFIER` + `CONTRADICT` | `NON_BLOCKING_CONTRADICTION` |
| unavailable non-hard evidence | `NON_BLOCKING_UNAVAILABLE` |
| stale non-hard evidence | `NON_BLOCKING_STALE_RISK` |
| otherwise | `NONE` |

Critical invariant:

```text
CONTEXT CONTRADICTION != HARD BLOCK
```

A missing or stale hard requirement may fail closed, but it is still labelled
as missing/stale evidence rather than being misreported as a thesis
contradiction.

## 8. Lane/timeframe ownership

The contract freezes ownership, not universal agreement.

### FAST

```text
setup/context       = 1H
parent thesis       = 1H context
entry structure     = 15M
execution precision = 5M
```

### MEDIUM

```text
setup/context       = 4H
parent thesis       = 1H
entry structure     = 15M
execution precision = optional 5M
```

### SWING

```text
setup/context       = D1 + 4H
parent thesis       = D1 + 4H
confirmation        = 1H
entry structure     = 15M
execution precision = optional 5M
```

All three lanes explicitly freeze:

```text
one_hour_is_universal_timing_hard_blocker = false
```

This preserves the post-#875/#916 lane-native ownership contract.

## 9. Deterministic envelope

`build_contract_snapshot(...)` only:

1. validates exact identity;
2. validates causal evidence items;
3. sorts evidence deterministically;
4. separates blocking conflicts from non-blocking risks;
5. emits the frozen lane ownership map;
6. emits mutation guards.

It does **not**:

```text
compute a bullish/bearish score
count votes
select a strategy
select a profile
resolve a thesis
change entry
change invalidation
change target
create READY
```

The output decision state is always:

```text
SHADOW_CONTRACT_ONLY
```

## 10. Safety/mutation guards

Frozen false:

```text
strategy_mutation
profile_mutation
entry_mutation
invalidation_mutation
target_mutation
ready_mutation
paper_mutation
telegram_mutation
be_mutation
live_order_change
```

## 11. Tests

Contract tests:

```text
tests/test_spot_v4_confluence_evidence_contract_v1.py
```

Coverage includes:

- shadow-only / no execution authority;
- exact generation identity required;
- stronger identity preserved, never fabricated;
- exact state/role vocabulary;
- unavailable vs contradiction distinction;
- context contradiction non-blocking;
- hard contradiction blocking;
- stale hard requirement fail-closed as stale;
- lane-specific timeframe ownership;
- future source event rejection;
- noncausal evidence cannot assert a state;
- deterministic ordering and blocker/risk separation;
- duplicate evidence-key rejection;
- no score/vote output.

Isolated contract test run before Git write:

```text
14 passed
```

## 12. Binance documentation check

Session 2 introduces no exchange-order or collector semantics. Official Binance
developer documentation was still checked before the change. No Binance API
behavior is consumed by this contract module; it only validates already-produced
BS evidence and causal timestamps.

Therefore:

```text
BINANCE_API_SEMANTICS_CHANGE_REQUIRED = NO
```

## 13. Session 2 exit criteria

```text
latest main checked                         = PASS
SOP v2.1 current contract checked           = PASS
canonical identity contract reused          = PASS
evidence states frozen                      = PASS
evidence roles frozen                       = PASS
lane timeframe ownership frozen             = PASS
blocker/non-blocker semantics frozen         = PASS
freshness/unavailable behavior frozen        = PASS
deterministic contract snapshot              = PASS
score/vote implementation                    = NONE
Trendline implementation                     = NONE
MACD implementation                          = NONE

isolated targeted tests                      = 14/14 PASS

runtime mutation                             = NONE
READY mutation                               = NONE
PAPER mutation                               = NONE
Telegram mutation                            = NONE
BE mutation                                  = NONE
LIVE order change                            = NONE

FINAL_STATUS = PASS_SESSION2_EVIDENCE_RECONCILIATION_CONTRACT
```

## 14. Next allowed session

**Session 3 only: reuse the existing Trendline20 research engine through an
adapter into this evidence contract.**

Session 3 must:

- reuse the preserved Trendline20 algorithm;
- maintain exact causal cutoff;
- emit TF-tagged evidence only;
- treat trendline as lane-aware dynamic geometry evidence;
- never make trendline touch equal BUY;
- never promote Trendline to a universal hard gate;
- add no MACD work yet.

MACD multi-timeframe packet completion remains Session 4.
