# P1 G1 security review packet — independent BS-only observational acceptance

Date: 2026-10-14. Draft PR #1200, unmerged. **AUTHOR review handoff only; NOT independent G1 sign-off, production approval or installable systemd unit.**

## Verified actual runtime boundaries

| Property | Active LEGACY | Protected S8 PAPER (inactive) | Proposed new BS-only observation (NOT installed) |
|---|---|---|---|
| Unit | spot-v4-unified-bs-v1.service | spot-s8-unified-bs-paper.service | spot-p1-bs-observation-v1.service |
| Identity | root | spotv4bs UID979/GID973 | dedicated spotv4observe UID/GID, not provisioned |
| State | /home/coin_screener_v4_0_0_rc1_1/research | /var/lib/bottrade-spot-s8/bs/research | /var/lib/bottrade-spot-s8/bs-observation-v1/research |
| Approval | existing legacy timer | APPROVED_FOR_PAPER_CUTOVER | proposed new independent APPROVED_P1_BS_OBSERVATION_ONCE_V1.json |
| Market | existing legacy pipeline | old S8 broker gate, disabled | future independent market UDS /run/bottrade-spot-p1-bs-observation/market/market.sock |
| Stage | legacy observations | inactive candidate | future UID0-only root Stage broker /run/bottrade-spot-p1-bs-observation/root/stage.sock |
| Authority | unchanged | must remain disabled | WATCH ONLY, no READY/PAPER/BE/LIVE/Telegram |

Original UID979 S8 owner snapshots: 67 matching identities and all 4 aged ~33.5h at operator inspection. Legacy active owner: 71 unique matching identities, 71 compatible market_context_id, market_data_as_of within 900s at live VPS audit. Two DIFFERENT COHORTS, no copying or timestamp adjustment. Neither implies trade readiness.

## Seven G1 BLOCKING findings

1. Existing scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py claims BS-only but pins STATE=/var/lib/bottrade-spot-s8/bs, a shared protected S8 PAPER owner state, and executes transient with User=spotv4bs/Group=spotv4bs/StateDirectory=bottrade-spot-s8/bs. This is NOT a separate observation owner.
2. S8 PAPER unit is gated on /etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER; missing and disabled. New observation must not reuse or create this marker, alter unit pointers or start that service.
3. G2.7 canonical root FD reader pins S8 BS_STATE=/var/lib/bottrade-spot-s8/bs and UID979. New dedicated user/state CANNOT inherit trust from this reader. A NEW VERSIONED source candidate G2.7B now exists, but it is **NOT root-run or independently reviewed**; do not weaken old G2.7.
4. Public market G2.11 source and AF_UNIX kernel fixture prove only transport/content. Original decoded Binance HTTP request/body digest does NOT certify that a reviewed immutable market issuer process produced that receipt. Need approved separate market UDS with kernel SO_PEERCRED/SCM_CREDENTIALS/SO_PEERPIDFD, exact immutable executable, UID/GID, PID start ticks and cgroup bound to original closed Klines/Native HTF.
5. T15–T22 root broker transactions/HMAC are trials; no installed UID0 sole writer, private root ledger or operator approval marker. Production needs exclusive protected prior-chain read, independently approved time-limited reservation, durable consumed token BEFORE fsynced append, root-owner bytes readback and exact HMAC on consumed journal, native inode/device/offsets, issuer identity and peer held through commit. Non-root synthetic MAC cannot be acceptance. Missing prior Stage must remain HOLD.
6. Proposed operator entrypoint scripts/ops/spot_v4_p1_bs_observation_once_approved_v1.py is NOT IMPLEMENTED. The added design policy module checks a projected exact-release path format only. Do NOT execute or deploy the design module as a runtime operator. Unit, UID/GID, private state, proper source closure and rollback still require a separate reviewed release.
7. Independent G1 review COUNT=0, no CODEOWNERS found at .github/CODEOWNERS, CODEOWNERS or docs/CODEOWNERS. Author cannot self-approve. PR #1200 stays DRAFT/UNMERGED.

## Implemented source design CHECK only

