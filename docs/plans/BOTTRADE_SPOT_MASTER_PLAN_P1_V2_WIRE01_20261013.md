# BOTTRADE SPOT Master Plan P0–P5 — P1.1-WIRE-01 addendum (2026-10-13)

This Git addendum belongs to the existing user-supplied Master Plan `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13_P1_V2_OWNER_CHECKPOINT.md`. It does not rewrite or delete its original P0–P5 requirements, scope or historical checkpoint.

## Three goals remain unchanged
1. FIRST SEEN / Stage / Pattern causal evidence: eight Stage states, 14 SMC patterns where proven.
2. Market/coin tradability: reason, blocker, next step from BS, not fabricated READY.
3. Native FAST/MEDIUM/SWING thesis WATCH and entry-timing evidence, under BS/BE boundary.

## P1.1-WIRE-01 exact source checkpoint
- P0 audit: PASS.
- P1.1 Stage V2 independent source: PASS on PR #1183, no runtime caller there.
- P1.1 owner integration: source-only candidate on separate stacked branch from P1 #1153. Post-V1-fsync owner unlock followed by optional, root-marker/exact-release-gated V2 seed/T1/T2 using same native closed-1H packet; read-only revalidation of the four protected snapshots under V2 lock. Identical original V1 path when marker/CLI is absent.
- QA: 513 selected integrated fixture PASS including 7 new tests; 27 original P1 immutable tests passed against unchanged #1153 head, NOT authority for the modified integrated HEAD. Source testing includes three persistent synthetic states only, no actual coin progression.
- Original P1 release manifest (45 files, 2,930 blobs), consumed Phase78 operators and existing S8 security pin must stay frozen. Require new exact merged-SHA signed manifest, independent approvals, root inert staging, UDS/55s and rollback, genuine natural BS-only acceptance. No extra cron or scanning service.
- P1 full runtime: HOLD; P2 API, P3 UI, P4 observational and P5 forward acceptance: pending. No READY/PAPER/Telegram/BE/LIVE/Futures mutations.

## Next single action
Review this exact stacked source diff for lock reentry, source packet capture, crash-replay and bounded runtime latency; create a **new** immutable release manifest rather than editing the historical operator. No cutover.

`P0_PASS / P1.1_WIRE_SOURCE_QA_PASS / P1_RUNTIME_HOLD / P2_P5_PENDING / NO_CUTOVER`

## Next checkpoint — P1.1-V2 immutable release preparation (source-only, no root staging)

New distinct preparatory operator `scripts/ops/spot_v4_s8_p1_v2_immutable_stage_inert_20261013.py` replaces **no** historical stage operator. Reviewed candidate base main `aaa0fb2b...`, P1 `2748d767...` 45 paths/2930 files, existing-owner #1184 `b7232c6...` 11 paths/2939 files. Operator and QA/runbook add three files, resulting candidate **57 paths/2942 files**. Holds five exact V2 source pins, ten sensitive S8 pins and five Social Radar pins. Requires future new exact merged SHA, independent source approval and root inert staging; no old once-only operator permitted. Read-only control plane: five disabled S8 candidates, three active legacy timers, V2 marker absent. Await source QA + Git review and natural BS-only/UDS 55s acceptance. P1_RUNTIME_HOLD / NO_CUTOVER.

**P1 preview QA closure:** 539/539 targeted PASS (26 new release tests + 513 integrated P1/V2/S8), canonical governance/docs sync PASS on candidate source commit `9045f6b...`; effective S8 pointers and root-owned old immutable dirs checked READ-ONLY. All runtime gating remains HOLD.

## T2 source-only natural operator checkpoint (2026-10-13)

T2 prepared in a **new** stacked research branch after PR #1185. Exact-release gated opt-in from the **existing** Stage 55s child; default scheduler still V1-only. A distinct one-shot natural BS-only operator is source-authored with trusted immutable code, root/marker/broker constraints, nonroot AF_UNIX isolation, O_EXCL+fsync run token and fail-closed V2 Stage history classification. No runtime execution, no marker, broker activation, root staging, PAPER, Telegram, BE or LIVE. Previous 57-path release manifest is intentionally invalid for new T2 source; fresh reviewed exact merged manifest required. New tests/runbook: `docs/operations/SPOT_V4_P1_STAGE_V2_NATURAL_BS_ONLY_ONCE_SOURCE_GATE_20261013.md`. Next T3: independent source review, new full 61-path/2946-blob manifest, natural one-shot risk/rollback gates. P1_RUNTIME_HOLD / NO_CUTOVER.

