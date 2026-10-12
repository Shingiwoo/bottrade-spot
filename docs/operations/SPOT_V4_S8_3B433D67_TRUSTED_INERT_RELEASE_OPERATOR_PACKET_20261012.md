# S8 immutable candidate 3b433d67 — root-operator inert source + dependency stage (2026-10-12)

Status: **EXACT-SHA VERIFIED OPERATOR PACKET PREPARED, ROOT EXECUTION PENDING, S8 PAPER CUTOVER NO-GO.** S8 candidate source remains Git-first; legacy Unified BS and Signal Dev PAPER continue their original root systemd services. The already installed immutable release 044de338988050e0f7628f5c7be5e564e1ae98b1 MUST NOT be modified.

## Completed source and QA gates

- PR #1134 candidate Telegram token-separated durable Unix broker, lifecycle delivery idempotency and canonical Telegram contract: merged into main at 3dd52b9e0382d961de3f3656b70d3f07e8758b7d. No candidate broker service was installed, no remote Telegram/Binance send.
- PR #1135 exact reviewed frozen S7 source-lineage acceptance: **merged at 3b433d6758c152d1a01166e0ae2fd08971e51303**; historical frozen replay JSON and all original negative controls were preserved. Exact merged source re-run: **465/465 PASS, 16 subtests PASS**, doc sync PASS, diff check PASS.
- Existing P0.12B operator real **2,755-file / 1,880,296,133-byte scoped recovery checkpoint and isolated restore PASS**, root checkpoint `/root/.spot-s8-p012b/20261011T182931Z`, all three original timers restored. Do not re-run generic storage census or copy a second checkpoint merely to produce another receipt.

## Deterministic candidate source packet (actual Git object, not arbitrary QA code)

```text
REPO=Shingiwoo/bottrade-spot
SOURCE_SHA=3b433d6758c152d1a01166e0ae2fd08971e51303
SOURCE_TREE_SHA1=c8f35849ad9329c595a41a20e430a23be88ed10e
TRACKED_BLOBS=2818
MODE_100644=2582
MODE_100755=236
GIT_ARCHIVE_FORMAT=tar
GIT_ARCHIVE_PREFIX=app/
GIT_ARCHIVE_SHA256=277085c146d97e71f5c9de8025c568d820053dd1d28ce2073f1cb13736afd170
GIT_ARCHIVE_BYTES=37406720
REQUIREMENTS_SHA256=5e9153df5c7b24f119fabf4f88210a98c517c4cdfb4bfcba533190a20ab9f23e
```

The already reviewed source-only root operator installer `scripts/ops/spot_v4_s8_g1_root_source_install_db637_20261011.sh` was re-pinned to the exact SOURCE_SHA, TREE_SHA, ARCHIVE_SHA and file count above (all four mandatory). Its existing policy requires repository owner/source ancestry, root-owned immutable source, archive hash, no unsafe/symlink files and **no service change**. The source-matched G2 installer `scripts/ops/spot_v4_s8_g2_root_venv_install_db637_20261011.sh` was re-pinned to the same SOURCE_SHA and archive; its embedded exact 18-PyPI-wheel hash lock was independently recalculated from the modified heredoc bytes to `f1fea97951a38d78b4da24830ca5f57239abafa0027301019fed5b24f46e7069`. It uses `pip --require-hashes --only-binary=:all:` and attests source paths/version origins, no legacy Python import. Both scripts were syntax checked using `bash -n` and denied nonroot execution; they have **not** been run as root.

Private QA-stage files (UID994-writable; **NEVER execute directly as root**, never edit source files in installed release):

```text
G1_STAGE=/mnt/spot/ext/tmp/spot-s8-candidate-release-packet-3b433d67-20261012/g1_root_operator_verified.sh
G1_SHA256=a8bb5a1f6d93b4e9f9fe01553946a4dec481d01dbb758fab9300773bede7a02f
G2_STAGE=/mnt/spot/ext/tmp/spot-s8-candidate-release-packet-3b433d67-20261012/g2_root_operator_verified.sh
G2_SHA256=d1d56444b0342cdd6801584a2e65836554ceb8025a4b790d8a11740dbaf42545
```

## Root-operator bounded **inert only** action

Only a true root operator may inspect, SHA256-verify and install each staged script into a private root-owned 0700 directory, compare hash **again after copy**, then execute. Run G1 then G2 in order, stop if either fails. Both root scripts clone/fetch authorized Git objects and may install pinned wheels over HTTPS. They never stop/start/reload systemd services, change timer states, send Telegram signals, place Binance orders, alter legacy research or turn on S8 opt-in. Do not run the scripts if their source/lock/hash does not match exactly, or if their existing release directory is present with different provenance.

The operator should return only `ROOT_SOURCE_INSTALL_PASS`, `SOURCE_SHA`, `ROOT_VENV...` / `WHEEL_LOCK_SHA256`, `S8_OPTIN=NO` and the three PAPER timer status lines; don't publish private credentials or state. Root-installed source `/opt/bottrade-spot/releases/3b433d6758c152d1a01166e0ae2fd08971e51303` remains **INERT**, no `/opt/bottrade-spot/current` symlink or candidate systemd unit is created.

**Do not treat this as S8 PAPER cutover.** Candidate nonroot BS/PAPER service identities, OS direct-network isolation, public-data/Telegram broker service provisioning, transitive child network boundaries, protected UID980 single-owner state projection, legacy Telegram dedup migration and natural actionable request→Generation→Qualification→READY→PAPER have NOT been attested. The existing root legacy services may contain exchange credentials and do not satisfy the required OS LIVE-order boundary. Root source+venv installation alone is intentionally insufficient.

## Outcome

```text
S7_S8_POSTMERGE_REGRESSION=465_PASS_16_SUBTEST_PASS
G1_G2_PACKET_STAGE_VERIFIED=YES
ROOT_RELEASE_INSTALLED_FOR_3B433=NO_PENDING_OPERATOR
PREVIOUS_044DE_IMMUTABLE_RELEASE_UNCHANGED=YES
LEGACY_PAPER_TIMERS=ACTIVE_ENABLED_3_OF_3
S8_CUTOVER_AUTHORIZED=NO
BINANCE_LIVE_ORDER_ACTION=NO
```

## S8 candidate OS isolation provisioning (2026-10-12, bounded root transaction)

The G1/G2 install referenced above has since been completed by the operator: root immutable source+venv are present at `/opt/bottrade-spot/releases/3b433d6758c152d1a01166e0ae2fd08971e51303`. **DO NOT reinstall G1/G2 or modify that immutable release.** The earlier "ROOT_RELEASE_INSTALLED=NO" entry is historical and superseded by live UID994 read-only presence, owner root 0755, both broker source SHA256 matches.

One existing-S8-owner operational change in Git: `scripts/ops/spot_v4_s8_os_isolation_inert_provision_v1.py`. It reuses the **already merged** public-market Unix broker and durable Telegram Unix broker sources without creating a new market or notification decision owner. The reviewed source has SHA-pinned hashes for both brokers. It intentionally installs five candidate *disabled* service definitions: nonroot Unified BS and Signal Dev PAPER, two instances of the same public GET broker (one per exact `SO_PEERCRED` BS/PAPER UID), and the Telegram-only notifier. The program creates four dedicated nonroot identities; no existing root process identity changes.

