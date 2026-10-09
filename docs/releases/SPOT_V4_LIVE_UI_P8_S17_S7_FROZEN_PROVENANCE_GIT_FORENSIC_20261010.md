# BOTTRADE-SPOT — P8-S17 Frozen READY Starvation S7 Provenance Forensic

Date: 2026-10-10 WIB. Repair session bounded to 20 minutes.

**Disposition: GIT-LINEAGE ROOT CAUSE PROVED; HISTORICAL FROZEN EXACT GATE STILL FAILS (INTENTIONAL); P8 RELEASE BLOCKED; NO PRODUCTION DEPLOY.**

## Scope, owner and baseline

- Existing owner: `research/spot_v4_ready_starvation_s7_causal_replay_v1.py` and its existing deterministic pytest. This is **forensic QA only**, not a new research pipeline or trading authority. Review conforms to `docs/canonical/CHANGE_CONTROL.md` and `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`.
- Draft PR #1060 checkout starts at `ce30670d88ea5054d6f523e444f551baaff8319f`; main observed `1b589bf4b06f613958e9875bc47627138b9cc4e6`. P1 #1057/P2 #1058/P3 #1060 remain Draft. No production runtime, code, fixture or trading decision has been changed.
- Prior P8-S16: 60-file selected Web/Candidate/Focused/READY/Custom/PAPER suite **500 PASS, 1 FAIL**, specifically the S7 exact replay. Previous S7 frozen document `docs/releases/SPOT_V4_READY_STARVATION_S7_CAUSAL_REPLAY_20261007.md` explicitly requires preserving prior evidence and notes the earlier #916 source-hash drift; it did not authorize overwriting frozen fixtures.

## Immutable Git history establishes the cause

Full git SHA refs (all verified from repository history):

- Original PR916 S6 replay fixture: `58f94b775178b1a7fedbf086076ce7984363d9d1` (2026-10-07). SHA256 of `research/fixtures/spot_v4_pr916_s6_causal_replay_v1.json`: **`e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e`**.
- S7 freeze commit: `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4` (2026-10-07). Its `research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json` correctly pinned that **exact** PR916 hash. Every one of its **seven** pinned candidate-source SHA256 hashes was verified against source bytes at the S7 freeze commit.
- PR #942 bridge reconciliation commit: `a7191edfe3f488a561d53458fe0e3698a735f4a4` (2026-10-08), titled `reconcile PR #942 S1-S7 onto latest main`. Its diff touched **only two `candidate_source_sha256` strings** in the existing PR916 replay fixture: `canonical_bs_plan_ready_v1.py` and `final_target_exit_plan_research_v1.py`. The rest of the PR916 JSON, including all outcome/control fields and all other manifest fields, is byte-equivalent after JSON decoding. Resulting file SHA256: **`2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f`**.
- At latest Draft P3, **three of the seven** S7 source files have changed since freeze: `canonical_bs_plan_ready_v1.py` (schema 2.6.0 → 2.7.0, adds Sonar-lineage annotation), `final_qualification_research_v1.py` (schema 1.10.0 → 1.11.0, adds Sonar provenance), `final_target_exit_plan_research_v1.py` (schema 1.4.0 → 1.5.0, adds Sonar provenance). Four other frozen sources still hash-identically match. These are real source modifications; a source-manifest mismatch must never be called universally safe merely because frozen outcomes match.
- Generated current manifest uses **correct hashes for all seven current source files**, and correctly hashes the modified PR916 JSON. The *S7 frozen* manifest remains anchored to the correct 2026-10-07 file. Neither manifest is fabricated; the two reflect different historical points.

