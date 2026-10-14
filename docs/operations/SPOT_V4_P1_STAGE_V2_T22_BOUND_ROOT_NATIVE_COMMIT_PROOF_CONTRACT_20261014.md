# BOTTRADE Spot P1.1 Stage V2 T22 — committed native receipt proof V2, SOURCE ONLY

Date 2026-10-14 WIB. Parent consolidated Draft PR #1200 HEAD 57df7273afdf274c0310c98bf637a86b72cb941d; unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. NO_CUTOVER.

## Verified T10/T21 contract gap
The T10 HMAC root-supervisor schema signs run ID, release SHA, process identity, reservation token and native receipt IDs. It does not bind the consumed journal digest, ledger device/inode/append offsets, or canonical native payload byte hash. T21 reads those values in synthetic tests, but a signed V2 envelope must bind them to stop a real signer regressing to mere claimed receipt IDs.

## T22 source-only proof V2 verifier
Added scripts/ops/spot_v4_s8_p1_v2_t22_committed_proof_contract_20261014.py.
- Versioned SPOT_V4_STAGE_V2_ROOT_NATIVE_COMMIT_PROOF_V2 requires exact run/reservation/source SHA, expected transient systemd unit and interpreter path, kernel peer UID979/GID973/PID/start ticks/cgroup, consumed/signed times, native receipt ID/parent/count, journal consumption digest, fsynced canonical native JSON payload SHA256, ledger device/inode/start/end offsets, and no-trade scope.
- Verifies against provided test peer context, full native causal ledger chain and all native receipt digests, consumed journal identity/record hash, T13 fsync witness, byte-identical canonical payload, and constant-time HMAC check. Missing expected peer GID is rejected.
- Rejects changed release/reservation, altered journal digest/content, forged native receipt/count, mismatched inode/device/offset/hash, invalid signature time, UID/GID/PID/cgroup/unit, READY/ORDER effects, and wrong key.
- Exposes ONLY a test verifier, never signs, never opens root secrets, never starts a server/service, never writes a ledger or authorizes runtime. Return always says root_issuer_authenticated=false, native_producer_authenticated=false, exclusive_root_writer_proven=false, runtime_acceptance_authorized=false, automatic_retry_authorized=false.
- Synthetic HMAC/peer/byte fixtures are NOT trusted operational proof. T9 natural once still correctly blocks unattributed transition exit 3; no root signer/marker/store exists. The real broker must independently establish socket sender process lifetime, native source packet origin and privileged sole-writer fsync, rather than trusting asserted client metadata.

## Remaining gates
G1 independent review of consolidated PR #1200; G2 root-owned sole append service, root-held secret, trusted exact release, real UID979/GID973 accepted socket and consumed single-use token, native packet provenance and root-issued commit proof; root provisioning and security negative tests; immutable SHA from reviewed merged main; protected natural closed-1H Stage/Pattern/FAST-MEDIUM-SWING + bounded market UDS. Separate approval before READY/PAPER/BE/LIVE/Telegram or trade activation.

Root audit: user observed UID0 root; account spotv4bs UID979/GID973; root broker state directory and approval marker both absent. SentinelX read-only audit agreed. No root mutation performed.

Public reference checked 2026-10-14: https://man7.org/linux/man-pages/man7/unix.7.html and https://developers.binance.com/en/docs/products/spot/rest-api . No Binance order or credential change.

STATUS: T22_SOURCE_QA / G1_REVIEW_PENDING / G2_ROOT_BROKER_MISSING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Committed-source QA evidence — 2026-10-14 WIB

- Exact first tested T22 source SHA a730090545ae7f686cffde59b4634ac85a13e3ed; original main unchanged aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- New T22 strict witness/journal/native HMAC compatibility focused **29/29 PASS**. Combined selected Stage/P1, S8 public market UDS, SMC, Pattern/Lane and root-store source behavior **1537/1537 PASS** across 78 files, 11 warnings and 6 subtests, 23.47 seconds.
- Four historic fixed/exact-SHA immutable manifest suites omitted unchanged. Not a full repository QA, immutable merged release test or protected natural 1H Stage/Pattern/Lane proof.
- Documentation Sync PASS and Canonical Governance PASS (research READY denied, LIVE order block, BS/BE separation, no paid GitHub Actions changes) against untouched main, 113 cumulative changed paths.
- GitHub repo collaboration read-only check: only Shingiwoo listed with collaborator access; PR #1200 has no requested reviewers, remains DRAFT/CLEAN but no CI checks reported. CLEAN is a Git merge-conflict signal, NOT G1 approval.
- T22 is an additional contract, NOT G2: there is still no root-held signing key, root-only sole writer, independently observed kernel peer-through-commit or real run provenance.