For BS/PAPER it declares `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny=any`, empty capabilities, no `EnvironmentFile`/`LoadCredential`, root immutable Python source, and a root-only cutover marker that **is not created** by the provisioning transaction. For brokers, `NoNewPrivileges`, exact source URL/method allowlist and UDS peer UID checks apply; the broker instances have their own root-controlled systemd unit declarations and segregated runtime sockets. The Telegram notifier additionally requires an independently provisioned owner-private 0600 credential/policy that this program never reads or creates. Broker egress path still requires separate operational attestation; **Python URL checks alone are not kernel-level hostname firewalling**.

Operational workflow for a **separately authorized true root operator**:
1. Read this source from an exact Git commit using `git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$PATH"`; hash-check that byte stream against reviewed `sha256sum`; install via `install -o root -g root -m 0600` under an existing/new `/root/.spot-s8-os-isolation` (0700), then recheck installed hash.
2. Execute `/usr/bin/python3 /root/.spot-s8-os-isolation/provision.py --provision` **once**. The program refuses if the release source differs, three existing Spot timers are not active+enabled, or cutover marker already exists. It never stops existing BS/PAPER, Web, A2, Futures, system cron or BE.
3. It creates/checks dedicated nonroot users, installs only five **disabled** candidate systemd units, checks `systemd-analyze verify`, briefly starts **only** two candidate public-data brokers and exercises each peer with a real systemd transient sandbox. The probe must fail direct `AF_INET` creation yet succeed a safe Binance market-data `GET /api/v3/klines` (BTCUSDT, 1m, limit 1) through exact UDS. Both public brokers are stopped afterwards. No Telegram production send, signed exchange API, real BS/PAPER job or Telegram token access occurs.
4. Failures leave the original Spot timers untouched; new units are removed (only if freshly created) and the systemd manager reloaded. Dedicated dormant user accounts are not deleted automatically. If a broker/start/probe fails, leave S8 NO-GO and report exactly the failed stage; do not run PAPER cutover.

Offline QA on the exact source branch: 10/10 isolated tests PASS, including negative source-policy assertions, root gate, exclusive unit writes, synthetic systemd verify failure with rollback, and a mocked success that only briefly starts/stops brokers. `systemd-analyze verify` on all five fully rendered units passed with exit 0; it also printed unrelated host XFS deprecation warnings. **Actual root provisioning, real kernel socket/INET probe and runtime parity remain PENDING until operator runs the pinned command.**

The full S8 PAPER cutover remains strictly separate: reconcile candidate access to *existing* protected market/generation/READY/ledger state without copying secrets or touching Chat C frozen 703 terminal history; classify precise affected writers, confirm fresh active PAPER positions/signals, preserve public ID 703/dedup continuity, and obtain natural Generation→READY→PAPER receipt. This package does not enable any S8 unit, create the cutover guard, wire an S8 timer, or change Binance LIVE.

```text
RELEASE_CLASS=R2_SHARED_PAPER_FUTURE; CURRENT_CHANGE=SAFE_INERT_PROVISION_ONLY
G1_G2=PASS_PRIOR_OPERATOR
LEGACY_CHATC_SHA=8ad82e9c216f8f5e262d13e7366b8964795ebbc2_UNTOUCHED
OS_UNIT_RENDER_VALIDATION=PASS
NEW_UNIT_INSTALLATION=PENDING_ROOT
KERNEL_ISOLATION_RUNTIME_PROOF=PENDING_ROOT
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

## 2026-10-12 root operator first attempt — isolated market probe corrected

The operator ran root-provision source from PR #1138, exact prior SHA `536ed022235d093b145911481820ab8be8d67fcf` and reported:

```text
result=BLOCKED_os_or_market_broker_smoke_not_pass
S8_OS_PROVISION_EXIT=4
s8_paper_cutover=false
live_order_change=false
legacy_timers=3_of_3_active_enabled
candidate_units=5_of_5_inactive_unloaded_after_rollback
```

**Concrete root cause in reviewed source:** its transient sandbox smoke asked for `GET /api/v3/ping`, which is **not** in S8 broker's existing hard allowlist `PUBLIC_PATH_PARAMS`. Thus `get_public_market_json` deterministically rejects it as `MarketOnlyRejected("not a market-only endpoint")`, even if Unix socket and kernel network isolation are otherwise correct. The earlier root output alone did **not** prove that either UDS or direct INET gating was failing; the sanitized combined error obscured that distinction. No need for another broad cron/writer/storage audit.

**Minimum source-only repair:** use exactly an already-permitted Spot market-data `GET /api/v3/klines` with `symbol=BTCUSDT`, `interval=1m`, `limit=1`, and validate a single kline array without printing any market prices. Do **not** add `/api/v3/ping` to the broker allowlist. Unchanged nonroot BS/PAPER `PrivateNetwork=yes`, `AF_UNIX` and exchange auth hard-block. Independent read-only VPS verification with the immutable 3b433 root-owned venv confirmed `OLD_PING_FAIL_CLOSED=YES`, `ALLOWLIST_VALID=/api/v3/klines`, and a credentialless real safe public GET returned one correctly shaped kline. This does not substitute for the still-pending **root-run kernel/UDS** smoke.

**Targeted regression:** 11/11 tests PASS, including an explicit negative control that the probe must not regress to `/api/v3/ping`, syntax-compilable transient Python, and explicit AF_UNIX-only + private network properties. Existing unit rendering and rollback tests retained. Operator should use a **new merged exact SHA** for root script selection, never execute the previous installed `/root/.spot-s8-os-isolation/provision.py` unless it has been SHA-replaced from reviewed Git and verified twice. No automated re-execution by SentinelX UID994.

```text
FINAL_STATUS=CORRECTED_ROOT_SMOKE_SOURCE_PASS_OPERATOR_RETRY_REQUIRED
S8_OS_ISOLATION=NOT_YET_ATTESTED_BY_ROOT
S8_RUNTIME_PARITY=NOT_YET_ATTESTED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

## 2026-10-12 — second real root smoke blocked: explicit bounded Unix readiness and failure classification

A second SHA-pinned root operator run of earlier corrected runner (Git `874d0f812abaa76700ad6baa572317522b15b30e`) still returned:

```text
RESULT=BLOCKED_os_or_market_broker_smoke_not_pass
S8_OS_PROVISION_EXIT=4
LEGACY_TIMERS=3_OF_3_ACTIVE
CANDIDATE_UNITS=5_OF_5_ABSENT_POST_ROLLBACK
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

An operator's later bounded `journalctl` category-only diagnostic returned `JOURNAL_READ_EXIT=0`, `DIAGNOSTIC_COUNT=0`, so it cannot establish whether broker socket DAC, market client, Python process, AF_UNIX, or `systemd-run` caused the failure. Do not infer that the broker operated successfully or that kernel isolation failed merely from empty journals.

**Actual, directly visible source defect:** the provisioning transaction uses `Type=simple` brokers, and `systemctl start` is not a readiness acknowledgment for the broker's bound Unix socket. The previous implementation immediately ran each transient smoke without any socket existence/owner/group/mode check. That is a startup readiness race, but it is **not proven to be the sole reason for the two operator failures**.

This scoped repair does not change any existing broker, immutable release, S8 strategy, Telegram message, BE/LIVE order, unit privilege/network policy, or production scheduler. In the **same existing provisioning source**:

1. On each `systemctl start` for the existing public-market broker service, bound the wait to 60 attempts with 0.2 seconds between absent sockets. Assert broker service still active, `/run/bottrade-spot-public-market/{bs,paper}/market.sock` is a real socket, runtime parent owner matches exact nonroot `spotv4market` UID, private peer GID matches broker's configured `spotv4bs` or `spotv4paper` group, parent mode exactly 0710 and socket 0660. If not, **fail closed** and roll back only candidate units; never relax DAC.
2. A transient BS/PAPER probe emits only a synthetic self-owned JSON verdict `S8_PROBE_RESULT`: direct AF_INET blocked, allowed 1m BTCUSDT kline shape, and a bounded exception class/errno if negative. It never includes HTTP response bodies, market prices, process environment, protected state, Telegram payload or other secrets. The operator summary categorizes malformed/no-frame, missing systemd bus, AF_INET unexpectedly permitted, and refused Unix/market request rather than emitting generic `BLOCKED_os_or_market_broker_smoke_not_pass`.
3. The public request remains exactly `GET /api/v3/klines` on the existing market-only broker's fixed public Binance origin with `BTCUSDT,1m,limit=1`. No `/api/v3/ping` allowlist addition and no Binance order or Telegram production send.
4. Root transaction remains **inert only**. Installs 5 disabled candidate service templates and starts only public-data broker instances during probe; always stops those instances. Legacy Unified BS/PAPER/storage timers, 703 frozen legacy history, Telegram dedup/public IDs, Chat C L3 SHA `8ad82e9c` and rollback state remain untouched.

**QA after this correction:** 16/16 dedicated tests PASS: original source/privilege/rollback/allowlisted market cases plus forced socket-not-ready, wrong socket DAC, positive bound socket, malformed/missing transient frame, direct INET inadvertently open, sanitized denied broker response. Systemd five rendered units' text is unchanged. This is still **synthetic offline QA**; real socket/AF_INET/GET acceptance requires true root operator execution.

**Single next operation:** download **new exact merged SHA source from Git**, verify SHA256 before and after copying to root-private `/root/.spot-s8-os-isolation/provision.py` and invoke `--provision` once. Do not reuse old runner, rerun G1/G2, or repeat 465 S7 tests/backup P0.12B. If fail, report exact new `BLOCKED_broker_socket_...` or `BLOCKED_sandbox_smoke_...` classification; do not inspect credentials or arbitrarily restart active legacy services.

```text
S8_OS_ISOLATION=NOT_YET_ROOT_PASS
S8_RUNTIME_PARITY=NOT_YET_ACTIVE
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
NEXT=ONE_SHA_PINNED_INERT_ROOT_RETRY
```

## 2026-10-12 WIB — Actual root operator provisioning PASS (source commit 73146c3f)

The operator executed the SHA256-pinned one-shot root provisioner from reviewed, merged Git SHA `73146c3f182862f13555fcaf58470a937fc1324d` and supplied the complete **sanitized** result:

```text
ROOT_STAGED_SCRIPT_SHA256=PASS
ROOT_PRIVATE_INSTALLED_SCRIPT_SHA256=PASS
result=PASS_INERT_S8_OS_PROVISION_AND_MARKET_SMOKE
S8_OS_PROVISION_EXIT=0
units_installed_disabled=5
bs.direct_inet_blocked=true
bs.public_broker_kline_ok=true
paper.direct_inet_blocked=true
paper.public_broker_kline_ok=true
live_order_change=false
s8_paper_cutover=false
spot-v4-unified-bs-v1.timer=ACTIVE_ENABLED
spot-v4-canonical-signal-dev-paper-v1.timer=ACTIVE_ENABLED
spot-v4-storage-housekeeping.timer=ACTIVE_ENABLED
```

This is a **real operator result**, not synthetic test evidence, and supersedes previous PENDING root install/root socket smoke status in this document. Two real transient systemd BS/PAPER sandbox probes denied direct AF_INET while successfully reading public 1m Binance Spot kline data through their peer-specific public-market Unix broker. The five candidate unit definitions were provisioned disabled, not enabled or used to run a BS/PAPER production cycle. Original Chat C L3 PAPER deployment remains in effect. No G1/G2 reinstall, mutable release modification, global cron stop, Binance LIVE order or BE change.

**Scope and unproven gates:** This receipt does **not** establish live Telegram broker readiness, private notifier credential provisioning or legacy 703/703 public ID/delivery dedup bridge; source and ledger access by nonroot candidate BS/PAPER; producer and lifecycle writer-drain/rollback compatibility; fresh `active_position_count`/`active_signal_count`; candidate runtime import/module parity or natural Generation→READY→PAPER. No epoch change has been authorized. Public market broker has source-fixed GET endpoint contract and nonroot identity; the successful probe does not establish OS-level destination pinning for its outbound HTTPS traffic.

Nonroot SentinelX control-plane connector became unavailable after this operator receipt (`agent_offline`); **independent post-provision filesystem/unit readback is pending**, though operator reported three original timers active+enabled. No separate root command should be inferred or executed from the documentation alone.

```text
S8_INERT_G1_G2=PASS_PREVIOUSLY
S8_OS_ISOLATION_PUBLIC_MARKET_RUNTIME_SMOKE=PASS_OPERATOR_RECEIPT
S8_CANDIDATE_UNITS_INSTALLED_DISABLED=5
CHATC_L3_PAPER_RUNTIME=UNTOUCHED
S8_CANDIDATE_PAPER_RUNTIME_PARITY=NOT_ATTESTED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
NEXT=TARGETED_CANDIDATE_STATE_AND_TELEGRAM_DEDUP_ACCESS_ASSESSMENT
```

## 2026-10-12 — PAPER state identity handoff precise source blocker (read-only, NO cutover)

**Operator-accepted baseline:** root provisioning of five disabled S8 candidate units and both public-market AF_INET-denial / Unix kline smoke PASS, exactly 5/5 installed systemd unit bytes match Git renderer; Spot legacy three timers active+enabled. Chat C deployed 8ad82e L3 and PAPER cohort with its 703 terminal archive and copied 703 public IDs + 703 Telegram message dedup identities. These historical numbers are **not** a fresh active-position/signal count.

**Observed conflicting data contracts in installed immutable 3b433 source and deployed unit definitions:**

- `spot-s8-unified-bs-paper.service` invokes its immutable Unified BS code with `--app-root /var/lib/bottrade-spot-s8/bs`. Unified BS sidecars write `app_root/research/...`, not into Chat C's existing legacy research root. The new namespace has not been naturally populated or linked to its real upstream sources.
- `spot-s8-signal-dev-paper.service` invokes `--state-root /var/lib/bottrade-spot-s8/paper --telegram-mode disabled` but **does not specify `--ready-feed`**. Signal Dev defaults to `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json`, which belongs to the legacy production BS; this is not a proven Generation→READY source identity for isolated candidate S8. It could silently couple old BS READY to new PAPER state.
- The active Chat C PAPER root `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1` has root UID and mode `0700`. No nonroot S8 ledger access or selective journal projection has been established. The S8 `/var/lib/bottrade-spot-s8/paper` namespace was absent at read-only inspection. A new empty state root would have new activation behavior and cannot substitute for Chat C public ID/delivery dedup continuity.
- Signal Dev persists public IDs at `state_root/telegram/public_signal_ids_v1.json`, delivery/message mapping at `state_root/telegram/messages.json`, and activation watermark at `state_root/activation.json`. Its new signals and triggers live in `state_root/{signals,triggers}`; historical terminal entries must remain protected. A fresh epoch may copy only the needed identity/notification files under a deliberate protocol after current counts and writer drain—not an unrestricted root directory clone.
- The durable S8 Telegram Unix notifier additionally requires its own notifier-private `policy.json` and `journal.jsonl`, with exact nonroot ownership 0600/0700, and does not automatically recognize legacy message IDs as confirmed broker ownership. The S8 Signal Dev unit's existing `--telegram-mode disabled` does not exercise notifier delivery. Never fabricate a CONFIRMED journal entry or resend old messages; legacy edits without notifier ownership are intentionally rejected.
- Fresh root-only PAPER active-position and active-signal counters were **not obtained**: SentinelX UID994 cannot read the 0700 ledger, and no root operator cutover transaction was executed. Therefore neither PAPER_NEW_EPOCH nor PAPER_CONTINUOUS was selected or authorized.

**One actionable blocker:** `PAPER_STATE_IDENTITY_HANDOFF` — candidate BS→canonical READY→Signal Dev state paths and private Telegram/public ID delivery identities are not aligned. Do not solve by chmod/chown of the live root-private ledger, by copying the entire ledger into S8, or by enabling the five candidate services. A verified bridge requires (a) the exact candidate READY owner and readable feed route, (b) zero-active/new epoch versus continuous selection from *fresh* root ledger with an affected-writer drain, (c) minimal identity transfer with nonretroactive watermark and unchanged historical sequence/dedup, and (d) notifier policy/journal readiness without old message replay. Existing P0.12B backup+isolated restore proof is reused, not rerun. Separate OS unit provisioning success alone does not establish S8 PAPER cutover acceptance.

```text
S8_OS_ISOLATION_PUBLIC_MARKET=PASS_OPERATOR
S8_INSTALLED_UNIT_SOURCE_PARITY=5_OF_5_PASS
S8_PAPER_CANDIDATE_READY_FEED_LINK=BLOCKED_DEFAULT_LEGACY_PATH
S8_PAPER_LEDGER_IDENTITY_PROJECTION=NOT_DONE
TELEGRAM_JOURNAL_IDENTITY_BRIDGE=NOT_ATTESTED
FRESH_ACTIVE_POSITION_AND_SIGNAL_COUNTS=NOT_ATTESTED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

