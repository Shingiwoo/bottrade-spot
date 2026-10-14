# Spot V4 Stage V2 — consolidated main-target independent-review gate

Date 2026-10-14 WIB. Main baseline: aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. Source-only review artifact. No merge, deployment, root provisioning, market operation or service mutation authorized.

## The stacked source problem
Open PR #1153 and #1183 through #1199 span the P1 integration, Stage V2 source contract, immutable previews, natural one-shot, provenance verifier, socket-origin pidfd, owner ledger CAS/fsync, storage preflight, broker simulation and consumed reservation trial. These PRs are not merged, and repeated historical immutable 45/57/64/69-file release manifests are pinned to older exact SHAs. None is a final runtime release manifest. The single consolidated review diff against main is necessary before any cutover.

## Required gates in strict order
1. Independent reviewer evaluates the complete consolidated code diff, confirms Git provenance and chooses a single review/merge path. Stacked PRs must be reconciled, not mechanically mass-merged. No source QA automatically approves privileged runtime.
2. True independently reviewed root service must own the *only* write-capable Stage V2 journal and reservation register, be protected from BS UID writes, obtain peer kernel credentials directly from accepted AF_UNIX socket (SO_PEERCRED and SO_PEERPIDFD), verify trusted systemd transient/executable/immutable SHA and root-issued run reservation, independently validate native Stage market packets, perform the durable consume-before-append+fsync sequence, and bind the actual committed receipt to the exact connected peer.
3. Root-issued HMAC run proof from root-private secret must bind actual committed receipt and reservation while remaining inaccessible to BS or BE. Require replay/crash/symlink/ACL/mount/FD inheritance tests and explicit fail-closed manual reconciliation of consumed-but-not-committed tokens. T16 trial is not this service.
4. After reviewed main merge, create a NEW final exact-SHA immutable release and rollback manifest. Preserve all old fixed-SHA release manifest tests and guards. Never weaken rules to make research branch pass.
5. Only with separately approved root credential/marker and immutable SHA may one gated natural Stage V2 one-shot run. Validate <=55s public-market UDS child, actual closed 1H Stage transition, Pattern and FAST/MEDIUM/SWING causal results, and no unintended READY/PAPER/BE/LIVE/Telegram effects. Candidate S8 services stay inactive and legacy timers stay active until separate approved cutover.
6. BS decides trade eligibility and full plan; BE alone executes exchange orders. No Binance trading keys or live orders touched by P1 provenance source tests.

## Root boundaries checked read-only
SentinelX control-plane euid 994; dedicated root-only store /var/lib/bottrade-spot-s8/stage_v2_root_writer_v1 ABSENT and /etc/bottrade-spot-s8/APPROVED_STAGE_V2_WRITER.json ABSENT. This state is expected while trusted broker not reviewed. Do not create the marker or store solely to satisfy a preflight. For a separately authorized non-mutating root audit, the operator can run:

    sudo bash -lc 'id; stat -c "%n owner=%u:%g mode=%a type=%F" /var/lib/bottrade-spot-s8 /var/lib/bottrade-spot-s8/stage_v2_root_writer_v1 /etc/bottrade-spot-s8/APPROVED_STAGE_V2_WRITER.json 2>&1 || true; systemctl is-active spot-s8-unified-bs-paper.service spot-s8-public-market-bs.service || true'

This command does not create files or restart services; do not paste secrets in chat.

STATUS: CONSOLIDATED_SOURCE_REVIEW_PENDING / G1_REVIEW_PENDING / G2_PRIVILEGED_BROKER_MISSING / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Consolidation QA candidate — 2026-10-14 WIB

- Candidate source SHA c72f2f04301205d3d226433903d9308d8c444ee4, 97 paths changed since original main; 1443 selected behavioral tests PASS. Frozen older exact-source manifest tests remain separate and must not be repurposed.
- All 20-source PR stack checks remained unreviewed; a main-target consolidated PR is preferred for independent review, not a license to skip source-level security gates.

## GitHub review handoff — 2026-10-14 WIB

- Consolidated main-target **Draft PR #1200**: https://github.com/Shingiwoo/bottrade-spot/pull/1200
- First consolidated docs-only final HEAD aac91677454ccd9d032d5d5226ad9554b6af7055; PR changes 97 paths / 72 source-history commits against original main.
- GitHub reports mergeStateStatus CLEAN but **0 independent review requests / no review decision / no CI checks reported**. CLEAN Git conflict status is NOT security acceptance. This PR must remain Draft and unmerged until independent review and source gate resolution; S8 candidate services and marker unchanged.
- T16 selected QA source 1443 PASS and final HEAD focused smoke 32 PASS; docs/governance PASS. Natural 1H Stage/Pattern/Lane and privileged broker proof remain missing; do not interpret source QA as runtime PASS.


## T17 integrated wire-sender check added to consolidated review — 2026-10-14

