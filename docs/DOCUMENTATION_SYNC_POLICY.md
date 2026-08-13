# Documentation Sync Policy

## Purpose

Prevent repository/runtime context drift. A Spot change is not complete until the documentation used by operators and future development work is synchronized in the **same branch/PR before deployment**.

This policy intentionally follows the discipline already used in `Shingiwoo/bottradefuture`, with stricter treatment for Spot runtime changes because this repository uses frozen runtime snapshots and versioned paper cohorts.

## Definition of Done

For Spot, Definition of Done is:

```text
IMPLEMENTATION
+ REGRESSION / CONTRACT TESTS
+ DOCUMENTATION UPDATE
+ EXACT SOURCE SHA
+ OPERATIONAL EVIDENCE WHEN DEPLOYED
= COMPLETE CHANGE
```

A code/config/runtime change is not complete because tests pass. Documentation impact must be resolved before the change is deploy-ready.

## Mandatory documentation impact declaration

Every branch/PR that changes repository content must declare one of:

```text
DOC_IMPACT=MATERIAL
DOC_IMPACT=DOC_ONLY
```

`DOC_IMPACT=NONE` is not valid for a code/config/script/runtime change.

### `DOC_IMPACT=MATERIAL`

Use for any change to:

- scanner discovery, ranking, candidate coverage, setup taxonomy or admission;
- WATCH / ARMED / READY semantics;
- blocker precedence or generation ownership;
- trigger, continuation, rearm or freshness logic;
- SMC, support/resistance, room, anti-chase, CVD or risk semantics;
- entry, invalidation/SL, targets, RR, lifecycle or settlement;
- paper ownership or executor behavior;
- Telegram routing, topic labels, message format or delivery state;
- runtime version, runtime path, frozen app snapshot or deployment process;
- cron/service ownership or timing;
- forward cutover/provenance/cohort definition;
- research-to-active promotion state;
- storage policy or protected evidence paths;
- live-order safety controls.

### `DOC_IMPACT=DOC_ONLY`

Use only when the repository change itself is documentation-only and does not alter runtime/test semantics. The documentation must still remain internally consistent with current operational truth.

## Mandatory documentation matrix

### For every material code/config/runtime change

Always evaluate and normally update:

```text
CHANGELOG.md
README.md
RELEASE_MANIFEST.md
```

Rules:

- `CHANGELOG.md` is mandatory for every material code/config/script/runtime behavior change.
- `README.md` must be updated when current active behavior, status, ownership, safety, runtime path, user-facing behavior, or major evidence changes.
- `RELEASE_MANIFEST.md` must be updated when active runtime/strategy version, cutover, owner, safety, active-vs-research state, or promotion state changes.

### Update by affected domain

| Change domain | Required documentation to evaluate/update |
|---|---|
| Architecture / ownership | `docs/ARCHITECTURE.md` |
| V4 strategy/rearm/version evolution | `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`, feature-specific V4 docs |
| Runtime cutover / rollback / cohort continuity | `docs/SPOT_V4_RC1_VERSIONED_PAPER_CUTOVER.md` or successor release doc |
| Telegram presentation / routing | `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md` |
| Storage / protected paths | `docs/SPOT_STORAGE_LAYOUT_V1.md` |
| Acceptance / forward evidence | relevant acceptance/result/cohort document under `docs/` |
| Defect / forensic result | relevant audit/fix document and changelog entry |
| Env/config/defaults | configuration documentation and env example when present |
| Cron/job ownership | runtime/release documentation and verifier contract |
| Research contract | feature-specific document under `docs/` |

If no existing domain document fits a material change, create one instead of leaving the behavior documented only in chat or commit messages.

## Automated enforcement

The repository includes a fail-closed checker:

```text
scripts/check_documentation_sync_v1.py
```

and PR workflow:

```text
.github/workflows/documentation-sync.yml
```

The checker evaluates the Git diff and requires documentation by change domain. At minimum every material code/config/test/script change requires `CHANGELOG.md`. V4, Telegram, cutover/runtime and storage changes require additional current-state/domain documents.

