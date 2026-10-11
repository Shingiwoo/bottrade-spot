# S8 Frozen S7 — historical source manifest reconciliation (2026-10-11)

**Change type:** strictly bounded regression-gate repair in existing BS test owner. **No runtime production changes.**

## Goal lock

- **Actual issue:** immutable Session-7 replay generator hashes current candidate code, but its historical fixture stores source hashes frozen at Git commit `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4`. After merged S8 #988 `be283fa96341a3cee5fc2bfcd6877699e547f0b3`, direct dictionary equality fails in only `source_manifest`. Baseline: **40 PASS / 1 FAIL**.
- **Desired outcome:** preserve historical fixture and all decision controls; reject unknown source changes; pass a *release-specific* strict source lineage attestation for exactly the reviewed S8 candidate.
- **Allowed scope:** `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py` and this incident documentation.
- **Non-goals:** rewrite frozen fixtures, regenerate historical events, alter READY/PAPER/strategy logic or systemd, edit root trusted release or venv, promote S8, relax a trading blocker or introduce new scheduler.
- **Definition of done:** Git historical byte provenance + current root candidate byte hash evidence, test with frozen fixture untouched, negative tamper tests, targeted regression, Git document and PR; root activation explicitly excluded.
- **Rollback:** revert this test-only commit. No runtime rollback necessary.

## Historical provenance (GitHub source verified against exact SHA256)

Frozen at `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4`; candidate at merged `be283fa96341a3cee5fc2bfcd6877699e547f0b3`.

| Path | Historical SHA256 | Candidate SHA256 |
| --- | --- | --- |
| `final_qualification_research_v1.py` | `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e` | `8f1e357676458d9e2c48fc1496492374465466fa0488d1d01f19cb1d7e00cb0a` |
| `final_target_exit_plan_research_v1.py` | `8416fb4dcb7af0f0088fefa702a913eb35d409a1bb2492b534c3c4f72fd7fa8b` | `64cacc9d75c02bff2765a41bd6242969ecda90cc630d70720f0f48af85eee5be` |
| `canonical_bs_plan_ready_v1.py` | `b2b0ae571edc776a7935467b91f6f0618ef9ba2d8ce7c3b61935d64332472bdf` | `faebfaf4b8a35787441181a3a14f0fb360b83dcd620a0143fa6bff3430e78938` |
| `research/fixtures/spot_v4_pr916_s6_causal_replay_v1.json` | `e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e` | `2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f` |

**Frozen Session-7 artifact** `research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json` SHA256 `006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb` matched both historical Git content and installed current code. **The original S7 fixture is not modified.** The original PR916 historical bytes are recoverable at the historical Git commit; its candidate copy had changed metadata before this repair.

Review found Qualification schema **1.10.0 → 1.11.0**, Target/Exit **1.4.0 → 1.5.0**, and Canonical READY **2.6.0 → 2.7.0**. These are real source revisions, **not** proof that every new trading path is behavior-equivalent. Only the replayed S7 decision payload is shown identical.

S7 source/s9 frozen input hashes were unchanged. The replay current-vs-frozen dictionary differs at **`source_manifest` only**; all **11/11 required replay outcomes** remain true, with the same six historical controls (ATOM, NOM, PHA, RLC, ALICE, LSK) and zero future leakage.

## Repair: two explicitly distinct, strict contracts

1. **Historical replay is frozen:** the historical S7 fixture's full byte SHA is pinned. Every non-manifest output from `build_report()` must exactly equal the frozen replay's corresponding output. Thus READY/WAIT, lineage, outcomes and safety flags have no comparison exemption.
2. **Candidate-source integrity is release-specific:** the source manifest's unchanged paths/hashes must equal the historical values; the three approved source revisions must match *both exact historical and exact S8 candidate SHA256 values*. The historical PR916 fixture SHA and current PR916 candidate SHA must match the separately reviewed pinned pair. All candidate source files and the current PR916 fixture must match their actual filesystem bytes. No wildcard acceptance.

**Negative controls:** a modified Canonical READY candidate hash or a modified historical PR916 frozen hash raises an assertion. Future changes to any of the four revised sources or to the frozen S7 fixture require fresh explicit review; this change does not create a general allowance to ignore manifest drift.