- The earlier T12 socket PIDFD observation is not per-message sender identity. New T17 SCM_CREDENTIALS gate rejects inherited-socket child writers, matches actual connected sender and process start ticks. Test-only UID994 positive and real child executable socket tests; protected UID979 still unverified.
- Root broker must retain kernel PIDFD across the *actual native fsync append*, not only while parsing the JSON frame. The current T17 read helper closes it before append and cannot be treated as process-to-receipt attestation. Do not merge/cutover on T17 tests alone.


## T18 kernel PIDFD commit-lifetime precondition (2026-10-14)

- T18 extends the T17 validated sender scope over a TEST-ONLY fd/fsync callback, retaining the socket-origin pidfd and enforcing post-commit UID/start ticks/cgroup/liveness. A real accepted AF_UNIX client exiting mid-callback denies success.
- This is not a root native writer, producer receipt signer or production append. Sender death after commit means HOLD/no automatic retry. G1/G2 privileges, immutable release and natural Stage/Pattern/Lanes pending.

## T18 source QA review addendum — 2026-10-14 WIB

- T18 tested code SHA 5b83f3553b4225b1ab2a8ffbb2af6462604771d0, 1465/1465 selected tests PASS across 74 files. Real Linux connected-client sender identity and PIDFD-held private fd/fsync callback are tested. Root private append, sole-writer ownership, and source-to-receipt attestation are NOT.
- Consolidated PR #1200 remains draft. Independent security review and separate root provisioning/one-shot natural acceptance stay blocked; do not merge on test counts alone.


## T19 exact producer service group scope — 2026-10-14

- Production Stage unit uses spotv4bs UID979/GID973. New T19 kernel checks exact SO_PEERCRED/SCM_CREDENTIALS GID and all /proc process Gid status fields (before/after frame and after trial commit). Read-only VPS and synthetic UID994/GID982 tests only.
- Same source-only approval limitations. No user-initiated root marker, service start/stop or exchange action; independent review and sole trusted root native append path still missing.

## T19 consolidated review QA — 2026-10-14 WIB

- Source d733f35e53c1311ea1545024cad4edac954397f3: 1477/1477 selected behavioral tests PASS across 75 files. Root-only process-to-receipt proof and independent code/security review still missing. Parent draft PR #1200 remains the single consolidated main-target review surface; do not interpret mergeable as approved.


## T20 post-crash root broker recovery prerequisite — 2026-10-14

- Added test-only read-only reconciliation between T16 consumed token journal and native ledger receipt under shared flock, with bounded digest and causal checks. Every classification, including matching bytes, stays HOLD/manual review; no auto retry or production root signer/acceptance. Duplicate journal keys and nonfinite JSON rejected.
- Final exact SHA and Stage/P1 runtime root attestation not established, G1/G2 independent review still missing. See T20 operations contract.

## T20 consolidated source evidence — 2026-10-14 WIB

- bb562f8d06709154077121e73d7fc8c71a385a57: 1490/1490 selected source behavioral PASS (76 files), 107 cumulative changed paths vs main. A shared-lock READ-ONLY ledger/reservation reconciliation classifies matched, burned, displaced, mismatched and unattributed rows but always HOLD for review. No root sole-writer process-to-actual-fsynced-receipt binding yet; no root marker/staging/cutover.


## T21 synthetic T10 proof/ledger-readback consistency (2026-10-14)

- Added non-privileged source-only fixture combining matching on-disk native V2 row/canonical payload bytes + T13 local fsync witness + T16 consumed reservation + T20 exact match prior to synthetic T10 HMAC. The fixture refuses euid0, uses an injected test key/peer and NEVER asserts root signer, native producer or production authorization.
- Operator's privileged read-only report: UID0(root), spotv4bs UID979/GID973, root-only store ABSENT, root approval marker ABSENT. No provisioning or service activation performed.

## T21 readback proof issuer trial QA — 2026-10-14 WIB

- Synthetic readback + T10 HMAC contract consistency tests: 1508 selected behavior PASS on first source SHA 9745bba3c2a6fbbb8e67794ae0fbb27dfb96d522. T21 intentionally rejects euid0, signs only synthetic fake test key, observes injected peer and never invokes T9 exit-zero path. These results do not satisfy G1/G2 approval for a real privileged signer.


## T22 stronger root signed-proof contract — 2026-10-14

- Proof V2 format binds fsynced canonical native ledger byte payload/inode/device/offset and consumed token digest inside HMAC, unlike T10 receipt ID only. Test key/peer are not root proofs; existing signed native process provenance remains absent. Do not approve merge or cutover from source QA alone.

## T22 security release gate summary — 2026-10-14 WIB

- The HMAC V2 proof format binds full native disk commit witness + consumed reservation digest and kernel expected UID979/GID973, but accepts synthetic fixture key/identity only and **does not issue real signatures**. 1537/1537 selected source tests pass; original G1/G2/immutable runtime conditions unchanged.
- PR #1200 Draft/CLEAN, no review request, no CI checks. Repo collaborators API returned only Shingiwoo; independent root/security review must be arranged rather than self-approved. Source may be prepared for review but NOT merged/cutover merely because source regression passes.


