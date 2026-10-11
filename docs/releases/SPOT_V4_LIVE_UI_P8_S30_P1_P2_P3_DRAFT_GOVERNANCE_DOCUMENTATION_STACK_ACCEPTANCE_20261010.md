# BOTTRADE-SPOT — P8-S30: Source-only P1→P2→P3 Git Stack, Governance/Documentation Sync and Staging Acceptance

**Date:** 2026-10-10 WIB. Single engineering session, maximum 20 minutes.
**Scope:** existing P8 Draft PR stack after P8-S29. **NO merge to main, NO production Web cutover, NO order/BE/Signal Dev action.**

## 1. Work order and hard boundaries

P8-S29 concluded that the historical frozen S7 replay passes only at the historical pinned tree; current source has three provenance/hash drifts, with **successor owner approval, independent holdout and plan-hash consumer compatibility still pending**. P8-S30 therefore performs only safe, source-only PR-stack reconciliation and acceptance. Newer Library P4/P6/P7 notes are **additional roadmap information, not an instruction to skip the existing sequence or start another P6 engine/workstream**.

Authoritative source: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, P8-S24 through S29 release docs. BS remains the sole canonical immutable plan/READY owner; BE exclusively executes; Web/Lane/Market Movers/Focused is observational; Signal Dev PAPER has separate admission/economic lifecycle. All modifications in S30 are branch Draft review **metadata + release/changelog/Telegram non-change documentation only**. No production source, BS, BE, LIVE, PAPER scheduler, legacy Telegram route, S7 frozen fixture or execution policy mutation.

## 2. Baseline commit chain and GitHub review state

The S30 session verified exact remote refs and `git merge-base --is-ancestor` for the existing stack:

```text
main = 1b589bf4b06f613958e9875bc47627138b9cc4e6
P1 #1057 (before S30) = d327930a8894b5c59de05d5d58b21aee4ea2f81b
P2 #1058 (before S30) = 14471495d91c55b36e201577c5e965bc7f9bde32
P3 #1060 (before S30) = ca422f470e4819967f7bb268cf981ae48298c4ea
```

All three GitHub PRs were **OPEN / DRAFT / technically MERGEABLE**, but `mergeStateStatus=UNSTABLE` from failed GitHub checks and **no merge approval**. This did not justify merging any branch to `main`. Repo data was read in an isolated QA clone from exact P3, with separate P1 and P2 worktrees.

## 3. Changes within the existing Draft PRs

**P1 #1057:** Preserve original PR description and append all **19** exact canonical governance change-control manifest markers; `CANONICAL_BEHAVIOR_CHANGE: NO`, `HOLDOUT: P8_S7_SUCCESSOR_INDEPENDENT_HOLDOUT_NOT_APPROVED`, and explicit no-deploy. Add a precise `CHANGELOG.md` entry reflecting the actual P1 menu/trio source-only review. Resulting P1 exact SHA `7cf6d7e57ffc75017a472259b60084d468e8e7a5`; local governance **PASS**, local documentation-sync **PASS**.

**P2 #1058:** Preserve original PR description, append same required governance metadata with P2-specific canonical lane *presentation* scope; inherit updated P1 exact SHA with a two-parent non-force merge (zero conflicts). Add P2 `CHANGELOG.md` entry reflecting exact canonical lane and FUI historical test-contract work, no new source code. Resulting P2 exact SHA `bfe4376d58abb82c94a302aa6568668500e8940e`; local governance **PASS**, documentation-sync **PASS**.

**P3 #1060:** Preserve its existing detailed 28,301-char PR body; append P3-specific canonical governance metadata. Inherit updated P2 via non-force, two-parent merge, zero conflicts. The inherited material is **only the two upstream CHANGELOG additions**. Add P3 `CHANGELOG.md` entry, release manifest declaration in `RELEASE_MANIFEST.md` **explicitly marked `SOURCE_ONLY_DRAFT_RELEASE_BLOCKED`**, and non-behavior-change synchronization in `docs/canonical/sectors/TELEGRAM.md` (no Telegram message edit, route revival, rule change or activation). The Telegram entry records permanent Phase9E.0 retirement of `HM_EARLY_WATCH` legacy route without modifying source or runtime. This satisfies the existing documentation-sync path requirement for P3's review diff; **not** an authorization to alter canonical Telegram policy. The mandatory release note is this document.