## 2026-10-12 — PAPER_NEW_EPOCH preflight PASS; scoped identity staging candidate (NOT A CUTOVER)

A true root operator performed a no-mutation PAPER identity preflight and returned:

```text
IDENTITY_PREFLIGHT=PASS
ACTIVE_SIGNAL_COUNT=0
ACTIVE_POSITION_COUNT=0
PUBLIC_ID_COUNT=703
TELEGRAM_MESSAGE_COUNT=703
TELEGRAM_IDS_MAPPED=True
PUBLIC_ID_SHA256=fb2480ae87cf64a6387f7af63c0aad24efd93dee5f22b81753f7458c741b172c
TELEGRAM_DEDUP_SHA256=261e568319757bf8b53ff1ab1ae69f05a1e72b9a664f87eeb0848d5dbac5a741
ACTIVATION_PRESENT=True
PRELIMINARY_MODE=PAPER_NEW_EPOCH_ELIGIBLE
CUTOVER_AUTHORIZED=NO
FILES_CHANGED=NO
```

These are **operator evidence at preflight time**, not a permanent guarantee of empty active lifecycle. Any state change at actual cutover requires reclassification to PAPER_CONTINUOUS.

**Smallest new operator-owned source:** `scripts/ops/spot_v4_s8_paper_identity_inert_stage_v1.py` — staging only, **never starts/enables a candidate S8 service**. It checks all three legacy Spot timers active+enabled and BS/PAPER candidates inactive/disabled; exact root-owned 3b433 immutable app/Python and exact preinstalled 5/5 SHA unit parity (Signal Dev SHA256 `8accee949d...`). It refuses an existing cutover guard, candidate PAPER namespace, or existing unit drop-in. Before copying it reads root-private canonical PAPER `latest_status.json` and rejects nonzero or inconsistent active counts.

The operator helper copies **only** unchanged SHA-pinned `telegram/public_signal_ids_v1.json` and `telegram/messages.json` into a *new, isolated* `/var/lib/bottrade-spot-s8/paper/telegram` namespace, mode 0700 and 0600 owned by dedicated nonroot `spotv4paper`; it materializes only the explicit Signal Dev `chat_id` and `message_thread_id` from root-private `telegram/route.json` (no token, no route extras), and checks all source hashes again after staging to detect concurrent legacy writes. No live root-private source is chmod/chowned/deleted/rewritten. No signals, triggers, terminal archive, event ledgers, legacy activation watermark, broker policy or Telegram bot token is copied.

The same *inert* transaction installs exactly one unit drop-in with an explicit candidate READY feed:

```text
READY_FEED=/var/lib/bottrade-spot-s8/bs/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json
PAPER_STATE_ROOT=/var/lib/bottrade-spot-s8/paper
NOTIFIER_MODE=disabled
```

This removes the accidental fallback to the legacy BS READY feed **without activating anything**. Source code immutable release 3b433 and original root-owned service file are untouched; the S8 unit stays disabled and still requires the missing guarded cutover marker. Source fixture regression: **8/8 synthetic checks PASS** (703 IDs+messages, route key minimization, zero counts, reject active, reject mismatched dedup/hash, correct READY path, Telegram disabled and no terminal/activation clone); Python `py_compile` PASS and UID994 direct invocation denied (return code 4).

On failure, remove only freshly staged S8 PAPER namespace and freshly installed drop-in, reload units; original three timers always left active. Re-run from scratch **only if a new staging attempt fails** and confirms no leftover candidate state. The staged files contain preserved public notification identity mappings but do **not** establish the new durable Telegram notifier journal's ownership of any **legacy** edit target. The notifier and its own private token policy are not installed by this helper; old messages must not be re-emitted or blindly imported as CONFIRMED. New PAPER epoch activation and watermark will be created **later**, only after a coherent S8 BS candidate READY source is demonstrated and a fresh writer-drained root state check remains zero.