**T2 exact source receipt:** candidate `cae01f533e514b49427cef0e659ee62d2c455ff1`; 537 selected PASS, governance/docs sync PASS, 61 changed files/2946 Git blobs. Operator not executed. Next T3: separate independently reviewed exact merged SHA inert staging/acceptance manifest; no reuse of old 57-path PR #1185.

## T3 new Stage V2 immutable release manifest checkpoint — source only (2026-10-13)

Added independent operator `scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py` for the cumulative T2 source with strict 64-path changed-file/2949 Git-blob equality vs current main. The new operator attests nine tested T2 code blobs, ten sensitive S8 blobs and five Social Radar main blobs. Old once-only Phase78 and historical 45-path/57-path stagers remain pinned and unusable for T3. No root staging, source activation, marker, natural UDS 55s, PAPER/READY/BE/LIVE/Telegram, or UI changes. Full reviewer-approved merge and new exact SHA, root-private staging+receipt, separate natural one-shot authorization and actual BS-only acceptance remain blocked. See `docs/operations/SPOT_V4_P1_V2_T3_RELEASE_MANIFEST_GATE_20261013.md`.

**T3 source QA closure (2026-10-13):** Tested `46482919de521f427f6e252125064e8903448697`, T3 exact 64-path/2949-blob manifest, **32/32 manifest PASS**, **569/569 selected combined PASS on retry**; inherited UDS rejected-peer race noted, test unchanged. Git/VPS read-only checks: main unchanged, candidate units disabled, old timers enabled, V2 approval marker absent. Binance REST reference checked; no endpoint changes. Next: independent code review + new exact merged Git SHA approval, not historical Phase78, then separate authorized root inert stage and natural BS-only owner acceptance. NO_CUTOVER.

## T4 — Natural BS-only One-Shot Receipt Hardening, source-only (2026-10-13)

Audit confirmed canonical V2 receipt model is already correct but found that a malformed V2 ledger could fail **after** reserving exclusive one-shot token but **before** the exception block wrote a terminal result. Fixed fail-closed atomic result path; reject dangling symlink and non-0600 V2 ledger; give UNOBSERVED a distinct CLI exit 3, not success. Actual synthetic V2 owner seed is parsed with checksum and chain tests. **27/27 focused and 550/550 selected integration PASS**. New 2 source/test+doc paths mean 66 changed paths/2951 blobs after commit; T3's 64/2949 manifest remains frozen and cannot stage T4. Separate new manifest + independent review + exact merged SHA/root authorization/UDS acceptance still pending. NO_CUTOVER.

## T5 (2026-10-14 WIB) — Immutable release source manifest, 69 path/2954 blobs

Source HEAD T4 `a50eda6ba7a71825a50b483cb0711ab565e2b8bd` is unchanged. New T5 operator `scripts/ops/spot_v4_s8_p1_v2_t5_immutable_stage_inert_20261014.py` pins T4 exact code, hard-blocks old SHA, requires exact 69-path/2954-blob main delta and root-owned staging without executing anything. Audit found original T3 operator had literal mandatory placeholder strings, so its preflight cannot succeed; new T5 replaces those with tested real path constants and leaves T3 frozen. Upstream PRs lack independent approval; new merged-main SHA, inert root receipt, real public-market UDS 55-second natural BS acceptance, per-coin Stage/Pattern/Lane truth, P2 API/P3 UI remain HOLD. No root stage, scheduler, exchange order or Telegram mutation. See `docs/operations/SPOT_V4_P1_V2_T5_IMMUTABLE_MANIFEST_GATE_20261014.md`.

**T5 actual QA checkpoint (14 October 2026):** exact tested source SHA `e2b3395898d89370994fba7025d16eebeb0793e7`; 69-file/2954-blob candidate, **38/38 manifest and 588/588 combined tests PASS**; governance/docs sync PASS. Read-only VPS: 5 S8 candidate units inactive/disabled, 3 existing timers active/enabled, V2 marker absent, immutable old app/venv root-owned. T3 literal mandatory placeholders fixed only in new T5 operator. G1 review/root-stage/real natural UDS 55s acceptance HOLD. NO_CUTOVER.

