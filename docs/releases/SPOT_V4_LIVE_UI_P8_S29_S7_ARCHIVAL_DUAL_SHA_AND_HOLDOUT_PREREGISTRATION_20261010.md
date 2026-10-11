# BOTTRADE-SPOT P8-S29 — Frozen S7 Dual-SHA Historical Replay and Successor Holdout Preregistration

**Date:** 2026-10-10 WIB. One bounded session ≤20 min.

**Decision: `PASS_HISTORICAL_FREEZE_VALIDATION` / `CURRENT_SOURCE_PROVENANCE_DIFF_CONFIRMED` / `SUCCESSOR_NOT_AUTHORIZED` / `P8_RELEASE_BLOCKED`.** This release memo does **not** constitute owner permission for a successor, independent holdout, frozen-test rewrite, PR merge, or deployment.

## 1. Exact Git source, scope and authority

- Repository `Shingiwoo/bottrade-spot`. P3 Draft PR #1060 starting HEAD `09418be965e441481183dc5dfc9ae48f44d800df` (inherits P2 #1058, P1 #1057); `main` `1b589bf4b06f613958e9875bc47627138b9cc4e6` at session start. All three PRs remain Draft. Existing canonical change control: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`. Prior prerequisite forensics: P8-S17, S18, S23 and P8-S28.
- **Existing owner:** S7 historical causal replay QA/research; no new research program, authority, scheduler, worker, source adapter or parallel READY/PAPER producer.
- Source-only changes permitted: test/QA-only dual-tree provenance attestation and this release documentation. **Explicitly unchanged:** frozen S7/PR916/S9 JSON fixtures, original S7 exact replay assertion, three touched Sonar-lineage source files, BS/PAPER/BE, admission, strategy, runtime Web, Telegram and LIVE orders.
- VPS `vmi3305168`, no root or service operations. Loopback Web `/api/v3/live-root` **HTTP 200** at session start. All checks use isolated Git worktrees and disposable Python dependencies, not production services or Binance authenticated API.

## 2. A stricter new proof: original Git freeze actually still passes

S7 was frozen at original commit `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4` (2026-10-07). The P8-S29 session checked out that exact historical tree **separately** from current PR #1060, using the **unmodified S7 test files native to their respective exact Git SHAs** and isolated QA Python dependencies.

| Exact source | Executed original S7 tests | Decision |
|---|---:|---|
| Original historical S7 Git tree `d6e0a4f2` | **5 passed, 0 failed** | The historical frozen test + manifest are consistent with their historical source |
| Current P3 Git tree `09418be9` | **6 passed, 1 failed** | Exactly `test_s7_ready_starvation_replay_regenerates_exactly` fails the historical checksum; causal outcome tests pass |

The number of tests differs because the later branch also has two additional provenance-focused S7 tests; both checkouts ran their **own** unmodified test file at their exact SHA. The historical S7 fixture SHA256 is **`006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb` in both trees**. The original PR916 fixture at the historical tree is **`e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e`**; the later PR916 file is **`2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f`**. PR916's **only** content change is two entries within nested `source_manifest.candidate_source_sha256`: canonical BS READY and final target/exit. Original PR916's decision payload and other manifest fields are identical to current.

This distinguishes a genuine archived-source invariance from merely `outcome_payload_equal=True` when rerunning a newer source. **The historical artifact is not corrupted and must not be rebaselined or deleted.**

## 3. Exact seven source hashes and source-code diff

Machine attestation is maintained by **`tests/qa/spot_v4_p8_s29_s7_dual_tree_provenance_audit.py`**, a standalone, *test-only* read-only auditor. It executes both trees' own `build_report` functions in separate Python processes with separate module-resolution roots. It requires frozen/current source hash parity to their respective manifests, the historical replay to reproduce exactly, the PR916 non-source-hash decision payload to match, all 11 current required causal outcomes and no future-read/mutation flags. It always reports `holdout_status=NOT_PERFORMED_NOT_AUTHORIZED`, `successor_status=NOT_CREATED_NOT_APPROVED`, and a **nonzero exit code** (2 for valid historical drift/approval pending, 3 for audit integrity failure); therefore running it cannot pass a release gate by itself.