**Explicit remaining cutover gates:** candidate Unified BS generated READY feed and data provenance, private notifier service token/journal ready with no old delivery replay, affected writer-only pause/drain/auto-resume, fresh 0/0 or continuous classification, and one genuine S8 BS→Generation→READY→PAPER cycle. G1/G2, OS market smoke, P0.12B backup/restore and accepted S7 regressions remain reused.

```text
RELEASE_MODE=PAPER_NEW_EPOCH_ELIGIBLE_NOT_CUTOVER
IDENTITY_STAGE_RUN=NO_PENDING_OPERATOR_ROOT
READY_FEED_UNIT_OVERRIDE=SOURCE_READY_NOT_INSTALLED
TELEGRAM_BROKER_ACTIVATION=NO
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```


## 2026-10-12 — Real identity stage PASS; exact-SHA opt-in missing in disabled candidate units

**Received true root operator receipt** for merged Git SHA `a7622ff2c6b32127d0f03b087a19a06d6875625d`:

```text
ROOT_SOURCE_AND_INSTALLED_SHA256=PASS
result=PASS_S8_PAPER_IDENTITY_INERT_STAGE_ONLY
stage_exit=0
identity_file_count=2
public_id_count=703
public_id_sha256=fb2480ae87cf64a6387f7af63c0aad24efd93dee5f22b81753f7458c741b172c
telegram_message_count=703
telegram_dedup_sha256=261e568319757bf8b53ff1ab1ae69f05a1e72b9a664f87eeb0848d5dbac5a741
candidate_ready_feed=/var/lib/bottrade-spot-s8/bs/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json
activation_created=false
terminal_history_copied=false
telegram_notifier_started=false
s8_paper_cutover=false
live_state_modified=false
be_live_change=false
```

**Independent UID994 post-staging readback**: `/var/lib/bottrade-spot-s8/paper` created for UID spotv4paper with 0700, nonroot read of its private descendants correctly denied; candidate PAPER drop-in `10-explicit-candidate-ready.conf` loaded; no candidate BS namespace or generated READY feed existed; all candidate S8 services disabled/inactive and original Spot timers still active/enabled.

**Precisely proven next startup blocker:** the five already-provisioned unit definitions have `SPOT_V4_S8_TRUSTED_CODE_ROOT` but the two BS/PAPER candidate units do **not** declare `SPOT_V4_S8_EXACT_MERGED_SHA`. The existing immutable source `scripts/spot_v4_s8_hotpath_opt_in_v1.py` calls `plan()`, which requires an exact 40-hex SHA. Running each immutable BS/PAPER Python entrypoint with its actual unit-style environment and only `--help` fails RC1 with `exact SHA required`. This is a source/OS configuration mismatch, unrelated to 703/703 identity projection. A second read-only process check providing exact immutable `3b433d6758c152d1a01166e0ae2fd08971e51303`, distinct per-role `SPOT_V4_S8_MUTABLE_RUNTIME_ROOT`, and immutable `SPOT_V4_S8_TRUSTED_PYTHON` succeeds `--help` for both. No READY or Telegram notification was generated by these checks.

**One minimal config repair, not installed yet:** `scripts/ops/spot_v4_s8_exact_release_opt_in_inert_v1.py` installs a separate root-owned disabled-unit drop-in `20-s8-exact-release-env.conf` for BS and PAPER with these *three nonsecret variables only*. It gates on 3 active legacy Spot timers, both candidate units disabled/inactive, root-owned original systemd unit hashes, absence of S8 cutover marker, previous PAPER state mode 0700, exact 703/703 copied SHA hashes and existing root-owned explicit candidate READY override still disabled for Telegram. It never starts a service, creates BS state/epoch, accesses credentials or modifies immutable 3b433 release. On a failure it removes only its own new files and reloads systemd. Tests target exact env, denial for wrong role, inactive/disabled systemctl nonzero status, nonroot refusal, and intact staged identity scope: **7/7 PASS** before Git merge. Post-merge exact hash/root implementation must be verified before an operator command is authorized.

**Important limitation:** Correcting startup opt-in does **not** establish an S8 BS discovery cycle; the candidate BS `/var/lib/bottrade-spot-s8/bs` still has no real upstream data or READY feed. Do not bridge PAPER back to the legacy READY feed. Legacy S8 Telegram notifier still has no proven owned policy/journal and candidate PAPER stays `--telegram-mode disabled`. Therefore do NOT create PAPER activation watermark, stop legacy writers, enable S8 units or declare `DEPLOYED_WAIT_NATURAL_EVENT`.

```text
S8_IDENTITY_STAGE=PASS_ROOT_OPERATOR
S8_PUBLIC_ID_AND_TELEGRAM_MESSAGE_MAPPING=703_703_HASH_PARITY
S8_CANDIDATE_READY_FEED=ABSENT
S8_CANDIDATE_STARTUP=FAIL_MISSING_EXACT_SHA_IN_INSTALLED_UNITS
CANDIDATE_ENV_FIX=SOURCE_TESTED_NOT_YET_INSTALLED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

## 2026-10-12 — Exact-SHA unit opt-in PASS; candidate BS native interpreter blocker (SOURCE FIX ONLY)

The operator ran exact-Git SHA-pinned root helper from merged `982c4592539a517388fce95cf34a54d3e500df16` and returned:

```text
ROOT_HELPER_SHA256=PASS
result=PASS_S8_INERT_EXACT_RELEASE_ENV
exact_immutable_sha=3b433d6758c152d1a01166e0ae2fd08971e51303
candidate_unit_dropins=2
telegram_mode=disabled
candidate_started=false
legacy_timers_changed=false
paper_cutover=false
be_live_change=false
```

Nonroot SentinelX readback confirms BS candidate and PAPER candidate opt-in `20-s8-exact-release-env.conf` files installed root-owned 0644 and both candidate services **inactive/disabled**. PAPER also has the earlier exact candidate READY override. Original Spot three timers remain active/enabled. No S8 BS state root, candidate generated READY feed, notifier private policy or activation marker exists.

**One proven next blocker: candidate Pure-BS native discovery executable interpreter.** The immutable S8 Unified BS orchestrator `scripts/spot_v4_strategy_matrix_shadow_v1.py` calls its Pure-BS sidecar with `--runtime-root /var/lib/bottrade-spot-s8/bs`; the existing `scripts/spot_v4_bs_pure_discovery_refresh_v1.py::_refresh_native_discovery` unconditionally sets `SPOT_V4_PYTHON` to `runtime_root/.venv/bin/python`. Direct runtime checks show **that file does not exist**, whereas the trusted root-owned immutable `/opt/bottrade-spot/releases/3b433.../venv/bin/python` does exist and the three native source Git blobs match the Pure-BS expected hashes. An isolated S8 BS cycle depending on fresh Pure-BS cannot be claimed successful with this missing interpreter.

**Smallest code-only source repair in this PR:** in S8 opt-in mode (and only that mode), choose `SPOT_V4_S8_TRUSTED_PYTHON` matching `/opt/bottrade-spot/releases/<EXACT_SHA>/venv/bin/python` with matching `SPOT_V4_S8_TRUSTED_CODE_ROOT`, exact 40-hex SHA, trusted root-owned executable and absence of mutable state `.env`, rather than selecting `bs/.venv`. The non-S8 native path and existing CLI/discovery/scanner/strategy/READY logic are unchanged. The existing immutable native `run_spot_v4_discovery_rc1.sh` continues to be used unmodified with the validated `SPOT_V4_PYTHON` environment; the discovery runner still must inherit the restricted BS sandbox and public market Unix broker. An untrusted interpreter or `.env` must fail closed. No BE or Binance LIVE authority introduced.

Targeted venv test: **9/9 PASS**, covering immutable-Python selection, native child env argument, absent SHA/wrong root/wrong interpreter/mutable `.env` fail-closed, and two legacy-no-opt-in preservation controls. No existing G1/G2, 5/5 unit provision, market smoke, P0.12B archive or S7 suite re-run.

**Critical release nuance:** this change lives in Git source but **NOT** inside the already-root-owned immutable release `3b433d67...`. Do not edit that immutable release in place or replace it with a mutable worktree; a separately reviewed exact-SHA immutable release/candidate cutover transaction with updated manifest and scoped tests is required before the corrected native child path can execute. Do not start BS or PAPER before that transaction, do not create PAPER epoch watermark, do not send Telegram or reset 703 identities. Telegram broker-private journal/route and actual candidate Generation→READY still require separate genuine acceptance before cutover.

```text
S8_IDENTITY_STAGE=PASS_ROOT_OPERATOR_703_703
S8_EXACT_RELEASE_ENV=PASS_ROOT_OPERATOR
S8_CANDIDATE_BS_NATIVE_PYTHON=SOURCE_FIXED_NEW_RELEASE_REQUIRED
S8_CANDIDATE_READY_FEED=NOT_GENERATED
S8_NOTIFIER_JOURNAL=NOT_READY
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

