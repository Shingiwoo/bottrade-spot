# Spot V4 — Continuation Character Profile Discovery V3

Status: **COMPLETE / NO PROFILE PASS / P3 HOLD / RESEARCH-ONLY**

Date: 2026-09-20

Base Git:

```text
main@61fc8b5ddbabd904ead17b41dc7ed5bdb407fea9
```

## Objective

Track B restarts Continuation character-profile discovery from the corrected
P2 V3.1/V3.2 evidence. The superseded
`CONFIRMED_HL_BOS_CONTINUATION` candidate is not reused.

The profile classifier is frozen from the outcome-free V3.1 feature dataset
before any V3.2 lifecycle outcome is scored.

## Source freeze

```text
V3.1 dataset semantic SHA
21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee

V3.1 fixture SHA
064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8
```

Scope:

```text
CONTINUATION_V4@4.0.0-rc1-paper generations = 163
full-plan integrity PASS                    = 139
structure provenance available             = 116
strict causal-profile eligible              = 77
```

The strict 77-row universe requires:

```text
full_plan_integrity_pass = true
native structure_provenance present
structure_provenance_complete = true
historical_reconstruction = false
selection_uses_outcome = false
temporal_integrity.status = PASS
```

The reduction from 92 structure-present/full-plan rows to 77 is caused by 15
incomplete structure-provenance rows. The gate is not relaxed to increase
sample size.

## Character axis

Profiles are mutually exclusive and use only causal event order already frozen
in V3.1.

```text
HTF_SETUP_THEN_LTF_REACCEL
  fresh 15M setup CHoCH→BOS
  then fresh 5M internal CHoCH→BOS

LTF_LEADS_HTF_CONFIRMATION
  fresh 5M internal CHoCH→BOS
  then fresh 15M setup CHoCH→BOS

SYNCHRONIZED_DUAL_BOS
  5M and 15M BOS timestamps equal

HTF_SETUP_WITHOUT_FRESH_LTF_BOS
LTF_BOS_WITHOUT_FRESH_HTF_SETUP
STRUCTURE_PRESENT_NO_FRESH_SEQUENCE
```

This implements the existing contract:

```text
15M = primary setup/structure authority
5M  = execution/refinement timing
```

without forcing a new entry rule.

## Chronological split

Frozen before outcome scoring:

```text
cutoff = 2026-09-16T00:00:00Z

DEVELOPMENT = decision_at < cutoff
HOLDOUT     = decision_at >= cutoff

eligible development = 24
eligible holdout     = 53
```

Pre-outcome profile counts:

| Character | Dev | Holdout | Total |
|---|---:|---:|---:|
| HTF_SETUP_THEN_LTF_REACCEL | 12 | 26 | 38 |
| LTF_BOS_WITHOUT_FRESH_HTF_SETUP | 5 | 9 | 14 |
| LTF_LEADS_HTF_CONFIRMATION | 4 | 8 | 12 |
| HTF_SETUP_WITHOUT_FRESH_LTF_BOS | 2 | 5 | 7 |
| SYNCHRONIZED_DUAL_BOS | 1 | 5 | 6 |
| STRUCTURE_PRESENT_NO_FRESH_SEQUENCE | 0 | 0 | 0 |

Only `HTF_SETUP_THEN_LTF_REACCEL` satisfies the pre-outcome minimum routed
sample in both windows.

## Frozen acceptance

For a positive research candidate:

```text
minimum routed each window        >= 10
minimum decisive each window      >= 8
TP1_FIRST rate each window        >= 65%
TP1 uplift vs same-window
eligible structured baseline      >= +10 percentage points
```

Passing this gate means only:

```text
P3_RESEARCH_CANDIDATE_AVAILABLE
```

It does not authorize canonical READY, strategy mutation, a hard blocker,
Telegram change, paper-execution change, BE change, or LIVE orders.

Other characters are still reported after outcome join but cannot satisfy the
pre-registered acceptance gate in this dataset because their development
sample was already below 10 before outcomes were opened.

## Preregistration artifact

```text
research/fixtures/
spot_v4_continuation_character_profile_v3_preregister.json

semantic SHA =
3b6e1d0e19b2370272a799cb95ccb8e9eedbaf4ef18fa03f5199b0948abd3cbc

file SHA =
f436d35b7a84ac15a81285598ef1b85b2af4d49476ac2a00ad5daaea7fa1d8de
```

Validation:

```text
6 / 6 PASS
git diff --check = PASS
```

## Safety

```text
AUTHORITY                    = RESEARCH_ONLY
OUTCOME_SOURCE_READ          = NO
SELECTION_USES_OUTCOME       = NO
FEATURE_RECOMPUTED_POST_OUTCOME = NO
PROFILE_BLOCKER_PROMOTED     = NO
P3_IMPLEMENTATION_ALLOWED    = NO
RUNTIME_MUTATION             = NO
SERVICE_RESTART              = NO
NEW_SHADOW                   = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
```