```bash
# From a QA shell with isolated dependencies and TWO pinned checkout trees:
python3 tests/qa/spot_v4_p8_s29_s7_dual_tree_provenance_audit.py \
  --frozen-root /path/to/frozen-S7-d6e0a4f2 \
  --candidate-root /path/to/current-P3-exact-SHA \
  --receipt /path/to/isolated-QA/s29_dual_tree_receipt.json
# Exit 2 intentionally means historical provenance is correct but successor HOLDOUT PENDING.
```

The machine receipt has **11/11 provenance/integrity checks PASS**, seven original source SHA256 and seven current source SHA256 verified byte-for-byte, with **exactly three changed current sources**, a 37-line addition / 3-line removal diff over those three files:

| Source owner | Frozen schema → current schema | What changed |
|---|---|---|
| `canonical_bs_plan_ready_v1.py` | 2.6.0 → 2.7.0 | A conditional `plan["sonar_lineage"]` block for `generation_source=SONAR_ACTIONABLE_CANONICAL_BRIDGE` adds source IDs/timestamps, `decision_authority=NONE`, `used_for_ready_decision=false` |
| `final_qualification_research_v1.py` | 1.10.0 → 1.11.0 | Sonar provenance fields and explicit `sonar_lineage_used_for_qualification=false` |
| `final_target_exit_plan_research_v1.py` | 1.4.0 → 1.5.0 | Sonar provenance fields and explicit `sonar_lineage_used_for_target_exit=false` |

Remaining four source files match frozen hashes. All **11/11 S7 required causal outcomes** agree, and the full non-manifest report exactly matches frozen S7, but those positive results are **not an independent holdout**.

**Important new contract-risk qualification:** `canonical_bs_plan_ready_v1.py::_pending_plan()` includes `sonar_lineage` in its plan object **before** computing `_hash(pending_plan)` and `_hash(canonical_plan)` for the candidate/immutable plan. A metadata-only addition can therefore **change plan bytes and `plan_hash` for applicable Sonar-origin generations** even if it never authorizes READY by itself. Existing S7/PR916 outcome controls alone do not cover every current Sonar-origin identity or prove generation/hash continuity. This possible schema/hash impact needs an explicit cohort-based risk review and positive/negative holdout; never assume "Sonar has NONE authority" makes immutable identity effects impossible.

## 4. Current-source source-contract QA (not an independent holdout)

The targeted test suite combined original S7 strict replay, Canonical BS Plan READY, Final Qualification, Final Target/Exit Plan, Sonar Bridge S6, and FAST Strength-first Admission. **153 passed / 1 failed**, with the **same single historical S7 strict source-hash mismatch**, no other failing source-contract IDs. Those tests verify lineage authority flags, generation/episode identity, and canonical negative guards in code, but test fixtures were already part of the development/test lineage. They **cannot** substitute for unseen market evidence.

**Fresh P8-S29 exhaustive repository regression** against the unchanged P3 source (only this documentation and a QA-only script staged): `python3 -m pytest -q --tb=line tests` with no deselections, no `--maxfail`, no test skip/xfail, QA-only isolated Python environment (pandas 3.0.6, numpy 2.5.3, pyarrow 26.0.0, FastAPI 0.143.0, httpx 0.28.1): **5,025 PASSED / 1 FAILED / 0 ERRORS**, 6 warnings and 41 passing subtests in 88.67s. The only failure remains exactly `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly`. The suite exited **1** (NOT RELEASE PASS), with **zero additional failure node IDs** relative to P8-S27. `s29_full_repo_regression.log` is retained on VPS. The new QA-only auditor source is not a production worker nor an automatic bypass test. Node syntax for unchanged root/Workspace JS, Python compile of the S29 QA script, and Git whitespace QA PASS.

## 5. Proposed independent holdout PREREGISTRATION — **not authorized yet**

