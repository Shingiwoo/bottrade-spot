# SPOT V4 — Phase 9E Semantic Explainability V1

**Status:** DEPLOYED / ACCEPTED / COMPLETE  
**Date:** 2026-09-23  
**Scope:** Phase 9E.1–9E.3

## Objective

Phase 9E.1–9E.3 improves operator understanding of the canonical Unified BS
pipeline without changing any trading decision.

The presentation now explains:

1. common system terminology in Indonesian;
2. the earliest visible blocker in the Phase 3–8 chain;
3. the propagation chain from upstream evidence to Canonical READY;
4. the phase that emitted each blocker using explicit `[P3]…[P8]` markers;
5. research-only visibility using `*R`.

`*R` never bypasses Canonical READY. It means only that the candidate remains
visible for research/observation.

## Phase map

```text
[P3] Invalidation / geometry evidence
[P4] Generation / requalification
[P5] Final Entry Policy
[P6] Final Qualification
[P7] Target / Exit Plan
[P8] Canonical READY
```

## Root-blocker join

All blocker evidence joins by the exact `opportunity_id`.

Symbol-only joins are forbidden.

Presentation sources:

```text
P3  spot_v4_unified_invalidation_research_v1/latest.json
P4  spot_v4_unified_generation_requalification_v1/latest.json
P5  spot_v4_final_entry_policy_v1/latest.json
P6  spot_v4_unified_final_qualification_v1/latest.json
P7  spot_v4_final_target_exit_plan_v1/latest.json
P8  spot_v4_canonical_bs_plan_ready_v1/latest.json
```

If optional explainability evidence is stale, missing, or malformed, the
presentation marks the missing phase evidence. It does not substitute old data
and does not alter the canonical plan state.

## Example

Before:

```text
BS Blocker:
PHASE7_NOT_COMPLETE
```

After:

```text
Akar blocker terdekat
[P3] Konteks / geometri Phase 3 belum lengkap
PHASE3_UPSTREAM_CONTEXT_INCOMPLETE

[P3] WAIT_CONTEXT
  ↓
[P4] WAIT_GEOMETRY
  ↓
[P5] WAIT_GEOMETRY · GEOMETRY_NOT_ENTRYABLE
  ↓
[P6] WAIT_ENTRY_POLICY · PHASE5_NOT_ENTRYABLE
  ↓
[P7] WAIT_FINAL_QUALIFICATION · PHASE6_NOT_QUALIFIED
  ↓
[P8] WAIT_TARGET_EXIT_PLAN · PHASE7_NOT_COMPLETE

*R RISET
Tetap tampil untuk analisis/research; gate Canonical READY tidak dilewati.
```

## Indonesian glossary

The Live Monitor adds an `Arti Istilah` dialog covering, among others:

- Rotation / HOT / EARLY / DISCOVERY;
- BS Dev;
- Market;
- Flow;
- Freshness;
- Room;
- D1 / EMA50;
- RS24 / BTC and RS7 / BTC;
- Vol 1H;
- Taker Buy;
- 4H / 1H;
- Structure Score / Flow Score;
- Canonical READY;
- Signal Dev;
- MFE / MAE;
- Invalid / SL;
- TP;
- [P3] through [P8];
- *R;
- Root Blocker;
- Blocker Chain;
- General fallback.

The glossary is presentation-only and does not contain decision logic.

## Canonical gate invariant

Every candidate projection includes:

```text
canonical_gate_bypassed = false
```

Non-READY rows may show:

```text
research_tracking = OBSERVE_ONLY_DOES_NOT_BYPASS_READY
research_marker   = *R
```

These fields are explanatory only.

## Validation

```text
Phase 9D/9E presentation tests = 24/24 PASS
Python compile                 = PASS
JavaScript syntax              = PASS
semantic static contract       = PASS

BS decision change             = NO
Canonical READY change         = NO
Signal Dev lifecycle change    = NO
BE mutation                    = NO
live-order change              = NO
```

## Deployment acceptance

Production cutover must verify:

```text
UI_MODEL                    = SPOT_V4_CANONICAL_PRESENTATION_V1
UI_STATUS                   = FRESH
GLOSSARY_SURFACE            = PRESENT
BLOCKER_CHAIN_SURFACE       = PRESENT
P3_TO_P8_PHASE_MARKERS      = PRESENT
RESEARCH_MARKER             = *R_PRESENTATION_ONLY
CANONICAL_GATE_BYPASSED     = FALSE
LEGACY_FALLBACK             = NO
BE_CONNECTED                = FALSE
BE_ENABLED_TIMERS           = 0
LIVE_ORDER_CHANGE           = NO
```

Runtime evidence and receipt must be appended after deployment.


## Production closeout — 2026-09-23

Successful semantic UI cutover:

```text
FINAL_STATUS                    = PASS_PHASE9E_SEMANTIC_UI_CUTOVER
DEPLOY_SHA                      = 719e1ced7ae78f22510db52eeef0297facf8adda
STARTED_AT                      = 20260923T014855Z

STAGING_BLOB_PARITY             = 9/9 PASS
READ_ONLY_PREFLIGHT             = PASS
SEMANTIC_CONTRACT               = PASS
HTTP_SEMANTIC_ACCEPTANCE        = PASS
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_DROPIN_PARITY           = PASS

UI_MODEL                        = SPOT_V4_CANONICAL_PRESENTATION_V1
UI_STATUS                       = FRESH
CANDIDATES                      = 10
CANONICAL_READY_COUNT           = 11

GLOSSARY_SURFACE                = PRESENT
BLOCKER_CHAIN_SURFACE           = PRESENT
P3_TO_P8_PHASE_MARKERS          = PRESENT
RESEARCH_MARKER                 = *R_PRESENTATION_ONLY
CANONICAL_GATE_BYPASSED         = FALSE

LEGACY_FALLBACK                 = NO
BE_CONNECTED                    = FALSE
BE_TIMERS_ENABLED               = 0
LIVE_ORDER_CHANGE               = NO
```

Current production presentation:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/current
→ /home/coin_screener_v4_0_0_rc1_1/presentation/releases/
  719e1ced7ae78f22510db52eeef0297facf8adda
```

Observed root blocker sample after cutover:

```text
phase  = P3
code   = PHASE3_UPSTREAM_CONTEXT_INCOMPLETE
status = WAIT_CONTEXT
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9E_SEMANTIC_UI-20260923T014855Z/deploy.receipt.txt
```

Combined Phase 9E receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9E_CONTINUE-20260923T014825Z/combined.receipt.txt
```

Phase 9E.1–9E.3 are complete.


## Phase 10A semantic correction

Phase 10A supersedes the initial Phase 9E root-selection heuristic.

The Phase 9E UI originally considered the earliest visible P3–P8 research
error as a possible root blocker. Live Phase 10A audit showed that the P3
research observer could report `PHASE3_UPSTREAM_CONTEXT_INCOMPLETE` for rows
that were nevertheless Canonical READY through persistent downstream state.

Therefore, after Phase 10A:

- root blocker selection is based on actual P5→P8 canonical gate propagation;
- P3/P4 are shown as blocker **origin** only when the canonical gate reason
  references their evidence;
- Phase 9E presentation invariant `canonical_gate_bypassed=false` remains
  unchanged.


## Arti Istilah V2 sectorized extension — 2026-10-05

The presentation glossary is now organized by canonical sector rather than a
single flat historical list.

The UI preserves the Phase 9E invariant that glossary content is explainability
only. Search, sector navigation and Macro M1–M9 definitions do not become
decision inputs.

Strategy/Profile descriptions explicitly preserve their current unpromoted /
research-only authority state.
