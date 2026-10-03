# Spot V4 — K4 WHY / BLOCKER / NEXT Normalization

Status: **IMPLEMENTED IN SOURCE / PREDEPLOY VALIDATED**  
Date: **2026-10-03**

## Objective

Normalize human-readable operational explanation for every protected candidate
using the current K1/K2 reconciliation row and current BS evidence.

The read model now exposes:

```text
operational_explanation
├─ why.text
├─ why.basis[]
├─ blocker.code
├─ blocker.normalized_code
├─ blocker.text
├─ blocker.specific
├─ next.condition
├─ next.text
├─ source
├─ decision_authority = NONE
└─ execution_effect = NONE
```

Schema version advances from `1.1.0` to `1.2.0`.

## Specific blocker precedence

K4 examines the whole current blocker chain rather than blindly displaying the
first propagation code. Specific operational conditions have precedence over
generic phase propagation.

Normalized examples:

| Evidence/code | BLOCKER | NEXT |
|---|---|---|
| CHASE / EXTENDED / HIGH_24H_EXTENSION | location extended / chase risk | structural reset or healthy retest |
| WAIT_RECLAIM | reclaim not confirmed | reclaim + hold |
| WAIT_RETEST | retest not confirmed | healthy retest + acceptance |
| FRESH_5M_REQUALIFICATION_REQUIRED | fresh requalification incomplete | fresh trigger requalification |
| WAIT_BOS | BOS not confirmed | BOS + post-break acceptance |
| WAIT_15M_HL | 15M HL not confirmed | confirm and hold 15M HL |
| WAIT_ROOM / NO_ROOM | insufficient room | resistance clear / room reopened |
| FLOW_WEAK | flow not supportive | evidence-backed flow recovery |
| RS_WEAK | relative strength weak | evidence-backed RS recovery |
| WAIT_GEOMETRY | plan geometry incomplete | valid entry/invalidation/target geometry |
| STALE | current evidence stale | fresh BS/evidence |
| INVALID / HARD_BLOCK | current state invalid | new valid state/requalification |

Generic propagation such as `PHASE7_NOT_COMPLETE` is used only when no more
specific current blocker is available.

Positive/provenance markers such as:

```text
PHASE7_TARGET_EXIT_COMPLETE
EXACT_PHASE*_JOIN
PHASE8D_READY_AUTHORITY_ACTIVE
POST_CUTOVER_*
CANONICAL_*_IMMUTABLE
```

are not misrepresented as blockers.

If no specific blocker is actually exposed, K4 says that explicitly instead of
inventing one.

## WHY grounding

WHY is derived only from:

- current reconciliation disposition;
- current source membership/provenance;
- current Fast Strength / early state when available;
- current Canonical READY state.

No sector, room, flow, RS, or other evidence is claimed unless it exists in the
current read model.

## UI

The K3 Four Priority cards now show:

```text
WHY
BLOCKER
NEXT
```

The Watch / Reentry / Captured / Not Now rows also show the same normalized
explanation. Candidate Workspace remains the deep-inspection owner.

## Validation

```text
NODE_CHECK = PASS
PY_COMPILE = PASS
K1+K2+K3+K4 focused assertions = 23/23 PASS
LIVE_DATA_DRYRUN = PASS
RECONCILIATION_SCHEMA = 1.2.0
PRIMARY4_ACTIVE = YES
OMITTED_WITHOUT_REASON = 0
WHY/BLOCKER/NEXT present on every protected row = YES
```

Live dry-run also confirmed successful normalization for current Primary-4 while
candidate membership changed naturally between cycles.

## Safety

```text
PRESENTATION_ONLY = YES
NEW_SCORE = NO
NEW_MARKET_FETCH = NO
NEW_ALERT_ENGINE = NO
CANONICAL_READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
```

K5 owns mapping the normalized blocker/next state into the existing P7 server
alert infrastructure.
