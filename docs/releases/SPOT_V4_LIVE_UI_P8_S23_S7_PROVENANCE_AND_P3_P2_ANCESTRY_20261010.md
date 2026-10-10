# BOTTRADE-SPOT — P8-S23 S7 Frozen Replay Attestation and P3/P2 Draft Ancestry

**Date:** 2026-10-10 WIB. One bounded session (max 20 minutes).

**Final disposition: FROZEN S7 EXACT GATE STILL BLOCKED; P3→P2 HISTORICALLY MISSING DOCUMENTATION INTEGRATED; NO APPROVAL TO MERGE P1/P2/P3 INTO MAIN, NO PRODUCTION DEPLOY.**

## 1. Source of truth and narrow repair boundary

- Git source `Shingiwoo/bottrade-spot`, initial P3 Draft PR #1060 exact SHA `a5a4bf5e0380d97d9380fd631a8ab7ca597519d8`; P2 Draft PR #1058 exact SHA `12d715ecaea0fac8328ac2c666f9af72bec3fc06`; P1 Draft PR #1057 exact SHA `0892e4ea0c383ea1757d25bc073fbef27fbfff08`. Git `main` read-only SHA `1b589bf4b06f613958e9875bc47627138b9cc4e6` as inspected at session start.
- Governance: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`; P8-S17 provenance forensic, P8-S18 successor eligibility, P8-S22 last full suite. BS solely owns immutable trade selection/READY; BE solely executes; Web has no independent trading authority.
- VPS production `/api/v3/live-root`: HTTP **200** at start. **No** restart, runtime source mutation, scheduler, PAPER state mutation, Telegram send, BE mutation, LIVE order, root operation or deployment.
- This session's Git mutation is restricted to the missing **13 lines of P2 release documentation**, inherited via a reviewed non-fast-forward **P2→P3 merge**, and **this new P8-S23 release note**. The pre-commit merge preview had **zero conflicts, zero changed application/test/research/deploy paths**, and precisely one staged file (`docs/releases/SPOT_V4_LIVE_UI_P2_CANONICAL_LANE_SOURCE_ONLY_20261009.md`). Preserve source/test blob exact parity.
- Official Binance *Spot* API documentation consulted, not futures API: <https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market>. Spot market endpoints include `GET /api/v3/depth` (bids/asks with price and quantity) and the book ticker route. These describe possible external quote/depth evidence for a **future** executable READY acceptance test. No Binance requests, no live quote/depth verification and no new exchange adapter are part of this session.

## 2. Immutable S7 source provenance attested against actual Git blobs

**Original historically frozen S7 source commit:** `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4` (2026-10-07). The existing `research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json` in P3 is **exactly JSON-equal** to `git show d6e0a4f:...`: immutable frozen evidence has not been rewritten.

**Original PR916 S6 fixture Git commit:** `58f94b775178b1a7fedbf086076ce7984363d9d1`. Original blob SHA256 `e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e` is the precise value pinned by frozen S7.

**Later PR #942 reconciliation commit:** `a7191edfe3f488a561d53458fe0e3698a735f4a4` (2026-10-08). Current same-path PR916 fixture SHA256 is `2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f`. Historical vs current PR916 **non-manifest payload and all non-`candidate_source_sha256` manifest fields are identical**, but the underlying file bytes are NOT. Do not substitute one for the other in the original frozen S7 snapshot.

Every one of frozen S7's **seven candidate source hashes** matches exact Git blob bytes from the historical freeze; every one of **seven current source hashes** matches its current working-tree source bytes. Exactly **three** changed after the freeze:

| Existing sector/source | Frozen schema | Current schema | Observed source diff |
|---|---|---|---|
| `canonical_bs_plan_ready_v1.py` | 2.6.0 | 2.7.0 | Adds Sonar lineage to pending plan only when `generation_source=SONAR_ACTIONABLE_CANONICAL_BRIDGE`; records `decision_authority=NONE`, `used_for_ready_decision=False` |
| `final_qualification_research_v1.py` | 1.10.0 | 1.11.0 | Adds Sonar provenance fields, `sonar_lineage_decision_authority=NONE`, `sonar_lineage_used_for_qualification=False` |
| `final_target_exit_plan_research_v1.py` | 1.4.0 | 1.5.0 | Adds Sonar provenance fields, `sonar_lineage_decision_authority=NONE`, `sonar_lineage_used_for_target_exit=False` |

The remaining four S7-pinned files hash-identically match historical source. The diff is **source-data annotation/schema change**, not evidence of a new ready/pass decision from tests. However source bytes and schema versions genuinely changed; observed replay outcome parity is **not** independent causal holdout for these differences.

S7's entire **non-manifest JSON** remains exactly equal to the frozen report. All **11/11 required causal outcomes** pass; no future outcome reads or PAPER/READY/BE/Telegram/live order mutation. **Full frozen source manifest comparison still fails**, with the precise old/current PR916 hash and three changed source paths in the diagnostic. No S7 test changed, skipped, xfailed or silenced, and **no successor V2 fixture was generated**.

Read-only machine receipt (retained on VPS): `/mnt/spot/ext/tmp/spot-live-ui-p8-s23-20261010/s23_s7_git_archival_attestation.json`.

## 3. Sonar provenance tests versus genuine independent holdout

Focused current-source S7/PR916/READY/qualification/target-exit regression selected **123 tests: 122 PASS, 1 FAIL**, and that single failure is the intentionally strict S7 historical `test_s7_ready_starvation_replay_regenerates_exactly`. Existing qualification/target-exit/READY Sonar tests explicitly verify `NONE` authority / `False` decision use. They test code contracts, not 2026-10-09 current-source holdout on unseen market events; outcome reproducibility alone is insufficient to sign off a new source hash.

**Successor V2 eligibility: NOT APPROVED.** A future version must be reviewed and authorized under the same existing S7 research/QA sector, with independent holdout, exact input cutoffs, immutable full SHA/blob and source manifest, proven no Sonar READY/target/qualification authority, matching generation/episode/timing identity, unchanged historical files, and explicit forward/rollback/release review before any change to a current-source acceptance gate. It must neither bypass the legacy S7 assertion nor synthesize natural executable READY. A new logical research subsystem/owner or unreviewed change to canonical schema is prohibited by the architectural freeze.

## 4. Stacked Draft ancestry forensic and repair

At session start Git graph showed:

- **P1 #1057 versus `main`: `main` had 17 commits absent from P1**, including Custom Plan Lane Stage V2 PR #1059. P1's merge-base with `main` was `89c1f33ddfb54557c859159d33e94d76ef935e85`. This is a **pending review/reconciliation item** before any P1→main merge, not a reason to modify main in this session.
- **P2 #1058 already inherited P1** (P1 head was an ancestor of P2).
- **P3 #1060 was missing exactly one P2 commit** (`12d715e`, 2026-10-09: 13 added lines to P2 docs only); P2 was therefore not an ancestor of P3. This is stale stacked PR ancestry, despite GitHub marking each PR Draft/mergeable.
- Isolated `git merge --no-commit --no-ff` of current P2 head into P3 yielded **0 merge conflicts, 1 changed file, 13 documentation-only additions, 0 code/test/source changes**. Preserve all production application blobs. Commit as a **non-force merge** so the exact P2 HEAD becomes a P3 ancestor. This repair does **not** reconcile P1's separate 17-commit divergence from `main` and does not approve merging the stack into `main`.

## 5. Regression and deployment boundary

- Focused P1/P2/P3/FUI/Custom Plan suite on the doc-only reconciled working tree: **234/234 PASS**.
- P8-S22 exact unmodified application/test SHA full-repo QA: **5,009 PASS / 1 FAIL / 0 ERROR**, S7 frozen exact-parity only. S23 did not rewrite any application, test, S7/PR916 fixture or research source; that exact full-suite receipt remains the base for this documentation-only merge. A fresh S23 full-suite run may be reported below if performed.

**S23 fresh full-repository pytest** on the P3 tree with P2's **documentation-only** change staged, private QA venv (pandas 3.0.6, numpy 2.5.3, pyarrow 24.0.0, httpx 0.28.1), `PAPER_TRADING=true`, `LIVE=false`, `BLOCK_LIVE_ORDER=true`:

| Test scope | Result |
|---|---|
| All `tests/`, no `--maxfail`, no test skip/xfail added | **5,009 PASS / 1 FAIL / 0 ERROR**, six environment warnings, 41 passed subtests, 78.16s |
| P1/P2/P3/FUI/Custom Plan selected suite | **234/234 PASS** |
| S7 + PR916 + canonical READY / qualification / target exit | **122 PASS / 1 FAIL**, strict S7 source hash only |
| Exact frozen Git S7 source-hash attestation | **7/7 historical + 7/7 current PASS** |
| Key P3 application/source/fixtures blobs compared with pre-merge P3 baseline | **9/9 SHA equality PASS** |

**Exact failed test:** `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly` — source hash/provenance drift, despite `outcome_payload_equal=True`. **The suite exits nonzero and cannot be called release PASS.**

Retained VPS receipts: `/mnt/spot/ext/tmp/spot-live-ui-p8-s23-20261010/s23_full_suite.log`, `s7_sonar_qa_current.log`, `s23_p1_p3_focused.log`, and `s23_s7_git_archival_attestation.json`. No full browser/UI exact-SHA production deployment acceptance was run.


Remaining blocking conditions: exact source S7 provenance/approved successor + independent holdout, natural current READY from **fresh executable quote/depth** with proper identity and geometry, independently approved final UI browser regression on exact Git SHA, P1/P2/P3 integration ancestry and reviewed merge order, and production deploy/rollback parity if explicitly approved later. No source promotion or release today.

## Change control

```text
CHANGE_ID=SPOT_V4_P8_S23_S7_PROVENANCE_P3_P2_ANCESTRY_20261010
PLAN=P8_INTEGRATION_QA_NO_PRODUCTION_CUTOVER
SECTOR_OWNER=EXISTING_S7_RESEARCH_QA_AND_STACKED_UI_PR_INTEGRATION
CHANGE_TYPE=APPROVED_SCOPE_DOCUMENTATION_RECONCILIATION_AND_PROVENANCE_AUDIT
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=P2_RELEASE_DOC_INHERITED_IN_P3,S23_RELEASE_DOC
INDIRECTLY_AFFECTED=P8_STACK_ANCESTRY_AND_S7_RELEASE_GATE_STATUS_ONLY
EXPLICITLY_UNCHANGED=BS_READY,BE,TELEGRAM,PAPER_RUNTIME,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,APPLICATION_CODE,TEST_SOURCE,S7_PR916_FROZEN_FIXTURES
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=GIT_ARCHIVED_S7_7_OF_7_HASHES_AND_CURRENT_SOURCE_7_OF_7_HASHES_VERIFIED
HOLDOUT=NOT_COMPLETED
FORWARD_VALIDATION=NOT_COMPLETED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=a5a4bf5e0380d97d9380fd631a8ab7ca597519d8
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: HISTORICAL_S7_PROVENANCE_CONFIRMED; P2→P3_DOC_ONLY_MERGE; NO_S7_GATE_WAIVER; P8_NOT_APPROVED_FOR_RELEASE.**
