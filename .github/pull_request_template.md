## Scope

Describe the exact change and why it is needed.

## Documentation impact

Select exactly one:

- [ ] `DOC_IMPACT=MATERIAL`
- [ ] `DOC_IMPACT=DOC_ONLY`

For `DOC_IMPACT=MATERIAL`:

- [ ] `CHANGELOG.md` updated
- [ ] `README.md` evaluated and updated if current operational state/behavior changed
- [ ] `RELEASE_MANIFEST.md` evaluated and updated if runtime/owner/cutover/promotion/safety state changed
- [ ] affected domain docs under `docs/` updated
- [ ] cutover/provenance chronology documented when applicable
- [ ] active vs shadow/research vs hold/historical status is explicit
- [ ] `scripts/check_documentation_sync_v1.py` passes for this diff

A code/config/script/runtime change may not use `DOC_IMPACT=NONE`.

## Strategy / runtime impact

- [ ] strategy semantics changed
- [ ] presentation/delivery only
- [ ] research/shadow only
- [ ] documentation only

If strategy semantics did **not** change, state the evidence:

```text
STRATEGY_CHANGE=
COHORT_RESET=
LIVE_ORDER_CHANGE=
```

If strategy semantics changed, record the successor version and new cohort/cutover plan.

## Safety invariants

Confirm all applicable invariants:

- [ ] `LIVE_TRADING=false`
- [ ] `BLOCK_LIVE_ORDER=true`
- [ ] paper ownership remains single-owner
- [ ] room/risk/SMC/anti-chase changes are explicitly documented or unchanged
- [ ] no old runtime/job is silently re-enabled
- [ ] frozen evidence/cutover history is preserved

## Verification

Record exact source SHA and actual test results:

```text
SOURCE_GIT_SHA=
DOC_SYNC_CHECK=
TARGETED_TESTS=
FULL_REGRESSION=
PREFLIGHT=
CUTOVER=
VERIFY=
```

Do not describe software PASS as proof of trading profitability.

## Deployment

- [ ] deployment uses the reviewed exact SHA
- [ ] no blind `git pull` deployment contract
- [ ] active runtime remains a frozen Git snapshot
- [ ] rollback/config backup is recorded for runtime ownership changes

## Reviewer gate

A material change is not deploy-ready until implementation, tests, documentation, exact SHA, documentation-sync check, and applicable operational verification are complete.

See `docs/DOCUMENTATION_SYNC_POLICY.md`.
