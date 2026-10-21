# L1/L2 — Original 14-pattern WATCH receipt integrity and natural coverage

Date: 2026-10-21. Scope: Bottrade-Spot roadmap 8 Stages x 14 Patterns x 3 Lanes (L1 and L2).
Decision: SOURCE_RECEIPT_INTEGRITY_PASS / FULL_NATURAL_PATTERN_ACCEPTANCE_PARTIAL.

## Source and provenance

Existing original SMC geometry detectors (screener_v33/smc.py) are used in existing native_htf_structure_v1.py, then verified by the existing Opportunity Stage native_pattern_lane_watch_source_v1.py. No new geometry detectors, Strategy or canonical READY owner created in this change. Existing receipt model is SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1, representing observational WATCH only.

VPS evidence: /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts*.jsonl, including three original bounded rollover shards and the active one. A protected read-only evidence report was written to /mnt/spot/research/ops_audit_receipts/root/l1_l2_native_pattern_receipt_integrity_20261021T0551Z.json, permission 0600. 287+288+288+67 = 930 distinct original WATCH receipt IDs covering source timestamps from 2026-10-15 through 2026-10-21.

All 930 pass the new offline audit: canonical-json SHA256 receipt ID, no duplicates across shards, source Opportunity/Generation/MarketContext identity shape, source-as-of/candle cutoff/confirmation not from the future, exactly 14 named patterns per existing timeframe, and no READY/PAPER/Telegram/BE/LIVE authority. In this cohort all four 15m/1h/4h/1d timeframes were present. The on-demand validator intentionally also permits a legitimate PARTIAL WATCH without 15m when FAST 15m evidence is absent; it never invents a missing timeframe.

## Natural evidence, not 930 independent trades

14/14 pattern status labels were reported. 13/14 patterns produced some state other than UNAVAILABLE (which can include FAILED and FORMING), and only 12/14 produced at least one CONFIRMED observation in the historical cohort. SYMMETRICAL_PENNANT had no natural non-UNAVAILABLE observation. CUP_AND_HANDLE had FAILED observations but zero natural CONFIRMED. These facts do not establish those two detectors are defective; they establish natural acceptance is incomplete. Do not lower causal pivot or geometry thresholds to force confirmation.

The 930 receipts can cover repeated timepoints for the same market episode and Generation, and recurring pattern states. They are NOT 930 independent setups, trades, forward outcomes or profit observations. PASS_OBSERVATIONAL for FAST/MEDIUM/SWING means the closed-bar source was attested, not three qualified lanes or a new BUY/READY plan. Other strategy/parent/child promotion gates remain independently required.

## New bounded audit helper and tests

One offline on-demand ops script at scripts/ops/spot_v4_l1_l2_pattern_receipt_integrity_audit_v1.py reads ONLY explicitly selected existing source receipt shards and creates a NEW report (never overwrites). No source writes, Binance API, auto-scheduler, market collector, scanner, Service restart, READY/PAPER/BE/LIVE mutation or order. It fails closed if an input file changes mid-read.

Nine new standard-library unittest cases PASS, including exact legitimate 14-pattern WATCH, accepted missing optional 15m, forged SHA, duplicate archive row, missing or 15th label, future cutoff/confirmation, forged source time, invalid status, bad identity and unauthorized trade effects. Original native receipt replay: 930/930 PASS. This is NOT an L7 release, full pattern backtest or claim that the full original geometry test suite was rerun this turn.

A reproducible authorized offline command (choose a new protected report path):
python -B scripts/ops/spot_v4_l1_l2_pattern_receipt_integrity_audit_v1.py --source-dir /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1 --output /mnt/spot/research/ops_audit_receipts/root/new_timestamped_pattern_audit.json

## Roadmap next step

L1/L2 receipt-source integrity PASS; natural pattern confirmation acceptance PARTIAL. Next focus is original causal geometry source and positive/negative actual closed-bar evidence for L2 SYMMETRICAL_PENNANT and CUP_AND_HANDLE, not retroactive symbol joins or synthetic confirmations. After that L3 causal stage transitions and L4 independent MEDIUM/SWING parent with exact child can proceed, with L0/S8 release governance before any promotion.

Webanalisa (8866) remains disabled as requested, Bottrade Web (8877) and native BS/Signal Dev unchanged. All source changes here are offline research audit and tests, with no deployed runtime change.


## 2026-10-21 — Schema-compatible geometry reason continuation

Original SMC per-pattern status_reason was NOT included in the legacy signed v1.0 native WATCH receipt, so absence of natural CUP_AND_HANDLE/SYMMETRICAL_PENNANT confirmation cannot yet be decomposed by exact source rejection reason. New source-only WATCH schema v1.1.0 contains optional verified causal reason code per pattern. This ops validator now verifies both immutable v1.0 archives and future v1.1 reason-code bounds, without modifying the source shards. Natural 944/944 v1.0 compatibility verified at 2026-10-21T06:02:41Z. The Stage owner/runtime remains pinned to the prior release; no production v1.1 packets claimed. Full details docs/operations/SPOT_V4_L2_SOURCE_GEOMETRY_REASON_OBSERVABILITY_20261021.md.


### Future v1.1 Bottrade read-only consumer release boundary

The Bottrade presentation's native WATCH read model formerly supported only v1.0 immutable receipt packets. In the related source-only L2 follow-up, it was updated to accept v1.0 and v1.1, with strict v1.1 diagnostic-code validation and the same exact current original BS source identity/generation guard. This is NOT a deployed Web release. Its new source and the original Stage writer new source must pass their independent immutable SHA-pinned cutover/rollback gates before any runtime v1.1 publication; do not start Webanalisa on port 8866. No historical receipt edits. See docs/operations/SPOT_V4_L2_SOURCE_GEOMETRY_REASON_OBSERVABILITY_20261021.md.
