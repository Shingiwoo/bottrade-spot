# Spot V4 — Profile Discovery and Failure Decomposition Direction V1

Status: **ARCHITECTURAL DIRECTION / RESEARCH GOVERNANCE / DOC-ONLY**

Date: 2026-09-18

Repository baseline:

```text
main@ad77eac7c2821a60003253cb6d6683d2d91b7a02
```

This document freezes the cross-sector research direction for Bottrade-Spot
(BS). It is intended as a handoff contract for future chats and branches that
touch entry quality, strategy/profile discovery, failure analysis, risk/SL,
targeting, exit management, or BS→BE plan ownership.

It does **not** change canonical READY, paper execution, Telegram behavior,
live-order capability, or BE authority.

## 1. Core principle

The system must not optimize by simply discarding losing trades until win rate
looks better.

The required research question is:

```text
WHY is this losing case different?
```

Therefore:

```text
BAD CASE != DISCARD
BAD CASE != AUTOMATIC BLOCKER
```

Every failure must first be decomposed.

## 2. Failure decomposition contract

For every strategy/profile cohort:

```text
PROFILE_A
│
├── GOOD
│     └── normal character that expresses the expected edge
│
└── BAD / FAILURE POOL
      │
      ├── ENTRY_GEOMETRY_DEFECT
      │      setup/thesis remains valid but entry location,
      │      timing, generation state, or invalidation geometry
      │      is wrong
      │
      ├── ALT_PROFILE
      │      the case is a consistent market character that
      │      should become a different profile
      │
      ├── MANAGEMENT_PROFILE
      │      entry is valid but TP/runner/exit behavior requires
      │      a different management policy
      │
      ├── PROFILE_BLOCKER
      │      point-in-time evidence consistently invalidates the
      │      edge of the parent profile
      │
      └── UNRESOLVED
             evidence is not sufficient; collect more data and
             do not force a blocker
```

These labels are research outputs. They are not automatically canonical
qualification states.

## 3. Outcome use: allowed for discovery, forbidden for production identity

Historical outcome data may be used to discover hypotheses:

```text
TP / SL / MFE / MAE
post-stop recovery
post-TP retrace
time-to-TP
time-to-SL
      ↓
failure mining
      ↓
candidate profile hypothesis
```

But a production/shadow profile classifier must use only causal,
point-in-time features available at or before the decision timestamp.

Forbidden:

```text
future outcome
→ profile label at entry
```

Required:

```text
causal structure
liquidity state
reclaim/acceptance
volume / market-quality evidence
generation freshness
BTC / USDT.D regime where available
support / resistance state
risk / invalidation geometry
anti-chase
      ↓
profile classification
```

No future leakage is allowed.

## 4. Strategy family is not character profile

The architecture is:

```text
MODE / LANE
    ↓
STRATEGY FAMILY
    ↓
CHARACTER PROFILE
    ↓
ENTRY PROFILE
    ↓
RISK / INVALIDATION PROFILE
    ↓
TARGET PROFILE
    ↓
EXIT / MANAGEMENT PROFILE
```

Examples:

```text
FAST
└── CONTINUATION
    ├── DIRECT_CONTINUATION
    ├── BREAKOUT_CONTINUATION
    ├── SWEEP_REGENERATION_CONTINUATION
    ├── SHALLOW_PULLBACK_CONTINUATION
    └── LATE_IMPULSE_CONTINUATION
```

The exact profile names above are hypotheses/examples, not canonical contracts.

A failure case may remain in the same strategy family while belonging to a
different character or management profile.

## 5. Blockers must be profile-specific

A blocker discovered for one profile must not automatically become global.

Example:

```text
PUMP_EXHAUSTION
bad cluster:
reclaim accepted
+ volume re-expansion
```

Possible result:

```text
PUMP_EXHAUSTION_BLOCKER =
RECLAIM_ACCEPTED_WITH_VOLUME_REEXPANSION
```