The P3 Git SHA after commit is pinned by PR #1060 itself; do **not** confuse its new Draft source commit with a Web runtime `DEPLOY_SHA`. Any future P3 branch movement requires a new exact-SHA source QA and review.

## 4. Why local governance and documentation sync initially failed

At session start, all three PR bodies lacked `CHANGE_ID:`, `PLAN:`, `SECTOR_OWNER:`, `CANONICAL_BEHAVIOR_CHANGE:`, etc. The **actual** repository governance validator, run locally against each PR exact BASE...HEAD and its existing body, returned `GOVERNANCE_ERROR=PR_CHANGE_MANIFEST_MISSING` for all three. The documentation-sync validator returned:

- **P1:** missing changed-file `CHANGELOG.md`.
- **P2:** missing changed-file `CHANGELOG.md`.
- **P3:** missing changed-files `CHANGELOG.md`, `RELEASE_MANIFEST.md`, and `docs/canonical/sectors/TELEGRAM.md` due to existing UI/presentation and historical Telegram-related material file paths.

P1/P2 manifests and sync were repaired honestly by adding review metadata and required explanatory docs; P3 change likewise **must** pass local versions of both validators on its final two-parent merge SHA. No governance test, workflow trigger, required marker list, threshold, release gate, READY authority or CI path classifier was weakened.

**GitHub Actions caveat:** at start, `canonical-governance` and `documentation-sync` Github check runs on all three branches showed `failure` in about 2 seconds, with **zero job steps** visible in GitHub API / no failed log lines. That is a separate hosted-runner/job-initialization problem; it cannot be honestly called a completed in-cloud source validation. The local validations reveal genuine manifest/document gaps, but passing locally does **not** turn GitHub hosted status green. Check and re-run GitHub-hosted validations only via supported workflow after runner reliability is restored, retaining the nonmerge release gate.

## 5. Exact-source QA on the combined P3 tree

### Integrated-source acceptance before P3 documentation-only merge commit

- P3 implementation and immutable S7/PR916 fixtures remain **12/12 byte-identical** to the previous P3 Git SHA `ca422f470e4819967f7bb268cf981ae48298c4ea`; zero merge conflicts. S30 source diff is only upstream/incremental documentation.
- Full `python3 -m pytest -q --tb=line tests` on the exact integrated working tree: **5,025 PASS / 1 FAIL / 0 ERRORS**, 6 warnings and 41 passed subtests, 71.09 s. Only failed node: `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly`, the historic frozen exact-source checksum mismatch; **exit 1, NOT a full-suite release PASS**. No S7 fixture edit or test waiver.
- Read-only virtual-origin Playwright Chromium on exact P3 Git HTML/JS/CSS with live localhost GET data (no deployment) **100/100 PASS** across 1440/1200/768/390 px. No JS page exceptions, no failed GET, no non-GET attempts; Market Movers has 10 gainers/10 losers on 1H/4H/24H, Copy All preserves visible order, menu/keyboard and lane controls work, Focused dialog cancels without mutation, Workspace navigation sends observational symbol/source only. **This is source-only staging, not deployed Web exact-SHA acceptance or an executable Binance BUY.**
- Root/Workspace JavaScript syntax and Web/reconciliation/tracker Python compilation PASS. Screenshot SHA256 4/4 verified against `s26-ui-1440.png`, `s26-ui-1200.png`, `s26-ui-768.png`, `s26-ui-390.png`; raw screenshot names are from the existing S26 reusable QA runner, but the underlying receipt source SHA is **S30 original P3** `ca422f470e4819967f7bb268cf981ae48298c4ea`.
- Receipts on VPS: `/mnt/spot/ext/tmp/spot-live-ui-p8-s30-20261010/s30_merged_full_regression.log`, `s30_merged_browser_qa.log`, `s26-browser-qa.json`, `s30_stack_acceptance_receipt.json`; test dependencies outside runtime. Final P3 head must be revalidated after the documentation-only commit.