## G2.1 real sandbox IPC integration — 2026-10-14

- Actual AF_UNIX pathname listener accepts native T15-shaped frame from an independent OS process. Kernel connect-time and per-message sender credentials checked against server-side run context; injection denied. NO native append/root proof or service cutover. G2.2–G2.4, G1 review and exact immutable release remain pending.

## G2.1 verified sandbox transport QA — 2026-10-14 WIB

- Source SHA 85cafa5dab59395e5bf9b5e2abee9cb3b0d20de6; 1556/1556 selected source behavior PASS, 19 real-socket focused cases. G2.1 is TRUE kernel AF_UNIX IPC in sandbox, not standalone T23 HMAC simulation. Client-supplied identities/run/token cannot change trusted server context. Actual root/native store append and signed fsync receipt remain pending G2.2–G2.3.


## G2.2 real AF_UNIX native fsync sandbox — 2026-10-14

- Existing kernel-socket G2.1 now calls existing T16 journal + locked native fsync from the same kernel-pinned callback, writing actual temporary native receipt. Root store not provisioned and sole-writer cross-UID security not demonstrated: same-UID attacker obtains ledger writable FD. Runtime remains HOLD.

## G2.2 native committed source QA — 2026-10-14 WIB

- Tested bfa36094c0f113d143455b6f913f5c101e3c85b7: 1567/1567 selected source tests PASS; actual AF_UNIX accepted process -> held PIDFD -> T16 native journal/CAS/fsync in temporary sandbox. Another SAME UID process opens ledger O_WRONLY, so G2.2 root isolation explicitly FAILS to qualify for production and is HOLD pending privileged cross-UID/root-owned sole store proof. No G2.3 signer or P1 activation.


## G2.3 real socket post-fsync trial HMAC (2026-10-14)

- User-reported G22_ROOT_DAC_DENY=PASS is for disposable /tmp root-owned path only. Actual G2.2 broker remains same-UID sandbox. G2.3 integrates native fsync, journal readback and synthetic T22 MAC inside one exclusive lock while connected socket peer PIDFD is held. No production root key, signer, approved release or code review.


## G2.3 committed-source QA receipt — 2026-10-14 WIB

- Exact code SHA 357ea9e7e430dbad0814a691246283f0b023ae4c tested: 1572/1572 selected tests PASS across 81 files. Real accepted AF_UNIX socket sends native receipt into journal/native fsync and post-fsync T22 MAC on in-lock readback, but owner/signing key unprivileged test fixtures. Root DAC report only disposable /tmp test; root writer and independent G1 reviewer still missing.


## G2.4 real process crash / future candle failclosed — 2026-10-14

- Tests kill actual separate AF_UNIX sandbox broker process at before token, after durable consumed token, after native fsync and after synthetic test HMAC. New process cannot replay consumed reservation; read-only root-style T20 reconciler HOLD. A newly found false-positive native Stage candle source_close_time in future vs evaluated_at is now rejected by T15 before any fsync. Independent closed candle source and root-held writer/signature still missing.

## G2.4 source QA and flaky unrelated concurrency test (2026-10-14 WIB)

- SHA 749f90a6288a4aac61dd5ee4efffc527ad23689c: G2.4 13 focused PASS, selected 82-file regression rerun 1585/1585 PASS; initial 1584 pass / 1 flaky unchanged public-market broker saturation timing failure, isolated suite 7/7 PASS. Future-native-close flaw corrected. Real independent source and root signer still HOLD.


## G2.5 atomic AF_UNIX kernel sender framing — 2026-10-14

- Existing accepted G2.1–G2.4 broker flows changed to SOCK_SEQPACKET to prevent stream message splicing across sender credentials; Stage fixed preflight refuses SOCK_STREAM, historical unit-only stream helpers remain. No root native service or G1 review granted.

## G2.5 source QA (2026-10-14 WIB)

- Tested code 022e622a7e69c3a94df3dc8c2f2fd4193bd25315: 1590/1590 selected Stage/S8/SMC/Pattern/Lane source tests PASS (83 files). One-packet SCM_CREDENTIALS sequence preserved across G2.1–G2.4 real AF_UNIX flow; root UID979 credentials still not tested in root-owned broker staging, so remain HOLD.

## Optional cross-UID root probe — 2026-10-14 WIB

- A standalone root-only ephemeral /tmp probe was added to test real UID0 SOCK_SEQPACKET listener and UID979/GID973 child through SO_PEERCRED + SCM_CREDENTIALS + SO_PEERPIDFD, including failure to open root ledger O_WRONLY. Not yet executed: operator must review and explicitly run it via sudo. It cannot attest production Stage root ownership or root signer.

## G2.5 final verified source checkpoint — 2026-10-14 WIB

- 28500c06e8d8cc23bc2fbb53e91418a877957fcd: 1592/1592 selected tests PASS (84 files). Fixed Stage AF_UNIX requires SOCK_SEQPACKET and per-message credentials, optional root-vs-UID979 probe NOT EXECUTED. No G1 independent approval, root sole writer/issuer, root-HMAC signing or independently verified candle source.