**Gate `OWNER_APPROVAL_REF`: PENDING. `INDEPENDENT_HOLDOUT_INPUT_MANIFEST`: NOT FROZEN. `HOLDOUT_RESULTS`: NOT COMPUTED.** The following is a reviewable **selection/evaluation protocol proposal**, not a completed holdout or a promise of positive trading results.

1. **Approval and exact source boundary before seeing outcomes.** The S7/Canonical BS owner must explicitly approve candidate exact Git SHA, original historical SHA, a separate successor model/version/name (e.g., `S7_CAUSAL_REPLAY_V2`, proposal only), the approved list of source-model schema changes, and whether this is a pure annotation or an immutable plan-hash behavior change. A reviewer independent of the implementation must approve cohort eligibility, denominator, sample requirements, acceptance limits and target replay code *before* any holdout outcome is opened.
2. **Independent candidate selection.** Reserve an independently sourced, time-stamped, frozen cohort of full market/BS opportunity source packets not used for S7 (`NOM812`, `ATOM807`, `PHA803`, `RLC806`, `ALICE`, `LSK`), PR916/S6, S9, Sonar Bridge S6/S7 development, or any source-code tuning. Exclude overlaps by exact `(opportunity_id, generation_id, episode_id)` and snapshot lineage—not merely by symbol. Reject unknown lineage; do not silently draw from legacy fixtures already consulted. If independence cannot be established, **holdout NOT_ELIGIBLE** until an approved untouched cohort exists.
3. **Freeze and representativeness.** Predeclare exact UTC decision/as-of cutoffs, immutable raw input SHA256s, observation delay/closed-bar conditions, inclusion/exclusion rules, and strata **FAST/MEDIUM/SWING**, Sonar-bridge vs non-Sonar, **READY/reachable healthy**, **WAIT/blocked**, stale and mismatched opportunity/generation, expired episode, terminal parent, TP1 already consumed and adverse market regime cases. Require both positive and negative controls in any stratum to be evaluated; **no fabricated backfill** if samples are missing. Proposed minimum N and threshold must be approved explicitly; do not invent a pass threshold after sampling.
4. **Cross-version causal replay.** Use historical and candidate source on the **same frozen pre-decision data** separately, with actual original information cut (no future outcome in selectors). Require unchanged correct **decision/actionability** and rejection reasons where metadata-only is claimed; require no duplicate READY owner, no retroactive re-entry, no stale generation reuse, no false Sonar readiness and no unauthorized BE/PAPER/Telegram effects. Record any identity/plan-hash difference under Sonar separately and test compatibility/invalidation of consumers against exact generation, signal ID and plan hash; hash differences are **not automatically a pass**.
5. **Acceptance and escalation.** The independently reviewed report must include exact cohort and per-lane denominators, status/identity confusion matrix, negative/positive examples, missingness, TP1 and structural risk geometry if relevant, and zero future leakage. Stop/fail if source unavailable, timestamp invalid, missing executable geometry, positive control suppressed by the new source, or a Sonar origin becomes unauthorized READY. Policy-affecting differences require research→independent holdout→forward validation→promotion and explicit owner review. Do not reinterpret the 11 original S7 controls as independent validation.
6. **Preserve archival CI while migrating a gate.** Original historical S7 V1 fixture and replay test must remain runnable **at frozen Git SHA**. Only after independent holdout and explicit governance approval can a separately versioned current-source successor acceptance test be introduced and CI organized to run the historical assertion on its original pinned tree and the new check on its approved source SHA. No `xfail`, `skip`, expected-hash rewrite or `--deselect` may be used as a shortcut. The current S7 CI failure must remain a release blocker until this migration is authorized and reviewed.

**Missing approval items:** owner and independent holdout reviewer identities, exact holdout source and reservation lineage, cutoffs, minimum counts/thresholds, successor version, plan-hash consumer compatibility, independent validation report, and promotion/migration sign-off. This S29 session cannot invent those approvals.