## T6 source checkpoint — FD verified protected BS state (2026-10-14)

Identified and removed time-of-check/time-of-use risk in T4 natural one-shot root read of UID979-owned Stage ledger and four upstream latest.json snapshots. All components are opened relative to canonical BS state with O_NOFOLLOW/dirfd and verified on the same descriptor; bounded read and post-read inode/mtime/size assertion; refuse symlinked owner paths, wrong mode, hardlink, oversize, non-BS path. Validated with source-backed synthetic owner seed and negative tests (**43 focused, 566 selected PASS**). SentinelX protected state was PermissionError; no claims of absence/data freshness. T5 immutable release pin intentionally invalidated, historical stagers untouched. No new stager chain; G1 external source review and consolidated final merged-SHA manifest required before separately authorized root inert stage and real UDS/55-second natural BS acceptance. NO_CUTOVER.

**T6 QA receipt:** source SHA `d289703ef479d814a2665fff5319901285e78105`; **566 selected PASS**, **43 focused PASS**, documentation/governance PASS; cumulative 71 paths / 2956 Git blobs. Do not claim production state absence based on SentinelX PermissionError. No deployment; next gate = independent review and consolidated final immutable merge, not T5 root stage.

## T7 — Source producer/consumer compatibility (2026-10-14 WIB)

Found **two proved reasons T6 natural preflight could never accept actual producer output**: four `latest.json` producers chmod to 0644, but consumer accepted only 0600; Market Context producer has top-level `observed_at`, not top-level `evaluated_at`. Corrected only the natural one-shot reader: exact UID979/path/mode protection maintained, allow 0644/0600 for latest only; V2 append-only ledger remains 0600. Per-model timestamp selection and 900s freshness remain strict. Source QA **54 focused PASS, 577 selected integration PASS**. No root state read or natural acceptance was authorized, and T5 staging manifest remains frozen/invalid for T7. Upstream stacked PR independent review and consolidated final release manifest pending. NO_CUTOVER.

**T7 exact-source QA:** SHA `cbc493b0958b3eaa9c924c2267d81bef1c8614c6`, **577/577 selected PASS**, **54/54 focused PASS**, governance and documentation PASS, main delta **73 paths / 2958 Git blobs**. Root production/market source freshness not proven. New manifest must be based on a **future approved merged-main SHA**, not this branch or frozen T5 operator.

## P1.1-T8 transition acceptance checkpoint (2026-10-14)

- The prior root natural one-shot reported Stage observation success on initial PRE_GAINER seed alone. T8 prevents this false positive: first/multi-coin seed is UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION, CLI exit 3; a parent-linked native transition remains WATCH only.
- No change to BS Stage/Pattern/Lane taxonomy, 55s child, protected market broker, BE execution authority, production units, signals or positions. NO root stage or natural runtime acceptance.
- Independent Git review, final exact merged source manifest, process-level attribution and 1H causal market/Pattern/Lane proof are still required. See docs/operations/SPOT_V4_P1_STAGE_V2_T8_TRANSITION_ACCEPTANCE_GATE_20261014.md. P1_RUNTIME_HOLD; P2–P5 pending.

## P1.1 T9 source checkpoint — 2026-10-14

- T8 Stage-transition-vs-PRE_GAINER-seed separation is retained. Hash-chained native V2 receipts and 1H close prove a market WATCH event, not which transient produced it.
- T9 introduces UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY / exit 3 and run_provenance_verified=false, eliminating success based on another concurrently approved owner's Stage writer.
- Approved per-run producer and cgroup-to-receipt attestation remains a prerequisite; do not treat bare run_id or timestamps as proof. P1 runtime and P2–P5 HOLD; no READY/PAPER/BE/LIVE/Telegram or release pointer change.
- See docs/operations/SPOT_V4_P1_STAGE_V2_T9_ONESHOT_RUN_ATTRIBUTION_HOLD_20261014.md.

## P1.1 T10 source contract checkpoint — 2026-10-14