The next operation is a read-only immutable identity join to the already-frozen
V3.2 outcome dataset, using this preregistration unchanged.


## Outcome score — frozen V3.2

The preregistration above was committed first at:

```text
fd61d180c9f2d725b7bb6dea3717571475d392bf
```

Only after that commit was the pinned V3.2 outcome fixture opened.

```text
V3.2 dataset SHA =
853aa7f5da68a73b8af93684268b0e346d4f33a0c268238b23baf5130ee0039e

V3.2 fixture SHA =
03dd79a4f2b516bd32412a82400d8b6496953b3efbdb88beb93e55ce0da05cc3
```

The immutable join matched all 77 preregistered rows by exact
`generation_id + signal_id + decision_at`.

### Same-window structured baseline

```text
DEVELOPMENT
  routed    = 24
  decisive  = 24
  TP1_FIRST = 5
  STOP_FIRST= 19
  TP1 rate  = 20.833333%

HOLDOUT
  routed    = 53
  decisive  = 52
  TP1_FIRST = 10
  STOP_FIRST= 42
  OPEN      = 1
  TP1 rate  = 19.230769%
```

These rates describe this strict full-plan / complete-provenance slice. They
must not be generalized to all Spot signals or to another strategy.

### Pre-registered acceptance profile

```text
HTF_SETUP_THEN_LTF_REACCEL

DEVELOPMENT
  3 TP1_FIRST / 9 STOP_FIRST
  rate   = 25.000000%
  uplift = +4.166667 pp

HOLDOUT
  7 TP1_FIRST / 19 STOP_FIRST
  rate   = 26.923077%
  uplift = +7.692308 pp
```

Frozen gates required:

```text
TP1_FIRST >= 65% in each window
uplift    >= +10 pp in each window
```

Result:

```text
DEVELOPMENT_PASS = NO
HOLDOUT_PASS     = NO
PROFILE_PASS     = NO

P3_RESEARCH_CANDIDATE_AVAILABLE = NO
P3_IMPLEMENTATION_ALLOWED       = NO
PRODUCTION_PROMOTION_ALLOWED    = NO
```

The 15M-setup-then-5M-reacceleration sequence is directionally better than the
same-window baseline, but not remotely strong enough to be an entry profile by
itself.

### Other character paths

Other paths are descriptive only because they failed the pre-outcome sample
gate.

```text
HTF_SETUP_WITHOUT_FRESH_LTF_BOS
  combined 0 TP1 / 7 STOP

LTF_LEADS_HTF_CONFIRMATION
  combined 1 TP1 / 11 STOP
  holdout  0 TP1 / 8 STOP

LTF_BOS_WITHOUT_FRESH_HTF_SETUP
  decisive 3 TP1 / 10 STOP

SYNCHRONIZED_DUAL_BOS
  1 TP1 / 5 STOP
```

These are negative research signals, not profile blockers. Their samples are
too small in the development window for blocker promotion, and the
preregistration explicitly forbids converting them into a hard blocker.

## Interpretation

The result rejects the hypothesis that causal BOS ordering alone is sufficient
to solve Continuation entry quality.

```text
15M_PRIMARY_STRUCTURE = KEEP
5M_EXECUTION_TIMING    = KEEP
BOS_ORDER_ONLY_PROFILE = REJECT
GLOBAL_PROFILE_BLOCKER = NO
```

The low TP1 rates with coherent target geometry indicate that the next causal
axis must include **entry location / pullback / acceptance / extension
geometry**, not merely whether 15M or 5M BOS occurred first.

The already-opened V3.2 cohort must not be retuned. New thresholds, sub-profile
definitions, or entry rules derived from these outcomes require a separately
frozen independent cohort.

## Track B closeout

```text
TRACK_B_STATUS                    = COMPLETE
PROFILE_ACCEPTANCE_PASS           = 0
PROFILE_BLOCKER_PROMOTED          = 0
P3_RESEARCH_CANDIDATE_AVAILABLE  = NO
P3_IMPLEMENTATION_ALLOWED         = NO
RUNTIME_MUTATION                  = NO
RUNTIME_DEPLOY                    = NO
SERVICE_RESTART                   = NO
NEW_SHADOW                        = NO
```

Next legal evidence path:

```text
NEW INDEPENDENT / FORWARD CAUSAL SAMPLE
→ freeze entry-location features before outcome
→ profile-specific characterization
→ historical/chronological validation

or proceed independently with:
STRATEGY_MATRIX_EXACT_EPLR_PLAN_OUTCOME_BRIDGE
```

No new shadow is created by Track B.

## Score artifact

```text
research/fixtures/spot_v4_continuation_character_profile_v3_score.json

dataset semantic SHA =
013bbaa47ccad31dcdcd79f3e03822e3968e8af070f34464b142c53ab2e83fd5

file SHA =
b3bd65f2f2911b6ed320604fcaec640f25a3d354dd5a1e6e85a58b0c67dcefb5
```
