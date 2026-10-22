# Web S8 reader-first recovery and Native WATCH 1.1 same-owner activation — 2026-10-22

**Scope**: actual deployed Web SOURCE_STALE repair and L4 FAST 15m Native 1.1 WATCH observational activation, not strategy or LIVE trading.

## Audit
- The old Web presentation `macro-etf-resilience-8aee3951-20261021` loaded canonical current sources from the original `/home/coin_screener_v4_0_0_rc1_1/research`, where Opportunity, READY/Ready-feed, PAPER, Refresh and external discovery timestamps were approximately 265–278 minutes stale. The Web service was active and `/` was 200 but `/health` was 503 `SOURCE_STALE`.
- Real current BS sources (owner UID979, private research tree) live under `/var/lib/bottrade-spot-s8/bs/research`. Real PAPER state (owner UID978) lives separately under `/var/lib/bottrade-spot-s8/paper`. Historical legacy files remain preserved. Legacy canonical ready feed contained 2,888 rows, whereas the new current S8 feed had two READY signals; current S8 PAPER status reported zero accepted PAPER signals. These separate epochs must not be concatenated, fabricated or silently converted to current.
- PR #1462 Native WATCH Web reader already supports signed 1.0 and 1.1 with exact source IDs, generation, SHA256 and no READY authority. The older live Web release did not. PR #1464 fixes a *canonical-only* S8 source split plus exact matching cache fingerprint while preserving other legacy Web routes.

## Repair/Test and immutable release
- Code: [PR #1462](https://github.com/Shingiwoo/bottrade-spot/pull/1462) and [PR #1464](https://github.com/Shingiwoo/bottrade-spot/pull/1464), all source changes in Git; PR #1464 merged Git SHA `eef9f2e86e5cc3ec534907a545f4d68d5c3ddd68`.
- S8-only canonical snapshot from existing production Web trusted Python virtualenv returned `ui.status=FRESH`, with Opportunity, READY and discovery all from current BS owner, PAPER from current separate PAPER owner. Existing legacy research root remains unchanged for other Web routes.
- The final three reviewed modules were placed in a separate immutable presentation candidate copied from the last live release, at `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-s8-canonical-native-eef9f2e8-20261022`. Their exact SHA256:
  - `spot_v4_web/app.py`: `3b96b6d9794b14a6023d85227c32c52aa2fd3a50c81c77190df28567e7967d22`
  - `spot_v4_web/adapter.py`: `197026ba471990ab5e52f7a1f15cc09204bac7f46e264750884e3ea3de27abdd`
  - `spot_v4_web/native_watch_read_model.py`: `be85dcf495682c7bd3a9b4b7be70f98ae347cb692c895b9132b6678ff6e2e164`.
- Focused tests: 54 PASS, documentation and canonical governance PASS. The exact candidate Web app `health()` function run with production trusted Web Python and read-only S8 flags returned `{'ok': True, 'status': 'FRESH', 'decision_authority': 'NONE'}`.

## Deploy
- Web first: original `presentation/current` symlink atomically switched to the immutable candidate. Read-only Web service drop-in `99-native-s8-canonical-readonly-20261022.conf` enables `BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY` and `SPOT_V4_WEB_NATIVE_S8_READ_ONLY=READ_ONLY`. Web-only service restart succeeded and `GET /health` returned HTTP 200/FRESH. `GET /` remained 200. Original Web release and rollback manifest retained at `/opt/bottrade-spot/rollback/web-s8-canonical-eef9f2e8-20261022`.
- BS second: original immutable Unified BS source release `72ff0ddb728c5bdd9ee07fa121781eccffc28755` (contains PR #1459 strict external FAST 15m attestation) remains the same. The existing BS producer drop-in has `Environment=SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN=WATCH_ONLY` added **only after Web accepted current S8 Native 1.1 read-only format**; configuration SHA256 after admission `5ce5c21586a24f61065ae3bf36b8a62946dd60d4eaabec1dd0feac8d988c4489`. Original WATCH-off config is backed up in existing `/opt/bottrade-spot/rollback/l4-fast15m-pr1459-release-72ff0ddb728c5bdd9ee07fa121781eccffc28755` directory.
- No manual Unified BS scanner start, no writer ownership change, no PAPER/Macro restart, no LIVE orders, no BE/Telegram changes or new timer.

## Verify / acceptance still required
- Stage flag effective in `systemctl show` applies to **next natural BS service process**; a current process may have begun before `daemon-reload`. Confirm the **new process** emits `UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR` `PASS`, persisted `stage_provenance_cycle_diagnostics.json` includes `native_watch_enabled=true`, and `native_watch_checked`/appended counts agree with stdout.
- A valid no-signal or no-Generation cycle may have zero Native WATCH receipts; that is not fabricated as positive evidence. Confirm Web remains FRESH and reads WATCH only when an exact current-generation signed receipt is genuinely present. If new owner stage fails, **restore WATCH_OFF** using saved drop-in and verify BS health.
- Watch-only is not canonical READY and does not establish entry timing profitability. Follow the roadmap 8 Stage × 14 Pattern × 3 Lane after these scoped deployment gates.

## Natural cycle acceptance — PASS 2026-10-22T03:46:08Z

The existing UID979 Unified BS Stage owner completed a natural cycle using the exact release and the pre-authorized read-only Web deployment. Independent VPS verification read both its actual systemd journal (last `UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR`) and the persisted `/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/stage_provenance_cycle_diagnostics.json`. They agree field-for-field on evaluation timestamp, `status=PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, `checked=5`, `native_watch_enabled=true`, `native_watch_checked=5`, `native_watch_appended=0`, and `native_watch_blocker_counts={CURRENT_GENERATION_MISSING:5}`. Parent sidecar reported `status=PASS`, returncode 0. The diagnostic writer and root are UID979, root mode0700; ready/paper/be/live mutation flags remained false, decision and execution authority NONE. The optional signed Native ledger is correctly absent because no candidate passed the existing current Generation gate; do not invent a positive Pattern or FAST 15m signal.

Post-verify 2026-10-22T03:48:58Z: production Web active with `/health` HTTP200, root HTTP200, exact immutable new Web presentation; both Web S8 read-only flags active. BS WATCH_ONLY effective in unchanged canonical BS owner; BS/PAPER/Macro timers active, storage housekeeping inactive, PAPER executable unchanged.

**Deployment verdict: PASS for Web reader-first repair and BS WATCH-only owner/cycle activation.** Forward validation of a real *nonzero* Native WATCH receipt and exact-current Web display remains **PENDING_SOURCE_ELIGIBILITY**, not a release failure and not READY authorization. Continue L3/L4/Entry Timing roadmap in separate bounded sessions. Historical legacy READY feed remains retained for historical evidence; never splice it into the new S8 current Web cohort.
