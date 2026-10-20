# Macro Daily production receipt — 20 October 2026

Feature: PR #1330 merged, SHA 0423e127fb72de5dfedfdd49407ed35dcceae65c.

The immutable active Web release is /home/coin_screener_v4_0_0_rc1_1/presentation/releases/macro-daily-0423e127-20261020. Previous Web release is releases/44e459b08ee1daf69878d58deb3bd1a8e67a7761. Exact previous path is saved in /home/spot-v4-hotfix-backups/macro-daily-web-previous-release-20261020.txt.

Producer: isolated Python at /home/coin_screener_v4_0_0_rc1_1/app/spot_v4_web/macro_daily.py, service runs as sentinelx under ProtectSystem=strict and only writes daily_scenarios.

The two systemd definitions in this PR match the installed service and timer on VPS. OnCalendar is 07:02 Asia/Jakarta for the closed BTC D1 candle at 07:00. First October 20 initial snapshot was accurately marked LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES, SHA256 b1fe210ba20d67d3dafdc0f44bf10a2707e2311cab84c341b7196ca305e2f2b0. Verified repeat service returned ALREADY_PUBLISHED.

After restart, /, /macro, /api/v3/macro-roadmap and four JS/CSS assets returned HTTP 200; API reported daily_today PUBLISHED, Macro PARTIAL, one of six official actual verified and no trade/READY/execution authority. 61 relevant Macro unit tests passed with JavaScript syntax checks. Some older tests expect obsolete cache literals or an invalid legacy M2 fixture and fail independently.

All weekly M1/M2/M7 original files and all trading/READY/PAPER/LIVE/BE services remain unchanged. No automatic market reaction or M7 reasoning was enabled. Post-event state waits for validated original M3/M7; official actual M2 never automatically rebases the morning daily path.

Rollback: atomically restore presentation/current symlink to previous release, restart fresh-rotation-web.service. Independently disable the new timer if needed. Do not delete immutable daily snapshots.