- T9 blocks natural one-shot success on V2 receipts that cannot be attributed to the subprocess. T10 adds a future root-signature verification contract binding one-shot reservation, source SHA, kernel identity/systemd transient/cgroup and exact native receipt IDs.
- No root supervisor or signing secret is implemented; positive synthetic proof tests are NOT actual process provenance. The T9 natural operator has no success path, and review/approval must precede any integration.
- Original Stage V1/V2 writer, 55s child, Pattern/Lane data, BS/BE boundary, READY/PAPER/Telegram/LIVE and immutable runtime pointers unchanged. P1 runtime HOLD, P2–P5 pending. See docs/operations/SPOT_V4_P1_STAGE_V2_T10_ROOT_RUN_PROOF_CONTRACT_20261014.md.

## P1.1 T11 kernel peer identity source checkpoint — 2026-10-14

- T10 root-HMAC proof verifier still has NO signer. T11 implements a separate kernel peer inspection precondition: SO_PEERCRED, pidfd and strict proc stat field22/UID/cgroup-v2 checks for the future root supervisor.
- Peer identity is NOT native Stage receipt provenance: future privileged signer must bind actual fsynced receipt ownership rather than accept an arbitrary client-supplied receipt list. T9 current natural once exit code 3 for un-attributed WATCH is unchanged, all production cutover gates still HOLD.
- See docs/operations/SPOT_V4_P1_STAGE_V2_T11_KERNEL_PEER_IDENTITY_20261014.md.

## P1.1 T12 kernel socket-origin PIDFD checkpoint — 2026-10-14

- T11 used os.pidfd_open(pid) after SO_PEERCRED and risked pinning a reused PID. T12 replaces it with SO_PEERPIDFD obtained directly from the same connected AF_UNIX socket, with strict fdinfo Pid equality to SO_PEERCRED, no fallback if unsupported, and bounded descriptor cleanup.
- T10 verifier and T9 un-attributed natural one-shot acceptance remain separate/inert. Kernel connection identity is NOT proof of Stage V2 native receipt writing; privileged trusted signer, exact source SHA, independent review and natural Stage/Pattern/three-Lane 55s UDS evidence still required. P1 runtime HOLD / NO_CUTOVER.
- See docs/operations/SPOT_V4_P1_STAGE_V2_T12_SOCKET_PEER_PIDFD_20261014.md.

## P1.1 T13 native append integrity — 2026-10-14

- Fixed unused expected_count in Stage V2 append; exact count, prior tail receipt digest, proposed native receipt digest/parent, inode and size are rechecked under original owner flock. An owner-local fsynced byte-offset/payload hash witness is returned without changing Stage receipt schema.
- Witness is NOT independent process attribution. A future root-supervised sole writer append and signed run-to-receipt proof are still needed; T9 WATCH remains exit 3, T10-T12 contracts inert, root marker absent, P1 runtime HOLD and NO_CUTOVER.
- See docs/operations/SPOT_V4_P1_STAGE_V2_T13_CAS_FSYNC_APPEND_WITNESS_20261014.md.

## P1.1 T14 dedicated sole-writer storage prerequisite — 2026-10-14

- T13 improved CAS/fsync integrity but current BS owner UID can still write its own Stage V2 ledger. T14 introduces an inert fixed root-only store verifier: root-owned 0700 directory, root-owned 0600 journal and lock, no-follow path walk, no caller path/owner override. Existing root-only dedicated store absent; nothing provisioned.
- Permission isolation is only one prerequisite, not root attestation or genuine writer-to-receipt process proof. No signer/sole-append broker, exact immutable merged SHA, root marker or natural 1H Stage/Pattern/Lane acceptance. T9 fail-closed remains. P1 runtime HOLD, P2–P5 pending, NO_CUTOVER.
- See docs/operations/SPOT_V4_P1_STAGE_V2_T14_SOLE_WRITER_STORAGE_PREFLIGHT_20261014.md.

## P1.1 T15 synthetic broker transaction core — 2026-10-14