## Latest operator G25 ephemeral root IPC evidence — 2026-10-14 WIB

- User returned `G25_EPHEMERAL_ROOT_UID979_SEQPACKET=PASS` and `G25_PRODUCTION_ROOT_BROKER_ATTESTED=NO`. This supersedes historical operator-pending notes **only for disposable root-vs-UID979 SOCK_SEQPACKET/DAC test**; does NOT attest or authorize any real Stage V2 root broker. Root store, approval marker, independent G1 reviewer, root-held key and candle source still missing. NO_CUTOVER. See G25 ops note.


## G2.6 root admission/candle witness preflight — 2026-10-14

- Added read-only UID0 fixed-path approval and separate source witness strict join, refuses nonroot and returns HOLD even on matching test inputs. Independently validated source, privileged writer, root key and G1 still pending; NO_CUTOVER.


## G2.7 protected BS source read prerequisite — 2026-10-14

- Source-only UID979 four canonical owner snapshots now read by bounded FD walk under fixed root-owned ancestors (Opportunity, Market, Phase3, Generation), exact model, age, SHA256 row, no client-provided packet accepted without match. G2.6 root wrapper integrates this under a time-bounded separate broker approval name; HTF 1H candle/Stage Fact independence remains absent and STOP-SHIP.

## G2.6/G2.7 source QA checkpoint — 2026-10-14 WIB

- e3bd23df3c042931bd6d908d02f66f2e2d62ee01: 1619/1619 selected tests PASS (86 files), G2.6/7 focused 27/27 PASS. Root admission collision with existing owner approval fixed by distinct fixed name. Four real canonical UID979 latest.json sources verified in source (synthetic fixture positive). Independent native 1H/Stage Fact and privileged writer/key not present; NO_CUTOVER.


## G2 production STOP-SHIP source map — 2026-10-14 WIB

- Native 1H HTF is derived by the existing Opportunity runner once and passed as in-memory handoff, not independently read by the root broker. Four canonical latest.json hashes can be independently checked, but market-source native HTF/Stage Fact cannot. Public-market-bs disabled. Independent root-held source read/issuer, immutable root release, sole writer, root key and G1 reviewer remain missing. See G2 production blockers operations runbook.


## G2.8 protected Market Context as_of -> native HTF recompute — 2026-10-14

- Exact protected UID979 Market Context market_data_as_of is now exposed internally after FD/hash/age verification; G2.8 builds the existing native 1H/4H/1D with a separately instantiated source TEST fixture and compares full native packet SHA and 1H close. Market UDS provider proof and Stage Fact recomputation remain missing, root signer denied.

## G2.8 tested three-timeframe rebuild — 2026-10-14 WIB

- Exact source 5449733bf3424215eb6d7b179a6d56620b647daa: 1631/1631 selected tests PASS from 87 files; protected Market Context as_of crosschecked with separate native 1H/4H/1D deterministic fixture rebuild, but independent original Binance market broker identity and Stage Fact still missing.


## G2.9 existing Stage Fact recomputation — 2026-10-14

- Source-only recomputation using existing L3.2 native 1H/Stage Fact producer, exact protected-owner-like identity/Generation and prior Stage, digest parity. Test fixture only; actual market UDS/old V2 root ledger/issuer and G1 reviewer still missing.

## G2.9 QA receipt — 2026-10-14 WIB

- Tested bfb4d5938395f754a9c8b9ae90a75e0dbdac9ab1: selected regression 1643/1643 PASS, 88 files; pure Stage Fact existing L3.2 recomputation 12/12 focused PASS. Fixture is not root-owned/market-issuer-authenticated. Root append/sign and independent G1 remain HOLD.


## G2.9 prior native Stage required — 2026-10-14

- Added missing-prior-stage negative test and hardening to require exact prior Stage identity plus closed source when recomputing Stage Fact SHA. Root-owned V2 ledger and independent market issuer remain HOLD; NO_CUTOVER.

## G2.9 tested prior-native Stage requirement — 2026-10-14 WIB

- Code SHA 7d484f51cde33e5b014a859bc56b9715726a59f8: 1644/1644 selected tests PASS across 88 files. Source-only same-stage transition never minted from missing prior Stage. Root native ledger witness and market broker provenance still not authenticated; G1 review pending.


## G2.7 cross-owner opportunity identity guard — 2026-10-14

- Hardened real UID979 snapshot reader: all four source owner rows must match the SAME opportunity_id and explicit symbol. Hash recomputation on individually valid but mismatched episode rows cannot bypass identity. Root source and G1 review still HOLD.

## Final G2.7–G2.9 source QA — 2026-10-14 WIB

- Tested eedd031e28dd53af2288cbd908fca1448e46503b, selected regression 1646/1646 PASS (88 files); canonical four BS owners tied to same opportunity_id and explicit symbol. No G1 independent approval, protected root ledger/key, verified true market issuer or protected natural Stage acceptance. STOP-SHIP.


## G2.10 protected prior ledger source QA (2026-10-14)

