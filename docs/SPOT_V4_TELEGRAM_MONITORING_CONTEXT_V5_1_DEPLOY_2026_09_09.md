# Spot V4 Telegram Monitoring Context V5.1 — Production Deployment Evidence

Deployment date: 2026-09-09
PR: #8
Merged deploy SHA: `150308a74907510326feceb9375d420dece092dc`
Runtime: `/home/coin_screener_v4_0_0_rc1_1`
Scope: Telegram presentation only

## Deployment result

`FINAL_STATUS=DEPLOYED_TARGETED_PASS`

The V5.1 helper deployed to production has exact Git blob parity:

- `telegram_monitoring_context_v5.py`: `6372e74085a41dc9ba93da4ecf01c250bd4bc0f6`
- inherited `telegram_presentation.py`: `ad3ad167c26a7e96390232329f5827b2054f400e`

## Production regression probe

The real COTI/USDT notification fixture was replayed directly against the production runtime.

Expected and observed after V5.1:

- detection price: `0.0177`
- latest price: `0.01862`
- displayed Move: `+5.20%` — PASS
- detection time: `08-09-2026 19:18 WIB`
- update time: `09-09-2026 20:03 WIB`
- displayed age: `1 hari 0 jam 45 menit` — PASS
- incomplete/future trigger at `09-09-2026 20:09 WIB`: suppressed — PASS
- fallback: `Struktur causal: BELUM TERSEDIA` — PASS
- complete causal trigger at or before snapshot: rendered — PASS
- adapter dynamically reports `SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_1` — PASS

## Safety invariants

- `READY_POLICY_CHANGE=NO`
- `STRATEGY_CHANGE=NO`
- `COHORT_RESET=NO`
- `LIVE_ORDER_CHANGE=NO`
- `CRON_CHANGE=NO`
- `SERVICE_RESTART=NO`

The global `APP_MANIFEST.sha256` was not regenerated. Ten pre-existing manifest mismatches remain an older runtime integrity debt and were not blessed by this presentation hotfix.

## Runtime evidence

Deployment receipt:

`/mnt/spot/ext/tmp/spot_v4_telegram_monitoring_context_v5_1_150308a.deploy.receipt.txt`

Rollback backup:

`/mnt/spot/backup/telegram_v5_1_20260909`