- Added versioned WATCH-only strict broker transaction validation (run/release/reservation/peer identity/native receipt chain) and synthetic private-dir append under root-style lock, reusing T14 storage gate and T13 CAS+fsync witness.
- NOT a root broker or proof of process-to-receipt origin: T15 uses injected fixture identity, no real socket or root signer, and the per-run reservation is not yet durably single-use; the same native receipt retry is denied, but full crash-safe replay defense requires a separately reviewed journal design.
- Original V1/V2 writers, T9 no-success, S8 units/timers, READY/PAPER/BE/LIVE/Telegram, and Binance calls unchanged. P1 runtime HOLD, P2–P5 pending. See docs/operations/SPOT_V4_P1_STAGE_V2_T15_BROKER_TRANSACTION_CORE_20261014.md.


## P1.1 T16 consume-before-append and consolidated review (2026-10-14)
- Added synthetic durable consumed-reservations journal, fsync-before-append, burn-on-crash, deny same token with new transaction ID. No root service/credential/signer, no protected natural Stage packet. Existing T9 fail-closed remains.
- Consolidated all stacked source review gates into docs/operations/SPOT_V4_P1_STAGE_V2_CONSOLIDATED_REVIEW_GATE_20261014.md. Independent review, root-only single writer, exact merged SHA, final release, P1 natural Stage/Pattern/Lanes and P2–P5 still HOLD; no cutover.


## P1.1 T17 authenticated wire-sender precondition — 2026-10-14

- SO_PEERCRED/pidfd identify who connected, not necessarily who sent a specific stream message. T17 reads kernel SCM_CREDENTIALS per AF_UNIX message (SO_PASSCRED), compares sender to connected peer with exact UID979/cgroup/start ticks, and rejects inherited socket senders. Actual Linux local tests only.
- Not a root-only broker; pidfd closes before future append, no independent root-issued SHA/reservation, signer or fsynced producer evidence, no Stage acceptance/READY or BE/LIVE mutation. Consolidated PR #1200 remains DRAFT, P1 runtime HOLD / NO_CUTOVER.


## P1.1 T18 socket PIDFD held across trial commit (2026-10-14)

- T17 message credentials alone close pidfd before disk commit. T18 adds TEST-ONLY callback inside the same kernel PIDFD lifetime and checks process start ticks/UID/cgroup/liveness after fsync, denying success on peer exit. This does NOT implement a root-only native Stage V2 sole writer nor trusted signed proof.
- G1/G2 independent review/root-authorized service, immutable merged-main release and natural 1H Stage/Pattern/3-Lane evidence remain HOLD. No cutover and no BS/BE changes.


## P1.1 T19 kernel group identity — 2026-10-14

- Extended T17/T18 identity gate to exact Stage group GID from local NSS and full /proc Gid field checks, including after trial commit. Real Linux kernel unit tests include negative wrong/mutated GID; runtime untouched.
- No root-only broker/issuer, natural Stage closed 1H or Pattern/Lane success; P1 runtime HOLD / NO_CUTOVER. See docs/operations/SPOT_V4_P1_STAGE_V2_T19_KERNEL_GID_SCOPE_20261014.md.


## P1.1 T20 post-crash consumed reservation/receipt reconciliation — 2026-10-14

- T16 at-most-once journal is now paired with TEST-ONLY read-only shared-lock reconciliation against native V2 chain and old ledger count/tail; classifies burned, mismatched, unattributed and matched receipt but always HOLD/no auto-retry and no root proof. Consumed journal duplicate JSON keys/nonfinite numbers rejected.
- Source-only; independent G1 review, root sole-append signer, exact immutable merged-main release and natural closed 1H Stage/Pattern/3-Lane tests remain G2/P1 HOLD. See docs/operations/SPOT_V4_P1_STAGE_V2_T20_READONLY_RECONCILIATION_20261014.md.


## P1.1 T21 fsynced-native readback and T10 synthetic issuer compatibility — 2026-10-14

- Added nonroot-only source trial that combines T13 native bytes witness, T16 consumed reservation and T20 on-disk native receipt reconstruction; denies mismatches before T10 HMAC schema proof is composed. Any test packet is synthetic/injected, explicitly not root-issued or acceptable by natural Stage one-shot.
- Operator root audit confirmed root-only broker store and approval marker ABSENT; do not provision merely to pass preflight. Independent root sole-writer signer, review, final exact merged-main immutable manifest and natural Stage/Pattern/Lane still HOLD. See T21 operations runbook.


