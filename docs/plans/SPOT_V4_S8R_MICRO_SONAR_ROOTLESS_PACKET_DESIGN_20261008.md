# S8R-4N Plan 3 — Rootless Micro Sonar shadow packet design

**Date:** 2026-10-08 (WIB). **Status:** DESIGN ONLY / `BLOCKED_NO_DEPLOY`.
**Review branch:** PR #988 DRAFT. **No deploy, service restart, policy change or live order.**
**Authority:** BS Signal Dev PAPER remains canonical; Micro Sonar is research-only with `DECISION_AUTHORITY=NONE`, `EXECUTION_EFFECT=NONE`. BE owns exchange actions.

## Grounded current behavior

- Root-owned Signal Dev service currently uses `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`, resolved to `/usr/bin/python3.14`. It passes its own interpreter to Micro Sonar with `PYTHONPATH=/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1`.
- The external Micro Sonar worktree and `scripts/spot_v4_micro_sonar_observer_v1.py` are writable by UID 994. Git SHA/clean status does not make root execution safe.
- Micro Sonar wrapper directly imports `screener_v33.spot_v4.micro_sonar_observer_v1`, which obtains public Binance Spot rolling market data. The wrapper currently writes `latest.json` and `state.json` with temporary files and `os.replace` under `.../research/spot_v4_micro_sonar_observer_v1/`, a UID 994-writable directory.
- Candidate S8 `_S8_TRUSTED_ROOT` path already skips untrusted external Micro Sonar. **Do not remove this skip** until a separately reviewed trust boundary is verified.
- Plan 3 source-path auditor: root-owned venv and nonroot-writable metadata inspection over 7,406 `site-packages` entries; no `.pth`, `.egg-link`, startup hooks or symlinks detected; 0 writable by UID994. Service `ExecStart` declarations match the venv link. This is NOT a complete importer/system-binary/hook attestation and does not prove root safety.
- An early auditor version falsely classified the venv Python symlink's displayed mode `0777` as a writable file. Fixed by ignoring mode write bits on symlinks and checking the resolved target and parent permissions. Revised 15/15 stdlib tests PASS.

## Proposed separated data path (not created)

```text
ROOT-CONTROLLED, VERIFIED CODE + DEPENDENCIES
  /opt/bottrade-spot/releases/<EXACT_MERGED_SHA>/app       (future)
  + independently reviewed pinned Micro Sonar code
                        |
             unprivileged observer process
             no shell/privileged worktree execution
             no READY/PAPER/Telegram/BE writes
                        |
                 JSON data packet ONLY
                        v
  /home/.../research/spot_v4_micro_sonar_rootless_candidate/
           + state.json (nonroot writer, research state only)
           + latest.json (nonroot writer, untrusted candidate data)
                        |
               bounded read-only consumer
                 no eval/import/exec of data
                        v
           SHADOW TELEMETRY, not canonical READY
```

### Explicit candidate data contract

Only as a proposed v1 review gate, not currently enforced:

1. Accept **JSON data**, never executable pickle, Python source, dynamic expression or symlink as a packet. Read with dirfd-safe semantics (`O_NOFOLLOW` for opened entry, validated regular-file type and stable inode/size); refuse untrusted path traversal and never trust a filename alone.
2. Suggested maximum latest packet **2 MiB** and maximum **2,000 rows**, bounds to be confirmed from observed actual normal cohort. Oversized, malformed, duplicate symbol, unexpected schema, non-finite numeric, stale/missing timestamp or unknown model must be rejected. Do not truncate and silently treat as PASS.
3. Required packet semantics: model exactly `SPOT_V4_MICRO_SONAR_OBSERVER_V1`; schema_version exactly `1.0.0`; `decision_authority=NONE`; `execution_effect=NONE`; latest row symbol whitelist `^[A-Z0-9]{2,30}$`; `counts.total` consistent with actual rows. No dynamic import/code lookups from `research/` or the old writable external worktree.
4. Track UTC `evaluated_at`, source pinned Git SHA, producer UID, packet digest, invocation identity and collector watermark. A digest alone does **not** provide authenticity: provenance requires nonroot isolation plus independent execution boundary and consumer trust rules; never promote from a writer-provided hash.
5. Suggested freshness limit **120 s** for the Micro Sonar handoff candidate, to be confirmed against the true scheduler cadence. Stale/missing rows become `INCONCLUSIVE`, never `ACTIONABLE`.
6. On failure, **skip/hold S8 shadow**; never silently fall back to a writable root-executed observer; retain legacy scheduler/Telegram behavior until separately approved change control.

### Proposed process isolation (not activated)

- Prefer a dedicated low-privilege `User=` for Micro Sonar, distinct from BS Signal Dev's root identity and with no access to credential envs. `NoNewPrivileges=yes`, restricted filesystem views (e.g. `ProtectSystem=strict`), explicit writable research spool only, `PrivateTmp=yes`, and resource/time limits need tests against actual data locality and permissions.
- Use an exact-reviewed release tree, an independently verified interpreter/environment, `PYTHONNOUSERSITE=1` and sanitized `PYTHON*`/dynamic-linker/shell injection variables. Do **not** assume `-I` plus ambient `PYTHONPATH` will load the intended project module; the import model must be explicit and tested.
- No service file, `User=`, `ReadWritePaths`, `chmod`, `chown`, ACL, cron or timer is changed in Plan 3. The existing output directory remains operational.
- Research packets from a mutable writer are **not** accepted as a root-trusted source or a production decision, even if they contain expected SHA fields or PASS labels.

## Test and promotion ladder

1. **Plan 3 now:** exact-Git-blob static interpreter/dependency audit and synthetic stdlib tests (PASS 15/15). Source and output boundary remain BLOCKED, no candidate activation.
2. **Next S8R-4O:** implement packet validator in isolated test-only/synthetic fixtures, including negative cases for symlink, stale timestamp, malformed data, oversized content, duplicate symbol and wrong authority; paired shadow feasibility check, still no service deploy.
3. **Later separate approval:** root-controlled release exact SHA and dependency manifest, ACL/UID attestation, protected rootless service configuration, independent root-held baseline, complete regression, no order path, and natural Sonar actionable request → exact episode → generation → READY → PAPER proof.
4. No production cutover and no S8R-5 simply because these docs/tests PASS.

```text
PLAN3_DESIGN=GIT_ONLY
SOURCE_TRUST=FAIL_MICRO_SONAR_WRITABLE_UID994
DEPENDENCY_STATIC_NONROOT_INVENTORY=7406_COMPLETE
SITE_STARTUP_HOOKS=0
AUDITOR_WRITABLE_SITE_ENTRIES=0
VENV_PYTHON_LINK=/usr/bin/python3.14
UNRESOLVED=ROOT_ENV_OTHER_UID_ACL_SYSTEM_BINARY_HASH_DEPENDENCY_MANIFEST
ROOTLESS_PACKET_CONSUMER=DESIGN_ONLY
CANDIDATE_DEPLOY=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4O_ROOTLESS_PACKET_VALIDATION_SYNTHETIC_ONLY
```


## S8R-4O checkpoint — synthetic-only packet validator (2026-10-08)

**Scope:** DRAFT PR #988 branch only; `scripts/spot_v4_s8_micro_sonar_packet_validator_v1.py` and `tests/test_spot_v4_s8_micro_sonar_packet_validator_v1.py`. These are **not wired into runtime**. Neither the production spool nor Micro Sonar observer was modified or executed. No systemd, permission, ACL, root, Telegram, READY, PAPER, BE or exchange-order change.

### Grounded producer shape (nonroot SentinelX read-only inspection)