- Source implementation + negative tests: `scripts/ops/spot_v4_s8_p1_g210_protected_prior_reader_20261014.py`, `tests/test_spot_v4_stage_v2_g210_protected_prior_reader_20261014.py`; T14 file metadata open hardened against FIFO blocking.
- Tested exact **code SHA `18a1292a0bb6a0489570d85ef284690a38fe6f17`** in isolated VPS research worktree; **68/68 focused PASS**, **1,272/1,272 selected PASS**, 63 changed test files, 11 deprecation warnings. The four historic immutable release manifest suites remain unchanged and excluded. These are source QA only.
- Reader pins UID0 fixed private native ledger via trusted O_NOFOLLOW fd path, independent lock, file mode 0600, whole-ledger count/tail, episode receipt, hash-chain, exact prior Stage and closed-1H ordering; bounded maximum 2,048 rows. Read-only synthetic fixture path stays explicitly unprivileged.
- A same-fixture G2.10-prior-ledger→G2.9-Stage recompute regression passes, but authentic market UDS issuer and original 1H Binance candle are NOT yet linked/attested.
- **No root Stage V2 store exists on the live VPS**, no root approval marker, no privileged signer, no independently reviewed sole writer and no natural UDS Stage/Pattern/Lane acceptance. G1 reviewer remains missing. **Never treat G2.10 PASS as G2.11/G1/G3 runtime release acceptance.**
- Details: `docs/operations/SPOT_V4_P1_G210_ROOT_PRIOR_LEDGER_READONLY_GATE_20261014.md`.

STATUS: `G210_SOURCE_QA_PASS / G211_ROOT_BROKER_NOT_DONE / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.


## G2.11 durable reservation journal security checkpoint (2026-10-14)

- **Partial G2.11 source-only security improvement, NOT the privileged root broker.** Existing T16 nonproduction journal read now rejects FIFO without blocking, detects same-inode size/mtime/ctime drift during bounded exact-size reads, and retains closed-fail replay semantics. T20 remains reconciliation-only; no root service, key, marker, or production append created.
- Tested **exact code SHA e86650658bb8359ab052b3c936186fa927a2a95c** in disposable VPS worktree: **51/51 focused**, **1,275/1,275 selected regression PASS**, 63 changed test files; 11 pre-existing NumPy warnings, immutable legacy SHA suites excluded.
- Latest read-only VPS `stat`: public market Unix socket `/run/bottrade-spot-public-market/bs/market.sock` **ABSENT**, root stage V2 store **ABSENT**, root broker approval marker **ABSENT**. Existing public market broker is a nonroot SOCK_STREAM read-only relay; its peer-UID checks do not authenticate an independent root-issued original 1H candle chain.
- **STOP**: G1 independent review, trusted original market issuer, production G2.11 UID0 reserved sole writer, SO_PEERCRED/SCM_CREDENTIALS/PIDFD signed fsync native receipt, exact reviewed merged SHA, and G3 natural Stage+Pattern+three Lane acceptance still missing. Leave PR Draft, no merged release, no runtime switch.
- Runbook: `docs/operations/SPOT_V4_P1_G211_DURABLE_JOURNAL_SECURITY_CHECKPOINT_20261014.md`.

**STATUS:** `G211_JOURNAL_SOURCE_HARDENED_PASS / G211_ROOT_BROKER_UNIMPLEMENTED / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.


### G2.11 source-only CAS follow-up (2026-10-14)

- Source SHA `84cfa19837c524e2e2e70bfe9f2d9a152f468e1f`: T16 durable journal pre-append CAS rejects a stale consumed journal head, reused token, malformed proposed journal row, or inode/size/mtime/ctime substitution on the append target; two new nonroot adversarial fixtures PASS.
- **53/53 focused + 1,277/1,277 selected regression PASS**, 63 changed tests, 11 NumPy deprecation warnings. Previous 51/1,275 at `e8665065...` preserved as historic earlier QA, not final.
- VPS public-market UDS unit is pinned to old release `3b433d6758c152d1a01166e0ae2fd08971e51303` (service configured User=spotv4market, Group=spotv4bs); runtime socket missing. Distinct UID0 Stage store and approved broker marker missing.
- **No actual privileged broker deployed**, no independently authenticated original Binance 1H, no root signer/approved one-shot, no independent G1 review or G3 natural acceptance. P1_RUNTIME_HOLD / NO_CUTOVER. Full checkpoint in `docs/operations/SPOT_V4_P1_G211_DURABLE_JOURNAL_SECURITY_CHECKPOINT_20261014.md`.


### G2.11 Binance closed 1H/4H/1D raw source integrity & 1ms Stage bridge (2026-10-14)