Git URLs: [S7 freeze](https://github.com/Shingiwoo/bottrade-spot/commit/d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4), [PR916 original](https://github.com/Shingiwoo/bottrade-spot/commit/58f94b775178b1a7fedbf086076ce7984363d9d1), [PR942 reconciliation](https://github.com/Shingiwoo/bottrade-spot/commit/a7191edfe3f488a561d53458fe0e3698a735f4a4).

## Independent read-only replay evidence

| Test | Result | Meaning |
|---|---|---|
| Exact historical S7 checkout at `d6e0a4f`: S7 pytest | **5/5 PASS** | Historical frozen outcome + historical source provenance genuinely reproduce |
| Same historical S7 checkout: PR916 S6 pytest | **10 PASS, 1 FAIL** | Expected legacy source SHA drift already described in the 2026-10-07 S7 release; not newly attributed to current P3 |
| Current P3: PR916 S6 pytest | **11/11 PASS** | Updated PR916 fixture/source manifest is internally consistent |
| Current P3: S7 pytest after S17 diagnostic patch | **6 PASS, 1 FAIL** | Exact frozen gate remains blocked, but independent semantic and live SHA tests pass |
| Generated S7 vs frozen S7, excluding **only** `source_manifest` | **EXACT PARITY** | All 11 `required_outcomes` PASS, same lineage/WAIT/PASS/future-leak control payload |
| Original PR916 vs current PR916, excluding **only** `candidate_source_sha256` | **EXACT PARITY** | Outcome payload and all remaining manifest fields unchanged |
| Frozen S7 seven original source hashes vs `git show d6e0a4f:path` | **7/7 PASS** | Historical source provenance authenticated |
| Current S7 seven dynamic hashes vs current file bytes | **7/7 PASS** | Present source provenance authenticated |
| S7 complete frozen report comparison | **FAIL — expected blocker** | Source SHA provenance drift has not been approved as a new frozen evidence version |

QA-only machine-readable receipt and logs (on VPS): `/mnt/spot/ext/tmp/spot-live-ui-p8-s17-20261010/s17_archival_provenance_receipt.json`, `historical_s7_pytest.log`, `current_s7_diagnostic_tests.log`, `pr916_repo.log` and `pr916_historical-s7.log`. QA dependencies are isolated; no production Python environment changed.

## What changed in tests — no waiver or weakened gate

Modified **only** `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py`:

1. `test_s7_ready_starvation_replay_regenerates_exactly` retains the same **strict whole-dict assertion**. On failure it now reports `outcome_payload_equal`, both PR916 hashes and the exact three changed source paths, instead of an opaque nested dict diff. Its result remains FAIL.
2. Added `test_s7_causal_outcomes_remain_identical_separately_from_provenance`, to independently verify all *non-manifest* replay payload values against immutable frozen S7. **This passing test cannot override the stricter assertion.**
3. Added `test_s7_dynamic_source_hashes_are_exact_and_other_manifest_fields_unchanged`, verifying every current file's SHA256, current PR916 fixture SHA256 and unchanged non-hash manifest fields against frozen S7. **This passing test cannot approve source changes or rewrite old evidence.**

No test deleted, skipped, marked xfail, or converted to a warning. No frozen JSON changed, no canonical rule or generation/provenance authority modified. No new autonomous service/program. There is no claim that semantic trading equivalence has been proven across the live system.

## S17 regression receipt (selected, not full repository)

- 60-file extended Web/Candidate/Focused/READY/Custom/PAPER suite: **502 PASS, 1 FAIL**, failed item only the strict S7 frozen equality. Previous S16 had 500 PASS + 1 FAIL; two new positive provenance assertions account for the two additional passing tests.
- P1/P2/P3/FUI/Custom Plan focused suite: **234/234 PASS**.
- Node JS syntax (`app.js`/`candidate-workspace.js`), Python web/reconciliation/tracker compile and Git whitespace: PASS. **0 application code changes.**
- Full 696-file project regression still NOT COMPLETE. Natural READY quote/freshness/depth acceptance and the Web-only approved exact-SHA production cutover remain pending.

## Recommendation / non-waivable follow-up

**Keep old S7 + PR916 frozen fixtures untouched.** If a current-source acceptance replay is necessary, create a separately identified, explicitly reviewed **successor immutable artifact** for the already existing S7 research component after source/decision review and holdout. It must preserve historical files, record exact version/source hash, use independent holdout and verify no authority creep from Sonar annotation to BS READY or BE execution. Do **not** amend the frozen snapshot under its original version or edit the tests to claim a pass. This audit is not approval to promote any trading policy. Next session can investigate broader repository regressions and approval prerequisites, while this S7 exact gate remains BLOCKED.

## Change control

```text
CHANGE_ID=SPOT_V4_P8_S17_S7_FROZEN_PROVENANCE_GIT_FORENSIC_20261010
SECTOR_OWNER=EXISTING_S7_RESEARCH_REPLAY_QA
CHANGE_TYPE=PATCH_TEST_DIAGNOSTICS_AND_INDEPENDENT_FORENSIC_ASSERTIONS
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=S7_EXISTING_REPLAY_TEST,RELEASE_DOC
INDIRECTLY_AFFECTED=P8_RELEASE_GATE_STATUS_ONLY
EXPLICITLY_UNCHANGED=BS_READY,PAPER_RUNTIME,BE,TELEGRAM,LIVE_ORDER,STRATEGY,PROFILE,SCHEDULERS,S7_FROZEN_JSON,PR916_FROZEN_JSON
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=HISTORICAL_GIT_SHA_AND_TWO_ARCHIVED_REPLAY_GENERATIONS_VERIFIED
HOLDOUT=NO_NEW_HOLDOUT
FORWARD_VALIDATION=NO_NEW_FORWARD_VALIDATION
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=ce30670d88ea5054d6f523e444f551baaff8319f
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: ROOT_CAUSE_CONFIRMED; FROZEN_S7_EXACT_REPLAY_BLOCKER_RETAINED; P8_RELEASE_NOT_APPROVED.**