- scripts/ops/spot_v4_p1_bs_observation_operator_design_gate_20261014.py is pure, no systemctl/shell/network/writes. Strict proposed-manifest validation; no service creation or auth.
- Forces one fixed new service identity spotv4observe, distinct /var/lib/bottrade-spot-s8/bs-observation-v1 state root, separate proposed market/root UDS, distinct root-only BS observation approval marker, immutable-release-formatted executable path, BS_ONLY and OBSERVATION_ONLY mode.
- Denies old S8/PAPER state/UID/marker; no direct market internet, Telegram, READY, PAPER, BE or live order authority.
- Proposed systemd properties include Type=oneshot, PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any, CapabilityBoundingSet empty, AmbientCapabilities empty, NoNewPrivileges=yes, ProtectSystem=strict, ProtectHome=yes, restricted namespaces/devices, ReadWritePaths exactly the new isolated state, Restart=no, TimeoutStartSec=600s, TimeoutStopSec=20s, KillMode=control-group, SendSIGKILL=yes. These are REVIEW SPECS, not installed tested process confinement.
- Return value is DESIGN_CONSISTENT_REVIEW_ONLY with all G1, UID creation, market issuer, new G2.7 owner contract, root commit and P1 acceptance flags explicitly FALSE.

## G2.7B versioned owner-reader source implementation (2026-10-14)

- Added `scripts/ops/spot_v4_p1_g27b_observation_owner_source_fd_v1_20261014.py` with **fixed** `/var/lib/bottrade-spot-s8/bs-observation-v1`, root-only production entry, exact user/group lookup `spotv4observe` with canonical reverse UID/GID lookup to reject aliases, root-controlled ancestor FD walk, private 0700 owner directories and 0600 one-link files, same-device check, JSON duplicate-key/nonfinite rejection and bounded reads. The existing UID979 G2.7 module was not changed.
- Requires exactly four canonical owner snapshots, matched row hash/unique episode, mandatory cross-owner `market_context_id`, <=900s source freshness, <=180s cross-owner skew and market_data_as_of age <=900s. Rejects missing new NSS account, untrusted files and stale data without falling back to old S8 or Legacy.
- No path/UID/time override in production entrypoint. A returned content hash is **not** Binance issuer or root Stage receipt authentication; output keeps market issuer/Native HTF/Stage Fact/prior root ledger/HMAC/runtime approval FALSE. G1 must inspect exact production import chain and validate NSS/systemd owner provisioning before real root reads.
- Source QA SHA `dd427650cf547293527ce652c67260f3c38c531e`: **32/32 G2.7B focused PASS**, **88/88 combined integration PASS**, **1,395/1,395 selected regression PASS**, 69 changed test files, 11 pre-existing NumPy warnings; four historic immutable SHA suites excluded. Real root run impossible while `spotv4observe` and state do not exist; do not create them solely to pass tests.
- Detailed operator review: `docs/operations/SPOT_V4_P1_G27B_OBSERVATION_OWNER_SOURCE_FD_ISOLATION_20261014.md`. G2.7B is implemented **source-only**, not accepted production provenance.

## Independent G1 reviewer acceptance checklist

- Review all cumulative source and dependency diffs to main; exact SHA must be frozen before review sign-off, and source-only QA is not a review.
- Validate immutable root-owned executable closure (interpreter, dependency versions, Python/LD env, source SHA) and ensure no imports from mutable Legacy state.
- Audit separate UID/GID and private owner state, no shared state paths or direct Internet. Independently review and root-test the new G2.7B fixed-root owner FD reader after operator-authorized UID/state provisioning; do not repoint UID979 old verifier.
- Review actual dedicated market-only HTTPS issuer, kernel UDS identity, closed-candle G2.11 and native 1H/4H/1D source attestation.
- Review actual UID0 Stage prior ledger sole writer, reservation crash/replay and symlink/mount protections, fsync, exact native bytes/offsets and root-secret HMAC, held pidfd.
- Approve NEW observation-only, exact-SHA, one-shot root authorization separate from PAPER; confirm no paper/BE/live/Telegram mutation, bounded lifecycle and rollback.
- Require an authorized natural Stage/Pattern/FAST-MEDIUM-SWING observational run with original market and owner data. If no root prior episode is established: HOLD, no invented seed/receipt.
- Record independent human reviewer, exact reviewed SHA, review disposition, findings and resolutions on PR #1200. Do not self-approve.

## Sources
- Binance Spot official market data: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- Linux Unix peer credentials: https://man7.org/linux/man-pages/man7/unix.7.html
- systemd unit sandboxing: https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html

QA source SHA and focused/regression counts must be populated from actual final code test results in changelog/PR body. Subsequent code changes require retest.