This must not become:

```text
GLOBAL_BLOCKER = RECLAIM
```

because reclaim can be a positive requirement for another profile such as a
reversal/reclaim strategy.

Global blockers remain reserved for genuinely global integrity/safety
conditions such as unavailable/stale market data, invalid exchange metadata,
non-tradable asset eligibility, impossible risk geometry, or equivalent
cross-profile invariants.

## 6. Entry-valid but management-wrong is not a failed setup

A losing final trade can still contain a valid entry edge.

Example:

```text
entry valid
→ TP1 reached
→ no continuation
→ later reversal
```

This may produce:

```text
ENTRY_PROFILE = VALID
MANAGEMENT_PROFILE = SHORT_BURST
EXIT = FULL_TP1
RUNNER = NONE
```

Another character may use:

```text
TP1 partial
TP2 partial
runner allowed
```

Therefore Entry Plan Quality and Profile-Specific Exit research must remain
connected but causally separated.

Exit profile selection must be frozen from information available before future
MFE/outcome is observed.

## 7. Current BS evidence motivating this direction

Entry Plan Quality P0 replay and the COTI fixture showed that the historical
failure population is heterogeneous.

For the frozen current research cohort:

```text
CONTINUATION_V4
├── TP1_FIRST controls
├── STOP_FIRST that later recover
└── STOP_FIRST without old-TP1 recovery
```

The old interpretation:

```text
winner
repair
no-trade
```

is too coarse for research.

The required interpretation is:

```text
GOOD
ENTRY_GEOMETRY_DEFECT
ALT_PROFILE
MANAGEMENT_PROFILE
PROFILE_BLOCKER
UNRESOLVED
```

A `STOP_FIRST` row is an outcome bucket, not proof that the setup should be
blocked.

## 8. COTI reference lesson

COTI demonstrated a valid example of entry/generation failure rather than
necessarily thesis failure:

```text
initial continuation signal
→ STOP_FIRST
→ liquidity resolution / sweep
→ fresh 5M CHoCH
→ fresh 5M BOS
→ new generation
→ strong continuation
```

The lesson is:

```text
signal generation terminal
!=
opportunity terminal
```

and:

```text
confirmation price
!=
execution price
```

A failed generation may therefore become a
`SWEEP_REGENERATION_CONTINUATION`-type research hypothesis rather than an
automatic blocker.

The old generation remains immutable and must never be revived. A fresh
generation must have new causal identity and new evidence.

## 9. HH/HL and ZigZag role

The current structure primitive is retained.

Recommended semantic separation:

```text
5M 2/2
= fast / micro structure
= CHoCH / BOS timing

15M 3/2
= setup structure

5M or 15M 5/5 ZigZag-style overlay
= slower confirmed structural context

1M
= optional precision execution layer
= not a universal hard gate
```

The 5/5 structural overlay is context/profile evidence. It must not globally
replace the faster structure owner.

Historical checks showed bullish HH/HL alone is not sufficient to distinguish
winners from STOP_FIRST failures. Therefore:

```text
HH/HL != ENTRY
ZIGZAG != READY
```

The intended stack is:

```text
MICRO STRUCTURE
+ STRUCTURAL OVERLAY
+ LIQUIDITY STATE
+ GENERATION STATE
+ LOCATION
+ RISK / INVALIDATION
+ MARKET QUALITY
→ PROFILE-SPECIFIC PLAN
```

## 10. Generation and requalification semantics

Existing generation/rearm ownership remains authoritative.

Required lifecycle:

```text
discovery
→ strategy hypothesis
→ setup
→ generation
→ entry plan
→ WAIT / ARMED
→ structural revalidation
→ fresh generation when required
→ full-plan recompute
→ READY / EXECUTABLE
```

Rules:

