# S8 P0.2 — Unified Attention Sonar orphan classification and quarantine recovery rehearsal

**Status:** READ-ONLY PRODUCTION EVIDENCE + SYNTHETIC REVERSIBLE QUARANTINE PASS / PRODUCTION QUARANTINE BLOCKED / S8 NO-GO
**Date:** 2026-10-11
**Change ID:** `SPOT_V4_S8_P02_UNIFIED_ATTENTION_SONAR_ORPHAN_RECOVERY_EVIDENCE`
**Owner:** existing Unified Attention Sonar BS observer and state writer. No new owner, scheduler or strategy.

## Source and defect inheritance

Verified latest Git main before work: `4bf1df0ae082639f60d2f303c784c2a002f4941e`. PR #1088 source repair had already merged in application source SHA `72266b1e6b727f6e64bc326bfe2d9cb8648421aa`. The root-installed, inactive trusted release remains `044de338988050e0f7628f5c7be5e564e1ae98b1`. **Do not patch that immutable release in place**. The active BS and Signal Dev timers still run legacy services, so exception cleanup from P0.1 is **not running in production**.

Legacy writer `scripts/spot_v4_unified_attention_sonar_v1.py` previously wrote `.<name>.json.<pid>.tmp` and `os.replace()` without exception cleanup. Python exception cleanup from P0.1 does not handle SIGKILL, OOM, filesystem power loss or previous accumulated orphan files.

## Production evidence (metadata only; no payload reads)

At 2026-10-11 08:44 UTC, a **read-only** directory metadata sample showed 201 temp files / 10,624,339,097 bytes (10.62 GB decimal), owned by UID0, no hard links, no matching currently living PID; age ranged approx 0.74 to 137.97 hours. There were also 9 non-temp files (~0.92 GB) including active snapshots and event ledgers; no changes allowed to them.

At 2026-10-11 08:48:17 UTC, new exact-match classifier `scripts/ops/spot_v4_s8_p02_sonar_orphan_observer_recovery_fixture_v1.py` performed **two metadata observations** with a short separation, giving:

- `file_count=201`; `temp_bytes=10624339097`.
- `metadata_stable_across_two_scans=true`; metadata fingerprint SHA256 `d8a80047efe5c204654ac28016b9d43f70780c73a8886935cc8f2224abca4c32` for that observed pre-latest-code version.
- `stale_candidates_over_24h=148`; `stale_candidate_bytes=7025971719` (~7.03 GB).
- `recent_or_unsafe=53`; these were NOT approved for moving.
- `spot-v4-unified-bs-v1.timer=active`, `spot-v4-canonical-signal-dev-paper-v1.timer=active`; `all_writers_frozen=false`, `live_fd_zero_attested=false`, `snapshot_atomic=false`, `cutover_authorized=false`.

The source classifier was subsequently hardened to fingerprint unexpected `.tmp` names too. The observed figures are a dated snapshot, **not a statement that files are still unmodified now**, nor an independent proof of all active writers or complete filesystem backup. The observation JSON receipt is stored privately on VPS at `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p02_sonar_orphan_observation_20261011.json`, SHA256 `6f89a5b6dd780e9581ebda2bcca48e62bc8f6a69f4453e180673b69875ba442e`. The receipt is *not* a content backup.

## Change — explicit production read-only, synthetic reversible recovery

Added `scripts/ops/spot_v4_s8_p02_sonar_orphan_observer_recovery_fixture_v1.py`:

1. By default and without CLI options, `main()` reads only metadata for the exact Unified Attention Sonar state root: `lstat`, UID, dev/inode, link count, mode, size, mtime/ctime and legacy basename matching `.(forward_state|forward_latest|forward_v2_state|forward_v2_latest).json.<pid>.tmp`. Unknown `.tmp` names are counted and fingerprinted but not eligible. Nothing reads snapshot or ledger contents. A second metadata scan detects changes.
2. `>=24h` and PID absence are *classification hints*, **not ownership or safety attestation**. Requiring UID0, a single regular-file link and exact legacy basename narrows candidate classification. A PID can be reused, writer can be elsewhere, and metadata stability is a momentary observation only.
3. The production invocation is always non-root, **always exits 4**, rejects any extra CLI arguments and has no branch that can move/delete production files. Root running the command is rejected (exit 40). Source is stdlib-only, so no external dependency network calls.
4. Reversible `fixture_quarantine()`/`fixture_restore()` functions are **strictly limited** to marked unprivileged `/tmp/spot_s8_p02_fixture_*` test roots with a `.S8_P02_SYNTHETIC_ONLY_DO_NOT_USE_PRODUCTION` marker. Their source/data are bounded to 8 MiB. Successful test fixture quarantine uses same-filesystem rename into a separate local `quarantine` directory and writes a SHA256-per-file recovery receipt. Fixture restore refuses tampering/collisions and restores exact bytes.
5. **No production quarantine function exists.** Do not reinterpret a synthetic recovery receipt as `rollback_restore_tested=true`.

