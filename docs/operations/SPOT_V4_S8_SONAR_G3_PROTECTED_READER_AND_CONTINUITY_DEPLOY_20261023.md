# S8 Sonar pre-child guard and Micro UID979 read-only handoff — production receipt, 2026-10-23

## Prior authoritative source and observed blockers

PR #1500 merged the Sonar S8 state-presence guard and truthful Web freshness; PR #1502 documented exact legacy 9-file backup/replay but did not deploy S8 production writers. Original live S8 BS from PR #1495 was at /opt/bottrade-spot/releases/390e770616bffb5bc086fefc703c8f75175c26d7 with its already proven CoinGecko Unix transport. Micro protected writer belongs to UID980; original PAPER process UID978 cannot change uid; the PAPER market UDS accepts UID978 only. UID979 BS did not have read/traverse rights for Micro state.

## Immutable runtime safety guard deployed

A complete exact copy of the active S8 BS release including pinned app and venv was staged at /opt/bottrade-spot/releases/31262d57403dc3b0c34b75dfceecbe7d5494fa63. Only the reviewed PR #1500 S8-only _run_unified_attention_sonar_sidecar state-presence guard function was overlaid; the resulting entire function was verified identical to PR #1500. Active old strategy-module SHA256 0f0d5669d2e06ed2c2bc71ff8b3411f86126b0474617b8efa4676154c16d7053; new SHA256 5acf8c8a5ac04f8b4771f557278a5f27c09c46cd2b5bdb74f6c51d160fe6580a. The release directory uses the PR #1500 merge SHA to identify the scoped patch; it is not a claim of full Git-main application byte parity.

Source tests: 12 focused PASS for PR #1500 Sonar continuity/documentation tests in the worktree, additional original PR #1500 broader QA 117 PASS. Real UID979 test with the staged pinned interpreter and exact trusted S8 code-root/SHA contract returned SKIP_S8_SONAR_STATE_NOT_RESTORED with history_reset=false; the child subprocess was mocked to raise if invoked, and was NOT called. No synthetic Binance requests or Sonar writes.

Original BS timer only was paused; a running BS cycle was allowed to finish naturally. At 2026-10-23T00:45:06Z an exact idle slot permitted installation of reversible /etc/systemd/system/spot-v4-unified-bs-v1.service.d/zz-s8-sonar-continuity-guard-20261023.conf. It updates only exact source app/venv provenance and ExecStart, leaving UID979, PrivateNetwork=yes, AF_UNIX, IPAddressDeny=all, existing Binance BS broker and CoinGecko USDT.D transport unchanged. BS timer restarted ACTIVE at 00:45:07Z. No forced kill/manual pipeline trigger. Natural S8 Stage receipt at 2026-10-23T00:51:13.910970Z showed PASS_RESEARCH_STAGE_RECEIPT_CYCLE, native_watch_checked=5, native_watch_appended=3, and all READY/PAPER/BE/LIVE mutation flags false. The service logged SKIP_S8_SONAR_STATE_NOT_RESTORED, proving that the original running S8 source now refuses an empty ledger bootstrap.

Rollback: during a later strictly bounded idle-only BS timer-pause, remove only named zz-s8-sonar-continuity-guard-20261023.conf, daemon-reload, verify the earlier 99-s8-usdtd-coingecko-uds-20261023.conf effective source and trusted venv, then restore BS timer. Both immutable releases retained; do not edit either release in place.

## Targeted protected Micro state ACL repair

State location: /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1, root:root mode 0770, with UID980 spotv4micro ACL and existing latest.json spotv4micro:spotv4micro mode 0660. Original ACL for exactly this directory and latest.json saved root-only under /var/backups/bottrade-spot-s8-micro-read-acl-20261023/original.acl with accompanying SHA256. No broad chmod or chown.

Added directory ACL u:spotv4bs:--x (traversal only), latest.json ACL u:spotv4bs:r-- (read-only), and directory default ACL u:spotv4bs:r-- for read inheritance when UID980 atomically replaces latest.json. Explicitly restored file ACL mask rw- so mode remains 0660 and no execute bit was added. Actual Linux tests: UID979 could read and parse protected latest but O_WRONLY raised PermissionError; UID980 retained original directory traverse and file read/write; UID978 PAPER read and write both returned PermissionError. No protected data bytes changed. Parent controlled root ownership remained unchanged. A later regression test of UID980 atomic file replacement ACL inheritance is still REQUIRED before declaring the Micro producer PASS.

ACL rollback if security acceptance fails: verify SHA256 of saved root-only ACL and run setfacl --restore=/var/backups/bottrade-spot-s8-micro-read-acl-20261023/original.acl. This restores only the named paths and not the historical payload bytes.

Micro latest evaluated_at is 2026-10-11T03:41:30.277768Z (about 11.9 days old at audit), decision_authority NONE. Its read permission is not evidence of a fresh source or permission to publish a Sonar cohort.

## Canonical history and remaining G3 production gates

Re-stream-hashed all nine legacy canonical files and all nine previously root-backed-up files against /var/backups/bottrade-spot-sonar-legacy-20261023-0725/backup_manifest.json: 9/9 current source and 9/9 backup SHA256 exact, 954,546,364 bytes per set. Previously documented forward registrations v1=74,081 and v2=40,561; isolated replay preserved both. However backup manifest explicitly says migration_authorized=false, single_writer_evidence=NO_ACTIVE_SONAR_WRITER_AT_PRECHECK_NOT_FROZEN. So no synced freeze, data migration, S8 canonical state directory creation, producer activation, forward-ledger reset, or Web source switch was performed. Sonar Web remains truthfully STALE.

Pending: (1) a reviewed fixed-action/root-owned on-demand UID978->UID980 Micro launch delegation preserving original PAPER cadence, without executing all PAPER as root; (2) peer-UID and fixed public-only market transport handoff for UID980 without signed/private endpoints or unapproved request budget; (3) fresh authentic Micro producer output and tests of atomic ACL inheritance; (4) writer-freeze plus hash/id/watermark-verified canonical Sonar cohort migration and accepted natural S8 cycles, then deliberate Web source switch. Do NOT bypass source freshness or copy historical bytes into canonical state on the basis of this presence guard alone.

Separate G1B Gate A complete actual same-IP senders/retries and Gate B global production REQUEST_WEIGHT governor remain HOLD. Binance official 2026 Spot REST docs: https://developers.binance.com/en/docs/products/spot/rest-api. Custom Signal is deferred behind S8 core.

Scoped final verdict: S8_SONAR_PRECHILD_GUARD=PRODUCTION_PASS; UID979_MICRO_PROTECTED_READ_ONLY=PASS; ORIGINAL_UID980_WRITE_PRESERVED=PASS; UID978_MICRO_READ_DENIED=PASS; HISTORICAL_9_FILE_BACKUP_SHA_MATCH=PASS; STAGE_PROTECTION=PASS; G3_ROOTLESS_MICRO_LAUNCH=HOLD; G3_UID980_PAPER_MARKET_UDS=HOLD; S8_CANONICAL_SONAR_HISTORY_MIGRATION=HOLD; WEB_SONAR_FRESHNESS=STALE_CORRECT; G1B_GATE_B=HOLD.