## 2026-10-12 — Git-first next immutable release staging for S8 BS native discovery (INERT ONLY)

Target code revision is **exact immutable Git commit** `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`; previous trusted rollback remains `3b433d6758c152d1a01166e0ae2fd08971e51303`. A read-only VPS comparison of the **two source Git trees** finds exactly nine diff paths: one modified native Pure-BS runtime source file, other changes are new candidate-only operator helpers/tests/docs and CHANGELOG. It introduces no changes to the active Chat C root runtime or original 3b433 S8 broker/unified BS/Signal Dev files. All **2,818 tracked Git blobs** of old 3b433 source were independently verified on the actual old root-owned release; 0 missing/0 hash mismatches. New Git revision contains **2,825 regular Git blobs and no symlink/submodule entries**. Old trusted venv is 160 MB, trusted app 40 MB, available release filesystem space 174 GB (these are snapshot values, not resource guarantees).

Operator-only helper `scripts/ops/spot_v4_s8_immutable_release_inert_stage_v1.py` creates **one new versioned release** `/opt/bottrade-spot/releases/51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`. Source is extracted from exact Git object archive to a private root-owned sibling temp directory only after manifest mode checks; every expected Git blob hash/owner/mode is verified after extraction and the corrected Pure-BS source independently matches SHA256 `82774d295083ff641d833e7bd104074ba284bd3b787bf1b9c1a73c666f1114d5`. The helper copies the previously root-owned immutable venv using local `cp -a --reflink=auto`, rejects any symlink or writable/nonroot venv entry, and on atomic same-device publish runs both candidate BS/PAPER **argument-parser help-only** imports at the real exact SHA location with scrubbed env and no secret/token. It also validates Python's relocated `sys.prefix`. On any failure it deletes only the new temporary/newly published release; old release and its accepted 2,818 verified blobs remain unchanged.

**Absolutely no cutover in this transaction**: no systemd unit drop-in changes or restarts, no new S8 BS runtime state, no paper/READY materialization, no notifier/journal/token access, no 703/703 public ID or Telegram message-map manipulation, no activation marker, no root cron modification, and no Binance live/BE order. The helper preflights absence of S8 cutover marker and new-release target, verifies three original Spot timers active/enabled and three S8 BS/PAPER/notifier candidate units inactive/disabled. A distinct subsequent exact SHA-controlled operator deployment transaction is required to **repoint** already-disabled S8 BS/PAPER units to the new code+venv. A successful `--help` import does not prove a native discovery cycle or canonical READY. Never run the old mutable state-root Python or change the immutable old version in place.

Targeted helper source QA: **7/7 PASS** (nonroot denial, regular Git tree-only, duplicate path denial, blob mismatch, exact target SHA, inert-only/no Telegram effects, existing-target fail-closed); Python compile PASS. Previous accepted 9/9 candidate-native Pure-BS tests apply unchanged to the pinned target source SHA. ROOT STAGING execution pending; no deployment claim.

```text
S8_OS_ISOLATION=PASS_ALREADY
S8_ROOT_IDENTITY_STAGE=PASS_ALREADY_703_703
S8_ROOT_EXACT_UNIT_ENV=PASS_ALREADY
IMMUTABLE_BASE_GIT_TREE=2818_OF_2818_PASS
NEW_SOURCE_TREE_ENTRIES=2825_REGULAR_BLOBS
NEW_RELEASE_STAGING=SOURCE_QA_PASS_ROOT_PENDING
S8_UNIT_RUNTIME_RELEASE=OLD_3B433_UNCHANGED
CANDIDATE_READY_FEED=NOT_GENERATED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```

## 2026-10-12 — First root 51f13 inert release stage BLOCKED: Git TAR mode normalization (source repair only)

A real operator executed the merged SHA `6b4203116179ad8ebd5fbfc1d2b24f7399ce360f` SHA256-verified release staging script and reported:

```text
ROOT_DOWNLOAD_SHA256=PASS
ROOT_INSTALLED_SCRIPT_SHA256=PASS
result=BLOCKED_source_mode_or_owner_invalid
S8_IMMUTABLE_RELEASE_STAGE_EXIT=4
candidate_started=false
paper_cutover=false
be_live_change=false
S8_BS_UNIT=inactive,disabled
S8_PAPER_UNIT=inactive,disabled
```

The helper's exception did not identify the first failing path, so the failure stage is **inferred from independent, directly measured evidence**, not the exception text. A subsequent read-only full metadata scan of all **2,818** existing old immutable source files showed **zero** owner, file-mode or hardlink mismatches: old source validation was not the cause. A direct examination of the exact new `51f13...` Git TAR archive showed **2,589 regular source files encoded as 0664 and 236 executable files encoded as 0775**, despite Git tree modes 100644 and 100755 respectively. The existing root tar extractor preserves these group-writable modes while `verify_tree()` correctly insists on root-owned files with exact **0644/0755** modes; the source stage was therefore blocked. A read-only VPS check confirmed no final new 51f13 release and no surviving `.s8-release-*` staging directory, preserving rollback and the original release.