## T22 root native commit-proof V2 binding — 2026-10-14

- Added stricter SOURCE ONLY HMAC V2 verifier to bind T10 run/receipt to T16 consumed journal digest, T13 fsync payload, inode and offsets, plus UID979/GID973 and NO TRADE fields. A synthetic HMAC does not establish root authority.
- Independent G1 review, G2 root sole-writer with verified kernel peer through native commit and root signing, immutable main release and natural Stage/Pattern/Lane remain HOLD. Root store and approval marker absent, no cutover.


## G2.1 actual AF_UNIX transport broker — 2026-10-14

- Replaces further standalone synthetic proof work with real AF_UNIX listener, accepted separate OS client and T15 request preflight under kernel SO_PEERCRED/SO_PEERPIDFD/SCM_CREDENTIALS. Explicit native append disabled, source-only sandbox, no root service.
- G2.2 privileged sole writer, G2.3 fsync/HMAC/root token, G2.4 crash/candle QA and G1 independent review, exact merged SHA, natural 1H Stage/Pattern/Lane remain HOLD. See G2.1 operations runbook.


## G2.2 native ledger append integrated with actual socket (2026-10-14)

- Real G2.1 client process, T17/T19 kernel identity held through T16 durable consumption, native V2 CAS append and fsync in temporary unprivileged test store. Still no root-owned separate principal, signer or real source input. Same-UID subprocess can directly open the ledger writable. G2.2 sandbox PASS, root UID separation HOLD. G2.3/4 and G1 pending.


## G2.3 native commit with test signer inside actual AF_UNIX broker (2026-10-14)

- Operator root disposable DAC test G22_ROOT_DAC_DENY=PASS; real production root store not present. G2.3 extends real socket/native fsync flow with T16 in-lock test callback, T21 actual native byte readback and T22 synthetic HMAC while kernel sender PIDFD is held. Root signer and immutable protected release pending, no cutover.


## G2.4 independent-process crash and source-bar negative controls — 2026-10-14

- New G2.4 real broker OS-process os._exit failpoints pre/post consumed journal, post native fsync and post synthetic HMAC; T20 reconciliation and fresh server replay HOLD when consumed. Fixed actual native acceptance of future source_close_time vs evaluated_at; old/cross-symbol bar negatives. This proves at-most-once for tested process failures only, not power loss, independent Binance candle source ownership or root broker service.
- G1 reviewer and G2.2 root store/G2.3 root signer/source issuer still pending. No cutover. See G2.4 operations runbook.


## G2.5 atomic sender packet boundary — 2026-10-14

- G2.1–G2.4 actual socket transport migrated to SOCK_SEQPACKET, preserving message boundaries and SCM_CREDENTIALS. Fixed Stage preflight refuses stream; root signer, reviewed sole writer, real 1H source still HOLD. See G2.5 ops runbook.


## G2.6 root admission/source origin prerequisites — 2026-10-14

- Source-only root fixed-path exact SHA/run/reservation/receipt and 1H witness read-only gate, explicitly denies acceptance without independent source issuer. Protected native writer/HMAC/review still missing.


## G2.7 descriptor-backed four canonical BS source owners — 2026-10-14

- Existing BS UID979 Opportunity/Market Context/Phase3/Generation latest.json independently re-read under descriptor verification and exact packet hashes, routed into G2.6 root admission. Distinct broker approval marker avoids T1/T2 collision. Native HTF and Stage Fact independent source still missing; no root writer/signature or Stage acceptance.


## G2.8 Native HTF independent recomputation trial (2026-10-14)

- Reuses exact Native HTF 1H/4H/1D producer and G2.7 protected Market Context as_of; separately supplied sandbox market client reproduces exact HTF digest and causal cutoff. This is not independent market issuer proof; no root signed production. Stage Fact/market broker/G1 still STOP-SHIP.


## G2.9 existing L3.2 Stage Fact recomputation trial (2026-10-14)

- Uses existing derive_movement_stage_facts_v1, no detector or strategy change, to verify Stage Fact digest from owner rows/native HTF/prior Stage with replay/authority negatives. Root market UDS and previous V2 ledger provenance still HOLD; no cutover.
