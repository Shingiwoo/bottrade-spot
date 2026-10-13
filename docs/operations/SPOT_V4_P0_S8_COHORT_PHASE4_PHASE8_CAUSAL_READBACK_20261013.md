# BOTTRADE-SPOT P0 — Exact-cohort S8 Phase4–8 forensic gate

**Date:** 13 October 2026 (WIB)  
**State:** P0.1 SOURCE REVIEW DONE / P0.2 AGGREGATE ROOT FORENSIC PREPARED / P0 FULL ACCEPTANCE HOLD  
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

## QA and HOLD at session P0 checkpoint

- Exact baseline-main existing Phase4/5/6 + Parent/S7/S8 regression:
  **144 pytest PASS + 23 subtests** (isolated Git checkout).
- After new P0 read-only tool: **156 targeted pytest PASS +23 subtests**
  including 12 new root/ID/cohort/owner/time/side-effect negative tests.
- Governance + documentation sync to run on exact new PR HEAD, no paid CI.
- Existing nonroot VPS services remain candidate inactive; no PAPER/BE/LIVE.
- **P0.1 source conflict graph: DONE.** **P0.2 runtime causal cohort
  verification: HOLD**, pending one legitimate read-only protected root
  receipt. Without it, no 11-case false-negative fix or Phase6 gate
  changes may be claimed. P0.3/P0.4 NOT DONE.

### Checkpoint

| WIB | P0 task | Base → branch | Source delta | TEST | VPS | Status | Next |
|---|---|---|---|---|---|---|---|
| 2026-10-13 | P0.1/P0.2 source forensics | `63c7fbca...` → exact PR HEAD | bounded read-only aggregate helper + tests + CHANGELOG/runbook | 156 targeted, 23 subtests PASS; governance pending | SOURCE_ONLY, NO_CHANGE | P0_PARTIAL_HOLD | Root operator outputs exact S8-67 aggregate, then classify 11 and 1 |