- elapsed time alone does not create freshness;
- old terminal generations remain immutable;
- fresh generation requires new causal evidence/identity;
- `INSIDE_ACTIVE_RESISTANCE` remains a hard same-generation blocker;
- finite resistance distance is observational under current Generation Rearm V2
  semantics and must not be silently restored as a legacy fixed-4% blocker;
- target minimum TP1 distance and resistance distance remain separate concepts.

## 11. Research matrix required per profile

Each candidate profile should maintain at least:

| Research field | Purpose |
| --- | --- |
| `GOOD` | cases expressing the expected edge |
| `BAD` | failure pool requiring decomposition |
| `ALT_PROFILE` | failures that form another repeatable character |
| `ENTRY_GEOMETRY_DEFECT` | correct thesis but bad execution location/timing/SL |
| `PROFILE_BLOCKER` | causal condition that consistently invalidates this profile |
| `MANAGEMENT_PROFILE` | valid entry but different exit/runner behavior |
| `UNRESOLVED` | insufficient evidence; do not force classification |
| `MFE / MAE` | risk/room/behavior research |
| `TP1→TPn behavior` | target/exit-depth behavior |
| `time_to_TP` | lifecycle / timeout evidence |
| `time_to_SL` | failure timing evidence |
| `post_stop_recovery` | generation/entry-defect discovery |
| `post_TP_retrace` | exit-profile discovery |
| `BTC / USDT.D regime` | profile context when causally available |
| `structure sequence` | HH/HL/CHoCH/BOS progression |
| `generation sequence` | original vs fresh-generation behavior |

Outcome-derived fields are research labels only unless the same information is
available causally at decision time.

## 12. Research workflow

For every profile:

```text
1. Freeze the cohort.
2. Separate GOOD and BAD by outcome only for research analysis.
3. Decompose BAD:
   a. entry geometry defect?
   b. alternate market character?
   c. management problem?
   d. true profile-specific blocker?
   e. unresolved?
4. Form candidate profile hypotheses.
5. Identify point-in-time discriminators.
6. Replay with strict causal cutoff.
7. Use chronological holdout.
8. Preserve positive controls.
9. Forward shadow on fresh samples.
10. Only then consider canonical promotion.
```

A candidate must not be promoted merely because it improves in-sample win rate.

## 13. Acceptance philosophy

The objective is not:

```text
find filters until WR >= target
```

The objective is:

```text
discover repeatable market character
→ define causal entry/risk/management semantics
→ validate out-of-sample
→ measure WR / PF / expectancy / MFE / MAE / TP depth
```

WR remains an important metric but is not sufficient by itself.

A lower-WR profile with strong R:R and positive expectancy may be economically
better than a high-WR profile with weak payoff.

Promotion reviews should therefore consider, where sample size permits:

```text
win rate
profit factor
expectancy
direct-SL rate
MFE / MAE
TP depth distribution
time-to-TP
time-to-SL
positive-control retention
profile diversity
regime diversity
```

## 14. Sector-specific consequences

### Entry Plan Quality

Do not collapse all STOP_FIRST rows into one blocker. First identify whether
they are entry-geometry, alternate-profile, management, blocker, or unresolved
cases.

### Strategy Matrix

Do not create a new strategy family for every entry archetype or character
profile. Strategy family remains the opportunity type; profile describes the
market character inside that family.

### Rise Profile

Rise Profile remains an overlay/classifier, not a strategy family. If it is
used for production decisions, its classification must be causal.

### Profile-Specific Exit

Do not freeze exit policy from realized outcome/MFE. Historical outcome can
discover candidate management profiles, but forward classification must use
causal features.

### Risk / SL

Do not widen or tighten stops globally to rescue a losing cluster. Determine
whether the profile uses a different structural invalidation geometry.

### Generation Rearm

A failed generation can lead to a fresh-generation profile, but the old
generation must remain terminal and immutable.

### BS → BE

BS continues to own:

```text
WHAT to trade
WHY
strategy/profile
entry archetype
entry
structural invalidation / SL
targets
exit policy
runner/trailing intent
causal provenance
```

BE continues to own exchange execution mechanics only. Profile research must
not transfer strategy authority to BE.

## 15. Safety / governance

This direction is documentation/research governance only.

```text
STRATEGY_MUTATION        = NO
READY_MUTATION           = NO
PAPER_EXECUTION_MUTATION = NO
TELEGRAM_MUTATION        = NO
LIVE_ORDER_CHANGE        = NO
BE_AUTHORITY_CHANGE      = NO
OUTCOME_LEAKAGE_ALLOWED  = NO
GLOBAL_BLOCKER_FROM_SINGLE_PROFILE = NO
```

## 16. Immediate next research direction

Related future work should follow this order:

```text
FAILURE DECOMPOSITION
→ PROFILE DISCOVERY
→ POINT-IN-TIME PROFILE FEATURES
→ PROFILE-SPECIFIC ENTRY POLICY
→ HISTORICAL CAUSAL REPLAY
→ CHRONOLOGICAL HOLDOUT
→ FORWARD SHADOW
→ PROFILE-SPECIFIC EXIT
→ BS FINAL PLAN CONTRACT
→ BE
```

The current V3 entry work should therefore be treated as input to profile
discovery, not as permission to promote one universal continuation filter.

## 17. Handoff rule for future chats

Before modifying any related sector, read at minimum:

```text
docs/SPOT_V4_PROFILE_DISCOVERY_FAILURE_DECOMPOSITION_DIRECTION_V1.md
docs/SPOT_V4_ENTRY_EXIT_RESEARCH_CONSOLIDATION_V1.md
docs/SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1.md
docs/SPOT_V4_ENTRY_PLAN_QUALITY_P0_REPLAY_V2.md
docs/SPOT_V4_GENERATION_REARM_V2.md
docs/ARCHITECTURE.md
```

Then verify current Git main and active runtime before making code changes.

Do not reopen already-closed infrastructure repairs unless new evidence requires
it. Do not promote a profile, blocker, entry rule, or exit policy solely from
historical outcome clustering.


## P1 implementation status — 2026-09-18

Plan 1 has been implemented and replayed as:

`docs/SPOT_V4_FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1.md`

and:

`research/spot_v4_failure_decomposition_profile_discovery_v1.py`

Current-contract result:

```text
78 rows
20 GOOD
11 ENTRY_GEOMETRY_DEFECT
12 ALT_PROFILE
35 UNRESOLVED
0 PROFILE_BLOCKER promoted
9 secondary MANAGEMENT_PROFILE candidates
```

P1 is complete and remains research-only.

The next authorized research step is:

```text
P2_POINT_IN_TIME_PROFILE_CHARACTERIZATION
```

P2 must not promote historical outcome labels directly. It must determine whether
candidate profile classes can be recognized from point-in-time causal features
before outcome.

## P2 implementation status — 2026-09-18

P2 is complete as `SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1`.
No characterized profile meets all P3 acceptance requirements. P3 canonical/profile-entry implementation remains HOLD; additional causal replay/evidence is required rather than threshold relaxation.


## P2 V2 research candidate — 2026-09-18

Failure decomposition has produced the first P2 research candidate that clears
the development characterization gate.

```text
PROFILE = CONFIRMED_HL_BOS_CONTINUATION

profile-specific blocker:
POST_PUMP_RETRACE

scope:
CONFIRMED_HL_BOS_CONTINUATION_ONLY
```

The blocker is not global. The refined current-contract development cohort is
6/6 TP1_FIRST, retains 2/2 positive controls, and repairs 4/4 P1
ENTRY_GEOMETRY_DEFECT rows.

This is evidence for the project rule:

```text
BAD CASE
→ characterize
→ profile-specific blocker when causally justified
!= global discard
```

P3 remains implementation-HOLD until independent historical holdout validation.
See `SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`.