- Source-only strict Binance REST `/api/v3/klines` page checks added, based on official 12-field Binance market endpoint, for existing G2.8 Native HTF 1H/4H/1D input. No alternative detector, Stage authority, lane router, READY, Telegram, BE, PAPER or LIVE mutation.
- Inclusive raw Binance closeTime `11:59:59.999Z` must equal native G2.8 1H cutoff; G2.10 exclusive closed-bar Stage boundary must equal `12:00:00.000Z`. The **exact +1ms bridge** is now a tested fail-closed contract; a mismatch refuses any source continuity claim.
- Exact code SHA `0f67696fbf5fb20b8b182c87109fc27d0b7e4ce8`: **43/43 focused, 1,297/1,297 selected regression PASS** (64 files, 11 NumPy deprecation warnings, four frozen historic manifest tests excluded). Tested synthetic raw pages only, not natural authenticated Binance source.
- New runbook: `docs/operations/SPOT_V4_P1_G211_RAW_BINANCE_KLINE_INTEGRITY_GATE_20261014.md`. Prior durable journal CAS documented separately. **G1 independent review, original trusted market issuer/UDS, UID0 native sole writer/HMAC, approval marker, reviewed merged SHA and G3 natural acceptance still absent; P1_RUNTIME_HOLD / NO_CUTOVER.**


### G2.11 canonical Binance limit+2 closed-only parity (2026-10-14)

- Reviewed production-path `BinancePublicClient.get_klines` code requests `HTF_SPECS.limit+2` before closed-only `klines_to_frame(...).tail(limit)`. The earlier strict G2.11 raw 160/180/180 rule needed an **audited raw response selector**, otherwise actual healthy Binance pages with a forming or older extra candle could be falsely blocked.
- Added `select_closed_from_canonical_binance_response`: full bounded source-row validation even for excluded extras, exactly contiguous UTC open/close, at most **one forming last bar excluded**, strict closed-only 160/180/180 revalidation, separate source-response digest and selected-closed digest. The existing Native HTF producer/Stage/Pattern/Lane/READY authority is unchanged.
- Exact code QA SHA `02678024373d00df37b700fa1bd3f9edbd10d98a`: **35/35 focused PASS; 1,312/1,312 selected regression PASS** over 65 changed test files, 11 NumPy warnings, four immutable manifest release suites excluded. Positive parity fixture uses the canonical `klines_to_frame` and existing `build_native_htf_structure`.
- Runbook: `docs/operations/SPOT_V4_P1_G211_CANONICAL_BINANCE_PLUS_TWO_CLOSED_RESPONSE_20261014.md`. **No authenticated real market issuer, UID0 root signer, independently approved immutable release, review or natural acceptance. `P1_RUNTIME_HOLD / NO_CUTOVER`.**


### G2.11 natural original public Binance HTTP body to Native HTF (2026-10-14)

- One-shot research observer on nonroot VPS fetches real Binance public HTTPS GET 1H/4H/1D using the EXISTING credentialless market-only egress. Captures decoded HTTP body bytes SHA256 (not raw TLS-record bytes), request parameters/digest, validated G2.11 source closed-page digest, original exact 1ms Native/Stage cutoff and existing Native HTF checksum; emits ONE explicitly UNSIGNED content commitment. No new Stage/Pattern/Lane authority.
- Natural BTCUSDT audit at UTC 10:34, 2026-10-14: three HTTP 200 responses, 162/182/182 raw rows, 160/180/180 fully closed selected, Native HTF PASS with the canonical engine. UNSIGNED observation commitment 9de416b853f1fec47b85d89f14fdd0e109268a32942d09dbf0f0cb1abcd2f4f0. Actual source is UID994 QA process; this is NOT a production root-verified market issuer.
- Exact code SHA 170b46a5fe4f4b726848e153e4b7ec9c473ecac2: 39/39 focused PASS; 1,316/1,316 selected regression PASS on 66 changed test files, 11 pre-existing NumPy warnings; 4 immutable exact-SHA suite exclusions; G1 external review absent. Original G2.7 UID979 owner snapshots and G2.10 UID0 prior Stage store remain unproven/inaccessible. No fsynced native receipt, private root HMAC or trusted issuer. Do not mark G2.11/P1 PASS.
- Full provenance evidence: docs/operations/SPOT_V4_P1_G211_LIVE_BINANCE_HTTP_BODY_TO_NATIVE_PROVENANCE_20261014.md.
- STATUS: G211_LIVE_PUBLIC_HTTP_TO_NATIVE_FUNCTIONAL_PASS / TRUSTED_ISSUER_MISSING / PROTECTED_PRIOR_MISSING / ROOT_COMMIT_NOT_DONE / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.


### G2.12 verified Legacy-vs-S8 owner path split, 2026-10-14