**Scoped fix:** introduce `normalize_new_archive_modes(staged_app, expected_git_manifest)` between `extract_archive(app)` and **unchanged strict** `verify_tree(app, manifest)`. It enumerates the private, newly extracted app tree only; checks that each directory/file is declared by expected Git paths, directory/file types and UID=root, no symlink, no hardlink, no extra files; changes permission of *only the new staged source* to 0644/0755 and subdirectories to 0755. The root-owned staging top remains private until the existing publish gate. Full Git SHA1 blob hashes and the separately pinned native source SHA256 are still checked **after** normalization. The old r3b433 immutable release, active Chat C state, S8 units, 703/703 identities, Telegram broker, BE and LIVE order boundary are unchanged.

**Evidence:** 10/10 dedicated isolated tests PASS (including 0664/0775 normalization, no extra files, no symlink, root gate and source verification). **Full 2,825-file Git TAR extraction in a disposable nonproduction QA directory PASS** after normalization: 2,589 regular file modes 0644, 236 executable modes 0755, and Git blob SHA1 parity **2,825/2,825**. The QA run used an unprivileged file owner simulated as root only for metadata validation; it **does not** establish a real root staging pass or legitimate root-owned release publication. No production or protected root state changed in QA. A new exact merge SHA of the *operator* source and SHA256 are mandatory before any single new root retry; **do not rerun the previously failed 6b420 script**.

```text
S8_OS_ISOLATION=PASS_PREVIOUSLY
S8_ROOT_IDENTITY_STAGE=PASS_703_703
S8_ROOT_EXACT_ENV=PASS
NEW_RELEASE_STAGE_FIRST_ATTEMPT=BLOCKED_TAR_SOURCE_MODE
NEW_RELEASE_STAGE_NORMALIZATION=QA_2825_OF_2825_PASS
ROOT_NEW_RELEASE_RETRY=NOT_RUN
CANDIDATE_UNITS=INACTIVE_DISABLED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```


## 2026-10-12 — Actual immutable 51f13 release staging PASS; candidate unit pointer switch remains INERT

Operator ran exactly Git-locked and SHA256-verified merged staging helper from `328c63a53fb1e64e985ccadd02b4feacc58a36a0`; receipt:

```text
ROOT_HELPER_SHA256=PASS
result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT
S8_IMMUTABLE_RELEASE_STAGE_EXIT=0
source_git_sha=51f13dc2d670b1c47974a1bd7d33e6bdf897aa46
source_blob_parity=2825
native_fix_sha256=82774d295083ff641d833e7bd104074ba284bd3b787bf1b9c1a73c666f1114d5
relocated_python_import_smoke=PASS_BS_PAPER_HELP_ONLY
prior_release_unchanged=true
candidate_units_changed=false
candidate_started=false
telegram_sent=false
paper_cutover=false
be_live_change=false
```

Independent SentinelX read-only verification confirms both root-owned immutables at `/opt/bottrade-spot/releases/{3b433d6758c152d1a01166e0ae2fd08971e51303,51f13dc2d670b1c47974a1bd7d33e6bdf897aa46}`; new native source SHA256 matches the pinned reviewed fix; Unified BS and Signal Dev scripts are byte-identical to old release; new/old trusted `venv/bin/python` hashes match. All five S8 units remain inactive/disabled and all three original Spot legacy timers active/enabled. Staged PAPER root still dedicated 0700 `spotv4paper`, candidate BS runtime root/READY absent, cutover marker absent.

**Next isolated OS config gate (NOT yet run):** `scripts/ops/spot_v4_s8_51f13_inert_candidate_repoint_v1.py` adds **only one new root-owned 30-level systemd drop-in for each of the two disabled candidate BS/PAPER units**. Old 10-level PAPER READY and 20-level exact-release unit overrides remain untouched. It pins effective BS/PAPER `ExecStart`, `WorkingDirectory`, `PYTHONPATH`, `SPOT_V4_S8_TRUSTED_CODE_ROOT`, `SPOT_V4_S8_EXACT_MERGED_SHA`, `SPOT_V4_S8_MUTABLE_RUNTIME_ROOT` (per role) and `SPOT_V4_S8_TRUSTED_PYTHON` to the now-attested root-owned **51f13** immutable release, while retaining candidate BS `--app-root /var/lib/bottrade-spot-s8/bs` and PAPER `--ready-feed /var/lib/bottrade-spot-s8/bs/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json --state-root /var/lib/bottrade-spot-s8/paper --telegram-mode disabled`. No market broker, Telegram notifier or production unit is repointed.

Before touching files it checks the two original root-owned candidate unit SHA256, the three original 10/20 drop-in SHA256, 4 exact release files and immutable Python hash, frozen 703/703 PAPER identity hash parity and existing nonroot 0700 owner, absence of cutover marker, all three legacy Spot timers enabled/active, and all five S8 units inactive/disabled with AF_UNIX-only private network. After installing only the two 30-level drop-ins it runs `systemctl daemon-reload` and `systemd-analyze verify`, reads effective systemd command/working-directory/environment/security fields to confirm new 51f13 and no 3b433 executable, and repeats no-activation checks. Failure rolls back **only the newly created two 30-level drop-ins** and reloads systemd. The accepted immutable releases, all existing 10/20 drop-ins, PAPER ledger, 703 IDs, and three live timers are not modified.

**Acceptance limit:** This is an **inert unit configuration change**, **not** a BS/PAPER process run or readiness proof. No BS runtime tree/READY feed created, no Telegram bridge journal/token provisioned, no PAPER epoch watermark, no legacy writer drain and no cutover. Those remain independent gates. Targeted simulated checks: **11/11 PASS** before merge. No G1/G2, market broker smoke, S7/S8 rerun.

```text
S8_IMMUTABLE_NEW_RELEASE_ROOT=PASS_OPERATOR_2825_OF_2825
S8_ROOT_IDENTITY_STAGE=PASS_703_703
S8_EXACT_UNIT_ENV_OLD=PASS
S8_NEW_RELEASE_UNIT_POINTER=SOURCE_QA_PENDING_ROOT
S8_BS_READY_GENERATION=NOT_RUN
S8_TELEGRAM_JOURNAL=NOT_PROVISIONED
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```


## 2026-10-12 — Actual 51f13 BS/PAPER inert unit repoint PASS; candidate BS discovery/rotation preflight blocker

The operator ran the exact SHA-pinned helper from Git merge 548b29e5472101d8aeb9563d41e38497ef4c6227 and supplied:

```text
ROOT_OPERATOR_HASH_VERIFICATION=PASS
result=PASS_S8_NEW_RELEASE_UNIT_POINTERS_INERT
S8_RELEASE_REPOINT_EXIT=0
code_sha=51f13dc2d670b1c47974a1bd7d33e6bdf897aa46
unit_pointers_switched=2
effective_sha_and_workdir_parity=2_OF_2_PASS
public_id_and_dedup_703_sha_preserved=true
old_release_preserved=true
candidate_units_active=false
legacy_timers_changed=false
notifier_started=false
paper_cutover=false
be_live_change=false
```

