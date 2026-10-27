# M37 Sesi 10 — SWING lane natural-evidence audit (27 October 2026)

Status: **NO_SWING_REGRESSION_FOUND / FAST_REMAINS_ON / SWING_REMAINS_OFF / WAIT_NATURAL_EVIDENCE_SWING**.

## Purpose

Determine whether the absence of a current SWING candidate is a broken lane path or simply current market/generation evidence. No lane threshold, readiness rule, strategy matrix priority, or observer gate is changed in this session.

## Runtime state

Current deployed runtime remains:
- BS release `8e5ad3e782005fdac351fb6912be377aabf8eb12`;
- FAST 1m observer ON;
- SWING 1W observer OFF;
- timer active/enabled;
- FAST continues to publish observation-only evidence with no READY/PAPER/Telegram/BE/LIVE mutation.

The latest sampled post-S9 steady cycle completed success/0 in 115.102s.

## Historical M19 lane evidence

The M19 event ledger contains real historical SWING evidence:
- 42 SWING event rows;
- all historical SWING rows in the retained ledger are OSMOUSDT;
- SWING first observed 2026-10-22T18:52:51Z;
- SWING last observed 2026-10-24T15:19:13Z;
- one historical SWING event reached `QUALIFIED_RESEARCH_CANDIDATE` on 2026-10-24T08:43:57Z.

Historical qualification-status distribution for SWING:
- QUALIFIED_RESEARCH_CANDIDATE: 1;
- WAIT_ACTIVE_RESISTANCE: 22;
- WAIT_EXECUTION_READINESS: 18;
- WAIT_MOMENTUM_FLOW: 1.

Therefore the SWING lane path is proven to have existed and operated in the current canonical M19 architecture.

## No owner-rule regression found

The lane source is the exact-generation Final Qualification Evidence identity. M19 consumes that evidence through the canonical lane annotation and rejects missing/mismatched lane identity.

Since 24 October, the only commit touching the Final Qualification Evidence owner was `cb2dfeb8` (`fix(bs): bound final qualification evidence concurrency`). Inspection shows that change parallelized independent evidence builds while retaining identity freeze/publication serially; it did not alter lane priority or lane selection rules.

No later Strategy Matrix / lane-native owner rule change was found that would explain SWING disappearing.

## Current natural evidence

A new natural M19 cycle at 2026-10-27T03:38:16Z produced:
- M18 ENTRYABLE: OSMOUSDT and SOLVUSDT;
- Final Qualification Evidence lanes: FAST=2;
- M19 lanes: FAST=2, SWING=0.

Most importantly, OSMOUSDT returned under a **new exact generation**:
- opportunity_id `UO-b52442872980fcb775d2`;
- generation_id `UG-ef960d8ff5aadd68eb19`;
- market_context_id `MC-e6ab600a242fdfac8093`;
- lane FAST;
- strategy PULLBACK;
- profile PULLBACK_EXPANSION;
- evidence_status IDENTITY_EVIDENCE_VERIFIED;
- identity_frozen=true;
- lane-native HTF compatibility PASS.

M19 then consumed the same generation as FAST and held it at `WAIT_ACTIVE_RESISTANCE`.

This is not stale SWING carryover. The prior OSMO SWING generation and the current OSMO FAST generation are different exact identities, which is the intended generation-specific behavior.

## Decision

No SWING code repair is justified.

Do not weaken lane assignment, Strategy Matrix, HTF compatibility, M18 entryability, or M19 readiness merely to generate a SWING sample.

SWING 1W remains OFF until a current exact M19 SWING lane appears naturally. When that happens, enable the existing 1W observer under the already-tested max-one-request budget and verify `EXACT_CURRENT_OBSERVATIONAL` / `OBS ONLY` with no canonical mutation.

Final: **WAIT_NATURAL_EVIDENCE_SWING, with no regression found**.