- Operator read-only protected UID979 S8 owner snapshots show 67 matched identities but all 4 snapshots aged 120415–120474 seconds (~33.5h); freshness 15m FAIL. Actual **S8** `spot-s8-unified-bs-paper.service` is INACTIVE/DISABLED and conditionally gated by operator PAPER cutover marker; that protected source is not refreshed by Legacy.
- Actual **Legacy** `spot-v4-unified-bs-v1.service` was ACTIVATING and writing /home/coin_screener_v4_0_0_rc1_1/research with 71/71 unique four-way matches, 71 compatible market_context_id, all market_data_as_of younger than 900s (snapshot ages 31–55s). No proof that legacy BS is down; the S8/Legacy folders are distinct. **Never copy/symlink/touch legacy output into protected S8 to falsely pass G2.7.**
- G2.12 diagnostic only: fix `NO_FRESH_CROSS_OWNER_CANDIDATE` fail-closed when no current complete matched owner identity; tested source SHA `5ef831d1c75ae3d9be40c1fb387dfcb1fce3150d`: 7/7 focused, 1,323/1,323 selected regression tests PASS across 67 changed files (11 NumPy warnings, 4 historical immutable exact-SHA suites excluded).
- Runbook: `docs/operations/SPOT_V4_P1_G212_CANONICAL_OWNER_RUNTIME_SPLIT_AND_STALE_HOLD_20261014.md`. Root G2.7 actual READ (as UID0) unexecuted. G1 review, authenticated market issuer, UID0 prior Stage and root fsynced receipt/HMAC still missing. P1_RUNTIME_HOLD / NO_CUTOVER.


### G1 isolated BS-only observation DESIGN, root broker still HOLD (2026-10-14)

- Verified existing Stage V2 natural-once operator still shares protected S8 BS/PAPER state and UID979; existing PAPER cutover marker is absent and S8 PAPER must remain disabled. New observational BS-only operator requires a distinct UID/GID, state root, approval path, market UDS and root UDS; never copy Legacy 71 fresh records over S8 67 stale protected cohort.
- A **pure DESIGN-ONLY** candidate policy gate is now in `scripts/ops/spot_v4_p1_bs_observation_operator_design_gate_20261014.py`. It enforces dedicated future `spotv4observe` account, own `/var/lib/bottrade-spot-s8/bs-observation-v1` state, private UNIX-only market/root sockets, strict sandbox, bounded 600-second oneshot and NO PAPER/READY/BE/LIVE/Telegram capability. The referenced future approved-once operator entrypoint does **not exist**, no user/service/socket/marker was created and no root Stage writer implemented.
- QA exact source SHA `76c9f033207ce85e1e0dbbc6378b299d4f86ae68`: **40/40 focused tests**, **1,363/1,363 selected regression PASS** across 68 files, 11 known NumPy warnings, four historical immutable exact-SHA tests excluded. **NOT** production owner/peer/kernel/root security proof.
- **Blocking G1 finding:** existing G2.7 hardcodes `BS_STATE=/var/lib/bottrade-spot-s8/bs` and UID979. It cannot authenticate dedicated future observer state/UID. A versioned root-controlled source FD reader plus actual market issuer and UID0 root committed fsync HMAC proof MUST be reviewed independently; never change legacy G2.7 expected owner just to make a test green.
- Author review packet: `docs/operations/SPOT_V4_P1_G1_BS_ONLY_OBSERVATIONAL_OPERATOR_SECURITY_REVIEW_20261014.md`. No independent G1 review; PR remains Draft, runtime HOLD, NO_CUTOVER.


### G2.7B distinct observation-owner read-only FD contract — 2026-10-14

- A separate **source-only** G2.7B root-readonly owner reader now exists: `scripts/ops/spot_v4_p1_g27b_observation_owner_source_fd_v1_20261014.py`; old G2.7 UID979 fixed S8 PAPER source untouched. New fixed path `/var/lib/bottrade-spot-s8/bs-observation-v1` with explicit separate `spotv4observe` NSS user+group (not installed), reverse UID/GID identity collision rejection, root-controlled ancestors, O_NOFOLLOW FD traversal, 0700 directories, 0600 single-link snapshots, 8 MB max, JSON duplicate/nonfinite rejection.
- Content comparator insists on exact four models+unique per-episode hashed rows, identical mandatory market_context_id, fresh producer and market timestamps <=900s, bounded source skew <=180s. Native HTF and Stage Fact client digests **remain untrusted for issuer/receipt authority**; all privileged-signature/root-prior/runtime acceptance flags FALSE. Source-only implementation cannot replace actual root-attested market issuer + UID0 sole-writer ledger.
- Exact tested code SHA **`dd427650cf547293527ce652c67260f3c38c531e`**: **32/32 focused G2.7B**, **88/88 combined G2.7B + historical G2.7 + BS-only design**, **1,395/1,395 selected regressions** (69 changed test files, 11 NumPy deprecation warnings, historical immutable SHA suites excluded). Tests ran on separate nonroot Git exact-SHA VPS worktree, NOT actual new observer UID or UID0 production.
- Source contract docs: `docs/operations/SPOT_V4_P1_G27B_OBSERVATION_OWNER_SOURCE_FD_ISOLATION_20261014.md`. Updated G1 independent review checklist: `docs/operations/SPOT_V4_P1_G1_BS_ONLY_OBSERVATIONAL_OPERATOR_SECURITY_REVIEW_20261014.md`. **G1 review still missing, new observer not provisioned, root broker and signed receipt absent, old S8 PAPER remains disabled, NO_CUTOVER.**