- `latest.json` observed size **408,188 bytes**, **340 unique symbols**, evaluated_at **2026-10-08T10:30:04.621228+00:00**, model `SPOT_V4_MICRO_SONAR_OBSERVER_V1`, schema `1.0.0`.
- Exact top-level keys: `counts, decision_authority, evaluated_at, execution_effect, fetch_telemetry, model, policy, rows, schema_version`. Counts in that snapshot: normal=132, micro_watch=160, building=38, early_armed=10, total=340. Row schema observed and pinned at **26 keys** (e.g. symbol, micro_state, observed_at, volume/rank evidence plus the explicit no-mutation flags).
- `policy.profile=RESEARCH_V0`, `policy.automatic_promotion=false`, `policy.cadence_target_seconds=60`. `decision_authority=NONE` and `execution_effect=NONE` occur on the snapshot, fetch telemetry and sample rows. These are data assertions only; they do not constitute transitive isolation proof.
- Candidate limits remain **2 MiB, 2,000 rows, 120 seconds freshness, 10 seconds future skew**. The observed cohort fits the size/row design bounds, but those limits have **not** been validated by an authenticated producer or an operational S8 shadow.
- Binance Spot official REST docs reconfirm separate public `NONE` vs signed `TRADE` security classes (https://developers.binance.com/en/docs/products/spot/rest-api); this session called **no** Binance API, changed **no** endpoint, and made **no** order.

### Implemented fail-closed synthetic validator

- In-memory untrusted JSON decoder rejects non-UTF8/malformed JSON, **duplicate JSON keys**, NaN/Infinity, oversized buffers, unexpected root or row fields, unknown model/version, invalid authority, automatic promotion, all explicit mutation flags, duplicate/invalid symbols, inconsistent state counts, invalid/missing/old/future timestamps and row count excess.
- Research candidate file reader can open **only absolute disposable `/tmp/` or `/var/tmp/` directories**; performs component-by-component pinned dirfd directory traversal with `O_NOFOLLOW`, then opens the literal `latest.json` via `O_NOFOLLOW|O_NONBLOCK`, regular-file/nlink checks, bounded read and pre/post dev/inode/size/mtime comparison. This reduces common symlink/path/race risks **in the fixture reader**; not a proof of a complete production TOCTOU or security boundary.
- On valid *synthetic* payload the return is `CANDIDATE_JSON_SHAPE_OK_UNTRUSTED` and every authority/deploy field remains false. On failure `REJECTED_SYNTHETIC_PACKET` with explicit reason. Direct CLI always exits 4 and never reads production.
- Source code imports no mutable observer, trading client, API credentials, network client, subprocess launcher or exchange API. It provides no native entrypoint that can run a production consumer.
- Exact branch Git blobs staged into a disposable directory on VPS and **40/40 real stdlib unittest PASS, 0 FAIL** (including race replacement/truncation, FIFO, hardlink, symlink parent/leaf, direct production path refusal, missing mutation flag, malicious row key); direct CLI exit **4** confirmed. Fixture and test workdir automatically removed.
- A supplementary **read-only compatibility execution on the real snapshot was not run** because the connector's safety gate blocked the attempted staging call. The earlier passive metadata inspection is real, but **does not imply validator passes the live packet**. Treat operational acceptance as **NOT_TESTED** rather than PASS.

### Outstanding trust / next checkpoint

- Mutable external Micro Sonar Git worktree still writable UID994; existing root observer execution cannot be approved. The real current `latest.json` producer UID and data authenticity are not cryptographically attested. A JSON packet digest only detects byte changes within the read session and does not establish trusted provenance.
- No production rootless producer, protected spool, authenticated consumer, runtime schedule/freshness integration, record-level causal lineage, root-owned pinned release, system/venv hashes or order-unreachability proof.
- Next bounded session: `S8R-4P_ROOTLESS_PROVENANCE_AND_HANDOFF_SHADOW_FEASIBILITY`. Remain **Git-only / synthetic-only** until immutable source and nonroot boundary are reviewed; do not merge, deploy, enable S8R-5, change services or allow READY/PAPER/order mutations.

```text
S8R4O_SYNTHETIC_PACKET_VALIDATOR=ADDED_GIT_ONLY
S8R4O_TESTS=40_PASS_0_FAIL
DIRECT_CLI_EXIT=4
MAX_JSON_BYTES_CANDIDATE=2097152
MAX_ROWS_CANDIDATE=2000
FRESHNESS_CANDIDATE_SECONDS=120
ACTUAL_SNAPSHOT_METADATA_SIZE=408188
ACTUAL_SNAPSHOT_METADATA_ROWS=340
ACTUAL_PACKET_VALIDATOR_EXECUTION=NOT_TESTED_CONNECTOR_GATE
MICRO_SONAR_SOURCE_TRUST=FAIL_UID994_WRITABLE
PRODUCTION_CHANGE=NO
DEPLOYMENT_AUTHORIZED=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4P_ROOTLESS_PROVENANCE_AND_HANDOFF_SHADOW_FEASIBILITY
```


## S8R-4P checkpoint — synthetic handoff provenance, replay and lineage (2026-10-08)

**Status:** Git-only/fixture-only implementation; DRAFT PR #988 remains unmerged. No service, timer, permission, ACL, root or exchange operations. This extends S8R-4O's 40/40 fixture packet decoder tests without changing the existing validator.

### Fresh read-only host evidence

- On 2026-10-08 10:43Z, the external Micro Sonar runner remained UID 994-owned, mode 0674, **writable by UID994**. Both research `latest.json` and `state.json` were still auditor-writable; a new 10:46Z `latest.json` passive metadata read retained the original nine top-level keys.
- The actual packet at `evaluated_at=2026-10-08T10:46:00.611683+00:00` had **no** `generation`, `boot_id`, `receipt_sha256`, or `trusted_anchor`. Therefore the real producer **cannot** satisfy the newly proposed handoff contract without an approved, separately designed producer/consumer boundary. This was *metadata-only inspection*, not execution of the S8R-4O/4P validator on a live spool.
- Latest Binance Spot REST documentation still distinguishes public market-data `NONE` and authenticated `TRADE` endpoint permissions (https://developers.binance.com/en/docs/products/spot/rest-api). No Binance API call was required/performed for this provenance proof.

### Added on Git review branch

- `scripts/spot_v4_s8_micro_sonar_handoff_provenance_v1.py` is a **pure in-memory candidate** checker. It composes the S8R-4O in-memory payload validator with a strict synthetic envelope containing stream/boot identity, generation, unique invocation ID, pinned source-commit claim, nonroot producer-UID claim, packet-byte SHA256, link to preceding receipt, UTC timestamp and deterministic receipt hash. All envelope fields are proposed test contract **not** present in the real producer.
- Caller-provided `independent_expectation` and `previous_receipt` are **structural test inputs only**. Their authenticity is **never attested**, even when source SHA, producer UID, stream ID and boot ID match; a mutable attacker can submit a forged anchor and complete valid-looking hash chain. This is explicitly covered by a negative-control test.
- Genesis must be generation 1 linked to a zero predecessor. Continuations require exactly +1 generation, strictly increasing evaluation time, unique invocation, same source/producer/stream/boot and exact previous receipt link. Missing payload, predecessor, hash mismatch, skipped generation, duplicate/replayed generation, rollback, identity change and wrong authority all HOLD.
- A syntactically valid synthetic chain returns `STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED` with all permission fields false: `independent_anchor_authenticated=false`, `candidate_producer_identity_attested=false`, `no_order_capability_attested=false`, `canonical_ready_authorized=false`, `paper_mutation_authorized=false`, `exchange_order_authorized=false`, `deployment_authorized=false`. Failure returns `HOLD_PROVENANCE_OR_PACKET_INVALID` and also never grants authority.
- Test module `tests/test_spot_v4_s8_micro_sonar_handoff_provenance_v1.py`: **37/37 real stdlib unittest PASS** with exact current Git blobs in auto-cleaned SentinelX UID994 temporary workspace; standalone script **exit 4** verified. Cases include forged entire chain and matching fake expectation (remains unauthenticated), packet digest swap, source UID/commit and boot mismatch, revoked invocation, gap/replay/rollback, false generation/UID types, missing packet or anchor, stale data, source manifest claims, order-path mutation, epoch reset and previous-receipt schema.
- The first test run had **34/34 assertions PASS but CLI exit 1**, because direct filename execution could not resolve the package import. Fixed by an immediate fail-closed CLI exit **before** package imports; re-run verified final 37/37 PASS and direct exit 4. Record initial failure as resolved; no production path touched.
- **Neither the S8R-4O nor 4P code was imported by production or tested as a rootless runtime deployment**; claims of natural episode/actionable/READY/PAPER evidence remain NOT VERIFIED.

### Gates for subsequent review

1. Independent pinned immutable release manifest must originate from a root-controlled reviewed deployment process; self-reported commit hash from a UID994-owned worktree cannot authenticate.
2. Demonstrate dedicated **nonroot** process identity and isolation (no credential envs, no BE/order APIs), nonroot spool and safe directory-fd handoff with a bounded schema, no root execution of writable code.
3. Design **trusted monotonic state** owned by a distinct verified consumer; packet-side previous receipt is not a replay defense if attacker can rewrite both packet and predecessor. Boot/session resets must be explicitly authorized by that distinct trust anchor, not implicit generation=1.
4. Only after source/dependency/ACL/rootless isolation and causal natural Sonar→Generation→READY→PAPER evidence can a reviewed activation proposal be considered. S8R-5 remains **BLOCKED_NO_DEPLOY**.

```text
SESSION=S8R-4P
NEW_CODE=scripts/spot_v4_s8_micro_sonar_handoff_provenance_v1.py
NEW_TESTS=tests/test_spot_v4_s8_micro_sonar_handoff_provenance_v1.py
VPS_STDLIB_TESTS=37_PASS
FIRST_CLI_IMPORT_FAILURE=RESOLVED
FINAL_STANDALONE_EXIT=4
LIVE_PACKET_GENERATION_RECEIPT_FIELDS=ABSENT
LIVE_PACKET_VALIDATOR_EXECUTION=NOT_TESTED
ANCHOR_AND_HASH_AUTHENTICATION=NOT_ATTESTED
SOURCE_UID994_WRITABLE=YES
OUTPUT_UID994_WRITABLE=YES
ROOTLESS_HANDOFF=DESIGN_ONLY
PRODUCTION_MUTATIONS=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4Q_TRUSTED_ANCHOR_AND_MONOTONIC_RECEIPT_DESIGN
```


## S8R-4Q continuation — source organization and monotonic checkpoint

S8R-4Q local Python fixtures must live in reviewed Git source, not the persistent Library or a production runtime. VPS test execution is allowed only in temporary, automatically cleaned sandbox. Matching writer-provided hash, UID and epoch fields does not authenticate a producer; consumer-owned monotonic state and independently approved immutable manifest are still required. No deploy authorization. Status: work in progress.

## S8R-4Q completion — Git-owned synthetic monotonic gate (2026-10-08)

**Why Git, not Library / runtime:** Previous session could not write Git, so two Python prototype files were created locally and surfaced as Library attachments. That was a temporary fallback, not a deployment layout. The reviewed form is now committed under `scripts/` and `tests/` on PR #988. Tests execute through the SentinelX disposable VPS workspace; production source, systemd units, observer, research output and scheduling stay untouched.

**Code:** `scripts/spot_v4_s8_trusted_anchor_monotonic_fixture_v1.py`; **tests:** `tests/test_spot_v4_s8_trusted_anchor_monotonic_fixture_v1.py`.

**Verified receipt:** The exact Git blobs were fetched from branch `fix/spot-v4-s8-readonly-acceptance-v1` and staged in an automatically cleaned `/tmp/s8r4q-git-tests.*` sandbox through SentinelX nonroot. `python3 -B -m unittest discover`: **26/26 PASS, 0 FAIL**. Direct script invocation returns **exit 4**, no runtime activation. Source file Git blob `a72b8d8f29bdc333fccf7708531914c820939398`; tests Git blob `e0822ff3e57281a4a13fb55973449b932c800987`.

**Scope and negative controls:** The pure synthetic checker compares only caller-supplied manifest, checkpoint, envelope, source SHA, stream/boot ID, nonroot UID, invocation ID, predecessor digest, strict +1 generation and UTC monotonic time. It rejects replay, rollback, jumps, same invocation, identity drift, lost checkpoint, bad hash/type, naive/nonmonotonic timestamps and an order-authorization field. A forged *matching* full chain still yields `HOLD_UNAUTHENTICATED`. A caller-provided `release_approved=true` or `allow_epoch_reset=true` is **never independent approval**. All verdicts preserve `independent_manifest_attested=false`, `protected_store_attested=false`, `deployment_authorized=false`, `ready_authorized=false`, `paper_authorized=false`, `exchange_order_authorized=false`. Code does not read/write files or import application/runtime modules.

**Unfinished security boundary:** Real immutable release manifest authentication, consumer-owned monotonic durable checkpoint, rootless service isolation, ACL/dependency pinning, packet producer generation fields, absence of exchange-order capability and natural actionable Sonar→Generation→READY→PAPER lineage remain **NOT ATTESTED / NOT DEPLOYED**. Do not interpret local/VPS sandbox test pass as approval to remove `S8_CUTOVER_BLOCKED` or merge PR #988.

**Next limited session:** `S8R-4R_CONSUMER_PROTECTED_CHECKPOINT_CRASH_RECOVERY_DESIGN`—first design an independent consumer-owned durable checkpoint with crash replay, atomic state promotion and boot-reset behavior under no production change. Only if its threat model and tests pass should an isolated rootless shadow feasibility review be proposed.

```text
SESSION=S8R-4Q_GIT_VPS_SANDBOX_COMPLETE
SYNTHETIC_GIT_TESTS=26_PASS_0_FAIL
DIRECT_CLI_EXIT=4
PYTHON_SOURCE_IN_GIT=YES
PYTHON_SOURCE_DEPLOYED=NO
PRODUCTION_RUNTIME_CHANGE=NO
ROOT_OR_ACL_CHANGE=NO
TRUSTED_MANIFEST_AND_CHECKPOINT=NOT_ATTESTED
S8R5=BLOCKED_NO_DEPLOY
```

## S8R-4R — Consumer checkpoint crash recovery model (2026-10-08)

**Status:** GIT-ONLY SYNTHETIC MODEL TEST PASS; production trust remains BLOCKED_NO_DEPLOY. This work continues the Plan 4Q in-memory monotonic gate; no root permission change, service modification, exchange request, Telegram/PAPER write, merge or runtime deployment.

**Exact new Git sources:** `scripts/spot_v4_s8_consumer_checkpoint_crash_model_v1.py` (blob `42944f1ed374a979a91f3a81ba8132b881103136`) and `tests/test_spot_v4_s8_consumer_checkpoint_crash_model_v1.py` (blob `3f77ac0136438dc9887604e099611d435a70b08d`).

**VPS isolated validation:** exact Git blobs staged in automatically cleaned `/tmp/s8r4r-git-tests.*` with nonroot SentinelX. Genuine `unittest` **33/33 PASS**, direct CLI exits **4**, explicitly no production IO. Read-only live metadata at 18:46 WIB remained negative: Micro Sonar runner UID994 mode 0674 writable; output latest.json root-owned but auditor-writable; research state.json likewise writable. Source path and output path are **not** root-immutable or authenticated.

**Abstract design tested:** An in-memory `Head` represents the consumer-held committed checkpoint; an immutable `Proposal` contains observed predecessor and suggested next head. Proposal requires an independently supplied pinned source SHA claim, identical stream/boot/UID, strict +1 generation, preceding SHA receipt, unique invocation and strictly increasing UTC. The model checks a compare-and-swap head before committing, simulates preparation and atomic head replacement, and simulates interruption before prepare, after prepare, and after commit. Recovery discards uncommitted prepare; completed commit rejects replay. Missing/corrupt checkpoint, changed epoch/boot, unknown crash stage, invalid clock and stale CAS all HOLD. Synthetic structural advancement stays `HOLD_UNAUTHENTICATED` and every deployment/READY/PAPER/order permission is false.

**Not established by in-memory model:** NO actual file-backed independent consumer exists, no separate principal/ACL has been audited, no fsync or directory fsync has been invoked or tested, no hardware or power-loss durability, no multiprocess locking, no real anchored code/dependency provenance, no authenticated packet producer, no bounded real consumer packet load, no BE/order-path isolation, no live incident recovery and no causal Sonar→Generation→READY→PAPER. Do not interpret `synthetic_checkpoint_advanced=true` as permission to promote a signal.

**Production-safe design constraints for later separate review:** consumer-held checkpoint must reside outside writer-controlled research subtree, with protected ownership and non-following pathname/open-fd access; stage state with controlled temporary write, file fsync, atomic replace, directory fsync and verified reread. Define explicit compare-and-swap serialization and crash injection against REAL protected test-only filesystem, including checkpoints lost before/after atomic replace, torn data, rolled-back backup, stale writer, two parallel candidates and recovery order. Never bootstrap generation 1 or change epoch from Micro Sonar's self-declared JSON. Verify a root-held exact SHA manifest independently, separate nonroot producer credentials (Binance public `NONE` endpoint only, no `TRADE` capabilities), and operator-approved reset ceremony. Official Spot REST endpoint permissions: https://developers.binance.com/en/docs/products/spot/rest-api#request-security

**Next maximum 20-minute session:** `S8R-4S_DURABLE_CHECKPOINT_TEST_ONLY_FILESYSTEM_DESIGN`. First implement a bounded *sandbox-only* durable file fixture with crash and malicious write tests **without access to production**; rootless deployment only considered after real ACL/release attestation and natural evidence. Keep `S8_CUTOVER_BLOCKED`, PR #988 DRAFT, S8R-5 BLOCKED.

```text
SESSION=S8R-4R_COMPLETE_GIT_ONLY
VPS_SYNTHETIC_UNITTEST=33_PASS
STANDALONE_CLI_EXIT=4
CHECKPOINT_BACKEND=IN_MEMORY_ONLY
PROTECTED_PERSISTENT_CHECKPOINT=NOT_INSTALLED
REAL_FSYNC_CRASH_EVIDENCE=NOT_TESTED
PRODUCTION_RUNTIME_MUTATION=NO
ROOT_CHANGES=NO
PR988=DRAFT
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4S_DURABLE_CHECKPOINT_TEST_ONLY_FILESYSTEM_DESIGN
```


## S8R-4S — Disposable filesystem checkpoint fsync fixture (2026-10-08)

**Scope:** Git-only, VPS disposable nonroot sandbox. Created `scripts/spot_v4_s8_sandbox_checkpoint_fsync_v1.py` and `tests/test_spot_v4_s8_sandbox_checkpoint_fsync_v1.py`. Exact current Git blobs `171df12302d260f604e01153b6df9f438f9dd22a` and `2554d246dd699f12d294661a5e06234da44e72c9`. Test-only code opens only a private absolute `/tmp` fixture dir, uses `O_NOFOLLOW` for each ancestor and checkpoint, exclusive lock via `flock`, bounded JSON plus SHA256 accidental-corruption checksum (NOT authenticity), CAS checks, temporary file `fsync`, atomic replace, and directory `fsync`. Simulates errors after file fsync, after replacement and after directory fsync.

**Validation:** exact Git blobs staged into auto-cleaned nonroot SentinelX VPS sandbox: **25/25 stdlib unittest PASS**; direct CLI **exit 4**. Initial run had 25/25 assertions PASS but direct CLI exit 1 due package import; fixed fail-closed exit and validated the persisted head, then retested: PASS including exit 4. Failures tested: replay, generation gap, wrong link/source/boot, missing/corrupt checkpoint, symlink/hardlink, public directory, wrong root path, checksum mismatch, stale CAS, and three crash injection stages.

**Limitations:** Real file/dir fsync system calls occurred only inside temporary sandbox, but simulated exceptions are **not real host power-loss tests**. Checksum is forgeable, not independent attestation. No production trust, rootless process isolation, protected independent durable store, multiprocess adversarial proof or natural trading evidence. External Micro Sonar source and latest output still UID994-writable at 19:01 WIB. No production writes, root, restart, or exchange call.

```text
S8R4S=COMPLETE_GIT_ONLY
VPS_STDLIB=25_PASS
DIRECT_CLI_EXIT=4
PROTECTED_PRODUCTION_STORE=NOT_INSTALLED
POWER_LOSS_DURABILITY=NOT_ATTESTED
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4T_CONCURRENT_WRITERS_AND_DURABILITY_FAILURE_REVIEW
```


## S8R-4T — Concurrent writers, syscall failure injection and rollback limitation (2026-10-08)

**Scope:** nonroot, Git-only code and disposable `/tmp` VPS sandbox. No changes to real runtime, Micro Sonar observer/production research spool, systemd, root/ACL, BS/BE/READY/PAPER/Telegram, exchange orders or Binance API. PR #988 remains DRAFT. Official Binance Spot REST Request Security reviewed: public `NONE` market-data endpoints are distinct from `TRADE` order endpoints (https://developers.binance.com/en/docs/products/spot/rest-api#request-security).

**Code fix:** `scripts/spot_v4_s8_sandbox_checkpoint_fsync_v1.py` updated Git blob `1a67927d1c1e9e5fdac7b7b3d4dc4eba4b1a1b4a`. During file write or `os.fsync(file_fd)` exceptions, a previous nested `try/finally` closed the fd but could bypass temporary-file cleanup. Reworked outer cleanup to apply on all post-creation failures; bounded positive-write check rejects `os.write(...)=0` instead of infinite spinning. This is fixture-only, not an installed protected consumer.

**New adversarial tests:** `tests/test_spot_v4_s8_checkpoint_concurrency_durability_v1.py` Git blob `7098dfd991a435f87b99be32413e2e41f9fc027d`. Two true processes use a start barrier against the same prior head: exactly **one** wins under `flock`, and losing process is rejected `STALE_CAS`; repeated independent cohorts also pass. Other cases: write exception, zero-byte write, file fsync exception, replacement exception, directory fsync exception, forced exceptions at each simulated crash boundary, replay, corrupted/missing/oversized head, symlink/hardlinked lock, world-writable lock, path ancestor symlink, and absent order/live consumer interface.

**VPS evidence:** exact Git source/test blobs staged under an automatically cleaned `/tmp/s8r4t-verified.*` via SentinelX nonroot. Genuine Python stdlib unittest: **25/25 existing S8R-4S regression PASS + 24/24 new S8R-4T tests PASS = 49/49**. Direct sandbox module invocation `exit 4` (fail closed). Real `fsync` calls occur only against temporary local fixture files; exception-injection proves branches taken but **does not validate actual host reboot or power-loss durability**.

**Critical discovered limitation (confirmed with negative control):** a caller who can rewrite the checkpoint file **and** its in-band SHA256 can replace generation 9 with a self-consistent older generation 8; the reader accepts that older head. This is intentionally captured by `test_19_backup_rollback_without_independent_anchor_not_detected`. A standalone checksum, file mode, and `flock` do not constitute an immutable monotonic ledger or independent producer authentication. Even same-UID adversaries within fixture directory can tamper the data; there is **no protected storage principal**.

**Directory fsync ambiguity:** on simulated `os.fsync(dir_fd)` error, the renamed newer head can be visible even though durability was not confirmed. The call returns failure rather than claiming success; subsequent old-head CAS rejects replay. This is not evidence of reboot durability or exactly-once external trading side effects.

**Remaining gates:** separately authenticated immutable source/dependencies, rootless producer without Binance TRADE/BE credentials, independent consumer-protected monotonic state with separate principal, authenticated epoch/reset, cross-UID ACL and actual service review, absence of order reachability, and natural Sonar→Generation→READY→PAPER evidence. Do not merge or deploy until independently demonstrated.

```text
SESSION=S8R-4T_COMPLETE_GIT_ONLY
VPS_REGRESSION=25_PASS
VPS_ADVERSARIAL=24_PASS
VPS_TOTAL=49_PASS_0_FAIL
DIRECT_CLI_EXIT=4
TWO_PROCESS_RACE=ONE_WINNER_ONE_STALE_CAS
FILE_FSYNC_FAILURE_TEMP_CLEANUP=FIXED_PASS
ZERO_WRITE_SPIN=FIXED_PASS
ROLLBACK_INBAND_SHA_DEFENSE=FAIL_BY_DESIGN_CONFIRMED
POWERLOSS_DURABILITY=NOT_TESTED
INDEPENDENT_PROTECTED_STATE=NOT_INSTALLED
PRODUCTION_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4U_INDEPENDENT_CONSUMER_ANCHOR_AND_ROLLBACK_NEGATIVES
```


## S8R-4U — Independent consumer anchor fixture and rollback negative controls (2026-10-08)

**Scope:** Git-only review and **nonroot SentinelX VPS disposable /tmp fixture**. No production imports or service installation. No root, ACL, systemd, BS/BE, LIVE/order, Telegram, PAPER or READY mutation. PR #988 remains DRAFT; S8R5 BLOCKED_NO_DEPLOY.

**New candidate code:** `scripts/spot_v4_s8_independent_anchor_fixture_v1.py`, Git blob `d28881357bd2f16843aae6be0d38d218d8bdfb8d`. Stores a `FixtureAnchor` in a *caller-held in-memory* frozen dataclass, not in the writer-controlled `/tmp` directory. Compares the on-disk test-only checkpoint with anchor identity, generation, receipt, invocation, timestamp, and a deterministic serialized SHA256. If the checkpoint generation is lower, `ROLLBACK_BELOW_CONSUMER_ANCHOR`; if greater, `UNANCHORED_GENERATION_ADVANCE`; if equal but changed, `SAME_GENERATION_RECEIPT_TAMPER`. Missing/corrupt anchor or checkpoint fail closed. `reconcile_ambiguous_commit` distinguishes an old visible head from a new visible head after simulated `os.replace`/dir-fsync failure; the latter remains `NEW_HEAD_VISIBLE_DURABILITY_UNCONFIRMED` and **never advances the anchor or authorizes effects**.

**New tests:** `tests/test_spot_v4_s8_independent_anchor_fixture_v1.py`, final Git blob `c8249afff33fc5dda25776177f18166922d408d9`. **30/30 PASS** on the VPS after correcting one test's expected fail-closed reason from `CHECKPOINT_PATH_OR_IO_INVALID` to the actual `CHECKPOINT_FIXTURE_ROOT_ONLY`. Initial 29/30 did NOT pass, then repaired and retested 30/30 PASS; tested prohibition is preserved. Together with prior sandbox cases: **30 + 24 (S8R-4T) + 25 (S8R-4S) = 79/79 genuine stdlib unittest PASS** from exact fetched Git blobs. Direct new standalone script invocation exits **4**. All workspaces auto-cleaned.

**Critical negative controls:** If the writer replaces a generation-9 file with a generation-8 file and valid in-band checksum, a separately held generation-9 fixture anchor detects rollback. Without that newer anchor, the old generation-8 file appears self-consistent and is not recognized as rollback. When both file **and** supplied anchor are forged to agree, structural match again looks valid but `independent_anchor_authenticated=false` and `deployment_authorized=false`. The in-memory anchor is **NOT a protected consumer process, durable monotonic ledger, TPM, signature, secure counter, or separately authenticated producer**. Do not portray structural tests as actual security attestation. Path refusal, malformed file, symlink, source/boot/UID drift, equal-generation tampering, ambiguous crash stages and lack of autonomous reseeding have explicit negative tests.

**Operational blockers unchanged:** External Micro Sonar source and research output were UID994-writable at previous host read-only audit. Independently controlled root-held exact SHA manifest, isolated nonroot producer, separate durable consumer storage/principal, ACL and systemd proof, real fsync/powerloss proof, absence of order path, and natural Sonar→Generation→READY→PAPER all remain NOT ATTESTED. This session did not use Binance APIs or live market prices; the Spot REST `NONE` vs `TRADE` permission split remains authoritative (https://developers.binance.com/en/docs/products/spot/rest-api#request-security).

**Next bounded session:** `S8R-4V_CONSUMER_ANCHOR_SEPARATE_PRINCIPAL_FEASIBILITY` — read-only UID/ACL/service reachability review and design of two-identity test-only denial fixture. Do not deploy/merge, change runtime ownership, or start services without source trust and explicit approval.

```text
SESSION=S8R-4U_COMPLETE_GIT_ONLY
VPS_NEW_ANCHOR_TESTS=30_PASS
VPS_PREVIOUS_CONCURRENCY=24_PASS
VPS_PREVIOUS_FSYNC=25_PASS
VPS_TOTAL=79_PASS
CLI_EXIT=4
ROLLBACK_WITH_PRESERVED_ANCHOR=DETECTED_FIXTURE_ONLY
ROLLBACK_WITH_COMPROMISED_ANCHOR=NOT_AUTHENTICATED
PROTECTED_CONSUMER_ANCHOR=NOT_INSTALLED
ROOTLESS_SERVICE_ISOLATION=NOT_ATTESTED
PRODUCTION_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4V_CONSUMER_ANCHOR_SEPARATE_PRINCIPAL_FEASIBILITY
```


## S8R-4V — Live read-only principal/ACL audit + fixture denial matrix (2026-10-08)

**Scope:** PR #988 DRAFT/Git-only. The new `scripts/spot_v4_s8_principal_acl_boundary_readonly_v1.py` (blob `ddde72bc32671053c9e377db4bf6f0bf8e63c52e`) inspects only selected fixed path metadata, named/default POSIX ACL, and *sanitised* systemd unit directives. It does **not** open EnvironmentFile contents or run the observer, switch UID, alter permissions, change service state, or inspect secrets. Direct script call always exits **4**, and all audit outcomes set `deploy_authorized=false`.

**Fixtures:** `tests/test_spot_v4_s8_principal_acl_boundary_readonly_v1.py` (final blob `9a46ba4b29d3819449b5429d7d27eb7906c241c8`). Tests include UID994 owner write, named/default ACL write, mask `#effective:` semantics, root-owned output writable by named ACL, symlinks, incomplete ACL, root/default user unit, incomplete `ProtectSystem`/NoNewPrivileges, secret-path redaction and absent paths. Exact Git blobs ran on VPS via SentinelX nonroot in auto-cleaned `/tmp`: **26/26 real Python stdlib unittest PASS**, CLI exit **4**, runtime live read-only audit `BLOCKED_NO_DEPLOY`. Initial 25/26 fixture test failed because the test matched the word `setfacl` in explanatory documentation rather than a mutation call; corrected the assertion and re-ran to 26/26 PASS. No code in production was executed.

**Actual observed host metadata at ~19:43 WIB, 8 Oct 2026:**

| Resource | UID | Mode | ACL / exposure |
|---|---:|---|---|
| external Micro Sonar worktree | 994 | 0775 | named/default `user:sentinelx:rwx`, owner writable |
| `scripts/` and observer `.py` | 994 | 0775 / 0674 | ACL allows UID994 write; observer named `user:sentinelx:rw-` |
| research output directory | 994 | 0775 | default ACL grants UID994 write |
| `latest.json` and `state.json` | 0 | 0664 | named ACL effective `rw-` to UID994 despite root ownership |
| BS and Signal Dev service unit files | 0 | 0644 | unit definitions root-owned, not the running service proof |

Both `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` files explicitly declare `User=root`, `NoNewPrivileges=true`, and environment-file directives. No `ProtectSystem=strict` was declared in the base units read here. Their `PrivateTmp` values differ: BS `false`, Signal Dev `true`. Environment contents are **not** read or interpreted; Binance TRADE credentials, BE socket reachability, effective live drop-in overrides and process state were **not** inspected. The static audit cannot prove actual service execution identity after override.

**Authoritative external references checked for review:** Binance Spot [REST Request Security](https://developers.binance.com/en/docs/products/spot/rest-api#request-security) distinguishes public `NONE` from signed `TRADE` (orders). Current systemd [systemd.exec](https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml) explains `User=`, `ProtectSystem=strict`, `ReadWritePaths=`, `NoNewPrivileges=`, and warns that read-only paths alone do **not** restrict IPC via AF_UNIX sockets. Hardening directives require a separate service compatibility review; don't assume adding them alone isolates order capability.

### Separate-principal target design (NOT deployed)

1. Release authority independently verifies a root-controlled exact-merged-Git-SHA code/dependency manifest. Neither the UID994 worktree nor a signed-looking writer-created packet constitutes that source.
2. A dedicated **nonroot producer** operates public market-data-only research, isolated from BS/Signal Dev environment files, Binance `TRADE` keys, BE IPC/socket, and canonical READY/PAPER/Telegram state. Its writable spool is explicitly bounded; no modification permission on immutable code or trusted checkpoints.
3. A distinct **nonroot consumer** validates untrusted JSON and maintains an independently protected monotonic anchor in a separate owner-controlled store. Producer must have no writer permissions (including inherited ACL, supplemental-group routes, pathname parent rename or symlink substitutions) over the anchor.
4. Need test-only *actual* cross-UID write-denial verification, direct UID/GID and ACL proof, protected service sandbox and effective systemd unit inspection, Unix socket and network order reachability denial, and crash/rollback recovery. **This session only ran one UID (SentinelX UID994)**; synthetic role/ACL fixture negatives are not an actual two-principal isolation demonstration.
5. Runtime cutover remains blocked until source and order path attestation, causal natural Sonar→Generation→READY→PAPER evidence and a separate approved manifest/receipt; review on PR #988 DRAFT only.

```text
SESSION=S8R-4V_COMPLETE_GIT_ONLY
AUDIT_USER=UID994_SENTINELX
REAL_UNIT_USER=ROOT_BOTH_BASE_UNITS
SOURCE_UID994_WRITE=YES
OUTPUT_UID994_WRITE=YES
FULL_CROSS_UID_WRITE_DENIAL=NOT_TESTED
LIVE_EFFECTIVE_SERVICE_OVERRIDE=NOT_ATTESTED
ORDER_PATH_UNREACHABLE=NOT_ATTESTED
VPS_UNITTEST=26_PASS_0_FAIL
VPS_REAL_READONLY_INSPECT=BLOCKED_NO_DEPLOY
DIRECT_CLI_EXIT=4
PRODUCTION_MUTATION=NO
ROOT_OR_ACL_CHANGE=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4W_EFFECTIVE_SERVICE_AND_SECOND_UID_DENIAL_DESIGN
```


## S8R-4W — Effective systemd manager properties and second-UID synthetic denial (2026-10-08)

**Scope:** review-branch-only read-only VPS audit, 20-minute timebox. No service/timer restart, privileged UID switching, root/ACL, environment-file content inspection, actual Binance order/API calls, BS/BE/Telegram/PAPER/READY mutations, merge, or runtime deployment.

### Live effective systemd snapshot (20:40 WIB, not a scheduler health verdict)

`/usr/bin/systemctl show` returned `LoadState=loaded`, `User=root`, `ProtectSystem=no`, `NoNewPrivileges=yes`, `PrivateNetwork=no`, `DynamicUser=no`, empty `DropInPaths`, and `NeedDaemonReload=no` for both `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service`. Unified BS `PrivateTmp=no`; Signal Dev PAPER `PrivateTmp=yes`. At one instantaneous observation, Unified BS was `inactive/dead` and Signal Dev `activating/start`; a later observation showed **both activating**, so these are **transient service states, not proof of failed timers**. Neither effective unit uses `ProtectSystem=strict`. File and credential paths, execution arguments, `Environment`, `EnvironmentFiles`, process environment and order credentials were deliberately omitted.

The prior S8R-4V ACL audit remains material: external Micro Sonar source UID994 writable, research directory writable, root-owned JSON outputs also UID994-writable through ACL. No separate installed producer or consumer services were identified by this narrow two-unit audit; **absence elsewhere is not attested**.

### Git-only regression

Added `scripts/spot_v4_s8_effective_service_second_uid_readonly_v1.py`, blob `ed4e8a7668d4dd579ab44343e839235c6fd2b195`. The auditor requests **only allowlisted** effective systemd properties. It excludes environment/credential data and sanitises `MainPID` to a presence flag. It models hypothetical file DAC for a distinct UID (owner/group/other, named user ACL and mask) solely as a negative-control thought experiment; it does not access files under another identity, consider parent replace ability comprehensively, validate all POSIX ACL group entries, or establish actual write-denial.

Added `tests/test_spot_v4_s8_effective_service_second_uid_readonly_v1.py`, final blob `3dae5f1d23803ae579f84b3f39d94452cd3f10bb`. **30/30 genuine stdlib unittest PASS** from exact Git blobs in automatically cleaned SentinelX UID994 VPS sandbox; standalone CLI exit **4**. First run had 29/30 PASS and a self-inflicted test false positive matching `runuser` in a documentation string; corrected the forbidden-*call* assertion, re-ran **30/30 PASS**. The read-only effective manager audit returned `BLOCKED_NO_DEPLOY`, with missing separate rootless identities, no protected monotonic anchor, root service exposure and no demonstrated BE/order-path denial.

### Review boundary / next session

Actual `runuser`, `setpriv` or `setuid`-based testing as another real UID was **not performed**: nonroot SentinelX cannot authorize a distinct principal and there is no approved dedicated second-UID fixture/service. No root changes were requested or used. A proper future review needs a separately authorized test-only producer/consumer identity, exact immutable source/dependency release, protected checkpoint ACL and ancestor ownership, observed file-write denied under real second UID, observed socket/credential denial (including AF_UNIX), and natural actionable Sonar → Generation → READY → PAPER provenance **before** any S8R-5 cutover.

External documentation: [systemd.exec](https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml) cautions `ProtectSystem=` read-only mount restrictions do **not** deny AF_UNIX socket access; [Binance Spot REST request security](https://developers.binance.com/en/docs/products/spot/rest-api#request-security) distinguishes public `NONE` market data from signed `TRADE` orders. This session made no order call.

```text
SESSION=S8R-4W_COMPLETE_GIT_ONLY
EFFECTIVE_UNIT_QUERY=PASS_READONLY
EFFECTIVE_UNIFIED_BS_USER=ROOT
EFFECTIVE_SIGNAL_DEV_USER=ROOT
EFFECTIVE_PROTECT_SYSTEM=BOTH_NO
SYSTEMD_DROPINS=NONE_FOR_BOTH
STDLIB_TESTS=30_PASS_0_FAIL
FIRST_TEST_FALSE_POSITIVE=FIXED_AND_RETESTED
DIRECT_CLI_EXIT=4
ACTUAL_SECOND_UID_DENIAL=NOT_TESTED
TRADE_CREDENTIAL_SOCKET_ISOLATION=NOT_ATTESTED
ROOTLESS_SERVICES=NOT_INSTALLED
SOURCE_WRITE_TRUST=FAIL_UID994_WRITABLE
PRODUCTION_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4X_SEPARATE_IDENTITY_TEST_ONLY_PERMISSION_PROOF_DESIGN
```


## S8R-4X — Actual second-UID denial feasibility gate (2026-10-08; <=20 min)

**Session result: BLOCKED_REQUIRE_EXPLICIT_ROOT_TEST.** No deployment/merge/systemd restart/permission or ACL mutation, no trading order, no source modification or production-file write. Git DRAFT PR #988 stays unmerged; `S8_CUTOVER_BLOCKED` unchanged.

Actual VPS nonroot SentinelX probe at 2026-10-08 13:57:25 UTC, UID994 groups [982,1001], inspected only availability of identity-transition tools and unprivileged namespace controls. `unshare` and `setpriv` installed; `newuidmap`/`newgidmap` missing. `/proc/sys/kernel/unprivileged_userns_clone=1`, `user/max_user_namespaces=42203`; however current UID994 has **no subordinate UID/GID allocations** in `/etc/subuid` or `/etc/subgid`. Actual nonroot `unshare --user --map-root-user id -u` returned **exit 1** with `write failed /proc/self/uid_map: Operation not permitted`. No namespaces or test account were established. This result is NOT proof any producer/consumer account permissions are secure.

### Safe two-principal test-only acceptance plan (NOT executed)

1. Require separate operator approval for ONE root-run, short-lived disposable fixture (never alter existing account/ACL, production service, runtime research directory or secrets). Use two **distinct existing low-privilege test identities** or approved ephemeral identities whose primary/supplemental groups do not overlap the producer/consumer protected store. Verify identities and existing privileges first, abort if unsuitable. Do not reuse UID994 as trusted consumer.
2. Create a freshly generated restrictive `/tmp` directory owned by test consumer, `0700`, file `0600` containing only randomized nonsecret test data; ensure canonical parent inode and no symlinks, carefully trap cleanup. Never point the fixture at `/home/coin_screener...`, `/etc/systemd...`, or Micro Sonar output.
3. Run a consumer UID read and intended atomic write PASS. Run producer UID direct open/write/rename/symlink/hardlink attempt to consumer file and parent: all must fail with kernel `EACCES/EPERM`. Validate effective UID/GID, supplementary groups, file owner/mode/ACL, and parent replacement denial, and confirm original bytes unchanged. Even with PASS, protected test-only filesystem DAC does **not** attest network, Unix sockets, Binance TRADE keys or the installed service.
4. Capture compact receipts without secrets or untrusted command execution. Require explicit abort on root, mixed UID, unintended supplemental group membership, permissions inherited from host, failed cleanup, unexpected writable target, or ACL grants. No `sudo` delegation to assistant, no root commands auto-run. Operator must approve and run a reviewed root-only test fixture in a separate session.
5. Only after static and actual DAC proof, independently attest untrusted source replacement protection, systemd effective identity, externally held immutable release, separate signed/trusted consumer monotonic anchor, and BE/order/credential denial before proposing S8R-5.

**Evidence status:** Rootless usernamespace feasibility FAIL; actual separate-UID DAC DENIAL=NOT_TESTED; root needed for a distinct local real UID under current agent scope. The previous S8R-4W `30/30` tests are synthetic only, not rerun or changed in S8R-4X. Source and output still previously observed UID994-writable. No permission probe to production data or credentials was attempted.

```text
SESSION=S8R-4X_FEASIBILITY_REVIEW
NONROOT_UID=994
UNPRIVILEGED_USERNS_CLONE=1
CURRENT_UID_SUBUID_SUBGID=NONE
NAMESPACE_UID_MAP_PROBE=DENIED_OPERATION_NOT_PERMITTED
DISTINCT_SECOND_UID_REAL_DENIAL=NOT_TESTED
PRIVILEGED_MUTATIONS=NO
PRODUCTION_RUNTIME_CHANGE=NO
GIT_DOC_CHECKPOINT=YES
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4X_ROOT_APPROVED_DISPOSABLE_SECOND_UID_TEST
```


## S8R-4X Plan 2 — Verified operator-only disposable two-real-UID test fixture (2026-10-08)

**Git-only / test-only completion, NO root operation was executed by assistant.** PR #988 remains DRAFT/unmerged, `S8_CUTOVER_BLOCKED` and S8R-5 `BLOCKED_NO_DEPLOY`.

- New standalone stdlib script `scripts/spot_v4_s8_two_uid_dac_disposable_fixture_v1.py`, Git blob `d40924d3fa4944b95fe68b23ee45c29e01318f61`, source SHA256 `16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e`. Source lives ONLY in Git, never in Library or live runtime.
- New `tests/test_spot_v4_s8_two_uid_dac_disposable_fixture_v1.py`, Git blob `e41d6f358e1f6c3faad91bfcfedfa7eaf4be7e26`. Exact Git blobs staged in auto-cleaned VPS `/tmp` by SentinelX UID994: **20/20 genuine stdlib unittest PASS**; unprivileged `--preflight` PASS; nonroot `--execute-root-fixture` EXIT 4, `BLOCKED_PREFLIGHT`.
- Current VPS read-only preflight at 2026-10-08 14:09:30 UTC: UID61231/GID61231 and UID61232/GID61232 not registered in NSS; `gh`, `git`, `sudo`, `python3` and `sha256sum` installed. The root step has **not** been run. The script repeats NSS and `/tmp` safety checks before running.
- Root-execution mode is **explicit opt-in**. It only creates a random root-owned `/tmp/s8r4x_two_uid_*` directory (mode 0711), a subdirectory owned by numeric test consumer UID/GID61232 mode0700, and one random 32-byte data-only file, mode0600. Forked short-lived children drop groups and switch UID/GID: consumer creates/reads file; test producer UID/GID61231 attempts read, append, create, unlink, rename, hardlink, symlink and rename of consumer directory. Each must be denied by kernel `EACCES/EPERM`; unchanged original bytes are checked. `finally` removes exact disposable directory. No user/group records or ACL are created/changed, no service, no production path or trading/credential file is accessed.
- **Security limits:** numeric IDs free in NSS does not alone prove absence of subordinate allocations or active mapped identities; the operator must inspect/review UID assignment and host policy before executing. Test proves only DAC on a disposable fixture, not production isolation, no socket credentials or BE/order reachability, no authenticated source or protected monotonic receipt.
- Failure policy: any consumer permission or producer denial failure returns nonzero; no mutation outside disposable test scope. If cleanup fails, operator manually checks exact disposable pathname. The script emits minimal nonsecret receipts. Don't run unreviewed or mutable Git worktree source directly as root; download by **exact Git commit** and validate file SHA256 *after* placing it in root-only directory.

### Operator command to run separately after review (NOT executed)

Use the immutable exact commit SHA recorded in the active handoff when this session closes (it includes this file); verify source SHA256 `16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e`. A root-protected staging path and `env -i` are mandatory. Never apply these operations to real BS/BE worktrees or services.

```bash
# Entire block runs in a CHILD shell. Errors will not close the SSH session.
bash <<'S8R4X_REVIEWED_TEST'
COMMIT=b4f5b091a73bda2dd623417e4be2f2c925cd9c26
EXPECTED=33072396969e90bddbaa43f37034f9dbf5c799c28945d0dce0e28ae8b7101d6c

WORK=$(mktemp -d /tmp/s8r4x-reviewed.XXXXXXXX)
if [ -z "$WORK" ]; then echo "ERROR: cannot create private staging"; exit 1; fi
INSTALLED=0
cleanup() {
  if [ "$INSTALLED" = 1 ]; then
    sudo rm -f -- /root/s8r4x_two_uid_reviewed.py
  fi
  rm -rf -- "$WORK"
}
trap cleanup EXIT

if ! gh api "repos/Shingiwoo/bottrade-spot/contents/scripts/spot_v4_s8_two_uid_dac_disposable_fixture_v1.py?ref=$COMMIT" --jq '.content' > "$WORK/source.b64"; then
  echo "STOP: GitHub API download failed"; exit 1
fi
if ! base64 -d "$WORK/source.b64" > "$WORK/probe.py"; then
  echo "STOP: base64 decode failed"; exit 1
fi
if ! printf '%s  %s\n' "$EXPECTED" "$WORK/probe.py" | sha256sum -c -; then
  echo "STOP: source SHA256 mismatch; no root action"; exit 1
fi
if ! sudo install -o root -g root -m 0700 "$WORK/probe.py" /root/s8r4x_two_uid_reviewed.py; then
  echo "STOP: root-only staging failed"; exit 1
fi
INSTALLED=1
if ! printf '%s  %s\n' "$EXPECTED" /root/s8r4x_two_uid_reviewed.py | sudo sha256sum -c -; then
  echo "STOP: staged root file SHA256 mismatch"; exit 1
fi
if ! sudo env -i PATH=/usr/bin:/bin /usr/bin/python3 /root/s8r4x_two_uid_reviewed.py --preflight; then
  echo "STOP: root preflight blocked"; exit 1
fi
if ! sudo env -i PATH=/usr/bin:/bin /usr/bin/python3 /root/s8r4x_two_uid_reviewed.py --execute-root-fixture; then
  echo "FAIL: review test receipt before any further action"; exit 1
fi
echo "DONE: disposable two-UID test only; production not authorized"
S8R4X_REVIEWED_TEST
```

The root command is for user-run manual execution only. Explicit success `PASS_TEST_ONLY_KERNEL_DAC_DENIAL` still has `deployment_authorized=false` and all production attestation flags false. On failure STOP and inspect; do not repeat against production.
Next: consume the operator's exact console receipt; if absent, keep `ACTUAL_SECOND_UID_DENIAL=NOT_TESTED`.

```text
SESSION=S8R-4X_PLAN2_ROOT_FIXTURE_PREPARED
PYTHON_STDLIB_UNITTEST=20_PASS
NONROOT_PREFLIGHT=PASS
NONROOT_ROOT_MODE_DENIED_EXIT=4
REAL_TWO_UID_ROOT_EXECUTION=NOT_RUN
SCRIPT_SOURCE_SHA256=16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e
GIT_ONLY=YES
RUNTIME_MUTATION=NO
ROOT_ACTION_BY_ASSISTANT=NO
PR988=DRAFT
S8R5=BLOCKED_NO_DEPLOY
NEXT=OPERATOR_RUN_TEST_ONLY_ROOT_UID_DAC_RECEIPT
```


### S8R-4X Plan 2 checksum and SSH abort erratum — 2026-10-08

The originally supplied `EXPECTED` SHA256 was wrong: a connector-to-heredoc test appended one newline (9,931 bytes) to the actual Git object (9,930 bytes). Its hash corresponded to the **extra-newline copy**, not the pinned GitHub blob `d40924d3fa4944b95fe68b23ee45c29e01318f61`. Read-only VPS verification of the GitHub API download at commit `dc98c22a5298628c01c7c849953f8825fc217e29`:

- API metadata: blob `d40924d3fa4944b95fe68b23ee45c29e01318f61`, size **9,930**.
- API-decoded SHA256: **`16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e`**.
- Connector content placed via heredoc: **9,931 bytes**, different SHA256 due to trailing newline.
- Updated corrected checksum check against GitHub API download: **PASS** (sha256sum -c returns 0); unprivileged `--preflight`: PASS.
- **No root DAC test executed**, real second-UID proof still NOT_TESTED. Earlier user command stopped after checksum mismatch; no `sudo install` or root fixture was reached.
- Operator command above now runs in a child `bash` without `set -e`, with **explicit stop gates** and private staging cleanup. Exit of child Bash does not close interactive SSH. NEVER ignore a failed checksum to continue.
- This erratum supersedes the wrong SHA in prior chat or archived handoffs; use updated value and pinned exact commit in the command block here.

```text
SESSION=S8R4X_CHECKSUM_ERRATUM
GH_API_BYTE_COUNT=9930
PINNED_GIT_BLOB=d40924d3fa4944b95fe68b23ee45c29e01318f61
CORRECT_SHA256=16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e
SHA256_VERIFIED_VPS=PASS
ROOT_TWO_UID_TEST=NOT_RUN
INTERACTIVE_SSH_ABORT_AVOIDED=CHILD_BASH_NO_SET_E
PR988=DRAFT
S8R5=BLOCKED_NO_DEPLOY
```

## S8R-4X Plan 3 — Root-test fixture watchdog and verified raw Git hash (2026-10-08)

**Status:** REVIEWED GIT-ONLY / OPERATOR ROOT EXECUTION STILL PENDING. Hardened the root-only two-UID test harness *before* suggesting it be executed. This session does not authorize a root action, production service restart, ACL change, or runtime deployment.

- `scripts/spot_v4_s8_two_uid_dac_disposable_fixture_v1.py` Git blob `29eeddf3804608e980922df35e32624b83b43407`. Each forked UID test child has an explicit **5-second monotonic watchdog**. Parent polls `waitpid(WNOHANG)`, kills a non-terminating child with SIGKILL, reaps it and returns `CHILD_TIMEOUT` instead of hanging the reviewed operator root session. Fork allocation errors return `CHILD_FORK_FAILED`, no implicit PASS.
- `tests/test_spot_v4_s8_two_uid_dac_disposable_fixture_v1.py` Git blob `93251680946b957b03de49be62ac9790d1b25e0e`. Added tests for timed-out child cleanup, mocked child IPC, fork setup failure, timeout bound, and persistent root-only execution gate. All **25/25 stdlib unittest PASS on nonroot SentinelX VPS**, initial 20 regressions preserved. Nonroot `--preflight` succeeds; nonroot `--execute-root-fixture` **exit 4 BLOCKED_PREFLIGHT**.
- Critical previous error avoided: **never hash a connector heredoc copy**. Exact GitHub API raw source at pinned **`b4f5b091a73bda2dd623417e4be2f2c925cd9c26`** has size **10,897 bytes**, Git blob `29eeddf3804608e980922df35e32624b83b43407`, verified SHA256 `33072396969e90bddbaa43f37034f9dbf5c799c28945d0dce0e28ae8b7101d6c`. The operator command above now pins that exact commit and checksum (not the stale prior 9,930-byte version).
- The operator command **does not include `set -e`**. It runs in a child Bash heredoc; every download/decode/hash/install/preflight/test step uses explicit guarded exit. A failing step terminates only the child Bash, not the interactive SSH session. Do not disable checksum enforcement or run root directly from mutable checked-out worktree.
- The reviewed script is a temporary DAC probe; **successful eight-operation denial does not attest Binance credentials or BE Unix socket unreachability**, exact immutable trading source or a production independent checkpoint.
- Actual root run **NOT PERFORMED**. In line with operator preference, privileged execution remains a command for the user, not for the assistant or SentinelX.

```text
SESSION=S8R4X_PLAN3_WATCHDOG_AND_HASH
STDLIB_TESTS=25_PASS_0_FAIL
NONROOT_PRECHECK=PASS
ROOT_REQUIRED_NONROOT=BLOCKED_PREFLIGHT_EXIT4
RAW_GITHUB_SOURCE_SHA256=33072396969e90bddbaa43f37034f9dbf5c799c28945d0dce0e28ae8b7101d6c
PINNED_CODE_COMMIT=b4f5b091a73bda2dd623417e4be2f2c925cd9c26
REAL_CROSS_UID_PROOF=NOT_RUN
RUNTIME_MUTATIONS=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=USER_OPERATOR_ROOT_TEST_RECEIPT
```


## S8R-4X Plan 4 — Operator root two-UID kernel DAC receipt ACCEPTED (2026-10-08)

**Update status:** The operator has now **actually run** the previously reviewed root-only disposable test using the pinned and SHA256-verified script. The earlier entries saying \`ROOT_TEST=NOT_RUN\` are historical timestamps **superseded by this receipt**; do not repeat the UID test.

### Operator-supplied exact stdout evidence

- Staging and root staging: both \`sha256sum -c\` outputs were **OK**.
- Root preflight: \`current_uid=0\`, \`producer_uid=61231\`, \`consumer_uid=61232\`, \`ids_unallocated_in_passwd_group=true\`, \`root_execution_available=true\`, \`tmp_parent_root_sticky_dir=true\`.
- Consumer seed: \`ALLOWED\`; consumer read: \`ALLOWED\`.
- Producer \`61231\` attempted **eight** operations against consumer \`61232\` disposable \`/tmp\` checkpoint: \`read\`, \`append\`, \`create\`, \`unlink\`, \`rename\`, \`hardlink\`, \`symlink\`, \`rename_dir\`. **All eight: \`DENIED_BY_KERNEL\`, \`errno=13\` (\`EACCES\`)**.
- Original payload: \`original_payload_unchanged=true\`.
- \`real_two_uid_kernel_test=true\`; operator command printed \`status=PASS_TEST_ONLY_KERNEL_DAC_DENIAL\`.
- Receipt expressly sets \`production_isolation_attested=false\`, \`consumer_anchor_protected_in_production=false\`, \`order_path_unreachable_attested=false\`, \`deployment_authorized=false\`. These **remain FALSE**.

**Independent nonroot read-only aftermath check:** SentinelX auditor UID994 at 2026-10-08 14:49:11Z found 0 matches for \`/tmp/s8r4x_two_uid_*\`, \`/tmp/s8r4x-run.*\`, and \`/tmp/s8r4x-reviewed.*\`. This checks those disposable \`/tmp\` artifacts **only**; \`/root/s8r4x_two_uid_reviewed.py\` is not independently inspectable from UID994 (\`NOT_VISIBLE_OR_ACCESS_DENIED\`), so do not claim independent verification of root staging cleanup.

### Acceptance scope and promotion prohibition

**CLOSE ONLY:** \`S8R4X_OPERATOR_TEST_ONLY_TWO_REAL_UID_KERNEL_DAC=PASS\`. This proves Linux DAC denial for the specified operations, under an isolated /tmp fixture and the two numeric identities, as reported by the operator. It is **not** a production service identity/ACL acceptance test, rootless producer deployment, transitive code/dependency attestation, durable consumer anchor, security of environment credentials, Binance \`TRADE\` isolation, or AF_UNIX/BE order capability proof. Prior active BS and Signal Dev units remained root-owned/run as root and Micro Sonar source/output were UID994 writable in previous audits; no change made here.

**Next real blocker:** Audit intended rootless release/consumer ownership transition and actual production order/credential/IPC reachability **read-only**, then propose reviewed migration/rollback operations. Prefer one bounded stage rather than repeating completed fixture tests. Maintain \`S8_CUTOVER_BLOCKED\`, PR #988 DRAFT, \`S8R5=BLOCKED_NO_DEPLOY\`.

\`\`\`text
SESSION=S8R4X_OPERATOR_RECEIPT_ACCEPTED
PINNED_SCRIPT_SOURCE_SHA256=33072396969e90bddbaa43f37034f9dbf5c799c28945d0dce0e28ae8b7101d6c
OPERATOR_ROOT_PREFLIGHT=PASS
CONSUMER_UID=61232
PRODUCER_UID=61231
CONSUMER_READ_WRITE=PASS
PRODUCER_DENIAL=8_OF_8_ERRNO13_EACCES
ORIGINAL_PAYLOAD_UNCHANGED=YES
TWO_UID_TEST_ONLY_KERNEL_DAC=PASS
TMP_RESIDUE_PATTERNS=0_READONLY_UID994
ROOT_STAGING_CLEANUP=NOT_INDEPENDENTLY_ATTESTED
PRODUCTION_TWO_UID_ISOLATION=NOT_ATTESTED
PRODUCTION_ANCHOR=NOT_INSTALLED
BE_ORDER_UNREACHABLE=NOT_ATTESTED
PRODUCTION_MUTATION=NO
PR988=DRAFT
S8R5=BLOCKED_NO_DEPLOY
NEXT=PRODUCTION_TRUST_AND_ORDER_ISOLATION_READONLY_AUDIT
\`\`\`
