# BOTTRADE Spot P1.1 T10 — root-verified Stage V2 run proof (SOURCE CONTRACT ONLY)

Date: 2026-10-14 WIB. Source parent: T9 PR #1193 SHA 8412e09f7b6136222c6ba786225d3026e752d5d8. Canonical main: aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. No root approvals or service deployment.

## Confirmed source risk
T9 forbids an exit-0 result if a valid V2 transition merely appears during the one-shot time window. A hash-chained Stage receipt proves that the event was published, but not **which running transient** published it. Environment run_id or timestamp alone can be spoofed or correlated incorrectly.

## New standalone source contract
The new script scripts/ops/spot_v4_s8_p1_v2_t10_root_run_proof_contract_20261014.py is a strictly typed HMAC-SHA256 verification utility for a **future independent root-supervisor attestor**. It does not sign, read secrets, run processes, or change READY. Inputs: an externally/root-provisioned 32+ byte private HMAC secret; the future root supervisor proof; exact source SHA, root reservation hash, run_id, start/check times and already validated V2 owner receipt states.

The verifier binds:
- Exactly matching model and root-supervisor identity, immutable release Python path, exact systemd unit name plus cgroup, UID979, positive kernel PID and process start ticks.
- Exact root-created reservation SHA256, run_id and release SHA, signed_at within a bounded root reservation and subsequent check time (max 1200 seconds), and timezone-aware timestamps.
- 1 to 5 distinct native transitioned Stage V2 receipt IDs only in the appended suffix of already hash/chain/episode-validated ledger rows, each same release, native prior Stage and parent receipt, non-PRE_GAINER target, native event kind and in-window evaluated_at.
- Root HMAC over canonical JSON with constant-time compare_digest. No secret or production key in repository. Test fixture secret is synthetic only.

**Root issuer is NOT implemented.** The HMAC does not prove process origin unless a separately reviewed root-controlled supervisor independently checks actual kernel SO_PEERCRED, UID/PID/process start ticks/cgroup and exact fsynced receipt IDs BEFORE signing. Signing caller-provided environment claims is disallowed. T10 itself does not provide this trust. The existing one-shot natural operator stays T9 **UNATTRIBUTED / exit 3** for transitions; this helper is intentionally NOT wired to an exit-0 path.

## Regression scope and remaining gates
New tests/test_spot_v4_stage_v2_t10_root_run_proof_contract_20261014.py verifies synthetic signed proof acceptance and fail-closed missing/wrong SHA, run, reservation, UID/PID/cgroup, prior owner receipt, timing, signature, extra fields, weak secret, malformed native Stage and replay/duplicate claims. These are structural *fixtures*, NOT actual root proof or natural Stage movement. The verifier relies on the existing T9 protected fd/no-follow Stage ledger validation and digest/chain checks, which are separate mandatory prerequisites.

No changes to V1/V2 Stage writers, S8 original 55-second Stage child budget, 3 Lanes, Pattern classification, Binance REST API calls, broker UDS, root marker, PAPER, READY, Telegram, BE, LIVE, Futures or production runtime. Historic consumed Phase78 and frozen 45/57/64/69-path staging operators remain unchanged.

Official Binance Spot General REST and Market documentation checked 2026-10-14: https://developers.binance.com/en/docs/products/spot/rest-api#general-api-information and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market .

Next: independent stacked PR review/consolidation and merged exact main SHA; reviewed root signer whose SO_PEERCRED/cgroup/exact receipt verification cannot be spoofed by UID979; one final reviewed immutable release manifest; separately authorized inert root staging; actual UDS child timing and natural closed-1H Stage transition/Pattern/FAST-MEDIUM-SWING evidence. No root commands in T10 source phase.

Status: T10_SOURCE_CONTRACT_QA / G1_INDEPENDENT_REVIEW_PENDING / G2_ROOT_SIGNER_UNIMPLEMENTED / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Verified committed-source regression receipt — 2026-10-14 WIB

- Tested exact source commit 00c52c4a431760d5f119b603469dbdb130cf6bc6. Unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. Cumulative 80 changed Git paths / 2965 regular blobs (verified by actual git commands).
- 43/43 focused T9/T10 contract PASS. 1337/1337 selected integrated Stage V2, S8 UDS, previous natural once and P1/SMC tests PASS from 66 files, 11 warnings and 6 subtests in 21.84s. Four old SHA-pinned 45/57/64/69-file stager suites intentionally excluded: they must reject newer exact-SHA code, and no historic tests/operators were changed. Full repo test suite NOT claimed.
- DOCUMENTATION_SYNC=PASS and CANONICAL_GOVERNANCE=PASS against original main, including research READY-write denial, live order hard block and BS/BE separation.
- No signer/root secret installed, no operator call to verifier and no runtime success route. Actual peercred/cgroup, natural closed-1H Stage event and broker UDS duration remain UNOBSERVED. Signing an asserted client ID would not be trusted evidence.
