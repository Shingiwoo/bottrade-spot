# Spot V4 P1.1 T13 — native V2 append CAS + local fsync witness

Date 2026-10-14 WIB. Parent T12 PR #1196 SHA 641ba32d7dfd1370448e0792a95c4149bc34104f. Main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. SOURCE ONLY. No root, service, release or exchange mutations.

## Confirmed source defect and change
The existing native Stage V2 owner adapter _append_checked(dirfd, receipt, expected_count) validated ONLY nonnegative expected_count, not actual ledger length or last receipt at append time. The owner flock serializes cooperative writers but does NOT attest a concurrent same-UID non-cooperative writer.

T13 requires the exact expected prior receipt digest in addition to expected_count. Before native V2 append, it:
- Confirms the candidate receipt's own digest and previous_v2_receipt_id agree with the verified expected tail.
- Reopens and rehashes the bounded ledger under the original owner's exclusive flock; rejects mismatched row count, last digest, malformed hashes, changed inode/file size. Never silently creates a missing ledger when expected_count is positive.
- Preserves O_APPEND, O_NOFOLLOW, private 0600 files, bounded payload and fsync(fd) + fsync(dirfd). After fsync validates inode/size and returns an optional owner-local witness with exact native receipt_id, prior digest, dev/inode, start/end file offsets, payload sha256, and fsync flag.
- Updates the existing native seed and T1/T2 transition writers to pass the expected tail. Native V1/V2 receipt schema, Stage detection, 55s child, Binance REST, BS/BE and READY/PAPER/BE/LIVE/Telegram remain unchanged.

## Trust limit
The returned witness is made by the local writer and is NOT independent root-signed process-to-receipt provenance. Same-UID hostile writers that ignore the owner flock can race file checks. A future separately reviewed root-supervised sole append broker/issuer must independently enforce writer identity and lock ownership while committing native receipt bytes before any positive one-shot Stage acceptance; no such broker or signer is present. T9 continues UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY / exit 3; T10–T12 remain inert contracts.

## QA boundaries
New tests/test_spot_v4_stage_v2_t13_append_cas_fsync_20261014.py covers real private temp ledger and fd fsync offset/witness consistency, stale count, forged last parent, hash corruption, competing writer and missing file. These are fixtures, not natural closed-1H Stage, Pattern/FAST-MEDIUM-SWING evidence, actual UID979 packet inspection, or root sign-off. Historic frozen release 45/57/64/69-path manifests must continue to reject the changed SHA. No runtime source tree merged and no cutover permitted.

Official references checked 2026-10-14: Binance Spot Market https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux SO_PEERCRED https://man7.org/linux/man-pages/man7/unix.7.html . No exchange call performed.

**Status:** T13_NATIVE_APPEND_SOURCE_QA / G1_REVIEW_PENDING / G2_TRUSTED_RECEIPT_ATTESTOR_MISSING / P1_RUNTIME_HOLD / P2–P5_PENDING / NO_CUTOVER.

## Committed-source T13 QA receipt — 2026-10-14 WIB

- Source-tested exact Git SHA **bb90b7e92e447041f28d1789df41597112c75a06**; main unchanged at **aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6**. Main-to-T13 cumulative 87 changed paths / 2972 Git tracked entries.
- Focused Stage V2 native owner/writer/T13 regression: **53/53 PASS** using temporary private owner ledgers. Selected combined Stage/V2/Pattern/Lane/S8/UDS/native/SMC behavioral suite: **69 test files** (four fixed historic manifest suites excluded).
- Initial integrated run **1381 PASS / 1 FAIL** in a pre-existing S8 public market broker bounded-concurrency timing fixture (BrokenPipeError on an overloaded fake connection; blocked fake upstream call timed out while waiting for a threading.Event). No broker source or test was changed. Focused rerun of that broker test module: **7/7 PASS**. Full unchanged integrated suite rerun: **1382/1382 PASS** in 19.42 seconds, 11 warnings, 6 subtests. This is evidence of timing sensitivity, not conclusive proof of absence of flaky tests; both outcomes retained for review.
- DOCUMENTATION_SYNC=PASS and CANONICAL_GOVERNANCE=PASS against original main, research READY ban/LIVE hard block/BS-BE ownership.
- Four old release-immutable 45/57/64/69-file suites intentionally not eligible for a changed SHA and omitted without modifying/xfailing them. This is not full-repository QA or a deployment acceptance.
- There is **no root signer, root-only broker, verified UID979 Stage event, approved marker, real 55-second market UDS timing, Pattern or lane natural promotion, trading effect or production cutover**.