**No changes made** to `research/spot_v4_ready_starvation_s7_causal_replay_v1.py` or to any frozen research JSON, runtime module, systemd service, root release or trading policy.

## Tests and baseline isolation

QA-only isolated copy (not root production):
`/mnt/spot/ext/tmp/spot-s8-s7-manifest-reconcile-20261011/app` from exact root-owned S8 release `be283fa...`, with **only the single S7 test file patched**.

- Patched test SHA256: `8992b86cb042bfd5e0354d5aa2a117348fa4b0175240f5e4584bfeec7c8d1172`.
- S7 + PR916 replay + Sonar generation request: **29 PASS**, 0 FAIL.
- Expanded nine-suite cross-contract regression: **189 PASS / 1 FAIL**. The remaining failure `test_phase6_scheduler_hook_uses_existing_runner_and_isolated_state_root` expects an obsolete scheduler source-path string.
- Independent pristine production-source baseline rerun of **both** the original S7 exact comparison and this Phase-6 scheduler test: **2 FAIL**; the Phase-6 failure reproduces in the unpatched source and is not caused by this S7 repair.
- Quarantined/immutable root source never modified. Existing G2 trusted venv was only used as the QA test interpreter; service declarations remain legacy and S8 opt-in remains OFF.

The Phase-6 scheduler assertion is **separate baseline debt**, not repaired or waived here. Do not claim an all-green broad suite.

## Acceptance and pending gates

**S7-specific verdict, PR #1071 merged at `c87a4c0810f61f1667aac544f607215c39df0404`:** `PASS_S7_HISTORICAL_PAYLOAD_AND_EXACT_RELEASE_LINEAGE_QA`. The original direct equality test is replaced by two stricter version-aware assertions; it is **not** acceptable to claim that current source bytes equal the old frozen source bytes.

**Not done:** merged-source acceptance/cutover preflight, UID980 G3 ACL, natural Micro→FAST evidence, effective PAPER/LIVE declaration attestation, and S8 PAPER opt-in. No BE/LIVE/order mutation. **S8 cutover still NO-GO.**

When validating the root-owned `be283fa...` candidate in future, run this reviewed test in an isolated QA source copy matching exact code bytes, not by modifying the root-owned immutable release. Preserve the original historical fixture and its hash.

## GitHub CI / merge boundary

PR #1071's GitHub workflow runs on the test-and-doc branch reported **failure without any executed steps**:

- Canonical Governance: run `38097552973`, job `114346503477`, steps **0**.
- Documentation Sync: run `38097552972`, job `114346503893`, steps **0**.

Job-log download returned `BlobNotFound`. This is not evidence of a code/test failure or success; paid-hosted CI was **not available as a validating signal**. Do not report these GitHub workflow runs as PASS. The reproducible local isolated QA results above remain the applicable evidence, and canonical governance/docs checks require independent local execution if a subsequent release gate specifically demands them.

**Review boundary:** historical fixture remains immutable, source S8 original root release remains byte-pinned at `be283fa...`; this test-only commit is not an S8 production deployment. Preserve all remaining cutover preflight gates.

## Postmerge verified closeout

PR [#1071](https://github.com/Shingiwoo/bottrade-spot/pull/1071) merged as `c87a4c0810f61f1667aac544f607215c39df0404` (test and documentation only). Independent Git main verification confirmed the new test's Git blob `f95e204d1fe9074c1d97e8a082a497fffe5503b5` is identical to the validated QA test source; historical S7 fixture's Git blob remained `ba7af0a1893e896afe6ae28d1aa8643490bb040d` (the frozen SHA256 remained `006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb`).

**Closure boundary:** `DONE_S7_TEST_RECONCILIATION_MERGED_QA_PASS`. The old test file within immutable root release `be283fa...` was intentionally **not** changed: any future cutover preflight must use the reviewed new Git test against an exact root release code-copy, with both source manifests pinned. An unmodified direct historical-vs-current hash comparison in the old root test remains expected to fail and must not be called PASS.

Existing unrelated Phase-6 legacy scheduler-string test remains baseline failing. GitHub workflow runners provided no executable steps and are not counted as green CI. G3 UID980 ACL, Micro→FAST natural continuity, root PAPER/LIVE attestation, rollback-aware cutover preflight and S8 activation remain pending. No production service, PAPER/READY or BE/LIVE mutation was performed here.
