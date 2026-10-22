# L3 Native WATCH fair active-Generation cohort — VPS deployment receipt (2026-10-22)

## Audit / tested change

Live S8 UID979 canonical BS owner had 69 exact four-way Opportunity/Market Context/Phase3/Generation matches, of which 15 carried active signed `ACTIVE_RESEARCH` Generations. The previous Native WATCH five-row arbitrary deterministic slice could spend all five bounded HTF slots on inactive Generation despite 15 live elsewhere. Production diagnostic verified `native_watch_checked=5`, `native_watch_appended=0`, `CURRENT_GENERATION_MISSING=5`. This was a **sampling prioritization problem**; individual inactive rows were correctly blocked. Do not loosen Generation validation or count synthetic Pattern/READY receipts.

Git repair [PR #1467](https://github.com/Shingiwoo/bottrade-spot/pull/1467), merged as `aab7fe83e008083585316715104105d7198b1f0f`, uses exactly the original Stage owner and same five-HTF-candidate budget. With Native WATCH opted in, selects up to three current active signed Generation rows plus two rotating others (spare slots redistributed), preserving fair coverage; without WATCH uses identical previous deterministic rotation. All Stage, 15m, pattern, lane, READY/PAPER/BE/LIVE guards remain intact.

- 227 targeted tests PASS when run as root; 8 deprecation warnings.
- 53 existing/added source tests PASS when run as actual production `spotv4bs` UID 979.
- Documentation Sync and Canonical Governance PASS; no paid hosted Actions.
- Binance Spot public `GET /api/v3/klines` route and candle closure unchanged, no new network request type.
- Actual read-only call of **final immutable source module** against current live four-way owner snapshots selected **3 active + 2 other**, total five; previous non-WATCH selection remains separate. This is selection proof only, not a fabricated WATCH receipt.

## Deployed configuration and rollback

- Original immutable Unified BS release: `/opt/bottrade-spot/releases/72ff0ddb728c5bdd9ee07fa121781eccffc28755`.
- New immutable complete source+venv release: `/opt/bottrade-spot/releases/aab7fe83e008083585316715104105d7198b1f0f` (source SHA256 `3a6fd59d730cb07d316a29402c6e52a6fea3c2548a9cb991a9800a62e71892ed`).
- Existing unit `/etc/systemd/system/spot-v4-unified-bs-v1.service.d/90-r2-6ce-signal-producer.conf` seven old release references were replaced with exact new release; no change to original UID979 owner, S8 app-root, `WATCH_ONLY`, scheduler, PAPER, Macro or Web. Old unit SHA256 `5ce5c21586a24f61065ae3bf36b8a62946dd60d4eaabec1dd0feac8d988c4489`, new `0b4596d27ffe39f19107c912a3bbe83387221a6e3dc86862ac494e22b2cccd01`.
- Exact old unit and manifest are root-private at `/opt/bottrade-spot/rollback/l3-native-stage-bounded-generation-aab7fe83e008083585316715104105d7198b1f0f`.
- `systemctl daemon-reload` PASS; new effective unit resolves to new release. Timers BS/PAPER/Macro remain active and Web `/health` is 200. No manual service restart, extra scanner, order or Telegram action.

## Verification distinction

The BS service process already running during the configuration change started `2026-10-22T04:30:14Z` from **old** `72ff0ddb` release. `systemctl show WorkingDirectory` reflecting the newly configured release **does not prove actual running executable switched**. For a full PASS, require a *subsequent natural process* that actually runs new exact source, reaches `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, and compare journal with UID979 persisted `stage_provenance_cycle_diagnostics.json`. The sample should include up to 3 genuinely signed active Generation rows, bounded total checked <=5; if missing upstream source or unconfirmed candles, report blockers honestly, do not make up a receipt.

**Verify pending until new natural cycle observed.** If new-cycle service fails, restore root-private original unit, run daemon-reload, verify health; preserve Web/PAPER services and prior source release. This is specific L3 acceptance, not whole roadmap completion.

## Final acceptance — exact new executable natural cycle PASS (2026-10-22T04:41:31Z)

The previous BS service actually ran old `72ff0ddb` until the scan completed. The next normal systemd timer-owned BS service process started `2026-10-22T04:40:35Z` (PID 1156457); the live `/proc/<pid>/cmdline` explicitly referenced the **new** immutable `aab7fe83e008083585316715104105d7198b1f0f` executable and original `--app-root /var/lib/bottrade-spot-s8/bs`. No manual restart or extra scanner occurred.

- Real `UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR` journal: `status=PASS`, `returncode=0`, with nested Stage `status=PASS_RESEARCH_STAGE_RECEIPT_CYCLE`.
- Owner UID979 persisted `stage_provenance_cycle_diagnostics.json`: `evaluated_at=2026-10-22T04:41:31.009772+00:00`, `checked=5`, `native_watch_enabled=true`, `native_watch_checked=5`, `native_watch_appended=3`, `native_watch_blocker_counts={CURRENT_GENERATION_MISSING:2}`. Every shared checked/clock/blocker field matched the journal value **exactly**.
- Production `native_pattern_lane_watch_receipts.jsonl` exists, UID979, normal owner private root mode0700. All **three newly written receipts** validated with independent canonical JSON SHA256 recalculation; `model=SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1`, schema 1.1.0, `PASS_NATIVE_PATTERN_LANE_WATCH_ONLY`, three distinct FAST/MEDIUM/SWING lanes, four evidence timeframes `15m,1h,4h,1d`. Each declares decision/execution authority NONE, `canonical_ready_authorized=false`, `ready/paper/telegram/be/live_order` mutations all false.
- The currently deployed read-only Web reader (unchanged from previous PR #1464) returned `ui.status=FRESH` and `candidate_reconciliation.native_watch_observations=3` from **current S8 exact owner input**. The public internal health endpoint `GET /health` remained HTTP200. This is an actual Web projection of the exact three WATCH observations, not just a signed file on disk.
- Two remaining sampled rows correctly recorded `CURRENT_GENERATION_MISSING`. No synthetic Generation was created and those rows remain ineligible. Unrelated Web/PAPER/Macro units/timers were not changed; original BS unit rollback retained.

**Release verdict**: Audit PASS → Repair PASS → Test **227 PASS** (plus 53 tests as production UID979) → Deploy PASS → **Verify PASS, including new natural BS process, signed nonzero ledger receipts, and Web current-generation consumption**. Follow the L3/L4/14 Pattern/3 Lane entry-timing roadmap next, separately validating pattern *accuracy and forward performance*; signed WATCH signals are **not READY**.
