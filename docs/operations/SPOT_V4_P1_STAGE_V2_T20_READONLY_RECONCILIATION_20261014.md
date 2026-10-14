# BOTTRADE Spot Stage V2 P1.1 T20 — read-only consumed reservation/native receipt reconciliation

Date 2026-10-14 WIB. Parent consolidated PR #1200 at T19 HEAD 6e10431518b45be03b04e91ee5704e80d5257445. Original main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Confirmed T16 post-crash problem
T16 writes and fsyncs a consumed reservation before the native V2 append. This is safe at-most-once semantics but may leave consumed-token/no-receipt after a crash, or a receipt with no matching consumed token if a noncompliant writer bypasses the broker. Automatic retry after either case is not permitted. Without a read-only reconciliation, a future broker operator cannot distinguish matched, missing, displaced and unattributed receipt states.

## T20 source-only repair
Added scripts/ops/spot_v4_s8_p1_v2_t20_reconciliation_trial_20261014.py:
- Test-only interface takes an already-open trusted private directory FD, a synthetic test owner UID, and a trusted-prefix count provided by a test fixture only. **No production root entrypoint, root path/UID override, signer, socket service, write/open-for-append, fsync, automatic retry or order action.**
- Pins existing private root-style ledger and reservation register under nonblocking shared flock on the same checked lock as the T16 exclusive writer, without creating missing files. Reuses T14 directory/ledger/lock security preflight, bounded digest-validated ledger reader, full native V2 causal chain checks and T16 consumed-journal validation. Inconsistent bytes or in-use writer fail closed.
- Reconciles each consumed reservation with exactly the native receipt expected at old ledger count and old tail hash. Flags observed exact source-SHA receipt, burnt reservation/no receipt, displaced receipt, mismatched old tail/release, duplicate claims, missing record, or extra native rows lacking an associated consumed reservation. Produces only HOLD_FOR_INDEPENDENT_ROOT_REVIEW even for perfectly matched disk rows.
- All results explicitly report root_attestation_valid=false, sole_writer_proven=false, root_signature=None, automatic_retry_authorized=false, requires_manual_reconciliation=true, and all READY/PAPER/Telegram/BE/LIVE mutations false. **An on-disk receipt alone does not independently prove what process fsynced it.**
- Hardened T16 JSONL parser against duplicate object keys and NaN/Infinity, which may otherwise be silently normalized before checking its digest. Existing T16 synthetic append fixtures remain compatible.
- A verified baseline seed must be independently attested by future production broker; synthetic test_trusted_preexisting_rows is not a production mechanism. This trial does not solve two-file atomicity, privileged mount/ACL/FD bypass or a source forged by UID979. Native Stage V2 owner remains BS-owned and root-only store is still absent.

## Synthetic evidence and negative scenarios
Temporary private fd-based storage; tests for valid consumed/native matching, crash after consumed-before-append, future reservation with another receipt at same old count, mismatched source/parent, unjournaled native append, corrupted native digest, truncated/duplicate/nonfinite consumed journal, lock contention, two token claims to one receipt, and invalid trusted-prefix fixture. No actual protected UID979 run, sealed root signer, trading, Binance REST, natural closed 1H Stage/Pattern/FAST/MEDIUM/SWING or public UDS cutover.

## Remaining trusted production gates
1. Independent security review of consolidated PR #1200 and fixed root-owned sole append service, including real connected Linux SO_PEERCRED + SO_PEERPIDFD + message SCM_CREDENTIALS + exact UID979/GID973/cgroup/executable SHA.
2. Root-issued durable single-use reservation and independent native-source validation; fsynced append and root-private signature from the same sole writer. A consumed but missing receipt stays HOLD/manual reconciliation.
3. Approved merged-main immutable exact release, authorized root marker, then natural Stage/Pattern/Lane/U DS/P1 tests. BE executes exchange actions only after separate approval. Zero READY/PAPER/BE/LIVE/Telegram changes by this research.

Official references checked 2026-10-14: Linux unix(7) https://man7.org/linux/man-pages/man7/unix.7.html ; Binance Spot REST https://developers.binance.com/en/docs/products/spot/rest-api and Spot Market https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No trading/API change was made.

STATUS: T20_READONLY_RECONCILIATION_SOURCE_QA / G1_REVIEW_PENDING / G2_TRUSTED_ROOT_SOLE_WRITER_MISSING / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Committed source QA — 2026-10-14 WIB

- Exact tested SHA: bb562f8d06709154077121e73d7fc8c71a385a57; unchanged original main: aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. Cumulative changed main paths: 107.
- T16+T20 focused 22/22 PASS with real temporary private files and shared-flock read-only audit, negative crash, alternative later commit, displaced native receipt, altered tail/source, unjournaled receipt, journal corruption/truncation/duplicate keys/nonfinite values, lock contention and duplicate receipt claims.
- Selected source behavioral regression Stage/P1/S8/SMC/Pattern/Lane: 1490/1490 PASS across 76 test files; 11 warnings, 6 subtests; 24.47 s. Four older immutable exact-SHA manifest suites intentionally excluded unchanged; not a full repo/release/runtime test.
- DOCUMENTATION_SYNC=PASS; CANONICAL_GOVERNANCE=PASS against main. Research READY denied, LIVE hard block, BS/BE ownership protected.
- The observed persisted bytes are NOT process-to-fsynced-receipt provenance and T20 intentionally returns HOLD for every possible outcome.
