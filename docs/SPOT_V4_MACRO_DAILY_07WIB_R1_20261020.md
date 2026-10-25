# Daily Macro BTC 07.00 WIB — Source-first, M1/M2/M7 read-only

Status: implementation R1. No effect on READY/PAPER/BE/LIVE, no trading orders.

## Architecture
- Weekly M1 remains frozen and remains the upstream macro roadmap.
- A separate daily producer reads **last fully closed** Binance Spot BTCUSDT 1D/4H/1H/15M candles as of 00:00 UTC (07.00 WIB). It rejects newer/open/stale/malformed bars.
- Daily baseline is a conditional BTC technical map using the **previous closed D1 high/low**, not a macro surprise signal and not an entry trigger.
- Emits date-addressed immutable `daily_scenarios/YYYY-MM-DD.json`; content SHA-256 and original weekly baseline ID bind the displayed data. Exclusive atomic hard-link publication means updates cannot silently rewrite a first publication.
- If scheduler starts late, captured_at is factual and capture_timing=`LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES`, never fake “published at 07:00.”
- Data not captured at that cutoff—DXY, yields, OI/funding/taker, exact consensus—are explicitly `UNAVAILABLE`; confidence `LOW`.
- Same verified M2 official actual already exposed by the original read model can be shown after release, but does not replace the frozen morning scenario. Without point-in-time validated M3 and official M7, `WAIT_MARKET_REACTION`. Only matching same-week verified original M7 `path_status` may be shown as a revision.
- Both `/macro` and Live Monitor modal read one `daily_today` object from the existing original `GET /api/v3/macro-roadmap`. No writes in GET; cache-busted JS/CSS and DOM `textContent` only.

## Schedule
- Daily planned timer 07:02 WIB, two minutes after Binance 1D close at 07:00, one-shot idempotent.
- Missed 07:02 execution may be reconstructed later from historical closed Binance candles, always labeled late.
- At 19:30 WIB Census M2 may become available; if not verified keep `WAIT_OFFICIAL`. After M2, status waits for market reaction and M7; no auto-rebase.

## Validation/rollback
- Unit tests cover pre-cutoff fail, stale and future bars, untrusted redirect, closed OHLC, same-day immutable snapshot, delayed capture, M2 post-event not mutating daily paths, M7 only when provided by existing trusted original read model.
- Producer installs separately from Unified BS trading. Web presentation only overlays Macro route/read model and selected static assets in a new immutable web release; rollback is restoring previous `presentation/current` symlink and restarting `fresh-rotation-web.service`.
- The systemd daily timer is separate and can be disabled without modifying M9A's 5-minute event scheduler.

Governance: SOURCE_ONLY / MACRO_DAILY_PRESENTATION / NO_TRADE_AUTHORITY.

## 2026-10-25 — Recovery of existing Macro Daily 07 WIB: production acceptance PASS

**Incident:** the existing `spot-v4-macro-daily-0700-v1.timer` did trigger at 2026-10-25 07:02 WIB, but its service failed `exit-code=1`; no `daily_scenarios/2026-10-25.json` existed. Logs show `ResearchBinanceRestHold: G1B_RESEARCH_BINANCE_DIRECT_HOLD`: the 24 Oct drop-in overrode PYTHONPATH to `/opt/bottrade-spot/releases/g1b-macro-three-owner-hold-4332fb18-20261024/app` and set `SPOT_V4_G1B_RESEARCH_BINANCE_REST=hold`. That effectively replaced the original Macro Daily V1 public Binance Spot candle fetcher with a held adapter. This is not a failure of the M4 Weekly Macro baseline, nor evidence that its independent snapshot must be rewritten.

**Fix (existing component only):** root-admin backed up and removed just `/etc/systemd/system/spot-v4-macro-daily-0700-v1.service.d/97-g1b-macro-independent-binance-rest-hold-20261024.conf`, then ran `systemctl daemon-reload` and `systemd-analyze verify`. The original, already-installed `/home/coin_screener_v4_0_0_rc1_1/app/spot_v4_web/macro_daily.py` resumed as source under the original systemd unit and `sentinelx` user, with the existing original, bounded four `GET /api/v3/klines` BTCUSDT 1d/4h/1h/15m public-candle requests. No new API endpoint, scheduler, source provider, writer, G1B governor, global egress interception, or cross-app dependency was added. Weekly M1, M2, M3, M7, Unified BS, Web, READY, PAPER, BE and LIVE were not modified.

**Validation:**
- Actual native module import contract PASS as original `sentinelx` identity; 10 targeted Macro Daily tests PASS, including fail-closed candles, immutable publication, delayed capture, and M2/M7 authority boundaries.
- One controlled service run at 2026-10-25T01:02:22Z completed `Result=success` / exit 0 at 01:02:24Z, publishing frozen `research/spot_v4_weekly_macro_context_v1/daily_scenarios/2026-10-25.json`.
- Immutable snapshot `date_wib=2026-10-25`, `cutoff_utc=2026-10-25T00:00:00Z`, `captured_at_utc=2026-10-25T01:02:22.989198Z`, `capture_timing=LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES`. Four source candle close_ms values all matched 1792886399999, from original Binance Spot public closed candles. `baseline_id=MW-2026-W43-PRE_RELEASE-OPERATOR-v2`; content_hash `3d1249f912ba81899c9d40533a522469a0091001b24d0c4c767efbddda0526da`. Source remains `PARTIAL_SOURCE` / `LOW`, `source_complete=false`, and all decision/READY/execution authority `NONE`.
- Existing Web `GET /api/v3/macro-roadmap` returned HTTP 200 with `daily_today.status=PUBLISHED`, matching day, hash, baseline and LATE capture; roadmap overall still `PARTIAL` due to other independently degraded modules.
- Idempotent second service start returned `ALREADY_PUBLISHED` with no file-byte or mtime change; hash immutability PASS.
- Original timer remained `active/enabled`, with next scheduled trigger 2026-10-26 at 07:02 WIB (service's next **natural** unattended run not yet verified). Unified BS timer, Canonical Signal Dev PAPER timer, and existing Web service all remained active. No G1B service or new relay was started.

**Rollback:** original drop-in and pre-state evidence are root-only at `/opt/bottrade-spot/rollback/macro-daily-restore-native-20261025`. If source fails later, restore just the backed-up named drop-in, `systemctl daemon-reload`, `systemd-analyze verify`, and inspect effective import/hold configuration. Never change the immutable 2026-10-25 file or rewrite historical M1 baseline. The rollback restores the prior HOLD and is **not** a repair to data-source coverage.

**Limits:** this single-issue closeout does not fix Wall Street/ETF Reaction timer inactivity, Farside `LATEST_FIFTEEN_INCOMPLETE`, old M3 reaction evidence or unverified W44 weekly publications. Natural 26 Oct 07:02 output should be checked separately. No claims of complete Macro freshness or trading readiness.