Independent SentinelX readback confirmed both disabled candidate BS/PAPER units resolve their ExecStart and WorkingDirectory to the new immutable 51f13 root, have the reviewed 20+30 (BS) and 10+20+30 (PAPER) drop-ins, remain inactive/disabled, retain per-peer PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX and dedicated spotv4bs / spotv4paper users. All three original legacy timers remain active+enabled. Neither /var/lib/bottrade-spot-s8/bs nor its canonical READY exists; the public BS broker and Telegram notifier remain inactive, and /etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER is absent. S8 PAPER state remains nonroot-private 0700. No activation watermark, no BE/LIVE mutation.

**Pre-run source contract inspection, NOT a natural cycle:**
1. New immutable native discovery source already chooses the pinned interpreter, but scripts/spot_v4_discovery_cycle_rc1.py::read_cutover() still requires the *BS-native* runtime marker `/var/lib/bottrade-spot-s8/bs/CUTOVER_AT`. Because the BS namespace is absent, a natural native discovery would fail closed with CUTOVER_REQUIRED. This marker is distinct from PAPER_NEW_EPOCH and the S8 systemd PAPER cutover guard; it must not be created from a fabricated historical timestamp or be mistaken for authorization to start PAPER.
2. The unchanged Fresh Rotation wrapper, scripts/spot_v4_bs_fresh_rotation_refresh_v1.py, uses legacy default snapshot `/home/market-intelligence-research/fresh_rotation_top10_latest.json`. Its scanner writes a second default funnel evidence log under `/home/coin_screener_v4_0_0_rc1_1/research/...`. Even though the scan source and immutable trusted Python are pinned, those mutable output locations violate S8 candidate ownership and the systemd `ProtectHome=yes` sandbox. Pure BS / Fresh Rotation discovery are both required before further BS Generation→READY can be claimed; do not bootstrap a BS state root or start units while a known legacy output remains.
3. The existing candidate BS unit has `ConditionPathExists=/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER`. It is intentionally non-runnable via normal `systemctl start` prior to final authorized cutover. A later natural validation must use a separately reviewed bounded nonroot sandbox mechanism that does not create the PAPER cutover guard, stops its market broker and cannot run Signal Dev or Telegram.

**One source-only repair staged in Git:** under S8 opt-in, Fresh Rotation wrapper now strictly requires `SPOT_V4_S8_MUTABLE_RUNTIME_ROOT=/var/lib/bottrade-spot-s8/bs`, selects its snapshot at `bs/research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json` and its child scanner `--evidence-jsonl bs/research/spot_v4_fresh_rotation_funnel_evidence_v1/rejections.jsonl`, without touching any external MI runtime or legacy directories. Without S8 opt-in, both prior default paths and the unchanged scanner child arguments remain intact. No API rules, candidate strategy, signal logic, watermark, root runtime, units, broker, ledger, idempotency mapping or Binance LIVE order flow are changed. Test evidence **5/5 isolated PASS**: candidate exact paths, scanner arg routing, wrong BS root hard error, unchanged two legacy controls. This source repair is **not in already-published immutable 51f13**; a new versioned exact-Git-SHA immutable staging + safe unit repoint would be required before activation. The known native discovery CUTOVER_AT bootstrap remains another separate gated task. No broad suite/G1/G2/old market smoke rerun.

```text
S8_IDENTITY_STAGE=PASS_703_PUBLIC_IDS_703_MESSAGES
S8_IMMUTABLE_51F13_SOURCE=PASS_2825_OF_2825
S8_51F13_INERT_UNIT_REPOINT=PASS_ROOT_OPERATOR
S8_BS_NATIVE_CUTOVER_AT=ABSENT
S8_FRESH_ROTATION_NEW_OUTPUT_ROUTING=SOURCE_FIXED_NOT_RELEASED
S8_NATURAL_BS_TO_READY=NOT_RUN
S8_TELEGRAM_JOURNAL=NOT_READY
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```


## 2026-10-12 — S8 BS next immutable 1dfe release and nonroot marker transaction (source-only, inert)

Root operator previously reported PASS_S8_NEW_RELEASE_UNIT_POINTERS_INERT from SHA 548b29e...: both disabled BS/PAPER units now select existing immutable 51f13 code, 703/703 ID/message identity unchanged, three legacy timers active/enabled, no BE/LIVE change. Independent SentinelX readback corroborated; /var/lib/bottrade-spot-s8/bs and S8 BS READY do not yet exist.

Fresh Rotation snapshot/funnel evidence output relocation to candidate BS-only paths was merged at 1dfe2c311d9a24af351d9370028224529be1340f, but not yet installed as an immutable release. New operator helper scripts/ops/spot_v4_s8_1dfe_immutable_release_stage_v1.py derives directly from previously proven root stage helper, pinned BASE=51f13 (2825 old Git blobs), TARGET=1dfe (2830 new Git blobs), expected Fresh Rotation source SHA256=7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219. It validates old source root/mode/blob parity, extracts exact new Git archive, normalizes only new staging permissions, verifies all new blobs and exact changed source digest, copies trusted old root-owned venv, publishes only one new versioned /opt/bottrade-spot/releases/1dfe2c... directory and runs BS/PAPER import-only --help at the new release path. Fails closed on old unit pointer drift or any noninert unit; failure removes only its own new release.

Separate new scripts/ops/spot_v4_s8_bs_native_marker_inert_bootstrap_v1.py strictly validates new immutable Fresh Rotation hash, all legacy timers active, all 5 S8 candidates inactive/disabled, BS/PAPER still pointing at 51f13 (not yet repointed), no PAPER cutover approval marker, and BS root absent. It creates only new /var/lib/bottrade-spot-s8/bs root (spotv4bs owner, 0700) and new BS native CUTOVER_AT (0600) with actual current UTC time for no-prebootstrap admission. On partial failure it removes only the newly created BS marker/dir, without touching other state. This BS-native timestamp is NOT PAPER_NEW_EPOCH, NOT /etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER, and NOT permission to start BS/PAPER.

Validation: 7/7 release-stage tests, 7/7 BS bootstrap tests, and disposable exact 1dfe Git archive 2830/2830 blob SHA1 and mode QA PASS with root ownership simulated (UID994 QA cannot create root-owned release). No root stage, bootstrap, unit repoint, market broker, BS cycle, READY feed, PAPER activation, Telegram journal, exchange orders, or production service changes occurred. Prior G1/G2/market smoke/S7 accepted evidence reused. Next separate transaction after operator stage receipt: update BS-only disabled unit pointer and prove real BS→Generation→READY with restricted Unix public-data broker in an isolated sandbox; PAPER and Telegram stay off.

    S8_NEW_IMMUTABLE_1DFE = QA_2830_2830_PASS_ROOT_PENDING
    S8_NATIVE_BS_CUTOVER_AT = ROOT_PENDING
    S8_51F13_UNIT_POINTERS = PASS_ROOT
    S8_1DFE_UNIT_REPOINT = NOT_DONE
    S8_NATURAL_BS_READY = NOT_RUN
    S8_PAPER_CUTOVER = NO
    BE_LIVE_CHANGE = NO