## Local test and governance acceptance

New `tests/test_spot_v4_s8_p02_sonar_orphan_observer_recovery_fixture_v1.py` uses private fixtures to validate: precise legacy file matching; newer unknown temp preservation; minimum-age; unexpected owner; symlink/hardlink rejection; mutation fingerprint detection; successful quarantine/restore; restore collision; tampering; exception after rename rollback; missing fixture marker; production-root cannot be used as fixture; production observation never authorizes changes; root/extra CLI args rejected. No paid GitHub Actions.

Required local verification: exact commit pytest targeted, canonical governance `ops/governance/check_canonical_governance_v1` with genuine PR body, documentation sync with `CHANGELOG.md`, `git diff --check`. After merge verify merged SHA, source tests and untouched runtime. Write exact results in Git docs.

## Why production quarantine is still blocked

**Do not quarantine the 148 apparent stale files yet.** Two active timers and independent producer/writer coverage incomplete. No root-level open-file-descriptor inspection or whole-state freeze receipt exists. A user process PID disappearing and two stable stats do not prove that a temp can be relocated without affecting a writer. The operator must first map and freeze all writers (systemd, cron/sidecars), ensure the trusted immutable maintenance script and manifest, prove no open FDs and no directory modifications during isolation, preserve named receipt and inode/dev and content SHA, use a dedicated same-filesystem protected quarantine, then explicitly rehearse restore and producer recovery. Those are **not accomplished in this session**.

Future operator quarantine requires a *new reviewed root-only procedure* copied by root into a root-private path after exact Git SHA256 verification. Do **not** execute mutable UID994 scripts under sudo. No wipe, truncation, automated retention cleanup, symlink-following recursive move or state/ledger/dedup touch.

## Boundaries and next actions

- Existing state files `forward_state.json`, `forward_latest.json`, `forward_v2_state.json`, `forward_v2_latest.json`, `state.json`, `events.jsonl`, `pulse_events.jsonl`, Telegram `messages.json` and all other ledgers/dedup: **UNMODIFIED**.
- No service restart/reload/stop, no timer, owner UID980 ACL, entry strategy, READY/PAPER/BE/LIVE or S8 cutover mutation.
- **Next:** independent writer freeze / open-FD and lock provenance; review root-only quarantine+restore script and disk-space/receipt placement; then controlled production quarantine with receipt. Only after that reconcile missing roots, coordinated atomic snapshot and rollback, non-root broker isolation, and natural PAPER acceptance.
- `S8_CUTOVER=NO_GO`, `PRODUCTION_QUARANTINE=BLOCKED_PENDING_FREEZE`, `SNAPSHOT_IS_ATOMIC=false`, `ROLLBACK_RESTORE_TESTED=false`.

**Verdict: P0.2_METADATA_CLASSIFIER_DONE / SYNTHETIC_RECOVERY_QA_DONE / PRODUCTION_QUARANTINE_PENDING.**

## Postmerge acceptance — 2026-10-11 08:53 UTC

- PR [#1090](https://github.com/Shingiwoo/bottrade-spot/pull/1090) merged at application source SHA `b96f9c540d5c9aebbbb2d659bd7169a8aa3d63ca`; exact Git tree `b16c9fb97e1e6686dd52b65c9ceac69a58271e79`; 2752 tracked blobs.
- Before merge, extended targeted suites **484/484 PASS** on exact source branch. After merge, 40/40 combined Sonar/P0.1/P0.2 tests PASS from exact merged Git checkout.
- Exact merged source local governance with actual PR body **PASS**; documentation sync **PASS**; Git diff whitespace check **PASS**; ZERO_PAID_GITHUB_ACTIONS policy PASS. No hosted CI was invoked.
- Exact merged observer script SHA256 `579bddd170d1273465dc5bb40f2727f879790c575b0b77192cc72b1af1c05f74`. Running it unprivileged against production **read-only** exited **4** (intentional blocker) at 08:53:24 UTC.
- Final metadata receipt at `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p02_sonar_orphan_observation_postmerge_20261011.json`; SHA256 `9aabd7e89a2b5f55b07e2419263d6c3aef72120d97672cbc1641d0e25e1f52a0`.
- Final observation: **201 temp files, 10,624,339,097 bytes**, **148 stale candidates, 7,025,971,719 bytes**, **53 newer/unsafe**. Two snapshots had matching metadata fingerprint. Writer freeze FALSE; open FD zero NOT ATTESTED; production quarantine FALSE; cutover FALSE.
- **No production orphan file was moved, modified or deleted**. Existing legacy service/timers were not restarted or stopped. Existing installed trusted release `044de338988050e0f7628f5c7be5e564e1ae98b1` remains immutable and inert. The new source commit does NOT imply a new trusted installed release.

FINAL_STATUS=S8_P02_CLASSIFIER_AND_FIXTURE_RESTORE_PASS__PRODUCTION_QUARANTINE_BLOCKED__ROLLBACK_NOT_ATTESTED__CUTOVER_NO_GO
