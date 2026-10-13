# BOTTRADE-SPOT P0 — Exact-cohort S8 Phase4–8 forensic gate

> **FINAL P0 UPDATE (2026-10-13):** Two SHA-pinned root-only reads have been completed and matched the 67-cohort. The second read proves all 11 zero-match cases have frozen T0 **threshold failures, not missing feature values or FAST ingress suppression**; the twelfth case has the exact 15M reset guard fail-closed. New Phase6→7→8 chained positive/negative fixtures are documented in [SPOT_V4_P0_PHASE4_TO_PHASE8_67_COHORT_CAUSAL_ACCEPTANCE_20261013.md](SPOT_V4_P0_PHASE4_TO_PHASE8_67_COHORT_CAUSAL_ACCEPTANCE_20261013.md). **P0 acceptance is completed at the source/frozen-cohort level; no runtime cutover or UI promise. Historical P0 root instructions below are archival; do not re-run them solely for P0.**

**Date:** 13 October 2026 (WIB)  
**State:** P0_SOURCE_AND_FROZEN_COHORT_PASS / NO_DEPLOY / NO_TRADE_CHANGE  
**Sector:** existing Unified BS (research forensic only; no new owner, scanner, scheduler, READY writer or endpoint).  
**Master control:** Library `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13.md`, P0.1–P0.4.  
**SOP:** Library `SOP-ANALISIS-CRYPTO-v2.1.md` canonical; V2.2 timing advisory is experimental, never BUY.

## Verified P0.1 source inventory

- Exact refreshed main at session start:
  `63c7fbcaac9aab71374ed24b027a729e0c70922c`.