**FINAL: G1_AUTHOR_REVIEW_PACKET_PREPARED / G1_INDEPENDENT_REVIEW_PENDING / BS_ONLY_OBSERVATION_DESIGN_ONLY / NEW_UID_NOT_PROVISIONED / G27B_SOURCE_QA_ONLY_ROOT_UNTESTED / AUTHENTICATED_MARKET_ISSUER_MISSING / ROOT_STAGE_RECEIPT_UNISSUED / P1_RUNTIME_HOLD / NO_CUTOVER.**


## G2 privileged issuer-to-root integration — live blocker audit 2026-10-14

**Scope freeze:** Do not add further owner readers, detectors, Stage shadow fixtures, or self-issued review approvals. G2.7B is the source candidate pending G1. This section records concrete current code/runtime integration blockers for the independent reviewer and implementer.

- `scripts/ops/spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014.py::require_stage_wire_sender` derives expected group from `spotv4bs` and uses fixed `EXPECTED_UID` / `spot-p1-stage-v2-<run>.service` cgroup. `scripts/ops/spot_v4_s8_p1_g26_root_trusted_admission_20261014.py` likewise fixes UID979:GID973, its G2.7 source import reads old S8 PAPER owner path and returns `HOLD_INDEPENDENT_HTF_AND_STAGE_FACT_ORIGIN_MISSING`. A newly provisioned `spotv4observe` process would **fail these current issuer-to-root identities**. Do NOT change global expected UID to make it pass, nor use test UID overrides in production. New root-side admission flow must be separate, versioned, reviewed and bound to its own exact unit/immutable SHA and validated NSS unique UID/GID.
- The existing `scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py` handles public GETs under SO_PEERCRED UID restrictions but returns JSON market data, **not independently bound evidence of the exact HTTP body/closed-bar/Native HTF signed by a privileged issuer**. G2.11 public HTTPS body observer emits an expressly **unsigned** content digest. Do not treat a client-calculated SHA as Binance publisher identity.
- `scripts/ops/spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014.py`, `...t16_durable_reservation_trial...`, `...t21_trial_issuer_readback...`, `...t22_committed_proof_contract...` are **test/trial/verifier modules, not a deployed root sole writer**. T17's fixed sender verifier likewise is a prerequisite rather than a production process that holds the same pidfd from message to committed bytes. Real root-only journal, lock, consume-before-append, fsync/read-back/HMAC and reconciliation must all be implemented under a single independently reviewed broker authority without a fake key, test peer, or user-origin signing.
- **Actual control-plane read-only verification on 2026-10-14:** `spotv4observe` NSS user absent; its `bs-observation-v1` state absent; isolated observation market/root UDS sockets absent; UID0 Stage V2 native store absent; Stage V2 root approval absent. `spot-s8-public-market-bs.service` and `spot-s8-unified-bs-paper.service` inactive; Legacy Unified BS timer active. No account, directory, systemd unit, signer, approval, or marker was created by this audit.
- **Earliest meaningful root acceptance milestone:** only after independent G1 review and operator-approved immutable release/provisioning, one actual euid0 broker must validate **the SAME authenticated actual issuer message, G2.7B owner evidence, G2.8/2.9 Native HTF + Stage Fact, G2.10 root prior and committed Stage bytes**, keeping kernel sender pinned through consume-before-append, fsync, read-back, and root-private HMAC. Prove crash/replay idempotence and no PAPER/READY/BE/LIVE side effects. Missing prior or fresh evidence is HOLD, not seeded synthetic acceptance.
- Independent review assignment remains an **external operator/human action**; author-side analysis does not count as G1 approval. Do not request GitHub self-review or mark PR ready merely because CI/source tests are green. NEXT: nominate independent reviewer and resolve the preceding privileged origin-to-commit gaps in a dedicated reviewed implementation.

STATUS: `G27B_SOURCE_QA_PASS / G1_EXTERNAL_REVIEW_MISSING / ROOT_ISSUER_UID_SCOPE_979_INCOMPATIBLE / MARKET_ORIGINAL_BODY_UNAUTHENTICATED / ROOT_SOLE_WRITER_MISSING / P1_RUNTIME_HOLD / NO_CUTOVER`.


## G2.11 original public HTTP body transport source — 2026-10-14

