# Capital Rotation V2 — Session 19 / E5B Small-N Observability

Date: 2026-10-08 WIB. Roadmap: PR #965, following E5A PR #989.
Baseline main: 33217d71418d5c8d132482d3b6778091894868da.
Scope: research metadata only; no actual score normalization.

## Five diagnostic fields (per sector)

| Field | Contract |
| --- | --- |
| effective_observed_n | integer; number of active sector members with a finite current return_30d_0 |
| sample_coverage | ratio/null; effective_observed_n / active configured sector members; null if no active members |
| small_n_confidence | NO_SAMPLE (N=0), LOW_N (1–3), PARTIAL_N (4–7), REFERENCE_MET (N>=8) |
| shrinkage_reference | object: reference_member_count=8, existing_coverage_factor, breadth_component_exponent=2, other_component_exponent=1, additional_shrinkage_applied=false |
| normalization_mode | E4_LEGACY_SCORE_UNCHANGED_E5B_OBSERVABILITY_ONLY |

Confidence is a sample-size reference tier only, not statistical confidence, performance validation, or entry authority.
Sample coverage is NOT the existing sector_coverage=min(N/8,1), nor 1H/4H/24H/7D source coverage.
A 4-member fully observed sector has sample_coverage=1.0, sector_coverage=0.5, and PARTIAL_N.
Only active configured members are in the denominator. Absent market returns are not substituted with zero.

## Schema and forwarding

SectorMap schema 1.4.0 -> 1.5.0; Shadow 1.7.0 -> 1.8.0.
Fields are emitted by Sector Map and forwarded through Shadow sectors, UI sector_map, UI summary top_sectors, and candidate sector metadata.
Scoring weights, percentile inputs, thresholds, sector states, candidate states, and downstream decisions remain unchanged.
E5A demonstrated breadth penalty already has a factor c^2 and other components c, where c=min(observed_n/8,1).
No additional shrinkage factor is applied by E5B.

## Test receipt

- Source branch test SHA: 82c133f85275f457362bd8a86fee3317e2c208da.
- Targeted and existing relevant tests: 41 PASS / 0 FAIL; E5A, E5B, Sector Map, and Shadow.
- Source: disposable SentinelX /tmp Git clone and isolated byte-identical capital_rotation_*.py modules.
- First incomplete isolated setup: 39 PASS / 2 import failures due to missing temporary runner modules.
- Corrected isolation: 41 PASS. Full repository regression NOT RUN.
- Same-input sector-strength/state/candidate-score/downstream parity: PASS in synthetic E5B paired fixture.
- No production packages, services, data, or scheduler modified.

## Runtime, authority, and next

- Git E4 merged, but SentinelX UI sector_map still lacked E4 fields at 2026-10-08 03:10 UTC.
- Historical deployment_receipt.json deploy_sha=66dcdae53a985991277a5a367ebf66f4fad1022b dated October 6.
- SOURCE_MERGE != RUNTIME_CUTOVER; E5B is not deployed.
- DECISION_AUTHORITY=NONE; EXECUTION_EFFECT=NONE.
- READY/PAPER/TELEGRAM/BE/LIVE_ORDER mutations=NO.
- No new network collector. No historical backfill. 7D remains unverified/stale.
- Rollback source parent: 33217d71418d5c8d132482d3b6778091894868da.
- NEXT SESSION: DQ1A, read-only D1/7D archive producer/freshness forensic before any producer repair.
