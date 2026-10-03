# Spot V4 — PR-J Legacy GitHub PR Cleanup

Status: **COMPLETE / LEGACY TARGETS CLOSED WITHOUT MERGE**
Date: **2026-10-03**

## Objective

Close the seven legacy Spot V4 pull requests identified by the canonical backlog:

```text
#1
#2
#3
#4
#6
#15
#90
```

None of these PRs is to be merged wholesale.

Each PR receives one of the allowed dispositions:

```text
SUPERSEDED
ARCHIVED_EVIDENCE
REBUILT_ELSEWHERE
REJECTED_HYPOTHESIS
```

The cleanup changes repository hygiene only. It does not change runtime code,
scheduler state, Canonical READY, PAPER, Telegram, BE, or LIVE order behavior.

## Canonical disposition

| PR | Legacy scope | Disposition | Current canonical/research replacement |
|---|---|---|---|
| #1 | entry structure confirmation + post-invalid rearm shadow | **REBUILT_ELSEWHERE** | `docs/SPOT_V4_GENERATION_REARM_V2.md`, `screener_v33/spot_v4/generation_rearm_v2.py`, current Unified Generation/Requalification path |
| #2 | discovery/storage retention contract | **REBUILT_ELSEWHERE** | production-active `docs/releases/SPOT_V4_RESEARCH_STORAGE_RETENTION_V1.md`; implementation PR #584 + timer repair PR #587 |
| #3 | V3.1 fail-open Rise Profile noise overlay | **ARCHIVED_EVIDENCE** | hard-filter safety lesson retained; current causal Rise Profile selector remains research-only / not promotable in `docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md` |
| #4 | causal 15M/5M paired entry timing shadow | **REBUILT_ELSEWHERE** | current causal entry-timing research and Sonar S4 Generation→Entryable timing: `docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md`, `screener_v33/spot_v4/sonar_generation_entry_timing_v1.py` |
| #6 | Opportunity Recall + first Persistent Opportunity engine | **REBUILT_ELSEWHERE** | `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1`, Sonar S2 lineage, S3 persistent generation, S4 timing observer |
| #15 | Counter-BTC Expansion overlay shadow | **ARCHIVED_EVIDENCE** | in-sample forensic only; no independent forward promotion and no current canonical Counter-BTC owner |
| #90 | setup/regime quality walk-forward plan | **ARCHIVED_EVIDENCE** | docs-only walk-forward start; current setup/regime audit remains a research reference, while current forward strategy evidence is owned by later exact-generation validation paths |

## PR #1 — REBUILT_ELSEWHERE

The old PR proposed a persistent post-invalid rearm watch based on 5M/15M/1H
structure.

Current main now has a stricter generation-scoped contract:

```text
old generation
  -> immutable blocker snapshot
  -> historical / superseded

fresh generation
  -> full causal requalification
  -> research candidate only
```

Current reference:

```text
docs/SPOT_V4_GENERATION_REARM_V2.md
screener_v33/spot_v4/generation_rearm_v2.py
```

The old branch must not be merged because it would reintroduce an obsolete
rearm architecture on a non-main base.

## PR #2 — REBUILT_ELSEWHERE

The old storage-retention PR was never the production closeout.

The current production implementation is explicitly documented as:

```text
Retention implementation PR  = #584
Retention implementation SHA = cdab0779c1ea9aa890f711c79e3521192bce8c4a

Timer recurrence PR           = #587
Timer recurrence SHA          = 09cef8d298f42091d06717b50a6141f4091d4f36
```

Natural housekeeping acceptance is PASS.

Current reference:

```text
docs/releases/SPOT_V4_RESEARCH_STORAGE_RETENTION_V1.md
```

PR #2 is therefore obsolete and must not be merged.

## PR #3 — ARCHIVED_EVIDENCE

The V3.1 noise-overlay branch contains useful historical evidence that an earlier
hard-filter interpretation was unsafe.

Its research result remains useful as evidence, but later causal Rise Profile
selector validation concluded:

```text
ROUTING NOT YET PROMOTABLE
PAPER IMPLEMENTATION BLOCKED ON SELECTOR
```

Current reference:

```text
docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md
```

The PR should remain preserved in Git history, but closed without merge.

## PR #4 — REBUILT_ELSEWHERE

The old paired shadow was limited to FAST/MEDIUM and depended on a paper cohort
that did not yet have complete native structure provenance.

Current research architecture now has:

```text
15M structural ownership
5M execution refinement
exact generation identity
forward-only timing observation
Sonar S4 Generation -> Entryable timing
```