### Nonroot kernel issuer original Binance body UDS integration — 2026-10-14

- Baseline issuer frame `faf6fcaa...` 1,420/1,420 selected regression PASS. A separate **nonroot research sandbox** module now carries three original decoded Binance HTTP body frames via actual AF_UNIX SOCK_SEQPACKET with >16KiB support, using SO_PEERCRED, SCM_CREDENTIALS (per message), PIDFD, exact /proc cgroup/start ticks/current UID/GID, exe link and a READY challenge send barrier. Existing Stage T17 16KiB wire contract and S8 PAPER units are unchanged.
- Exact source QA `48a66e407c9db2f38ba0ea11107a677fda93c046`: 12/12 focused and 1,432/1,432 selected regressions across 71 test files PASS, 11 NumPy warnings. Real nonroot Binance BTCUSDT 1h/4h/1d original decoded bodies 28876/33082/33771 bytes @2026-10-14T13:52:00Z accepted over independently spawned child UDS, parent ACK. Kernel peer held through read only; immutable release and root receipt FALSE.
- This is **NOT** the root-bound issuer, native reconstruction nor UID0 committed signed receipt. Test-only expected identity/cgroup/nonce are provided by nonroot sandbox. Do not call it trusted production source or promote root status. G1 independent review, true root-issued challenge, original market issuer immutable service, G2.8/G2.9/G2.10 and root fsynced HMAC all pending. Runbook `docs/operations/SPOT_V4_P1_G2_ISSUER_KERNEL_SEQPACKET_SANDBOX_20261014.md`. P1_RUNTIME_HOLD / NO_CUTOVER.


### G2.9 protected-prior Stage Fact content join, root acceptance still HOLD (2026-10-15)

- Source-only G2.9 Stage Fact source-to-content adapter now validates expected four-owner episode, 1H/4H/1D native frame cutoff parity, true Binance inclusive 1H +1ms exclusive Stage boundary, claimed G2.10 prior content, and recomputes exactly one canonical WATCH-only event SHA. Tests SHA `35ed15fa82a6bfc81fce3c2d9aeb33ff5c013de8`: 24/24 focused, 81/81 combined and 1,462/1,462 selected regression PASS (72 changed files, 11 warnings). Actual nonroot Binance data: 14/14 pattern timestamps match G2.8 Native cutoff as UTC instants.
- This source helper does **not** read the protected UID0 ledger; its result and caller-supplied G2.10 dict are not root authority. Actual prior Stage store absent; independent G1 review missing; issuer immutable-release provenance, UID0 exclusive-held sole-writer lock, native fsync/readback/HMAC all missing. No synthetic prior or bypass. `P1_RUNTIME_HOLD / NO_CUTOVER`. Detail: `docs/operations/SPOT_V4_P1_G29_STAGE_FACT_FROM_G28_G210_CONTENT_GATE_20261015.md`.


### G2.10 prior selection INSIDE T16 exclusive trial transaction — 2026-10-15

- Source QA SHA `f948ba66f8650ff9b1743237565143ec1204c521`: 19/19 new tests, 59/59 combined G2.10/T16 tests and 1,481/1,481 selected regression PASS (73 changed test files, 11 NumPy warnings; four fixed-SHA historic suites excluded). Changes are existing nonroot T16 trial + tests ONLY; no privileged broker deployed.
- The real G2.10 read-only prior helper normally acquires/releases its own SH lock. New optional nonroot T16 trial argument uses existing G2.10 `_select_prior` **inside already-held T16 LOCK_EX** with the same FD and checks ledger-global tail, prior episode, previous Stage and receipt links **before reservation consumption**. Tests verify lock remains exclusive during post-fsync callback, crash burns token and denies replay.
- Trial additionally verifies original locked FD has same private inode as currently published lock pathname after flock, preconsume and after fsynced append, rejecting lock inode substitution with an ambiguous/consumed HOLD; Linux flock is advisory. This is security hardening, not proof of UID0 sole writer.
- **Blocking G1/G2 gaps unchanged**: all issuer and run IDs are injected fixtures in T16, real observer account and root-native Stage ledger absent, new root issuer/process exact source and kernel peer PIDFD are not bound to actual G2.8/G2.9/G2.10/commit in a production root service, root-issued reservation/secret/HMAC not installed. The trial's optional G2.10 argument MUST be required and root-owned by a separately reviewed future production entrypoint. Never treat the trial callback output as a root receipt.
- G1 independent reviewer/approved immutable exact SHA **0**. G3 natural BS-only WATCH Stage+14 patterns+FAST/MEDIUM/SWING has not run. Do not enable S8 PAPER or create marker/user/key/ledger to force test success. Runbook `docs/operations/SPOT_V4_P1_G210_T16_ONE_EXCLUSIVE_LOCK_TRIAL_20261015.md`. Status `G2_TRANSACTION_SOURCE_QA_PARTIAL_PASS / G2_ROOT_RUNTIME_HOLD / G1_REVIEW_HOLD / G3_NATURAL_HOLD / NO_CUTOVER`.
