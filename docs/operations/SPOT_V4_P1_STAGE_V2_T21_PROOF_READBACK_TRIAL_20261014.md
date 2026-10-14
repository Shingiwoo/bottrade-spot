# BOTTRADE Spot Stage V2 — T21 synthetic post-fsync proof issuer/readback contract

Date 2026-10-14 WIB. Consolidated main-target PR #1200 parent T20 HEAD a7c9d19e3d1155151566c5129134a71fd50037c8. Original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Read-only root audit supplied by operator
The operator ran the proposed root read-only status command. Observed euid=0(root) inside that shell; spotv4bs UID979/GID973; dedicated root-only store /var/lib/bottrade-spot-s8/stage_v2_root_writer_v1 ABSENT; approval /etc/bottrade-spot-s8/APPROVED_STAGE_V2_WRITER.json ABSENT. SentinelX independently verified the two absent paths and unchanged main. This establishes **no existing dedicated broker or approval**, not permission to create them or evidence of a trusted release.

## T21 source-only contract gap
T10 verifier accepts a root HMAC packet when called with a trusted private key plus release/run/peer and validated native rows; it cannot know independently which filesystem bytes were fsynced or which reservation was durably consumed. T13 emits a local witness, T16 durable consumed record, and T20 returns read-only HOLD classification. A future reviewed signer must require all three to match the exact same committed receipt before even considering issuance; must not sign a client-supplied receipt ID.

## Implemented, deliberately non-production
Source: scripts/ops/spot_v4_s8_p1_v2_t21_trial_issuer_readback_20261014.py.
- Explicitly TEST-ONLY and REFUSES to execute as euid=0. There is no production command/daemon/root key path or service configuration.
- Uses a synthetic private 0700 store, bounded existing 0600 ledger and lock, O_NOFOLLOW and shared nonblocking flock. Reuses T14 private storage, T16 validated consumed journal and T20 matching ledger/reconciliation. A reservation without a corresponding row or an unmatched/unattributed row cannot be signed.
- Verifies exactly one native receipt after a synthetic verified seed; checks receipt ID/old count/prior tail/source release/run versus consumed reservation AND T13 witness. Reopens the actual native ledger fd, fstat-verifies device/inode/size, performs bounded offset pread, checks on-disk SHA256 payload against fsync witness and requires byte-identical canonical JSON serialization of the exact validated native row. Rejects stale/forged offsets, inode, digest, size, noncanonical serialized bytes and a competing lock holder.
- Constructs a synthetic T10 schema-compatible WATCH-only HMAC packet with fixed expected transient unit, code-release executable, run, root-reservation identity and given producer identity. Runs existing T10 verifier on this packet for **contract compatibility only**. Test key is caller-supplied, not root-protected; connected socket peer is injected and not independently observed here.
- Always returns root_issued=false, actual_peer_verified=false, native_writer_attributed=false, runtime_acceptance_authorized=false, automatic_retry_authorized=false, decision_authority=NONE and execution_effect=NONE. The synthetic T10 HMAC is NOT production authorization and MUST never be supplied to T9 natural-once as proof.

## Explicit remaining security gaps
Matching disk bytes and synthetic HMAC do not prove that fsync completed durably on an independently root-controlled device, nor that the UID979 signer/provenance is authentic. T21 operates read-only and has no root-only ledger store or protected signing key. Future service must be independently security-reviewed: sole root-owned writable journal, real SO_PEERCRED/SO_PEERPIDFD/SCM_CREDENTIALS at the actual accepted socket pinned through native fsync, independently approved exact SHA and native source packet validation, atomic-at-most-once root journal, protected root key, durable verified receipt/signature and a crash reconciliation policy. Only then obtain G1 review, exact merged main SHA, immutable release manifest and separate G2 root approval; then natural closed 1H Stage/Pattern/FAST-MEDIUM-SWING and bounded market UDS QA. None is complete here.

Documentation checked 2026-10-14:
- Linux AF_UNIX socket credential semantics https://man7.org/linux/man-pages/man7/unix.7.html (connect peer versus per-message sender)
- Linux secure pathname resolution https://man7.org/linux/man-pages/man2/openat2.2.html
- Binance official Spot REST https://developers.binance.com/en/docs/products/spot/rest-api (no market/order code changes)

Status: T21_SYNTHETIC_READBACK_HMAC_CONTRACT_SOURCE_QA / G1_INDEPENDENT_REVIEW_PENDING / G2_ROOT_NATIVE_ISSUER_NOT_IMPLEMENTED / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Source QA evidence — 2026-10-14 WIB

- Original T21 source SHA 9745bba3c2a6fbbb8e67794ae0fbb27dfb96d522, unchanged original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- 18/18 T21 focused PASS; T20+T21 31/31 PASS; selected combined source-behavior 1508/1508 PASS across 77 files, 11 warnings, 6 subtests, 24.49 seconds. Four original SHA-pinned immutable manifest suites excluded without modification. Not full repository CI.
- Document Sync and Canonical Governance PASS against main, research READY deny and BS/BE separation preserved.
- Post-QA maintenance: replaced Python assert of T10 verification with a mandatory fail-closed explicit comparison (assertions disappear under python -O); T20/T21 focused 31/31 PASS. Full integrated suite repeated on final code separately.
- Synthetic key and peer input demonstrate schema compatibility only. No protected root key, issuer, actual native receipt process attribution or root store/approval.

## Final source regression confirmation — 2026-10-14 WIB

- Post-security-fix tested exact SHA 39d881045166cac76f0668425a847fccb6c0e951, selected source behavioral regression 1508/1508 PASS from 77 files (11 warnings, 6 subtests) in 23.61 seconds.
- Four historic exact release SHA manifest suites omitted unchanged; Documentation Sync PASS, Canonical Governance PASS vs unchanged original main. Native Stage runtime is NOT proven.
- This post-fix full suite confirms mandatory T10 proof comparison remains effective even if Python assertions are optimized away.
