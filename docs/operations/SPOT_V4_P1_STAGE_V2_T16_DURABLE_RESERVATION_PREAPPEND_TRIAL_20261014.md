# Spot V4 P1.1 T16 — Durable consumed reservation journal (SOURCE ONLY)

Date 2026-10-14 WIB. Parent T15 PR #1199 HEAD e58bcb0a47a40bd18ed64909ea99d47a5fdc7844. Main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Confirmed T15 gap
T15 rejects a repeated native receipt using count/tail CAS but cannot prevent a different native receipt with a new transaction ID from reusing the same unconsumed run reservation. A crash between transaction validation, ledger write and acknowledgment can cause repeated writes without durable root-controlled reservation consumption.

## T16 inert consume-before-append trial
New script scripts/ops/spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014.py. In a synthetic private ledger+lock store, under nonblocking exclusive flock and T14 file private-store preflight:
- Checks strict T15 run/immutable SHA/reservation/peer-shaped/native-chain transaction, full existing ledger, and bounded root-style consumed reservation journal.
- The pre-existing journal .consumed_reservations_v1.jsonl must be regular 0600, single-link, expected UID, same filesystem, O_NOFOLLOW, and <=1 MB. Validates each append-only digest-linked JSON row, unique 64-hex reservation and exact end newline; corruption/missing file fails closed.
- Writes CONSUMED_PRE_APPEND with exact run, reservation token, transaction id, native receipt id and old ledger count/tail, then fsyncs the journal and directory. Only afterward attempts the T13 fd-scoped native receipt CAS append/fsync.
- A simulated crash after consumption burns the reservation even though the ledger remains unchanged. Restart or new transaction ID reusing that reservation gets HOLD, never an automatic retry. This is at-most-once safety, NOT an atomic two-file transaction or guaranteed delivery.
- Outputs TEST_ONLY receipt and fsync witness with root_signature=None, exclusive_writer_proven=false and run_provenance_verified=false. No root broker, real connected UID979 kernel peer, root-issued token, signer, key or production runtime integration exists.

## Technical trust limits
The peer identity and root reservation are injected synthetic test inputs; their names do not authenticate them. Real single-root-writer service must separately secure its root-only ledger/journal, authoritatively read SO_PEERCRED/SO_PEERPIDFD from the connected socket, verify exact root-approved release/run, independently validate native Stage source packets, and bind fsynced receipt to that observed producer before root signing. No such service installed. Existing T9 natural once still rejects unattributed transitions (exit 3). Historic exact release manifests unchanged.

## Evidence and constraints
Tests cover success, crash after durable consumption, same token/new transaction ID, journal omission/permission/symlink/hardlink, corruption and truncation. These are synthetic local disk tests, NOT protected native closed-1H Stage, Pattern/FAST/MEDIUM/SWING, UID979 runtime, or root approval.
Binance official Spot API pages checked 2026-10-14: https://developers.binance.com/en/docs/products/spot/rest-api and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . Neither public data endpoint nor orders, credentials, rate limits or the BS/BE boundary changed.

STATUS: T16_SOURCE_QA / G1_INDEPENDENT_REVIEW_PENDING / G2_ROOT_BROKER_AND_PROVENANCE_MISSING / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Committed-source QA — 2026-10-14 WIB

- T16 source tested SHA c72f2f04301205d3d226433903d9308d8c444ee4; original main unchanged aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- T14/T15/T16 focused 61/61 PASS after same-device journal guard; T15/T16 focused 32/32 PASS, including simulated crash/replay.
- Selected Stage/P1, SMC, S8 market UDS, Pattern/Lane/native receipt behavioral suite: 1443/1443 PASS, 72 test files, 11 warnings and 6 subtests, 24.31 seconds. Four historic source-SHA frozen manifest test suites intentionally excluded unchanged; no full repo or runtime QA implied.
- DOCUMENTATION_SYNC=PASS; CANONICAL_GOVERNANCE=PASS vs original main (research READY denied, LIVE hard block, BS/BE separation). Cumulative source main-to-T16 97 changed paths. All actual root signer/broker, protected market UDS natural Stage, and release approval gates remain HOLD.
