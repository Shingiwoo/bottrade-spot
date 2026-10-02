# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-2 CLOSEOUT

Date: 2026-10-01
Status: **SEB-2 SOURCE COMPLETE / MERGED / RUNTIME ACTIVATION DEFERRED**

## Provenance

```text
IMPLEMENTATION_PR=#567
IMPLEMENTATION_MERGE_SHA=af7aafe6d35fbb9655b300a3709401f4c7f7f84a
MAIN_SYNCED_BEFORE_MERGE=5bf5907e7f583f18d9aa8631e0d88496cebd245d

RUNTIME_CUTOVER=NO
SERVICE_RESTART=NO
NEW_SCHEDULER=NO
THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO
QUALIFICATION_CHANGE=NO
READY/PAPER/TELEGRAM/BE/LIVE_CHANGE=NO
```

Runtime activation remains SEB-7 only.

## Implemented

`SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1` is now schema `1.1.0` and can read-only join
current canonical BS context from:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1
SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1
SPOT_V4_CANONICAL_BS_PLAN_READY_V1
```

Each source must be model-valid, non-future, and <=15 minutes old.

Opportunity join is not symbol-only. Allowed causal relations:

```text
external_last >= opportunity episode_anchor
-> EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE

external_last < opportunity episode_anchor
AND lead <= 6h
-> EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY
```

If current BS contains the symbol but the relationship cannot be proven:

```text
current_bs_present=true
current_opportunity_id=null
current_bs_status=CURRENT_OPPORTUNITY_CAUSAL_RELATION_NOT_PROVEN
```

## Generation reuse guard

Generation identity follows the existing R2 lineage semantic:

```text
GI-<sha256(opportunity_id | generation_id | generation_started_at)[:24]>
```

After an episode is bound to one generation instance, a changed generation
instance does not inherit old evidence. It remains:

```text
NEW_GENERATION_REQUIRES_POST_START_EVIDENCE
```

until the episode contains a causal source event at-or-after the new generation
start.

Qualification and plan/READY are joined only by exact:

```text
opportunity_id + generation_id + symbol
```

A symbol-only READY cannot be attached.

Previous opportunity bindings are kept in a bounded history of at most four
records, so identity changes are explicit rather than silently overwritten.

## Point-in-time safety

```text
external observed_at <= bridge observed_at
external fetched_at <= bridge observed_at
current source evaluated_at <= bridge observed_at

symbol_only_join=false
future_source_read=false
outcome_source_read=false
```

No TP/MFE/MAE/outcome data participates in the join.

## Validation

The VPS has no pytest installation; no package/environment mutation was made.
Existing assertion suites were executed with direct Python harnesses.

```text
SEB-2 core                                    20/20 PASS
External Intel + sidecar + Micro + UO         25/25 PASS
Generation + Canonical Plan/READY             34/34 PASS
Canonical lane cases                            3/3 PASS
Generation writer serialization                 1/1 PASS
TOTAL                                          83/83 PASS

post-main-sync SEB-2 core                     20/20 PASS
git diff --check                               PASS
live-data isolated probe                       PASS
```

One transient mismatch was traced to stale worktree `__pycache__`; after
clearing only the development worktree cache, the SEB-2 suite was deterministic
at 20/20.

## Live probe

Probe output was isolated under:

```text
/mnt/spot/ext/tmp/seb2_final_probe
```

Final probe:

```text
EPISODES_RETAINED=246
FRESH_EPISODES=5
PERSISTENT_EPISODES=90
MULTI_HIT_EPISODES=56
CURRENT_BS_JOINED=133
CURRENT_BS_ABSENT=113
CURRENT_BS_UNKNOWN=0
CURRENT_GENERATION_JOINED=17
CURRENT_READY=3
```

`CURRENT_READY=3` mirrors existing exact canonical READY relationships; the
bridge did not create READY.

HEMI original early episode:

```text
current_opportunity_id=UO-1b6370576ee86a534606
relation=EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY
current_generation_id=null
current_bs_status=WAIT_TARGET_EXIT_PLAN
current_blocker=PHASE5_NOT_ENTRYABLE
current_plan_available=false
```

MOVR earliest episode at final validation:

```text
current_opportunity_id=UO-056fecc241360b4c7e59
relation=EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE
current_generation_id=null
current_bs_status=WAIT_TARGET_EXIT_PLAN
current_blocker=PHASE5_NOT_ENTRYABLE
current_plan_available=false
```

MOVR canonical opportunity identity changed during normal upstream cycles in
this session. SEB-2 follows current canonical identity rather than freezing a
symbol-only guess; bounded binding history covers transitions after activation.

## Authority

```text
decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
changes_admission=false
changes_score=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

## Next exact task

```text
SEB-3 — TRADE DECISION BOARD BRIDGE
```

SEB-3 may add `early_evidence_candidates` as attention-only input.
External-only rows may be WATCH/DETECTED but must never become ENTRY NOW,
NEAR ENTRY, or READY from external evidence alone. Candidate Detail remains
SEB-4.
