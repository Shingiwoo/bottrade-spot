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