Current references:

```text
docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md
screener_v33/spot_v4/structure_provenance_observability_v1.py
screener_v33/spot_v4/sonar_generation_entry_timing_v1.py
docs/releases/SPOT_V4_PR_H_SONAR_S4_ACTIVATION_20261003.md
```

Merging the old branch would duplicate/split the current timing evidence path.

## PR #6 — REBUILT_ELSEWHERE

PR #6 was foundational research and remains historically useful, but current
main now owns the same problem at finer identity granularity:

```text
Persistent Sonar lineage
  -> exact Opportunity
  -> Unified Generation/Requalification
  -> S3 persistent generation evidence
  -> S4 Generation/Entryable timing
```

Current references:

```text
docs/research/SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1.md
screener_v33/spot_v4/unified_generation_requalification_v1.py
screener_v33/spot_v4/sonar_evidence_lineage_v1.py
screener_v33/spot_v4/sonar_persistent_generation_requalification_v1.py
screener_v33/spot_v4/sonar_generation_entry_timing_v1.py
```

The legacy 51-commit branch is no longer a valid merge unit.

## PR #15 — ARCHIVED_EVIDENCE

The Counter-BTC overlay contained only same-cohort/in-sample forensic evidence:

```text
strict terminal = 10
selected terminal = 4
selected >=4% = 4/4
selected >=8% = 0/4
```

The PR itself explicitly states that this was not validated WR and not promotion
evidence, and prospective activation was not performed.

There is no current canonical `COUNTER_BTC_EXPANSION` owner in main.

Therefore its observations are retained as historical research evidence but the
branch is not merged or promoted.

## PR #90 — ARCHIVED_EVIDENCE

PR #90 contains a single documentation commit that starts a temporal
setup/regime walk-forward plan. It does not contain the completed walk-forward
implementation.

The current main still retains the underlying audit document:

```text
docs/SPOT_V4_SETUP_REGIME_QUALITY_AUDIT_V1.md
```

Later current research uses exact-generation forward validation and keeps
setup/regime quality research separated from execution authority.

The old docs-only branch is preserved as historical planning evidence and
closed without merge.

## Safety

```text
RUNTIME_MUTATION=NO
VPS_MUTATION=NO
SCHEDULER_MUTATION=NO
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
WHOLESALE_LEGACY_MERGE=NO
```

## Acceptance

```text
#1   CLOSED / REBUILT_ELSEWHERE
#2   CLOSED / REBUILT_ELSEWHERE
#3   CLOSED / ARCHIVED_EVIDENCE
#4   CLOSED / REBUILT_ELSEWHERE
#6   CLOSED / REBUILT_ELSEWHERE
#15  CLOSED / ARCHIVED_EVIDENCE
#90  CLOSED / ARCHIVED_EVIDENCE

OPEN_TARGET_LEGACY_PRS=0
FINAL_STATUS=PASS_PR_J_LEGACY_GITHUB_PR_CLEANUP
```


## Closure closeout

The canonical disposition record merged in PR #746 as:

```text
7046588371535323de042f0d1a99476e875a3276
```

Each target then received a PR-local disposition note and was closed without
merge.

Final target state:

```text
#1   CLOSED / merged=false / REBUILT_ELSEWHERE
#2   CLOSED / merged=false / REBUILT_ELSEWHERE
#3   CLOSED / merged=false / ARCHIVED_EVIDENCE
#4   CLOSED / merged=false / REBUILT_ELSEWHERE
#6   CLOSED / merged=false / REBUILT_ELSEWHERE
#15  CLOSED / merged=false / ARCHIVED_EVIDENCE
#90  CLOSED / merged=false / ARCHIVED_EVIDENCE

OPEN_TARGET_LEGACY_PRS = 0
WHOLESALE_LEGACY_MERGES = 0
```

Three other user PRs remained open at closeout and were intentionally preserved
because they are outside the PR-J legacy target list:

```text
#716 docs(spot-v4): plan Asset Intelligence + Sector Rotation V1
#717 docs(spot-v4): record SWING lane-native invalidation forensic
#740 docs(spot-v4): define Weekly Macro BTC integration into Unified BS
```

PR-J did not assess or close those unrelated active work items.

Safety:

```text
RUNTIME_MUTATION=NO
VPS_MUTATION=NO
SCHEDULER_MUTATION=NO
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

```text
FINAL_STATUS = PASS_PR_J_LEGACY_GITHUB_PR_CLEANUP
PR_J = COMPLETE
OFFICIAL_BACKLOG_PR_A_TO_PR_J = COMPLETE
```
