# Sonar — S8 historical-replay acceptance and Web source freshness rollout

Date: 2026-10-23 WIB. Owner: existing Attention Sonar.
Source merged: PR #1500, SHA 31262d57403dc3b0c34b75dfceecbe7d5494fa63.

## Web presentation rollout — PASS

- Before rollout, the active BTC-inclusive Web release was /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-sonar-btc-rolling-reference-84b96c1b-20261023. It had an obsolete hardcoded ui.status=FRESH, even though Sonar latest evaluated_at remained 2026-10-22 05:51 WIB.
- Compared against exact merged Git source before deployment. All non-Sonar functional code was byte-equivalent; the only unrelated difference was an existing BTC WebSocket comment. All actual BTC price extraction and source logic was preserved.
- New immutable active Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/sonar-source-freshness-31262d57-20261023. Exactly one file changed versus the previous release: spot_v4_web/app.py.
- app.py exact Git source SHA256: db447f616c9a5d489376c8ffab62f05b2b818862ffef723eaec54d0a06d92457.
- Atomic presentation/current cutover and restart **fresh-rotation-web.service only**. Unit active; GET /health, /sonar, /api/v2/sonar all HTTP200. Sonar API returned ui.status=STALE, source_age_seconds=91,943, summary.total=100; FAST projection remains 5 items (5 STALE, 0 review-ready); private /api/v2/research/evidence still HTTP401 without login.
- Root-only rollback manifest: /opt/bottrade-spot/rollback/web-sonar-source-freshness-31262d57-20261023/rollback_manifest.json. Original immutable release retained. No strategy, PAPER, READY, BE, LIVE, Telegram, BTC or USDT.D logic changes.

## Root-only historical backup — PASS

- Source (untouched): /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1/
- Backup (root 0700, files 0600): /var/backups/bottrade-spot-sonar-legacy-20261023-0725/
- Exactly nine canonical files, **954,546,364 bytes**, copied; **all nine source and backup SHA-256 hashes matched**. Root-only backup_manifest.json has per-file hashes/byte counts. Orphan .tmp files from larger ~3.1 GB legacy directory were not included or removed.
- Existing last-seen legacy forward v1=74,081 registrations, v2=40,561 registrations and 9,960 unique opportunities.
- A no-active-Sonar-writer snapshot at precheck is **not** a frozen-scheduler or transactional multi-producer checkpoint. The backup remains rollback evidence, not authorization to publish a different canonical state.

## Isolated replay — PASS, production unchanged

- Root-only replay workspace: /var/backups/bottrade-spot-sonar-replay-20261023-0728/
- Input: copies of historical state.json / forward_state.json / forward_v2_state.json and the then-current S8 Unified Opportunity latest.json. Explicitly disabled independent leader shadow; did not pass protected Micro, market credentials or market-fetch flags. The Sonar script was run from the reviewed PR source against an isolated output root only; no production mutable path was written.
- Result: exit 0, **18.74 s** elapsed, max RSS 1,716,172 KB.
- Forward v1 registrations **74,081 -> 74,081**, v2 **40,561 -> 40,561**, original pulse activation watermark preserved; micro_sonar_source_available=false was truthfully emitted. No fake new pulse was reported. All backup file hashes still matched their manifest after rehearsal.
- The 18.74 s sample is below the existing 45-second Sonar subprocess limit, but does not prove every future loaded market cycle fits 45 s or that the G3 protected Micro boundary can be bypassed.
- Focused source QA before release: 117/117 PASS (S8 continuity guard, Web freshness, historical performance/atomicity, auth and sidecar tests).
- **No production S8 BS immutable release was changed, activated, restarted or patched in place**. PR #1500's S8 state-presence guard exists in Git main, not the currently executing root-owned BS release.

## Still blocked — do not shortcut

1. Existing Micro Sidecar in UID978 PAPER process returns SKIP_S8_MICRO_PARENT_NOT_ROOT. Rootless PAPER cannot drop credentials into UID980. Never run whole PAPER as root.
2. UID980 Micro lacks traversal/connect authorization for PAPER broker socket, while UID979 BS cannot read protected UID980 Micro state. Any targeted access change must be explicitly reviewed and root-attested; no blanket chmod, new network route, user password, arbitrary broker bypass or second timer.
3. Protected Micro data remains stale; before enabling an S8 writer, validate a single canonical producer, source freshness, root-controlled provenance, state cohort continuity and natural-cycle success.
4. Web currently serves truthful **STALE historical Sonar**; must not claim live restored. After the trusted owner/handoff is corrected and single-writer release is deployed, migrate history from the verified backup with full state/ID/watermark QA, then verify multi-cycle PASS and intentionally switch the Web read root.

**Verdict: WEB_FRESHNESS_PASS / HISTORY_BACKUP_PASS / ISOLATED_REPLAY_PASS / REAL_S8_MICRO_AND_SONAR_PRODUCER_HOLD.**
