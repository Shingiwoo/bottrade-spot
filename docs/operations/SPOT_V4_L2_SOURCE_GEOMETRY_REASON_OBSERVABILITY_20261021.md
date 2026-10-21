# L2 — Source-exact geometry status_reason in native Stage WATCH

Date: 2026-10-21. Source only; **NOT DEPLOYED to native Stage writer**.

## Roadmap gate and observed gap

The owner-approved 8 Stage x 14 Pattern x 3 Lane implementation remains partial. L1/L2's existing 14 SMC detectors in screener_v33/smc.py already return a detailed status_reason alongside UNAVAILABLE/FORMING/CONFIRMED/FAILED. But screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py used to project only pattern_status, direction, source_close_time and confirmation_close_time. The original bounded native WATCH receipt ledger omitted status_reason, so a producer-consumer analysis of historical WATCH *cannot distinguish* rejection reasons such as NO_CONFIRMED_SYMMETRICAL_GEOMETRY from more specific cup/rim/handle gates. Do NOT claim reasons were present in historical signed receipts and do NOT reconstruct them by symbol or later candles.

Natural original source archive: offline read-only audit at 2026-10-21T06:02:41Z verified **944** native WATCH records, 14/14 label schema, 13/14 with any state besides UNAVAILABLE, 12/14 with at least one CONFIRMED; SYMMETRICAL_PENNANT never had any non-UNAVAILABLE state and CUP_AND_HANDLE had FAILED but no confirmed receipt. These are repeated WATCH snapshots, not 944 independent trading episodes. The source itself does NOT prove either detector is broken or correct on every market. Original protected audit: /mnt/spot/research/ops_audit_receipts/root/l2_legacy_watch_schema_compat_20261021T0610Z.json, permission 0600.

## Bounded exact-source diagnostic patch

The existing original WATCH receipt builder now has schema_version 1.1.0 for FUTURE approved source releases and an additive per-pattern status_reason on CAUSALLY VERIFIED source frames only:
- The original SMC item must itself declare causal_boundary_verified=true and have a valid source_close_time not later than the verified closed_bar_cutoff; otherwise status_reason=null.
- Only bounded uppercase original reason codes ([A-Z][A-Z0-9_]{1,95}) are exported. Free-text, price forecasts, fake BUY fields and invalid/missing reasons become null, never inferred or promoted.
- The same original source Opportunity, Generation, MarketContext, episode, closed-bar chronology, confirmed geometry and single canonical Stage owner remain compulsory. Receipt SHA256 still covers the new field. Native FAST 15m is included ONLY when its separate exact 15m source is verified. If D1 source is future or 15m episode mismatches, their new diagnostic never appears.
- Existing L1/L2 status/geometry rules, pattern eligibility, confluence/admission, READY/PAPER/Telegram/BE/LIVE, order and Web presentation are NOT changed. The new diagnostic neither changes a detector status nor qualifies an entry.

Historical native receipts are immutable schema 1.0.0. The offline original native receipt validator now explicitly accepts both v1.0.0 historical rows and v1.1.0 future rows; v1.1 requires a correctly bounded optional reason field on every pattern and fails closed on arbitrary reason/BUY text, missing reasons or invalid version. Old receipts remain unmodified. New receipt IDs differ because both schema and optional source reasons are included in the hash. There is NO migration that rewrites or backfills signed archived records.

## Tests / release boundary

Five newly added hermetic native source projection tests PASS: 4H/1H/D1 separate original source reason, synthetic 15m causal reason, missing future D1 and wrong FAST episode, bad/free-text reason and unauthenticated Generation. The updated original receipt audit has eleven passing unittest tests (including two schema cross-compatibility/negative-control additions). Bottrade's existing read-only native WATCH consumer previously enforced schema 1.0.0. It now accepts precisely schema 1.0.0 (historical) and 1.1.0 (future), enforcing bounded diagnostic code/null on every v1.1 pattern before accepting the hash/current-generation packet. It does NOT turn UNAVAILABLE diagnostic rows into a tradable coin score or surface a new UI BUY; invalid or missing v1.1 reason fails closed. Four new Web read-model compatibility tests PASS, including original v1.0, future safe v1.1, forged free-text reason and wrong Generation. Its live deployment must be coordinated with any future original Stage owner release. Webanalisa 8866 remains off, while the existing Bottrade presentation 8877 is untouched.

Total **20 new/updated focused unit tests PASS**. Natural old schema regression audit **944/944 PASS**; no new Binance calls or native market replay. Positive reason fixtures are synthetic tests, NOT confirmed natural CUP/SYMMETRICAL_PENNANT detection.

Deployment remains **SOURCE-ONLY HOLD** for BOTH the native Stage writer and the Bottrade read-only Web consumer. Original Stage writer executes as part of live Unified BS, and earlier release security pins/immutable artifact acceptance apply. Do not directly edit its live Python source, restart BS/Signal Dev/Web, repoint current, resubmit old oneshot tokens, or alter existing original receipts. Deploy new WATCH schema only in a separate explicitly authorized L0/S8 Stage-owner cutover with release manifest, source hash, legacy ledger compatibility, protected-state parity and immediate rollback. The native writer and current logged WATCH remain schema 1.0.0 until such release is accepted. No Webanalisa change: port 8866 remains off; Bottrade Web on port 8877 stays active.

## Follow-up exact gate

Once v1.1.0 is separately deployed with proper authority, collect fresh original same-generation native closed-bar reasons for SYMMETRICAL_PENNANT and CUP_AND_HANDLE. Compare actual rejection reason distribution, pivot anchors, and timeframe availability. If original geometry shows a demonstrable error, fix only that detector with positive + adversarial causal tests; do NOT loosen thresholds for the sake of a nonzero CONFIRMED count. After L2 natural diagnostic acceptance, proceed L3 stages, then L4 independent MEDIUM/SWING parents and child Generation, governed by L0/S8.


## Later current L0/S8 release gate check: 2026-10-21

Immutable existing WATCH ledger continues to produce valid v1.0 receipts. The expected native Stage v1.1 app module could not be located at the presumed active BS app source path, while the active Bottrade native WATCH consumer still accepts only v1.0. An explicit hash-pinned, no-network read-only release preflight returned HOLD_DO_NOT_DEPLOY_WATCH_V11 (8 new tests PASS); it is not permission to replace the producer or Web service. Full details: docs/operations/SPOT_V4_L2_WATCH_V11_RUNTIME_RELEASE_PIN_GATE_20261021.md.
