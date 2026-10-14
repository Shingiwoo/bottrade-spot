# BOTTRADE Spot P1.1 T14 — root-only sole-writer storage preflight (SOURCE ONLY)

Date: 2026-10-14 WIB. Parent T13 draft PR #1197, source final 7711de87487baf510fb704fdfdae9722b13ab02c. Baseline original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. This is NO_ROOT_ACTION / NO_CUTOVER.

## Evidence-backed design finding
The current V2 owner stores native Stage receipts in a BS owner state directory and writes with os.write through the existing owner's private fd and flock. T13 correctly checks expected count/tail and emits an fsync witness, but a second process running as that same UID can ignore flock and obtain a writable descriptor. T10 root-signed HMAC (not implemented) and T11/T12 socket-origin process credentials alone cannot prove which competing same-UID producer appended a receipt. A truly exclusive append path requires an independent root-owned state boundary inaccessible to the BS UID plus a separately reviewed sole-append broker that owns every committed byte.

## T14 inert root-only preflight
Added scripts/ops/spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014.py, a read-only prerequisite checker for a **future** dedicated root-only store, not the legacy BS writer.

- Fixed production target: /var/lib/bottrade-spot-s8/stage_v2_root_writer_v1; the public API takes no caller-defined path or owner UID and requires actual geteuid()==0.
- Uses absolute trusted directory traversal from / with per-component O_DIRECTORY | O_NOFOLLOW, refuses non-root-owned or group/world writable ancestors. Root-only leaf must be exactly mode 0700.
- Requires both a pre-existing root-owned stage_episode_continuity_v2.jsonl and a .root_writer.lock regular file with exact 0600 permission, single hardlink, bounded size, O_NOFOLLOW and same device as root-only directory. Missing store, symlink, hardlink, incorrect UID or permission, changed mode, oversized data or missing ledger fails closed.
- Returns only the state ROOT_STORAGE_PREREQUISITE_ONLY, metadata and explicit flags root_signer_enabled=false, run_provenance_verified=false, exclusive_writer_proven=false, receipt_append_authorized=false, decision_authority=NONE and all execution mutations false.
- The internal audit accepts a synthetic UID in tests ONLY, operating on fd-pinned temporary private fixtures; this capability does not exist on the public root-only entrypoint.
- Real read-only VPS inspection showed service agent geteuid=994 and fixed root-only store ABSENT on 2026-10-14. The guard cannot pass on this host without a separately authorized root-owned provisioning procedure. No root commands were attempted; the checker did not create directories, secrets, locks, receipts or services.

## Explicit limitations and next reviewed steps
This is only a necessary **file ownership/permission precondition**. Root ownership alone is not evidence of an exclusive broker; pre-opened writable descriptors, privileged competing processes, bind mounts and a root signing key compromise still require an independent security review. No writer broker, root issuer, root key or socket service is implemented. The direct BS-ledger writer still exists and must NOT be promoted to successful natural once Stage; T9 UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY and exit 3 remain. T10–T12 previous proof/identity source contracts remain inert and not connected to this preflight.

A future separate PR should implement and review a single root-controlled append API that **alone** accepts authenticated kernel-bound peer transactions, revalidates native V2 chain and causal source from approved SHA, owns the only writable file descriptor, checks atomic fsync commit, binds the signed receipt ID to the exact observed socket peer/transaction, records replay-safe durable reservation, and strictly prohibits direct BS-UID writes. Only then could any one-shot operator acceptance logic be reviewed. Exact merged main SHA + new immutable release manifest and separate root approval are still prerequisite; no T1/T2 natural 1H Stage, Pattern or FAST/MEDIUM/SWING evidence exists.

No change to spot strategies, Binance REST, broker market UDS, BS/BE boundary, READY/PAPER/BE/LIVE/Telegram or Futures. Official Binance docs reviewed: https://developers.binance.com/en/docs/products/spot/rest-api and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . Linux UNIX socket credential reference: https://man7.org/linux/man-pages/man7/unix.7.html .

Status: T14_SOLE_WRITER_STORAGE_SOURCE_QA / G1_REVIEW_PENDING / G2_AUTHENTICATED_ROOT_BROKER_UNIMPLEMENTED / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Committed-source regression receipt — 2026-10-14 WIB

- Exact source QA SHA **41f6d27545a614c89cbff1cb969adbdaf9980c64**, unchanged main **aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6**, cumulative **90 changed paths / 2975 Git file entries** against main.
- Focused T13–T14 temporary owner journal/security preflight **41/41 PASS**. Selected 70-file P1, Stage V2, owner/transition, S8/UDS, Pattern/Lane, SMC behavioral regression **1411/1411 PASS**, 11 warnings and 6 subtests in 22.43 seconds.
- Four frozen old exact-SHA manifest suites excluded from this behavioral run. These legacy manifests remain unchanged; full-repo acceptance and new immutable merged-main manifest NOT claimed.
- DOCUMENTATION_SYNC=PASS; CANONICAL_GOVERNANCE=PASS against main, including BS/BE ownership, research READY deny, LIVE hard-block.
- The T14 source never opens the protected runtime Stage ledger, root private paths, market UDS or Binance API on VPS; current agent UID994, future store absent. Root-only production preflight was not run as root, nor provisioned.
- Explicit HOLD: root sole append broker, approved exact release, separate root issuer and true kernel-bound process-to-receipt proof unimplemented; T9 one-shot no exit 0, P1 runtime unproven.