- New `scripts/ops/spot_v4_p1_observation_market_issuer_body_frames_v1_20261014.py` is an actual **nonroot Binance public HTTPS body capture + bounded frame carrier**, not the previously hash-only G2.11 research observation. Exact source QA SHA `a70784a69a4a846f1b387272bdab39b09eb1a6d7`: **25/25 focused PASS**; full regression not run in this checkpoint.
- BTCUSDT real public HTTPS pages on 2026-10-14T13:23:00Z had HTTP 200 for 1h/4h/1d with 28874/33082/33770 decoded response bytes and strict content checks PASS. Origin for these results is nonroot VPS QA, **not** the approved issuer process or a root-signed source.
- Future trusted root side must receive these bodies over **separate reviewed kernel-authenticated issuer socket** (legacy T17 16KiB packet is undersized), match its own challenge/exact immutable process/gid/cgroup and recompute canonical closed-only Native HTF. This bridge is only a DATA producer and provides NO actual UDS listener, PIDFD commit lifetime or root native Stage writer/HMAC.
- Review `docs/operations/SPOT_V4_P1_ISSUER_ORIGINAL_BINANCE_BODY_FRAMES_20261014.md` before any G1 authorization. Existing root signer/approval/store absent; P1_RUNTIME_HOLD/NO_CUTOVER.


## Actual nonroot issuer SOCK_SEQPACKET integration (G2 sandbox) — 2026-10-14

- New source `scripts/ops/spot_v4_p1_observation_issuer_seqpacket_sandbox_v1_20261014.py`: actual nonroot isolated Unix SOCK_SEQPACKET transports 3 full decoded original Binance HTTP body frames, over 16KiB old T17 frame cap. Kernel SO_PEERCRED and per-message SCM_CREDENTIALS match; SO_PEERPIDFD held throughout receipt, /proc peer UID/GID/cgroup/start ticks and executable link checked. READY nonce barrier closes a real SO_PASSCRED enable/send race. Explicitly rejects connected FD inheritance to alternate sender PID and oversize packets. **Still no immutable release SHA/source modules or root principal attestation**: all test expectations are supplied by nonroot sandbox. NO root append/witness/signing.
- **Exact source QA `48a66e407c9db2f38ba0ea11107a677fda93c046`**: **12/12 focused PASS**; **1,432/1,432 selected regression PASS** on 71 changed test files (11 NumPy warnings; four historical fixed-SHA immutable manifest suites excluded). Prior issuer-source regression at `faf6fcaa7ff7eace8217fbc13949404ec3fa3708`: 1,420/1,420. These do not include UID0 operation.
- **Real nonroot BTCUSDT Binance public HTTPS→child fetch→separate UDS receiver** @ 2026-10-14T13:52:00Z: 1h/4h/1d original body bytes 28876/33082/33771; all three messages ACK, kernel peer pinned TRUE, immutable issuer proof FALSE, root native Stage/HMAC FALSE; transient socket cleaned.
- Reviewer runbook `docs/operations/SPOT_V4_P1_G2_ISSUER_KERNEL_SEQPACKET_SANDBOX_20261014.md`. **Remaining hard blockers:** root-issued challenge/approval, exact *reviewed release* binary+Python import closure, new observer account and market issuer isolation, trusted service ACL, G2.7B owner + G2.8 Native HTF + G2.9 Stage Fact + G2.10 prior Stage recomputation and actual root sole-writer consume-before-append fsync/readback/HMAC bound to the same socket peer. None is deployed. `P1_RUNTIME_HOLD / NO_CUTOVER`.


## G2.11→G2.8 canonical Native HTF from original Binance bodies — 2026-10-15

- The existing issuer original-body module now implements `rebuild_native_from_original_body_content_only`: strict 3-frame Binance HTTP body/challenge checks; canonical closed-only G2.11 rows; existing `klines_to_frame` + native HTF engine G2.8 recomputation with exact 1H+1ms Stage boundary. It **ignores** sender-asserted Native HTF and has NO mutable trading/runtime authority.
- Source test SHA `5def15865d7afe04713a09326941951cfef41ca0`: **43/43 focused PASS; 1,438/1,438 selected regression PASS**, 71 changed test files, 11 existing NumPy warnings, four historical immutable exact-SHA tests excluded.
- Real nonroot BTCUSDT public HTTPS `2026-10-14T21:47Z` body lengths 28884/33081/33772; rederived canonical Native HTF complete SHA256 `e760b193ac7c3e670385a4560b693cf735f08b4c7aca138391a2ab799b34aa85`. **Not** a kernel-attested production issuer, root protected source, Stage Fact, Stage prior or signed native receipt.
- Reviewer blocker remains: must connect this data computation only after immutable issuer source+UDS kernel identity attested by **root**, then obtain real G2.7B owner + root G2.10 protected prior under sole-writer lock, calculate G2.9 Stage Fact, commit consumed reservation/append+fsync/readback/HMAC with held PIDFD and replay/HOLD policy. No G1 approval, UID/state provisioning or prior ledger. See `docs/operations/SPOT_V4_P1_G211_TO_G28_ORIGINAL_BODY_NATIVE_RECOMPUTE_20261015.md`. `P1_RUNTIME_HOLD / NO_CUTOVER`.


