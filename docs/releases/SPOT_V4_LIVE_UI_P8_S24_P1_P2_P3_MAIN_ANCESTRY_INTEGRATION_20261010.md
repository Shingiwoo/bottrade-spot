# BOTTRADE-SPOT — P8-S24 P1/P2/P3 Draft Branch Ancestry Reconciliation

**Date:** 2026-10-10 WIB. Bounded repair session, max 20 minutes.

**Disposition: SOURCE-ONLY PR STACK INTEGRATION / NOT MERGED TO MAIN / NOT DEPLOYED TO WEB / P8 RELEASE REMAINS BLOCKED.**

## Operational safety, source and contracts

- Source: `Shingiwoo/bottrade-spot`, `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, current read-only `main` `1b589bf4b06f613958e9875bc47627138b9cc4e6`, P8-S23 frozen S7 provenance receipt, and the P0–P3 Trading Lane UI runbook.
- Before S24: P1 Draft #1057 HEAD `0892e4ea0c383ea1757d25bc073fbef27fbfff08` diverged from `main` by **17 commits behind / 19 ahead**. P2 Draft #1058 HEAD `12d715ecaea0fac8328ac2c666f9af72bec3fc06`, P3 Draft #1060 HEAD `06d440c1056cdb9dc1395d18a04a59cd38ba609c`. P1, P2 and P3 were all Draft; main and production were **not** modified.
- At session start VPS `/api/v3/live-root` HTTP **200**. BS owns complete canonical trade selection/READY, BE owns exchange execution, Web/Lane/Custom Plan and Movers are read-only/manual presentation. LIVE=false, PAPER_TRADING=true, BLOCK_LIVE_ORDER=true for test environment. No Binance private API, order, real Telegram send, scheduler, root action, runtime deploy, restart, or production file mutation.
- Official Binance Spot REST general market data docs were consulted as reference only; this change carries **no** Binance API behavior/quote/depth collection and cannot prove real-executable READY.

## Three-stage Git-first integration evidence

### Stage 1 — `main` → P1 Draft #1057

- Isolated clone `/mnt/spot/ext/tmp/spot-live-ui-p8-s24-20261010/repo` from exact P1 head. `git merge --no-commit --no-ff origin/main` → **zero conflicts**. Eight `main`-owned Custom Plan Lane Stage V2 files were imported without editing P1's V4 UI operational trio, one Market Movers panel, 1H/4H/24H Top 10 gainers+losers, Copy All, existing 7 navigation routes or protected Lane/READY behavior.
- QA 6-file suites: **64/64 PASS**; JS root/Workspace syntax, Python Web app/tracker compilation and Git diff whitespace PASS.
- Non-force push of a **two-parent merge** to existing P1 Draft PR #1057: `d327930a8894b5c59de05d5d58b21aee4ea2f81b`, parent1 `0892e4ea0c383ea1757d25bc073fbef27fbfff08`, parent2 exact `main` `1b589bf4b06f613958e9875bc47627138b9cc4e6`.
- Git receipt: `docs/releases/SPOT_V4_LIVE_UI_P8_S24_P1_MAIN_CANONICAL_INHERITANCE_20261010.md`.

### Stage 2 — updated P1 → P2 Draft #1058

- Isolated Git worktree from prior P2 exact `12d715ecaea0fac8328ac2c666f9af72bec3fc06`. Merge new P1 exact HEAD **zero conflicts**; preserves P2 canonical FAST/MEDIUM/SWING source. QA P1/V4/P2/FUI2B/WIB Macro/V2 Custom Plan: **71/71 PASS**. Node JS, Python Web/tracker compile and Git diff whitespace PASS.
- A broad mixed historical 8-suite run had **82 pass, 5 fail**. The **same five FUI2A/FUI2C legacy test node IDs** failed on the original pre-merge P2 SHA (**11 PASS/5 FAIL**) and on the newly merged P2 (**11 PASS/5 FAIL**), proving **zero new historical failures** from this merge. Those stale P2-only historical FUI assumptions were reconciled later by prior P3 S22 tests, not by editing canonical business logic here. Do not claim entire P2 suite is green.
- Non-force push two-parent merge to existing P2 Draft PR #1058: `e8745458550ba8676625bcd3a7c45ebf77df3a94`, parents old P2 `12d715ecaea0fac8328ac2c666f9af72bec3fc06` and new P1 `d327930a8894b5c59de05d5d58b21aee4ea2f81b`.
- Git receipt: `docs/releases/SPOT_V4_LIVE_UI_P8_S24_P2_P1_MAIN_STACK_INHERITANCE_20261010.md`.

### Stage 3 — updated P2 → P3 Draft #1060

- Isolated worktree from previous P3 exact `06d440c1056cdb9dc1395d18a04a59cd38ba609c`. `git merge --no-commit --no-ff` against updated P2 exact `e8745458550ba8676625bcd3a7c45ebf77df3a94` → **zero conflicts, two inherited S24 documentation files only, no application/test/research/deploy changes**. New P3 S24 release note adds only documentation. The existing P3 Web source therefore remains byte-identical to pre-integration SHA.
- P3 P1/P2/P3/FUI/Custom Plan focused suite: **234/234 PASS**. JS root/Workspace syntax, Web app/reconciliation/tracker compilation and Git whitespace PASS.
- A full-repository current P3 QA run against this doc-only staged source is reported below. Do not lower thresholds, bypass S7 frozen source parity, or promote natural READY from synthetic/static data.

### Final exact-source P3 test receipt (after updated P2 merge, docs only)

- QA isolated venv, pandas 3.0.6 / pyarrow 24.0.0, and code source unmodified; `PAPER_TRADING=true`, `LIVE=false`, `BLOCK_LIVE_ORDER=true`.
- **Full `pytest -q --tb=line tests`** (all test files, no `--maxfail`, no ignored files, no waiver/xfail change): **5,009 PASS, 1 FAIL, 0 ERROR**, six Python environment warnings and 41 passed subtests, 94.34s; exit 1. **Sole failing node:** `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly` (known immutable historical source-hash mismatch). Compared to S23 full suite: no new failures and same 5,009 PASS / 1 FAIL result.
- Focused P1/P2/P3/FUI/Custom Plan on this exact tree **234/234 PASS**. Node syntax and Python Web/tracker compilation PASS.
- Ten critical Git source/fixture blobs, including `spot_v4_web/app.py`, `index.html`, `app.js`, `app.css`, `candidate-workspace.js`, reconciliation, tracker, canonical READY owner, original S7 frozen fixture and PR916 fixture, are **10/10 identical** to pre-merge P3 SHA `06d440c1056cdb9dc1395d18a04a59cd38ba609c`.
- QA logs retained on VPS: `/mnt/spot/ext/tmp/spot-live-ui-p8-s24-20261010/p3_full_suite.log`, `p3_234_focused.log`, `p1_main_merge_focused.log`, `p2_supported_contracts_qa.log`, `p2_fui_legacy_baseline.log`, `p2_fui_legacy_after.log`. No runtime/source deploy receipt exists because no production deployment occurred.

**P3 full-suite status FAIL** (frozen S7 provenance only); **not a release approval**. The P1/P2/P3 source-only PR ancestry repair does not alter trade selection, terminal paper economics, or new order execution authority.


## Unresolved release gates after ancestry remediation

1. Frozen S7 exact source provenance historical fixture remains **hard FAIL** from three source annotation SHA changes and later PR916 bytes; S23 proved **7/7 frozen + 7/7 current hashes** genuine, 11/11 causal outcomes identical. No successor fixture, approved independent holdout or forward validation was created; no historical checksum or pytest was changed, skipped, xfailed or replaced in S24.
2. Natural canonical READY with independently fresh **Binance best ask/quantity, order-book depth, entry zone, size/slippage/TP room and exact SHA/generation evidence** is not established. No execution or positive simulated trade has been claimed.
3. Draft PRs #1057, #1058, #1060 must still undergo operator review, explicit acceptance and browser/exact-SHA UI verification and approved Web-only cutover. They must **not** be merged to main or deployed automatically merely because Git ancestry was repaired.
4. Production release audit still needs controlled deployment receipt, runtime hash parity and rollback validation; no production mutation in S24.

## Change-control declaration

```text
CHANGE_ID=SPOT_V4_P8_S24_STACKED_P1_P2_P3_MAIN_ANCESTRY_20261010
PLAN=P8_GIT_FIRST_DRAFT_STACK_RECONCILIATION
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_PRESENTATION_PR_STACK
CHANGE_TYPE=RECONCILE_MAIN_AND_INHERIT_EXISTING_CANONICAL_V2_SOURCE_IN_DRAFT_P1_P2_P3
CANONICAL_BEHAVIOR_CHANGE=NO_NEW_POLICY
DIRECTLY_AFFECTED=GIT_DRAFT_ANCESTRY_AND_ALREADY_EXISTING_MAIN_V2_SOURCE_INHERITANCE,DOCUMENTATION
INDIRECTLY_AFFECTED=P8_INTEGRATION_REVIEW_GATE
EXPLICITLY_UNCHANGED=BS_READY,BE,PAPER_RUNTIME,TELEGRAM,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,S7_PR916_FROZEN_FIXTURES,P3_APPLICATION_SOURCE
INPUT_CONTRACT_CHANGE=NO_NEW_CONTRACT
OUTPUT_CONTRACT_CHANGE=NO_NEW_CONTRACT
SCHEMA_VERSION_BEFORE=EXISTING_P3_SOURCE_SCHEMA
SCHEMA_VERSION_AFTER=UNCHANGED_P3_APPLICATION_SOURCE
RESEARCH_EVIDENCE=NONE_NEW
HOLDOUT=NOT_COMPLETED
FORWARD_VALIDATION=NOT_COMPLETED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET_P1=0892e4ea0c383ea1757d25bc073fbef27fbfff08
ROLLBACK_TARGET_P2=12d715ecaea0fac8328ac2c666f9af72bec3fc06
ROLLBACK_TARGET_P3=06d440c1056cdb9dc1395d18a04a59cd38ba609c
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: DRAFT PR ANCESTRY AND SOURCE INHERITANCE RECONCILED; P8 STILL BLOCKED FOR CANONICAL S7 PROVENANCE AND REAL EXECUTABLE READY ACCEPTANCE.**