- PR [#1153](https://github.com/Shingiwoo/bottrade-spot/pull/1153):
  `integration/chatc-l3l4-s8-source-20261012`, HEAD
  `26e1956cbf2fe194da6667ac3a345318103d8535`;
  **Draft, 40 files, 8 commits ahead / 0 behind current main, mergeable,
  no submitted review**. Source has additive SMC/Stage/Lane changes and modifies
  existing Unified BS runner; its reported QA is source-only. **Not merged**.
- PR [#1168](https://github.com/Shingiwoo/bottrade-spot/pull/1168):
  `fix/ui-three-point-lifecycle-truth-20261012`, HEAD
  `f3bd1c37e753179a407397927a68968013646e55`;
  **Draft, 5 files, 9 ahead / 71 behind current main, unmergeable,
  no submitted review**. This is P3 source and should not be rebased or
  merged as a shortcut before P0/P1/P2 gates.
- The two PR diffs overlap **only `CHANGELOG.md`**.
  #1153 materially edits `scripts/spot_v4_strategy_matrix_shadow_v1.py`
  and existing SMC/Stage/Lane sectors; #1168 edits UI JS/tests/README.
  There is **no code-path overlap between these two diffs**, but
  #1153's operational changes still require a NEW immutable release
  manifest, trusted review and new natural acceptance. Consumed S8
  Phase78 operators may not be widened/reused.
- Frozen authority unchanged:
  `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`,
  `SECTOR_REGISTRY.md`; Lane can only be adopted on exact causal
  generation and market-context evidence, Strategy/Profile unpromoted.

## Reported cohort baselines (not yet independently rooted in this session)

Master plan P0 records **S8 cohort 67** with 49 no Generation + 18 having
Generation. Phase5: `WAIT_THESIS_RESET=23`, `WAIT_RETEST=24`
(22 no Generation / 2 with Generation), `ENTRYABLE_RESEARCH_CANDIDATE=12`,
`OBSERVE_PRE_ACTIVATION_GENERATION=4`, `WAIT_GEOMETRY=3`,
`WAIT_REQUALIFICATION=1`. Total 67.

Phase6: 55 `WAIT_ENTRY_POLICY`, 11 `WAIT_LANE_EVIDENCE`, 1
`WAIT_EXECUTION_READINESS`; zero qualified. On 12 Lane evidence contexts,
11 `NO_REVIEWABLE_MATCH`; one `IDENTITY_EVIDENCE_VERIFIED` followed
by `WAIT_15M_STRUCTURE_RESET`. Phase7: 67
`WAIT_FINAL_QUALIFICATION`. Phase8: 67 `WAIT_TARGET_EXIT_PLAN`.
These are *reported* from the master baseline; individual ID joins and
source timestamps are pending independent exact-cycle protected readback.

The **legacy 72-cohort** (72 missing Lane/Strategy/Profile/Thesis from
legacy qualification) is NOT the same cohort and must NEVER share its
denominator or inferred Lane with S8 67.

## Existing source contract and causal issue classification

- Phase5 derives entryable only from closed-generation evidence and frozen
  structural invalidation; missing Generation is WAIT, not synthetic ID.
- Existing Phase6 `final_qualification_evidence_v1.py` recomputes Strategy
  Matrix as-of market closed bars; `REVIEWABLE_CELLS` is intentionally 11
  non-reversal cells. `_reviewable_owner()` returns
  `NO_REVIEWABLE_MATCH` when no reviewable cell matches. This is a
  **valid fail-closed outcome**, not by itself proof of defect.
- Source retains `lane_conversion_diagnostics` with
  `all_matched_cells_before_ingress`, `matched_cells_after_ingress`,
  `suppressed_by_fast_only_ingress`, and
  `reviewable_unmatched_reasons`: compare these to as-of facts before
  declaring 11 no-match rows false negative. FAST_STRENGTH-only ingress
  may deliberately restrict candidates to FAST cells.
- Phase6 consumes exact Opportunity + Generation from Entry Policy plus
  exact Market Context, and has explicit legitimate
  `WAIT_REVIEWABLE_LANE` for known unresolved research status. It must
  retain 15M reset, S/R, risk, flow, anti-chase and execution-readiness.
- Phase7/Phase8 process PASS from S8 natural cycle **only proves**
  executable pipeline and pending plan assembly, not any admitted plan or
  Canonical READY. Distinguish `TARGET_EXIT_PLAN_RESEARCH_CANDIDATE`,
  `CANONICAL_PLAN_CANDIDATE` from process PASS.

## Prepared protected-state P0 readback (NO BS rerun)

New file `scripts/ops/spot_v4_p0_s8_funnel_forensic_readonly_20261013.py`
has *one fixed six-path allowlist* for the protected S8 natural 2026-10-13
01:30–01:38 UTC cohort: Phase4, Phase5, Lane Evidence, Phase6, Phase7,
Phase8. It requires root, exact owner model, regular non-symlink BS
UID=979 state files, single hardlink, parent trust and max 8 MiB each.
Each source must be stamped within the exact natural-cycle window.

Output is exclusively aggregate counts (no symbols, Opportunity ID,
Generation ID, market-context ID, price, position, plan, secrets,
preregistration, or Signal Dev data). It reports source stamps and
cohort cardinality, Phase5/6/7/8 status waterfall, Lane matched/reviewable
classification, frozen-T0 diagnostic presence, absent generations, and
exact identity mismatch *counts*. Identity-drift diagnostics MUST remain
zero to regard the snapshots as same-cohort evidence. No root state
write, no scheduling or subprocess execution.

### Operator command (run ONCE after this diagnostic PR is merged)

Replace `<REVIEWED_MAIN_SHA>` and `<REVIEWED_HELPER_SHA256>` **only**
with values verified at the completed PR merge. Do not replace by an
unreviewed branch, old consumed operator, or moving `main` alone.

```bash
sudo bash -euo pipefail <<'P0_S8_READONLY'
umask 077
SHA='<REVIEWED_MAIN_SHA>'
HELPER_HASH='<REVIEWED_HELPER_SHA256>'
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || exit 2
[[ "$HELPER_HASH" =~ ^[0-9a-f]{64}$ ]] || exit 2
W="$(mktemp -d /root/s8-p0-forensic.XXXXXX)"
trap 'rm -rf "$W"' EXIT
git clone --quiet --branch main https://github.com/Shingiwoo/bottrade-spot.git "$W/repo"
test "$(git -C "$W/repo" rev-parse HEAD)" = "$SHA"
P="$W/repo/scripts/ops/spot_v4_p0_s8_funnel_forensic_readonly_20261013.py"
printf '%s  %s\n' "$HELPER_HASH" "$P" | sha256sum --check --status
python3 "$P"
P0_S8_READONLY
```

This is not a request to enable READY, give false status, create
preregistration, or run 13-stage historical operators again. If the
protected files are absent, owners mismatch, or cycle timestamps differ,
it should return BLOCKED rather than confusing unrelated cohorts. Do NOT
relax `ProtectHome` or copy full protected data to a world-readable path.

## Actual root readback: exact 67-cohort reconciled — 2026-10-13 03:18:57 UTC

Operator returned `model=S8_P0_COHORT_CAUSAL_FORENSIC_READONLY_V1` against
immutable S8 source SHA `0e90dfb0889684d185f97d5e8097c054d04e7258`;
`observation_only=true`, `raw_symbol_or_ids_exported=false`,
`ready_authority_changed=false`, `paper_be_live_access=false`.
This JSON was supplied by the operator after the SHA-pinned root read-only
command; counts and T0 timestamps match the frozen baseline. The root output
is not falsely described as a separately accessible protected raw row dump.

| Stage | T0 timestamp UTC | Total | Status/reasons |
|---|---|---:|---|
| Phase4 Generation | 01:34:23.391951 | 67 | 18 active Generation, 23 Thesis Invalidated, 22 WAIT_RETEST_CANDIDATE, 3 WAIT_GEOMETRY, 1 WAIT_REQUALIFICATION |
| Phase5 Entry | 01:34:25.327508 | 67 | 12 ENTRYABLE, 23 WAIT_THESIS_RESET, 24 WAIT_RETEST, 4 OBSERVE_PRE_ACTIVATION_GENERATION, 3 WAIT_GEOMETRY, 1 WAIT_REQUALIFICATION |
| Lane Evidence | 01:34:27.623284 | 12 | 11 WAIT_STRATEGY_PROFILE with NO_REVIEWABLE_MATCH; 1 IDENTITY_EVIDENCE_VERIFIED |
| Phase6 Qualification | 01:36:04.542191 | 67 | 55 WAIT_ENTRY_POLICY, 11 WAIT_LANE_EVIDENCE, 1 WAIT_EXECUTION_READINESS with WAIT_15M_STRUCTURE_RESET; **0 qualified** |
| Phase7 Target/Exit | 01:36:12.697517 | 67 | 67 WAIT_FINAL_QUALIFICATION; 0 target+exit candidates |
| Phase8 Canonical Plan | 01:36:16.391573 | 67 | 67 WAIT_TARGET_EXIT_PLAN, `CANONICAL_PENDING`, READY registry 0, READY mutation false |

Phase4 has 18 with a Generation ID, 49 without. Phase5 repeats exactly
18 with Generation and 12 entryable. `lane_evidence_cohort_missing=55`
is **expected sparse coverage**: Lane Evidence is only attempted on 12
eligible Phase5 rows. Every other named six-source Opportunity coverage
missing/extra count in the receipt is 0. No generation/market-context
mismatches are reported by the collector's identity counters (keys omitted
when zero). Distinguish this from proving market rule correctness.

**Specific P0 bottleneck proven:** 11 `NO_REVIEWABLE_MATCH` rows had
`MATCHED_ZERO_AFTER_INGRESS=11` and
`HAS_T0_UNMATCHED_REASON_TRACE=11`. Current evidence does **not**
separate closed-bar missing data from true rule threshold failures.
Therefore 11 is **not** 11 confirmed defects; do not permit an automatic
Lane fallback or remove Matrix conditions. One other Lane was exact-ID
verified yet Phase6 correctly returned WAIT on the 15M reset guard.

**P0.2 outcome:** exact six-source **funnel totals verified**, identities
cohort-aligned, and Phase7/8 WAIT propagation explained. **P0.3 still
HOLD** pending detailed, redacted T0 rule reasons and exact 15M reset
causal guard. No canonical-ready activation or plan candidate.

## P0 continuation: frozen-T0 rule and 15M reset follow-up

The **existing** P0 helper was extended in a separate source-only PR with
a small bounded `lane_t0_detail` aggregate. It neither changes the BS
strategy matrix nor adjusts Phase6 qualification. It distinguishes
`MISSING:<whitelisted-matrix-field>` from
`FAIL:<whitelisted-matrix-field>:<rule>:<threshold>` **without exporting
threshold values**, raw symbol/ID/feature/price or plan details. Counts
are grouped by allowed field and affected Opportunity, not by coin.
Unsupported/dynamic reasons appear only as `UNKNOWN_REASON_REDACTED`.

T0 provenance is checked against the existing
`ASOF_LANE_NATIVE_CONVERSION_TRACE_C3` field and source timestamps,
with explicit counts for invalid/future traces. Reports ingress source
scope and whether any matched cells existed before/after FAST ingress
suppression. For the one Phase6 WAIT execution case, reports whether
lane identity matches the exact evidence, guard `gate_pass=false`,
`state=WAIT_15M_STRUCTURE_RESET`, and `causal_boundary_verified=true`.
No generated provenance or favorable reclassification if unavailable.

Do not equate `HAS_MISSING_FEATURE_REASON` with a code bug. A missing
point-in-time feature may be a legitimate transient data gap; a failed
rule threshold may be a valid WAIT. Inspect exact current rule contracts,
holdout and positive/negative causal fixtures before deciding source repairs.

### Root-only **follow-up** operator after PR merge

Exact amended source checkout QA: **161 targeted pytest PASS +23 subtests** and
**165 additional S8 credential, UDS, broker, hotpath and rollback security
checks PASS**. These are source tests, NOT substitute proof of production
Lane reasons. No paid GitHub Actions.

This is a safe second **read-only** invocation of the P0 forensic script,
NOT any of the already-consumed S8 natural-stage operators. Replace SHA
and HASH below with the verified merge SHA/hash of the updated script;
the SHA-pinned Git clone must be exact, and no fallback branch allowed.

```bash
sudo bash -euo pipefail <<'S8_P0_T0_FOLLOWUP'
SHA='<REVIEWED_FOLLOWUP_MERGE_SHA>'
HASH='<REVIEWED_SCRIPT_SHA256>'
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] && [[ "$HASH" =~ ^[0-9a-f]{64}$ ]] || exit 2
W="$(mktemp -d /root/s8-p0-t0.XXXXXX)"
trap 'rm -rf "$W"' EXIT
git clone --quiet https://github.com/Shingiwoo/bottrade-spot.git "$W/repo"
test "$(git -C "$W/repo" rev-parse HEAD)" = "$SHA"
SCRIPT="$W/repo/scripts/ops/spot_v4_p0_s8_funnel_forensic_readonly_20261013.py"
printf '%s  %s\n' "$HASH" "$SCRIPT" | sha256sum --check --status
python3 "$SCRIPT"
S8_P0_T0_FOLLOWUP
```

**STOP and HOLD** on different source times, owner models, mismatched ID
counts, invalid T0 trace, stale/absent files or inconsistent 15M guard.
No third natural BS run, synthetic Generation, READY/PAPER/BE/LIVE or
candle re-query is authorized.

## QA and HOLD at session P0 checkpoint

- Exact baseline-main existing Phase4/5/6 + Parent/S7/S8 regression:
  **144 pytest PASS + 23 subtests** (isolated Git checkout).
- After new P0 read-only tool: **156 targeted pytest PASS +23 subtests**
  including 12 new root/ID/cohort/owner/time/side-effect negative tests.
- Governance + documentation sync to run on exact new PR HEAD, no paid CI.
- Existing nonroot VPS services remain candidate inactive; no PAPER/BE/LIVE.
- **P0.1 conflict graph DONE, P0.2 exact 67-cohort totals VERIFIED from root readback.**
  P0.3 Lane T0 rule attribution and 15M reset provenance remain HOLD until the
  follow-up root aggregate is read. P0.4 Phase7/8 positive fixture NOT DONE.
  No Phase6 gate change is justified from counts alone.

### Checkpoint

| WIB | P0 task | Base → branch | Source delta | TEST | VPS | Status | Next |
|---|---|---|---|---|---|---|---|
| 2026-10-13 | P0.1/P0.2 source forensics | `63c7fbca...` → exact PR HEAD | bounded read-only aggregate helper + tests + CHANGELOG/runbook | 156 targeted, 23 subtests PASS; governance pending | SOURCE_ONLY, NO_CHANGE | P0_PARTIAL_HOLD | Root operator outputs exact S8-67 aggregate, then classify 11 and 1 |


## Closed P0 checkpoint — 13 October 2026

- Actual second readback at `2026-10-13T03:31:40.233212Z`: 11/11 exact T0 threshold failure traces, no missing-feature reason or FAST-only suppressed matches; 271 Matrix **cell-rule** events; one exact causal 15M reset guard (`gate_pass=false`, `state=WAIT_15M_STRUCTURE_RESET`).
- Root input and output remain protected; root commands above are historical evidence instructions, **not new required steps**. No operator should replay natural S8 Phase7/8 or activate READY.
- Phase6→7→8 chained positive and wrong-ID/15M/risk/tick/resistance/trading negative fixtures verified in `tests/ops/test_spot_v4_p0_s8_phase678_pending_chain_20261013.py` (9 tests).
- Final P0 acceptance evidence and room-authority limitation: `docs/operations/SPOT_V4_P0_PHASE4_TO_PHASE8_67_COHORT_CAUSAL_ACCEPTANCE_20261013.md`. P0 source/frozen cohort PASS, P1–P5 not covered; P0 does not deploy anything.
