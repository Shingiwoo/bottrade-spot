# BOTTRADE Spot P1.1 G2.4 — real broker process death and native candle provenance negatives

Date 2026-10-14 WIB. Original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6; source baseline PR #1200 c7d68311f789aa1e527d274c60586a8a857cab6b.

## What is real in this test
- The G2.1 listener accepts a real AF_UNIX connection from an independent subprocess; the G2.2/G2.3 native journal/ledger fsync and synthetic MAC path is executed by a SEPARATE sandbox broker OS process (multiprocessing fork, not a thread).
- Failpoints intentionally call os._exit(86) from the broker child; the process exits abruptly without an application-level exception handler or reply. Linux kernel releases its native flock and socket descriptors. A fresh server/client connection then attempts the same native reservation.
- Crash checkpoints: before consumption (no journal/no native receipt; retry permitted as no token was ever consumed), after durable journal consumption (token burned/native absent; retry HOLD), after native fsync (token burned/receipt persisted, no signed response; retry HOLD), and after T22 synthetic test MAC but before socket reply (token burned/receipt persisted; retry HOLD).
- T20 read-only recovery classifies the actual disk states. EVEN when bytes are exactly present, a match is only OBSERVED_EXACT_RECEIPT_WATCH_ONLY; every reconciliation is HOLD_FOR_INDEPENDENT_ROOT_REVIEW. No root signer authenticity or natural trading acceptance is inferred.
- Other negative tests: same token with newly recomputed transaction and mutated event_kind after crash is denied; torn/truncated appended native ledger fails closed; client changes symbol or reuses the same/old candle close and recomputes receipt+transaction digests, still denied.

## Real causal vulnerability repaired
Existing T15 native broker validator checked the 1H source bar monotonicity against its episode parent and required evaluated_at within the reserved run window, but did NOT require native receipt source_close_time <= evaluated_at. A synthetic request could set source_close_time to a future bar at 03:00 with evaluated_at 02:00:20, recompute receipt and transaction hashes and be accepted by the actual G2.2 socket->fsync path. New G2.4 negative test demonstrated this exact bug before repair.

T15 now parses source_close_time as an aware timestamp and explicitly rejects future close_time relative to evaluated_at or trusted checked_at with NATIVE_SOURCE_CLOSE_AFTER_EVALUATION. Existing T15 chain/linkage checks still apply; this rule is only a NECESSARY temporal bound, NOT independent authentication of Binance closed candles, upstream source release, symbol/interval or actual 1H market provenance. The broker must still fetch/verify owner-source packet independently before root signing.

## Still unproven
- Kernel crash injection is PROCESS failure (os._exit), not host/power failure; no fsync power-fail hardware guarantee or journaling filesystem durability test.
- All files belong to the sandbox test UID; mode0600 does not establish root-vs-UID979 sole writer. User's disposable DAC result G22_ROOT_DAC_DENY=PASS is only for that temporary UID0-owned path.
- No root native writer installed, no root-held key or approved durable reservation issuer, no independent live 1H candle source check; G2.2/G2.3 root gates remain HOLD.
- G1 independent review, merged-main immutable exact SHA release and natural 1H Stage/Pattern/3-Lane acceptance remain pending. Do not activate READY/PAPER/BE/LIVE/Telegram.

Linux references checked 2026-10-14: https://man7.org/linux/man-pages/man7/unix.7.html (SO_PEERCRED/SCM_CREDENTIALS), https://man7.org/linux/man-pages/man2/openat2.2.html . Binance Spot market REST: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance API calls or trading code changed.

STATUS: G2_4_REAL_PROCESS_CRASH_REPLAY_PASS / G2_4_FUTURE_BAR_REJECTION_PASS / G2_4_INDEPENDENT_CANDLE_SOURCE_HOLD / G2_ROOT_OWNER_SIGNER_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Exact SHA source QA evidence — 2026-10-14 WIB

- Source SHA 749f90a6288a4aac61dd5ee4efffc527ad23689c, 13/13 G2.4 focused tests PASS; selected 82-file Stage/P1/S8/SMC/Pattern/Lane regression **1585/1585 PASS** on second full run, 11 warnings, six subtests.
- First integrated run at this SAME SHA had 1584 PASS / one test FAILED: public-market UDS broker fake upstream timed out after 3s, producing BrokenPipeError in test_saturated_server_rejects_without_upstream_or_waiting. This test file and its implementation were NOT changed by G2.4. Isolated broker suite rerun 7/7 PASS; exact same selected integrated suite rerun 1585/1585 PASS. Track its timing flakiness for release CI: an all-green rerun does not erase earlier failure.
- Documentation Sync PASS and Canonical Governance PASS against unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. Four historic exact-SHA immutable manifest suites intentionally omitted unchanged; NOT full repository/real root/power-loss acceptance.
- Real process hard death used os._exit(86) in separate unprivileged server OS process; it does not simulate whole-host power loss. No protected UID979 Stage source or separate trusted closed-1H upstream attested.
