# L4 Pattern confirmation recency — signed Native WATCH Web read model (22 October 2026)

## Audit — current system defect, not a new trading strategy

The original UID979 S8 Unified BS signed Native Pattern WATCH 1.1 receipts contain verified 14-pattern geometric `CONFIRMED` states across 15m, 1h, 4h, 1d. The existing Web reader projected these under a single `CONFIRMED` status without distinguishing **when the confirmation candle actually closed**. Several real receipts showed a 1D pattern confirmation from roughly 95–119 days earlier, alongside much more recent 15m and 1h confirmations. This can mislead UI timing evaluation: historical *structure* != new *entry trigger*.

SOP-ANALISIS-CRYPTO v2.1 requires adaptive movement stage, lane-specific confirmation, anti-chase, and stale plan revalidation; its v2.2 addendum is an experimental SHADOW timing observation, not permission to replace canonical decision policy. Current Binance Spot public Kline/candlestick data includes a close time; source-level closed-bar and SHA256 checks are unchanged. **Do not retroactively treat old structural patterns as new BUY eligibility**.

## Scope of this repair

Only `spot_v4_web/native_watch_read_model.py` (existing, read-only Web observation consumer) changes. No alteration to Stage, Native WATCH receipt builder, source signatures, 14-pattern detectors, lane geometry, trading strategy, READY/PAPER/BE/LIVE, Telegram, timers, Binance endpoints, or service network access.

For every **signed, exact-current, source-verified** Pattern `CONFIRMED`, the reader now derives:
- `confirmation_age_closed_bars` = elapsed **source-timeframe closed candles** from signed pattern `confirmation_close_time` through signed timeframe `closed_bar_cutoff` (15m / 1h / 4h / 1d). No wall-clock shortcut; no future candle.
- `confirmation_timing_recency`: `RECENT_CLOSED_BARS` if age <= **6** bars; `HISTORICAL` otherwise. The 6-bar split is an explicit **reporting heuristic** to distinguish latest timing from legacy geometry, not a backtested entry rule.
- `confirmation_timing_by_timeframe` with counts of recent/historical BULLISH/BEARISH; `confirmation_recency_window_closed_bars=6`.

Original structural `pattern_status=CONFIRMED`, `patterns_by_timeframe`, and original receipt SHA256 are **not rewritten**. Web reader fails closed if a supposedly CONFIRMED pattern's confirmation timestamp is after its own closed-bar cutoff, even if the overall packet `evaluated_at` is later. Non-confirmed patterns retain prior projection without fabricated recency.

The metadata remains an *observation* under `native_watch_scope=EXACT_CURRENT_NATIVE_BS_WATCH_NOT_READY`, `canonical_ready=false`, and does not calculate target/invalid/entry levels. No claim of 4% profit or trading accuracy is made.

## Audit → Repair → Test → Deploy → Verify

- AUDIT: signed production Native WATCH receipts with valid SHA256; confirm 1D patterns old ~95–119 days are counted structurally, requiring a separate recency read model.
- REPAIR: read-only Web recency projection and future confirmation fail-close; source and Web reader's four-way current Generation owner gate unchanged.
- TEST: isolated UID0 owner-fixture Web regression including old 1.0/1.1 schema compatibility, 1D historical vs 15m recent, non-confirmed unchanged, and post-cutoff spoofed confirmation rejected. Initial relevant local QA **53 PASS**. Exact-branch and runtime production-venv checks are required before deploy.
- DEPLOY: approved immutable copy of current trusted Web presentation, updating only this reader; preserve original symlink and any environment drop-ins; restart only Web after preflight. No changes to existing BS writer or PAPER.
- VERIFY: Web `/health` remains HTTP200/FRESH and root UI HTTP200, exact current S8 evidence displays recent/historical fields without changing receipt content, and rollback is available. If the live source disappears/stales or Web fails, restore old presentation symlink and restart Web; do not use optimistic fallbacks.

The six-bar observation window requires forward study before any strategy/timing promotion. Continue the roadmap incrementally; no need to wait for the full 8 Movement Stages × 14 Patterns × 3 Lane roadmap to deploy a scoped Web quality fix.

## Production deployment and final verification receipt — PASS

- PR [#1471](https://github.com/Shingiwoo/bottrade-spot/pull/1471) merged into exact Git main `e616e75f081836fcb75a57da8ed9879f47333724`, containing only the read-only Web timing projection, focused tests and documentation. Documentation Sync and Canonical Governance PASS; **53 targeted tests PASS** under exact branch, with original 1.0/1.1 SHA/current-owner gates intact.
- Old served Web presentation: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-s8-canonical-native-eef9f2e8-20261022`, original reader SHA256 `be85dcf495682c7bd3a9b4b7be70f98ae347cb692c895b9132b6678ff6e2e164`.
- New immutable Web presentation: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/native-watch-confirm-recency-e616e75f-20261022`; **only** `spot_v4_web/native_watch_read_model.py` changed; exact merged Git source SHA256 `6a108b2a113d6fdf4dc725a9e7e33858cec8119dad90bc98c5e1ee012d6eddaf`. Other app/adapter files preserved byte-identically.
- Reader-first isolated real S8 signed input, using the current trusted Web Python, passed: **3 exact-current Native observations**, **2 recent confirmed patterns**, **11 historical confirmed patterns**, no READY authority. Import and Web `health()` returned FRESH.
- Current Web symlink atomically switched to new presentation; Web service was the **only** service restarted. `GET /health` HTTP200 FRESH and `GET /` HTTP200; original Web read-only flags preserved; BS/PAPER/Macro timers remain active, BE/LIVE/Telegram untouched.
- Independent **post-deployment live Web** call to current served `app._snapshot_cached()` returned UI FRESH, **3 native WATCH observations**, `confirmation_recency_window_closed_bars=6`, recent count **2**, historical count **11**, all `canonical_ready=false`. Verified the reader import resolves through the active new presentation symlink. This is end-to-end reader acceptance, not just staged source acceptance.
- Rollback: root-private `/opt/bottrade-spot/rollback/web-native-pattern-confirm-recency-e616e75f-20261022/rollback_manifest.json` contains old/new exact module SHA256 and presentation paths. Prior Web release was retained. A failed cutover would automatically restore original symlink and restart Web; **rollback not required** in this successful attempt.

**Final: Audit PASS → Repair PASS → Test 53 PASS → Deploy Web PASS → Verify real signed Web projection PASS.** Historical source geometry remains preserved; six closed-bar grouping is an *unvalidated observational timing heuristic* and must not be used to auto-promote READY. Continue Movement Stage × 14 Pattern × 3 Lane quality evaluation and forward entry timing in subsequent bounded sessions.
