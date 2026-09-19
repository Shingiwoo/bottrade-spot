## Scope

Describe the exact change and why it is needed.

## Canonical change manifest

```text
CHANGE_ID:
PLAN:
SECTOR_OWNER:
CHANGE_TYPE: RESEARCH | BUGFIX | CANONICAL_PROMOTION | RETIREMENT | GOVERNANCE
CANONICAL_BEHAVIOR_CHANGE: YES | NO

DIRECTLY_AFFECTED:
INDIRECTLY_AFFECTED:
EXPLICITLY_UNCHANGED:

INPUT_CONTRACT_CHANGE: YES | NO
OUTPUT_CONTRACT_CHANGE: YES | NO
SCHEMA_VERSION_BEFORE:
SCHEMA_VERSION_AFTER:

RESEARCH_EVIDENCE:
HOLDOUT:
FORWARD_VALIDATION:

REPLACED_RULE:
RETIRED_COMPONENTS:
ROLLBACK_TARGET:

DEPLOY_SHA:
RUNTIME_PARITY:
DOCUMENTATION_UPDATED: YES
```

## Documentation impact

- [ ] `DOC_IMPACT=MATERIAL`
- [ ] `DOC_IMPACT=DOC_ONLY`
- [ ] `CHANGELOG.md` updated for material implementation changes
- [ ] canonical sector/system contract updated if canonical behavior changes
- [ ] release state updated if ownership/runtime/promotion changes
- [ ] research docs remain explicitly non-authoritative when not promoted

## Safety invariants

- [ ] `LIVE_TRADING=false`
- [ ] `BLOCK_LIVE_ORDER=true`
- [ ] research cannot write canonical READY
- [ ] crypto-only exact-membership boundary preserved
- [ ] BS decides WHAT + immutable plan
- [ ] BE decides HOW to execute only
- [ ] frozen evidence/cohorts preserved unless explicitly versioned

## Verification

```text
SOURCE_GIT_SHA=
DOC_SYNC_CHECK=
CANONICAL_GOVERNANCE_CHECK=
TARGETED_TESTS=
FULL_REGRESSION=
PREFLIGHT=
CUTOVER=
VERIFY=
```

Do not describe software PASS as proof of trading profitability.

## Deployment

- [ ] reviewed exact SHA used
- [ ] no blind `git pull` deployment contract
- [ ] runtime parity/receipt recorded when runtime-affecting
- [ ] rollback target recorded