## 6. Evidence receipts and P8 release disposition

VPS isolated QA directory `/mnt/spot/ext/tmp/spot-live-ui-p8-s29-20261010/` holds:

- `s29_frozen_original_sha_pytest.log` (historical original tree **5/5 PASS**), `s29_current_sha_pytest.log` (current tree **6 PASS / 1 S7 FAIL**), and `s29_s7_sonar_source_contract_targeted.log` (**153 PASS / 1 S7 FAIL**).
- `s29_s7_dual_tree_provenance_receipt.json` machine-audited, **11/11 integrity checks PASS**; hashes for frozen/current seven sources and both versions of PR916 plus explicit nonapproval gate.
- `s29_dual_tree_console.log` with intentional exit **2**; warning that `release_gate=BLOCKED_PENDING_APPROVED_INDEPENDENT_HOLDOUT_AND_FROZEN_S7_REVIEW`. No stdout makes an order or claims LIVE/PAPER mutation.
- Negative-control `s29_negative_tamper_rejection.json`: a **third disposable current-SHA worktree only** had one S7 frozen fixture field deliberately altered; auditor correctly returned `QA_INTEGRITY_FAILURE` **exit 3**, proving it does not blindly mark any two trees as valid. Disposable tamper worktree deleted after QA; original historical and current frozen fixtures remained untouched.

**Determination:** `S7_HISTORICAL_ARCHIVE_PASS; CURRENT_PROVENANCE_DIFFERENT; NO_AUTHORIZED_SUCCESSOR_OR_INDEPENDENT_HOLDOUT`. Proceed to follow-up owner review of a holdout protocol before executing/preregistering actual input samples. P8-S30/P8-S31 cannot treat this memo as permission to merge or deploy; other P8 release gates, including natural executable READY, remain open.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S29_S7_DUAL_SHA_ARCHIVAL_FORENSIC_20261010
PLAN=P8_S7_FROZEN_ARCHIVAL_REPLAY_AND_SUCCESSOR_HOLDOUT_PREREGISTRATION_PROPOSAL
SECTOR_OWNER=EXISTING_SPOT_V4_S7_CAUSAL_REPLAY_AND_WEB_QA
CHANGE_TYPE=QA_ONLY_DUAL_TREE_SOURCE_ATTESTATION_AND_RELEASE_DOCUMENTATION
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=ONE_TEST_QA_HELPER_AND_RELEASE_DOC
INDIRECTLY_AFFECTED=P8_S7_RELEASE_BLOCKER_AND_OWNER_HOLDOUT_APPROVAL_REQUIREMENTS
EXPLICITLY_UNCHANGED=BS_READY,PAPER_RUNTIME,BE,TELEGRAM,LIVE_ORDER,SONAR_DECISION_SOURCE,S7_FROZEN_FIXTURE,PR916_FROZEN_FIXTURE,S7_EXACT_TEST,PRODUCTION_WEB,STRATEGY,PROFILE,SCHEDULERS
INPUT_CONTRACT_CHANGE=NO_PRODUCTION_INPUT_CHANGE
OUTPUT_CONTRACT_CHANGE=NO_PRODUCTION_OUTPUT_CHANGE
SCHEMA_VERSION_BEFORE=UNCHANGED_IN_PRODUCTION
SCHEMA_VERSION_AFTER=UNCHANGED_IN_PRODUCTION
RESEARCH_EVIDENCE=EXACT_FROZEN_GIT_SHA_5OF5_AND_CURRENT_GIT_SHA_6OF7_PLUS_7OF7_SOURCE_BLOB_ATTESTATION
HOLDOUT=NOT_PERFORMED_OWNER_APPROVAL_PENDING
FORWARD_VALIDATION=NOT_PERFORMED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=09418be965e441481183dc5dfc9ae48f44d800df
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**FINAL STATUS: PASS_P8_S29_HISTORICAL_FORENSIC_ONLY; S7_CURRENT_GATE_FAILS; SUCCESSOR_AND_P8_RELEASE_BLOCKED.**
