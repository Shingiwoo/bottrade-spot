# BOTTRADE Spot P1.1 T15 — native Stage V2 broker transaction core trial (SOURCE-ONLY)

Date: 2026-10-14 WIB. Parent T14 PR #1198, final SHA 0e2b70b90bab63f66546cb1285d58fff22499dbf. Canonical main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. NO_ROOT_ACTIVATION / NO_CUTOVER.

## Findings from repository/VPS inspection

The current BS owner directly fsyncs Stage V2 receipts into BS-UID private state using its original lock, despite T13 count/hash CAS. T14 only checks whether a **separate future** root-owned directory and ledger would be privately held. It does not provide an append broker. Previous T10 HMAC proof and T11–T12 AF_UNIX SO_PEERCRED/SO_PEERPIDFD identify future process evidence but do not bind actual fsynced native receipts to a trusted root commit. All previous stacked PRs remain draft/unmerged and the dedicated root store plus Stage writer approval marker are ABSENT.

## T15 bounded source implementation

Added scripts/ops/spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014.py.

- Pure validator for an explicitly versioned WATCH_ONLY, no-effect native Stage V2 append transaction. Strict required fields, bounded canonical JSON size (200 KB), SHA256 transaction digest, exact expected run ID, immutable source SHA and root reservation SHA256 and a 20-minute-or-shorter timestamp window.
- Required peer evidence fields mirror future T12 kernel-origin SO_PEERCRED + SO_PEERPIDFD inspector: exact UID979, positive integer PID and start ticks, matching systemd transient unit/cgroup. These values are only trusted if supplied by a *future independently reviewed root service directly from the kernel*; accepting client-supplied JSON would defeat provenance.
- Checks expected existing owner ledger count and last hash, full native receipt digest, source SHA and no READY/PAPER/Telegram/BE/LIVE authority, plus original V2 episode chain/parent/cross-closed-bar invariants. The native owner chain and fsync code remain reused without changing V1/V2 receipt schema.
- An explicitly internal, synthetic-only function obtains nonblocking exclusive flock on the candidate root-private lock, rechecks the T14 storage precondition (test owner UID injected only in fixture), validates the full actual bounded ledger and candidate transaction, then appends exactly one native receipt via the T13 CAS/fdatasync writer. Returns the transaction ID, native receipt ID and file-offset/fsync witness marked TEST_ONLY with root_signature=None, run_provenance_verified=false and exclusive_writer_proven=false.
- No socket listener, no root-only public append entrypoint, no root key or signature, no actual /proc or Binance call, no UID979 process, no systemd-run, no BS runtime registration and no change to existing T9 natural once. The root-only store and approval marker remain ABSENT.

## Scope and blocking trust gaps

This trial does **not** implement genuine sole-writer enforcement or full anti-replay authorization. Same native transaction retry is rejected when the ledger count/tail change; this does not stop a fresh different receipt from reusing a root reservation without a durable root-only single-use reservation journal. The trial takes a caller-provided peer dictionary and run context for fixtures: that is NOT production authentication. A malicious same-UID producer might self-assert valid native fields unless the broker independently verifies protected source packets. Two-file ledger/journal crash-atomicity or repair protocol, real kernel peer lifetime, root service binary/executable trust, inherited sockets, mount/ACL isolation, and actual durable root-signed per-run receipt proof need independent design and negative testing.

A future reviewed deployment must provide a single privileged writer that owns the only write-accessible native V2 store, retrieves authenticated peer identity from the *connected socket* using T12, uses a separately root-issued and consumed durable single-use run reservation, independently validates native source packets, and commits plus signs the exact same fsynced receipt under one controlled append path. Do not use the root signature in T10 as a substitute for proven write origin. The original BS writer must be disabled/retired for this isolated store before claiming sole writer. T9 continues UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY / exit 3, no positive acceptance.

## Test evidence and external documentation

New tests/test_spot_v4_stage_v2_t15_broker_transaction_core_20261014.py uses actual private temporary files and synthetic Stage V2 native seed/transition, without network/root/market access. Positive fsync witness matches bytes, negative tests cover repeated receipt/replay, wrong root-run/reservation/release/window, altered native hash, wrong UID/PID/cgroup, unsafe directory, concurrent flock contention and schema authority escalation.

Checked public references 2026-10-14: Binance Spot general REST https://developers.binance.com/en/docs/products/spot/rest-api and Linux AF_UNIX SO_PEERCRED https://man7.org/linux/man-pages/man7/unix.7.html . There are no Binance API modifications; market broker UDS, Pattern, FAST/MEDIUM/SWING and exchange orders remain unchanged.

Gates: review and merge stacked PRs, freeze new exact-SHA immutable release after merged main, independently reviewed root signer/broker/store and durable reservations; bounded actual UID979 market UDS ≤55s, natural closed 1H Stage T1/T2, Pattern and FAST/MEDIUM/SWING evidence before runtime promotion.

STATUS: T15_TRANSACTION_CORE_SOURCE_QA / ROOT_BROKER_NOT_DEPLOYABLE / G1_REVIEW_PENDING / G2_SINGLE_WRITER_AND_RESERVATION_UNIMPLEMENTED / P1_RUNTIME_HOLD / P2–P5_PENDING / NO_CUTOVER.

## QA on exact committed source — 2026-10-14 WIB

- Commit tested: **ea19fe08a879ad10a74f95fb35c35388ab032764**; original main remains **aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6**. Cumulative main-to-T15 changed paths: 93; Git tracked tree file entries: 2978.
- T13/T14/T15 **64/64 focused PASS** after adding native receipt digest check. T15 standalone **23/23 PASS** includes real private temporary file append and repeated native-transaction denial. Neither is privileged runtime evidence.
- **1434/1434 selected integrated Stage/P1/SMC/Pattern/Lane/S8 UDS source behavior PASS** (71 files, 11 warnings, 6 subtests) on unchanged tested source in 22.19 seconds.
- Four frozen historic exact-SHA manifest test suites excluded: source tests for older 45/57/64/69-file releases must remain historical and cannot authorize this code. Not modified, not marked xfail. Full repo/release acceptance NOT claimed.
- DOCUMENTATION_SYNC=PASS, CANONICAL_GOVERNANCE=PASS vs unchanged original main, research READY denied and LIVE order hard block preserved. Worktree clean at tested code SHA.
- T15 is only a source fixture helper; no privileged root-only store, run approval marker, root single writer, signer, single-use durable reservation, fsynced producer attestor, actual UID979 natural Stage/Pattern/3-Lane or 55s UDS observation. G1/G2/P1 runtime remain HOLD.
