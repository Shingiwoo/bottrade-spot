# P1 SONAR S4 — Anchor +4 observation versus entryable remaining room

Date: 2026-10-20. Owner: existing Unified BS SONAR S4 source. Status: SOURCE REPAIR; deployment requires exact-SHA cutover and natural-cycle acceptance. No new collector, scheduler, Binance request, public IP, Canonical READY/PAPER/BE/LIVE authority.

## Observed defect and independent exact source proof

Legacy plus4_objective_observed_count counts the first Phase 5 snapshot whose observed price reaches frozen SONAR anchor × 1.04 **at or after** entryable (p5_at >= entryable_at). This is an anchor-target **observation**, NOT a +4% movement from entry price, realized trade, or profit. Grouping same-snapshot already-consumed targets with later crossings obscures causal capture room.

Protected original VPS receipt: /mnt/spot/research/ops_audit_receipts/root/p1_s4_plus4_room_reclassification_20261020T015737Z.json, SHA256 fc17b66f51db885de79ef8f59f188c0a6fd824d33cd4fb97d552200e30ed4d64. Original S4 latest source proof: 240 tracked generations (MAX_TRACKED=240, not 240 independent trades), 123 entryable, 55 old anchor +4 observed; of those 55, **52 were already over SONAR anchor +4 at the same first entryable snapshot**, only **3 were first observed later after an entryable snapshot with positive remaining room**, 0 unclassified in this historical cohort. Median remaining room in 55 = **-5.888357 percentage points** versus the anchor objective. Six retained historical identity failures, zero current identity failures. Even the 3 later anchor crossings are NOT evidence of realized +4% gain after entry.

## Minimal additive source change

Update only existing screener_v33/spot_v4/sonar_generation_entry_timing_v1.py, schema 1.1.0 -> 1.2.0. Preserve historical plus4_objective_observed_count and frozen timestamps/prices/events. Add summary counters plus4_target_already_consumed_at_entryable_count, plus4_target_later_observed_with_positive_room_count, plus4_target_observation_unclassified_count and explicit plus4_realized_post_entry_capture_proven=false. Policy plus4_capture_semantics=NOT_POST_ENTRY_PROFIT_OR_REALIZED_TRADE. Unknown/missing/inconsistent/identity-invalid data are UNCLASSIFIED, never silently counted as post-entry capture.

No changed entry/qualification thresholds, source reads, scheduler, trading decision, historical identity, new market requests or event emission. Main SOP crypto v2.1 remains primary; V2.2 entry timing addendum is experimental/shadow, cannot authorize BUY or loosen anti-chase. This one issue is strictly S4 research reporting semantics.

## Acceptance and deployment boundaries

Focused pure and existing build_s4_snapshot integration tests must PASS, including same-snapshot +4 already consumed, valid strictly later objective, timestamp/identity contradictions, zero/negative room and no false realized return. S2/S3/S4/P1.5 regression PASS required. Existing original S4 module SHA256 must be 86dcca71653af3e1e9bf079287cb7cba51616dd7cd91f5e501d2487beb4d0642 before any replacement. Validate original source/dependency parity, protected exact prior backup and reversible single-file atomic candidate replacement only after PR merged. Do not restart systemd, manually run full source producer or add Binance calls. Allow existing natural Unified BS cycle to materialize additive summary. Accept when new S4 summary shows legacy 55 = 52 + 3 + 0, remains FRESH, authority NONE and all trading flags false, Web remains FRESH, and previous source/state rollback proven. Otherwise HOLD or rollback, no claim of deployed PASS.

This historic cohort is capped (240) and mostly first observed in October 3-4. It does not prove independent forward entry edge. After this narrow repair, assess separate genuinely fresh causal requalification samples and negative controls; do not add a second Sonar collector or use it to promote a trade.