### Governance synchronization evidence

- P1 #1057: `canonical-governance` **PASS**, `documentation-sync` **PASS** locally at updated SHA `7cf6d7e57ffc75017a472259b60084d468e8e7a5`.
- P2 #1058: `canonical-governance` **PASS**, `documentation-sync` **PASS** locally at updated SHA `bfe4376d58abb82c94a302aa6568668500e8940e`.
- P3 #1060: both validators must be rerun **after committing** the updated P2 inheritance and final source-only docs. GitHub Actions hosted status remains a separate mandatory gate, not replaced by local validation.


## 6. Remaining mandatory release blockers

1. Frozen S7 historic replay remains **hard FAIL on current P3**; original frozen SHA `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4` passed **5/5** in S29, but no owner-approved successor / independent holdout / plan-hash consumer compatibility is available. **Do not rewrite the archival fixture or skip/x-fail the test.**
2. Natural executable READY has not been observed with fresh Binance Spot best ask/quantity/L2 depth, operator sizing/slippage, exact BS generation and plan-hash/PAPER admission evidence; source-only UI action remains WAIT/fail-closed. No fake positive is sufficient.
3. GitHub Actions hosted checks are not green. S30 local governance/docsync PASS is only local, and any CI failure must be reviewed without removing guard checks.
4. The three PRs are **Draft** and remain unmerged. Browser/source acceptance is read-only staging, not a controlled Web-only release/rollback acceptance. P8-S31 production cutover must not proceed until explicit owner approval, all gates, exact SHA rollback plan, runtime hash parity and HTTP/browser acceptance.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S30_STACKED_DRAFT_GOVERNANCE_DOCSYNC_ACCEPTANCE_20261010
PLAN=P8_S30_EXISTING_UI_DRAFT_STACK_RECONCILIATION
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_PRESENTATION_AND_GOVERNANCE_QA
CHANGE_TYPE=DOCUMENTATION_ONLY_AND_PR_REVIEW_METADATA_WITH_GIT_ANCESTRY_INHERITANCE
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=P1_P2_P3_DRAFT_CHANGELOG_RELEASE_MANIFEST_TELEGRAM_NONCHANGE_AND_RELEASE_RECEIPT
INDIRECTLY_AFFECTED=P8_SOURCE_ONLY_UI_REVIEW_GOVERNANCE_AND_DOCUMENTATION_CHECKS
EXPLICITLY_UNCHANGED=BS_READY,PAPER_RUNTIME,BE,STRATEGY,PROFILE,SONAR,TELEGRAM_ROUTES,SCHEDULERS,LIVE_ORDER,S7_PR916_FROZEN_FIXTURES,WEB_RUNTIME
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO_CANONICAL_TRADING_OUTPUT_CHANGE
SCHEMA_VERSION_BEFORE=EXISTING_CANONICAL_SCHEMA
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=GIT_EXACT_SHA_SOURCE_CONTRACT_REGRESSION_AND_GET_ONLY_CHROMIUM_STAGING_NOT_TRADING_OUTCOMES
HOLDOUT=NOT_PERFORMED_NOT_APPROVED
FORWARD_VALIDATION=NATURAL_READY_NOT_EXECUTABLE_VERIFIED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE_IN_THIS_CHANGE
ROLLBACK_TARGET_P1=d327930a8894b5c59de05d5d58b21aee4ea2f81b
ROLLBACK_TARGET_P2=14471495d91c55b36e201577c5e965bc7f9bde32
ROLLBACK_TARGET_P3=ca422f470e4819967f7bb268cf981ae48298c4ea
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**FINAL: P8-S30 DRAFT PR-STACK SOURCE GOVERNANCE/DOCSYNC REPAIR, FULL RELEASE STILL BLOCKED; NO MERGE/DEPLOY.**
