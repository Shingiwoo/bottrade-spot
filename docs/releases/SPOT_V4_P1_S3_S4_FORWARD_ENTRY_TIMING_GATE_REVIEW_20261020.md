# P1 SONAR S3/S4 — Forward entry timing and exact lineage review

Date: 2026-10-20. Decision: **HOLD_UNTIL_DECLARED_FORWARD_GATE**. Existing Unified BS research-only owners; no new service, IP, market-data source, or trading authority. This is the bounded milestone after accepted S4 PR #1326/1328 and does not start the future 8-stage/14-pattern lifecycle project. SOP crypto v2.1 remains primary; V2.2 timing addendum remains research/shadow.

## Authoritative original-VPS evidence

Protected root-only receipt: /mnt/spot/research/ops_audit_receipts/root/p1_s3_s4_forward_gate_review_20261020T043700Z.json, SHA256 56ffbe6526574211dc3ba8c950ddacfae95a474cd0393792cc25f2eba0b7d513. The read-only receipt includes SHA256 and evaluated-at timestamps for actual S2/S3/Phase4/S4/P1.5 latest.json inputs, original-source counters, negative controls, and chronological checks. The original S3 source join and current S3 gate, not a symbol-only approximation, determine acceptance.

| Cohort / check | Live result | Correct interpretation |
| --- | ---: | --- |
| S2 lineage rows | 120 (full cap) | Persistent SONAR identities; not new independent trades |
| S2 distinct current Opportunity IDs | 55 | Some persistent lineages converge |
| S3 current Opportunity groups | 55 | All WAIT_EXACT_PHASE4_JOIN; challenger = 0 |
| Phase 4 Opportunity contexts | 68 | Independent existing source |
| Phase 4 active Generation contexts | 49 | 40 PURE_BS_ONLY and remaining existing classes |
| Exact S3 and Phase 4 opportunity_id intersection | **0** | Current required exact lineage join absent |
| Overlapping S3 and Phase 4 symbols | 11 | NEGATIVE CONTROL: never replace Opportunity ID with symbol |
| S4 historical tracked Generations | 240 (cap) | 0 current candidates; not today's fresh forward cohort |
| S4 first entryable | 123 | Latest first entryable was 2026-10-04 18:13:55 UTC |
| S4 SONAR anchor +4 observation | 55 | 52 already consumed at entryable, 3 later with positive prior room |
| S4 identity defects | 0 current, 6 historical retained | Never silently rebind old records |
| P1.5 6h-matured episode cohort | 60 | Episode-grain negative controls, distinct from S4 generation-grain |

S4 first-generation observations were last first started October 4; historical rows stopped receiving observation updates October 5. A regenerated S4 schema 1.2.0 summary on October 20 is not a new sample. S4 has 240 distinct generation IDs, 224 distinct Opportunity IDs, 36 symbols and 74 persistent lineages. These are not 240 independent profitable trades. In the frozen S4 rows, zero generation-before-SONAR-registration, zero entryable-before-generation and zero target-before-entryable chronology conflicts were observed; this is internal data consistency only.

**Important causality distinction:** Phase 4 currently has 49 active generations yet the S3 current SONAR-bound set does not exactly match their Opportunity IDs. Most are PURE_BS_ONLY. Eleven shared symbols must not be treated as shared episodes. Earlier 2026-10-03 PR-G recorded 33 exact joins and three genuine challengers in older snapshots; this historical source repair remains accepted, but it is NOT a new current forward cohort. Independently captured current Phase 4 and S3 input timestamps may be offset by one natural producer cycle; their raw times are sealed in the receipt. A present identity/provenance gap does not by itself prove a new code bug.

P1.5 negative controls include SONAR_ONLY, OPPORTUNITY_NO_GENERATION, GENERATION_NOT_ENTRYABLE and READY_PAPER_SUPPRESSED. Never combine its 60 episode-level cases with S4's 240 generation-level rows as a single success-rate denominator. Also, +4 here is relative to a SONAR anchor, NOT a net +4% captured after the entry price or actual fill.

## Declared forward unblocking conditions

Outcome for this bounded evidence review is **HOLD_UNTIL_DECLARED_FORWARD_GATE**. Existing S2/S3/S4/P1.5 and the S4 1.2 reporting repair stay **KEEP_DEPLOYED_READ_ONLY**. No runtime fix is justified by this source snapshot alone.

1. In a future normal cycle, observe a genuinely fresh S2 persistent Opportunity whose exact opportunity_id **and** symbol match a Phase 4 context, whose episode/lineage evidence is supported, and whose nested generation.generation_id plus started_at are valid as-of. No symbol fallback, no retroactive ID rebinding.
2. S3 must itself produce PASS_GENUINE_CHALLENGER, fresh new_generation_challenger_count > 0, zero identity collisions, and a verifiable same-generation-instance transition. A surrogate analyst count cannot override S3's gate.
3. The same new generation must be observed by S4 with a genuinely later first entryable or explicit negative WAIT/INVALID. Check Phase 5 exact generation-instance, time ordering and available room at that timestamp; do not reinterpret a pre-consumed anchor +4 as prospective profit.
4. Before changing strategy/entry/READY, preregister independent held-out episodes, negative controls, forward maturity, entry price, MFE/MAE, SL-first versus TP-first and fees/slippage. A single genuine challenger is only a gate to begin forward *research*, not approval of a trading rule.

If a fresh same-episode exact-match candidate is demonstrated in source snapshots but S3 rejects it, only then open one narrow, verified original source identity/contract repair with regression and immutable rollback. Do not create a new market collector, manually forge joins or relax anti-chase / Canonical READY/PAPER/BE/LIVE. P2-A G1B shared-IP new Spot market acquisition and four-coin pilot remain HOLD.

This review has a **terminal HOLD decision and measurable next evidence requirement**; it is not indefinite WAIT_SAMPLE and no new deployment was necessary.
