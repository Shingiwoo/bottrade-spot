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