## G2.9 protected-prior result → canonical Stage Fact content join (2026-10-15)

- Source candidate `scripts/ops/spot_v4_s8_p1_g29_stage_fact_rebuild_trial_20261014.py::recompute_stage_fact_from_prior_content_only` now recomputes one canonical WATCH-only Stage event from independently supplied G2.8 Native HTF and G2.10-style prior evidence content; validates owner episode/context, 1H/4H/1D cutoff parity, Binance inclusive 1H +1ms Stage exclusive boundary, causal prior and no trading mutations. This is **not** a trusted root-origin verifier: a forged G2.10 result dict could be passed, and the function has no root FD/issuer/sole-writer lock/signer.
- Tested SHA `35ed15fa82a6bfc81fce3c2d9aeb33ff5c013de8`: **24/24 G2.9 focused**, **81/81 combined**, **1,462/1,462 selected regressions PASS** (72 test files, 11 known NumPy warnings; historical immutable SHA suites excluded). Live nonroot Binance data showed **14/14** actual 1H pattern timestamps match Native cutoff when normalized to UTC, no production time adapter warranted.
- **G1 BLOCKER:** G2.10 current root prior reader releases SH lock before returning; do not read it in a separate transaction and assume root append authority. Actual UID0 sole writer must pin the ORIGINAL authenticated issuer peer and hold the exclusive root writer lock through protected G2.7B+G2.10 verification, G2.9 computation, consumed reservation, fsync/bytes readback and HMAC. Root Stage native private store and `spotv4observe` are not installed, external reviewer=0. NO_CUTOVER.
- Runbook: `docs/operations/SPOT_V4_P1_G29_STAGE_FACT_FROM_G28_G210_CONTENT_GATE_20261015.md`.


## G2.10–T16 same exclusive-lock content trial: G1 still required (2026-10-15)

- Source QA SHA `f948ba66f8650ff9b1743237565143ec1204c521`: 19/19 new tests, 59/59 combined G2.10/T16 tests and 1,481/1,481 selected regression PASS (73 changed test files, 11 NumPy warnings; four fixed-SHA historic suites excluded). Changes are existing nonroot T16 trial + tests ONLY; no privileged broker deployed.
- The real G2.10 read-only prior helper normally acquires/releases its own SH lock. New optional nonroot T16 trial argument uses existing G2.10 `_select_prior` **inside already-held T16 LOCK_EX** with the same FD and checks ledger-global tail, prior episode, previous Stage and receipt links **before reservation consumption**. Tests verify lock remains exclusive during post-fsync callback, crash burns token and denies replay.
- Trial additionally verifies original locked FD has same private inode as currently published lock pathname after flock, preconsume and after fsynced append, rejecting lock inode substitution with an ambiguous/consumed HOLD; Linux flock is advisory. This is security hardening, not proof of UID0 sole writer.
- **Blocking G1/G2 gaps unchanged**: all issuer and run IDs are injected fixtures in T16, real observer account and root-native Stage ledger absent, new root issuer/process exact source and kernel peer PIDFD are not bound to actual G2.8/G2.9/G2.10/commit in a production root service, root-issued reservation/secret/HMAC not installed. The trial's optional G2.10 argument MUST be required and root-owned by a separately reviewed future production entrypoint. Never treat the trial callback output as a root receipt.
- G1 independent reviewer/approved immutable exact SHA **0**. G3 natural BS-only WATCH Stage+14 patterns+FAST/MEDIUM/SWING has not run. Do not enable S8 PAPER or create marker/user/key/ledger to force test success. Runbook `docs/operations/SPOT_V4_P1_G210_T16_ONE_EXCLUSIVE_LOCK_TRIAL_20261015.md`. Status `G2_TRANSACTION_SOURCE_QA_PARTIAL_PASS / G2_ROOT_RUNTIME_HOLD / G1_REVIEW_HOLD / G3_NATURAL_HOLD / NO_CUTOVER`.