Local usage:

```bash
python scripts/check_documentation_sync_v1.py \
  --base <base-sha-or-ref> \
  --head <head-sha-or-ref>
```

Expected success:

```text
SPOT_DOCUMENTATION_SYNC_CHECK_V1
MATERIAL_CHANGE=TRUE
DOCUMENTATION_SYNC=PASS
```

A missing required document produces `DOCUMENTATION_SYNC=FAIL` and a non-zero exit code.

The automated checker is a minimum mechanical gate. Passing it does not replace reviewer responsibility to verify that the documentation is factually correct and complete.

## Changelog entry requirements

A material entry must state:

- what changed;
- why it changed when correcting a defect;
- status: `ACTIVE PAPER`, `ACTIVE PRESENTATION`, `ACTIVE SHADOW / RESEARCH`, `HOLD / NOT PROMOTED`, or `HISTORICAL`;
- exact runtime/strategy version when relevant;
- exact cutover/provenance if chronology changed;
- important safety behavior preserved;
- test/verification evidence when a new baseline is established.

Do not write ambiguous statements such as "V4 uses feature X" if X is only research.

## Required status language

Use explicit state labels:

```text
ACTIVE PAPER
ACTIVE PRESENTATION
ACTIVE SHADOW / RESEARCH
HOLD / NOT PROMOTED
HISTORICAL
```

For presentation-only patches, explicitly record:

```text
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
```

when those statements are true and verified.

For strategy successor cutovers, explicitly record the new cohort cutover and the prior version's transition to historical/rollback status.

## Forward evidence and performance rule

Software PASS must never be documented as proof of strategy edge.

When performance evidence is discussed, document:

- exact cohort/cutover;
- sample size;
- finalized versus unresolved count;
- TP/SL or net-PnL metrics as applicable;
- frame/semantic integrity errors;
- whether evidence is sufficient or insufficient for promotion.

Target win rate/profit-factor values are evaluation goals, not guarantees.

Historical replay, same-cohort rule sweeps and hindsight diagnostics must be labeled as historical/research evidence. They cannot be described as forward proof.

## Frozen runtime rule

The active runtime executes a frozen Git snapshot. Therefore:

1. a later Git commit does not silently modify the active runtime;
2. runtime-affecting changes require a new reviewed prepare/preflight/cutover path;
3. documentation-only commits after a frozen runtime activation do not require a strategy cohort reset;
4. the README/release manifest must distinguish active frozen runtime SHA from later documentation-governance commits when they differ.

## Merge/deploy readiness checklist

Before a material Spot change is treated as deploy-ready:

1. scope is exact and no unrelated strategy mutation is bundled;
2. targeted regression/contract tests pass;
3. full regression passes when required by the change class;
4. live-order safety invariants remain explicit;
5. `CHANGELOG.md` contains the change;
6. `README.md` reflects the post-deploy current state when affected;
7. `RELEASE_MANIFEST.md` reflects current operational ownership when affected;
8. affected domain docs are synchronized;
9. exact cutover/provenance is documented when chronology changes;
10. active versus research/promoted state is unambiguous;
11. exact Git SHA is recorded;
12. deployment uses the reviewed exact SHA, not a blind `git pull`;
13. post-cutover verifier output is recorded for runtime ownership changes;
14. documentation-impact declaration is present;
15. `scripts/check_documentation_sync_v1.py` passes for the reviewed diff.

If any required item is unresolved, the change is not deploy-ready.

## PR template requirement

The repository PR template must include documentation-impact, documentation-sync checker, safety, exact-SHA and deployment checkboxes. Reviewers should reject a material change whose documentation section is incomplete even when tests pass.

## Responsibility going forward

For every future Spot repair, feature, strategy change, runtime migration, or presentation change, documentation synchronization is part of the implementation itself, not a follow-up task.

A prior fix that existed only in chat, a VPS runtime, or an isolated patch is not considered safely preserved until its contract is represented in Git documentation and regression coverage.
