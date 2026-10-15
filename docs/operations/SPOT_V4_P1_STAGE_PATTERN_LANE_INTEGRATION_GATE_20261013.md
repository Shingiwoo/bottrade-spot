# BOTTRADE-SPOT P1 Stage / Pattern / Lane — current source integration gate

**Date:** 2026-10-13 WIB  
**Owner:** existing BS Opportunity/Generation, native HTF Structure, Parent Thesis, Lane Evidence. No new scheduler or independent READY owner.  
**Program:** Library `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13.md` P1.1–P1.4.  
**Source PR:** [#1153](https://github.com/Shingiwoo/bottrade-spot/pull/1153), synchronized by merging exact `main=816c680c107187021309bcfb4d17e75c9c2c9ba5` into PR head on 2026-10-13; merge commit `917c32f2e448f6dc9192a1755ba5add3a9314c64`, then P1 contract test added on top. **All work source-only.**

## P1.1 Eight Stage

Existing `screener_v33/spot_v4/unified_opportunity_v1.py` owns the *observational* Stage lifecycle. Exact eight legal Stage values:

`PRE_GAINER, EARLY_IGNITION, ACTIVE_MOVER, HEALTHY_PULLBACK, SECOND_LEG_REACCELERATION, POST_EXPANSION, POST_EXPANSION_REJECTION, FAILED_IGNITION`.

New evidence from 2026-10-13 integration review: existing dedicated positive and negative fixture tests cover Stage transition/failed ignition, pullback→second leg, post-expansion rejection, closed-bar as-of, partial T1 and persistent provenance. No mandatory linear progression and no fabricated Generation. Existing Opportunity owner script publishes append-only `stage_provenance_receipts.jsonl` (lock/idempotent) and overwritten **cycle diagnostics** for observers; the ledger is **not** a canonical READY writer.

**Actual natural evidence LIMITATION:** only 5 older hash-valid Stage WATCH receipts, all PRE_GAINER, were reported in earlier source diagnosis. The four-coin post-T0 replay report `docs/operations/data/CHAT_C_L3_POST_T0_EXISTING_REPLAY_RECEIPT_20261011.json` explicitly states `natural_confirmed_stage_transitions=0` and `stage_carryover_authorized=false`; T1 coverage receipt lacks complete ordered owner events. Therefore do not invent first pump→pullback→second leg from those archival events or present them as today's live Stage. P1 natural Stage transition = **RUNTIME_TRANSITION_UNOBSERVED** pending a fresh approved integrated immutable release and real closed-bar natural owner cycle (or governance-approved equivalent full as-of replay).

## P1.2 Fourteen geometry Pattern

Implementation in existing `screener_v33/smc.py` includes **8 detector families, 14 labels**:
- Double reversal: DOUBLE_BOTTOM / DOUBLE_TOP
- Head/shoulders: INVERSE_HEAD_AND_SHOULDERS / HEAD_AND_SHOULDERS
- Wedge: FALLING_WEDGE / RISING_WEDGE
- Flag: BULLISH_FLAG / BEARISH_FLAG
- Triangle: ASCENDING_TRIANGLE / DESCENDING_TRIANGLE
- Cup: CUP_AND_HANDLE
- Pennant: BEARISH_PENNANT
- Symmetric consolidation: SYMMETRICAL_TRIANGLE / SYMMETRICAL_PENNANT.

Tests `test_smc_*_l*.py` cover label-specific causal swing geometry, breakout/failure and missing sources. New `tests/test_spot_v4_p1_eight_stage_fourteen_pattern_three_lane_contract_20261013.py` fixes 14-label vocabulary, each of **5 TFs (5m/15m/1h/4h/1d)** with empty closed-bar source → `UNAVAILABLE`, correct direction, `decision_authority=NONE`, no READY/PAPER/BE/LIVE. (New contract tests 74 PASS.)

Existing detector projection explicitly supports `FORMING / CONFIRMED / FAILED / UNAVAILABLE`. Master plan also names `CONFIRMING` and `INVALIDATED` as possible presentation states; no causal transitions for those two additional distinct states have been demonstrated by this implementation. **Do not claim six-state status lifecycle complete or synthesize missing statuses**. Review semantic requirements in the separate P2 UI read-model phase without changing Stage/Pattern authority. Bearish patterns are WATCH/risk only for Spot, never automatic SHORT.

## P1.3 Three WATCH Lane, one existing canonical owner

Existing `lane_parent_thesis_lifecycle_v1.py` exposes exactly:
- FAST pattern source `15m/1h` (5m execution precision remains downstream);
- MEDIUM pattern source `4h/1h` (15m child);
- SWING pattern source `1d/4h` (1h trigger, 15m optional only with valid source).

Native pattern watch requires exact Opportunity/Market Context/episode/source-as-of and same-generation when supplied. Missing 15m remains `PARTIAL`, not borrowed from 1h. Negative tests cover stale, identity mismatch, cross-lane attestation, independent parent/child thesis, no forced owner and no READY mutation. A Lane WATCH hypothesis does not constitute `canonical_lane`; canonical adoption remains under `SECTOR_REGISTRY.md` and Phase6 exact identity gates.

## P1.4 QA / Git governance and release HOLD

Source head after P0-main sync and 74-test contract addition:
`0d8039622511038dd5b9c0298fd5beb35dc67d20`.
On that exact SHA, isolated VPS nonroot Git checkout with existing immutable release Python:
**1069 selected pytest PASS, 11 warnings** — encompassing P1 stages/patterns/lane, P0 Phase6/7/8, S8 UDS/credentials/hotpath/rollback, and 74 new contract tests.
Additionally 642 targeted Stage/Pattern/Lane tests passed before main sync and 771 selected tests passed on the merge-simulated main integration.

**Known expected immutable gate blocker:** root-staging test
`tests/ops/test_spot_v4_s8_phase78_stage_operator_v1.py::S8StageSafety::test_exact_delta_only_allowlist` is **FAIL** on the integrated feature branch even with full Git history: that once-only Phase78 operator pins a previous exact base/delta and correctly rejects extra new P1 source files. Do not widen allowed changes or replay the consumed operator; create a NEW independently reviewed integrated P1 immutable release staging manifest/operator at the future exact merged commit SHA, plus root proof. This is a BLOCKER for production S8 deploy and final P1 runtime acceptance, **not** a new product code regression.

Not claimed here: P1 FULL PASS, operator reviewer attestation, actual Stage transition after PRE_GAINER, 14 current per-coin pattern packet, live three-Lane owner evidence, canonical promotion, PAPER, Telegram, BE or LIVE cutover. Existing S8 candidate services remain inactive, original legacy timers active. No market API calls, database mutation or secret export in this review.

### Decision

**P1_SOURCE_TESTS_PASS / P1_GIT_BRANCH_SYNCHRONIZED / P1_RELEASE_MANIFEST_MISSING / P1_RUNTIME_TRANSITION_UNOBSERVED / P1_FINAL_ACCEPTANCE_HOLD**.

Required next gates: (1) independent code review current PR exact head, new integrated SHA manifest and security/provenance compatibility gate; (2) inert root staging with byte parity; (3) bounded BS-only natural Stage source cycle and owner receipts; (4) verify 8-stage current transitions if present, exact 14-geometry as-of snapshots and one-watch Lane owner before P1 runtime PASS. If market does not produce any valid Stage transition, report `RUNTIME_TRANSITION_UNOBSERVED` and do not counterfeit data or enter P2 live-source acceptance.

## P1.4 follow-up — new separate immutable operator source

The original Phase78 once-only release and natural operator remains CONSUMED.
Instead, a **distinct new inert staging operator** was added at
`scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py`.
It pins the exact P0 main `816c680c…`, previous trusted S8 release
`0e90dfb0…`, 45-file candidate allowlist, 2925 exact Git-tree entries,
and merged-main-only source identity; Draft PR source is explicitly denied.

The associated `tests/ops/test_spot_v4_s8_p1_immutable_stage_inert_20261013.py`
contains 19 nonroot/identity/security/immutability negative checks.
More detailed source and conditional root command:
`docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`.

This is not P1 runtime admission: root inert staging has **not** run, the PR
is still Draft, independent code review is pending, no natural Stage cycle
has executed, and no 14-per-coin Pattern or real Lane owner was attested.
No component mutates READY, PAPER, Telegram, BE, LIVE or systemd.


### P1.4 source checkpoint 2026-10-13

New inert root stage requires exact live GitHub main (not just local origin/main), fixed reviewed delta and trusted immutable release. 21 safety tests PASS and 275 S8/P1 targeted tests PASS; root not run. See docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md. PR remains Draft and no natural Stage transition is claimed.

### 2026-10-13 — P1.4 Social Radar main sync

Source branch was merged from `main=aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` (PR #1182 Social Radar). No conflict; all five Social Radar Git blob IDs remain identical to `main`, with **zero** Social Radar files changed relative to that base. PR #1153 still changes exactly **45 paths**, while its full Git tree increases **2925 → 2930**. No Social Radar ownership or research promotion was introduced by P1.

The new inert operator pins updated BASE_MAIN and 2930 exact regular blobs, and verifies all five Social Radar reviewed blob IDs in addition to the ten original S8 security pins. Additional tests cover stage receipt child upstream skip, success with bounded `timeout=55`, fail-closed timeout; protected UDS/credential existing tests remain mandatory. For a future natural BS-only run, use a newly reviewed, separately bounded one-shot operator with exact staged SHA, socket isolation, Stage ledger provenance, and scoped rollback, **never** the consumed Phase78 operator. The complete specification and STOP conditions are in `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`.

**P1.4 continues on HOLD** until independent PR approval, merged SHA, root inert staging and real BS-only natural receipt. No PAPER/BE/LIVE/Telegram or READY change.

### 2026-10-13 12:34 WIB — source QA and PR review state

P1 branch synced with Social Radar main `aaa0fb2b…`, full tree 2930, 45-file P1 delta unchanged; source exact `9c7bca850d9e3d103c37ffc60116ad11f3adcfd1` tested: 1112 pytest PASS, 11 warnings, governance/documentation sync PASS. PR #1153 moved Ready for Review, **independent approval outstanding**, no merge, root stage or actual natural Stage. Separate BS-only natural acceptance specification is in P1 inert release runbook. Runtime remains HOLD.

### P1.1 source review correction — Stage cannot progress across natural snapshot IDs yet

New issue found on current PR source: `_snapshot_id(opportunity_id, observed_at)` changes whenever the market snapshot timestamp changes; the existing Stage owner writer, Stage builder and Stage replay require exact unchanged Market Context ID for its previous Stage. A later 1H-close paired-source test confirms `EPISODE_OR_SNAPSHOT_ROTATED_NO_CARRYOVER`. This protects against stale Stage but prevents the P1 requested natural PRE_GAINER→EARLY_IGNITION and later movements across distinct native cycles. **Do not attribute zero transitions merely to market activity.** This must be fixed through a separately reviewed versioned, exact-episode + Generation + prior-receipt cryptographic continuity contract, not by deleting the identity gate or auto-copying old Stage. Precise approach and go/no-go described in `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`. P1 source labels/fixtures pass; natural Stage transition gate remains BLOCKED. No root staging or cutover authorized.

## 2026-10-15 — latest main reconciled (R2 source-only)

- Git main now `e3ce7ba82ce2d45f2eef1ad58eed65fff244af79`, including operational R1 Web PR #1202 and the single-owner release policy **for R1 only**. Those main files are **not** part of P1 change scope. PR #1204 signed same-episode Stage rotation fix was merged into PR #1153 before the main sync. Historical prior baseline `aaa0fb2b…`, 45 delta, 2930 tree descriptions above refer exclusively to 2026-10-13 checkpoints; **do not stage using those older identifiers**.
- The existing inert S8 P1 operator now explicitly pins new baseline main `e3ce7ba82ce2d45f2eef1ad58eed65fff244af79`, exactly **46 remaining changed paths** (including the 2026-10-15 causal Stage receipt runbook), and **2933 regular Git blobs**. Old trusted baseline `0e90df…` keeps **2888** blobs; ten high-risk S8 source Git blobs and five Social Radar blobs remain pinned to their trusted hashes. Test failure on the old 45/2930 manifest was expected and corrected by an exact re-attestation, **not by disabling the gate**.
- No code merged to production S8; root inert staging must operate on a future exact **merged main** Git commit with clean source, verified hash and the unchanged S8/PAPER/Broker pointers, active original timers, disabled candidate services and explicit rollback. The existing S8 candidate Stage root remains inactive. For full UI goal, Stage/Pattern read model needs current as-of closed-bar proof, zero fabricated BUY/READY, and a new bounded BS-only natural acceptance.
