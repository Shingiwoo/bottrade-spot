# S8 frozen S7 lineage reconciliation — exact-source hash review, 2026-10-12

**Status: source-only test governance repair; immutable historical S7 evidence unchanged; no S8 release/service activation.**

## Why this work was required

A comprehensive current S8 candidate dry-run after PR #1134 yielded **459 PASS, 1 FAIL, 16 subtests PASS**. The sole failed test was `test_s7_ready_starvation_replay_regenerates_exactly_with_reviewed_release_lineage`. The same failure was **reproduced on pre-PR #1134 main 475ec18b**, proving that this is not caused by the new Telegram notifier code. The frozen historical fixture itself, its required outcome truth and its source hash were intact. The failure came from the too-old, exact reviewed source-hash allowlist in the test.

No READY, WAIT, causal replay, signal ledger, Telegram data or production service was mutated. No frozen fixture or original historical sample was edited.

## Review and exact provenance

S7 historical fixture SHA256 remained:
`006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb`.

The following are **exact historical-to-current SHA256 pairs**, not regular expressions, broad allow rules, or unchecked exceptions:

| Source | Frozen source SHA256 | Reviewed current SHA256 | Evidence |
|---|---|---|---|
| `screener_v33/spot_v4/lane_entry_timing_v1.py` | `755641523b4104b7e9cb174133b32dea5fd04ac96c3ea6eee5aef55b79ff2ad3` | `bdc6bec5ccec0fb375a025be19b2b18619ade168ee38aa17031a9a38e8e14fa1` | STRK 5M/15M cutoff and immutable ingress provenance work `ef5d5d72`; current source hash already identical in trusted installed 044de and pre-PR current main |
| `screener_v33/spot_v4/final_qualification_evidence_v1.py` | `c23097729ab63c77ffbc73c5f9114d38ec55a3ded30cccac62fe1bfbe94449b0` | `f135c4db1d4997ee2a78380e342e3c9756eb4d94d48982affeffc1a8bc1060ff` | Contradictory FAST_STRENGTH_ONLY source-class fail closed `7ebbd23c` and frozen MEDIUM/SWING as-of reasons `aa234cf7`; same hash in installed 044de and pre-PR main |
| `screener_v33/spot_v4/final_qualification_research_v1.py` | `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e` | `61f363e05155c958bf5ae020eedc3e0b936236a03eeaff620e6754af5f2420f5` | The older `be283` / `db637` root source hash was `8f1e3576...`; current source changed before trusted installed `044de` and was already `61f363...` in that exact root release and pre-PR main |

Original three separately reviewed source revisions `canonical_bs_plan_ready_v1.py`, `final_target_exit_plan_research_v1.py` and `final_qualification_research_v1.py` remain exact-hash checked; only the current final research source hash required updating from the earlier candidate revision. The two missing source entries above were added as exact pairs. No unknown source drift is now silently tolerated.

## Negative controls and scope

- Test `_assert_reviewed_manifest_lineage` still requires the **exact set of changed source paths**. Existing unreviewed-source and tampered-historical-hash controls stay intact.
- New parameterized negative tests deliberately alter each newly pinned source hash, requiring hard failure. Positive test verifies exact frozen/current pair and current Git file bytes for each reviewed source.
- Original S7 fixture contents are not rewritten, re-generated, or shortened.
- The production broker/trading/WAIT/READY settings and all runtime services/timers are untouched.

## Reproducible QA

Exact isolated Git detached worktree, using the pre-existing trusted `044de...` interpreter only as a test runner (NOT deploying these source bytes into the root release):

- **30** S7/S8 test files: **465 passed; 16 subtests passed; 0 failed** (the former 459+1 failure is now resolved).
- Do not misrepresent this as a real S8 natural actionable request→Generation→READY→PAPER acceptance or proof of OS network/order isolation.
- Candidate Telegram notifier implementation from PR #1134 remains source-only; root release `044de...` remains inert; P0.12B root backup/restore PASS remains valid and unchanged.

## Status / operational boundary

The previously generated UID994 staging packet pinned to **3dd52b9e...** is **SUPERSEDED for any root execution** because its source does not include this S7 test-lineage fix. A new exact merged Git SHA/tree/archive and a new corresponding operator-only source/venv stage must be generated *after* this PR merges, with actual hash verification. Never silently substitute the original packet or overwrite the installed immutable 044de root release.

**S7_LINEAGE_EXACT_HASH_ACCEPTANCE=PASS; FROZEN_FIXTURE_MUTATION=NO; REGRESSION_465_PLUS_16_SUBTESTS_PASS; S8_PAPER_CUTOVER=NO_GO; BINANCE_LIVE=UNCHANGED.**
