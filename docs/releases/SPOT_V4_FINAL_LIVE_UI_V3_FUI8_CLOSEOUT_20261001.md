# Spot V4 Final Live UI V3 — FUI-8 Production Closeout

Date: 2026-10-01
Status: **DEPLOYED / PASS**
Deployment SHA: `39cef3323544bdf27e0e3023af4b9a620c19ebfc`

## Runtime identity

- Previous presentation: `4388badf404322f3072fd3e8878c0c29f17acc40`
- Current presentation: `39cef3323544bdf27e0e3023af4b9a620c19ebfc`
- Cutover UTC: `2026-10-01T04:21:34Z`
- Service: `fresh-rotation-web.service`
- Change class: presentation-only.

## Exact-SHA and parity

- Cutover script blob: `e422395f4fa027b1e93fd6f8659c6b4371c813d6`.
- Stage parity: 21/21 PASS.
- Release parity: 21/21 PASS.
- Runtime-source parity: PASS.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FINAL_LIVE_UI_V3_FUI8-39cef332-20261001T042134Z/deploy.receipt.txt`.
- Rollback: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FINAL_LIVE_UI_V3_FUI8-39cef332-20261001T042134Z/rollback.sh`.

## Acceptance

- `HTTP_FINAL_LIVE_UI_V3_ACCEPTANCE=PASS`.
- UI status FRESH.
- Compact root: 173,299 bytes.
- Rotation Candidates: 10; READY: 0; OPEN: 2.
- Cutover mover age: 703 ms; backend Binance connections: 1; browser Binance connections: 0.
- Independent warm audit: root p50 1.88 ms; compact root p50 11.89 ms; movers p50 9.79 ms; Candidate Detail p50 2.36 ms; warm mover age 93 ms.
- Service memory during independent audit: VmRSS 488260 kB; VmSize 910408 kB; Threads 10.

## Safety

- BS / READY / PAPER / Telegram / BE / LIVE-order / scheduler / gate changes: NONE.
- Unified BS restart: NO.
- Signal Dev restart: NO.
- `fresh-rotation-web.service` restart: YES.
- BE timers enabled after cutover: 0.
- Unified BS and canonical Signal Dev PAPER timers remain active.

## Final UI contract

- Root: Market Movers → Trade Decision Board + Rotation Candidates → Open PAPER Positions → Candidate Detail.
- Candidate Detail sections 01–04 are compact.
- Section 05 requires a current real READY/OPEN plan.
- Section 06 additionally requires valid entry / invalidation / target geometry.
- Deep actions: Show Detection Evidence / Show Full Structure / Show Extended Targets.
- `MAGNITUDE ROOM` remains distinct from `ACTIVE TARGET PATH`.
- Compact root remains presentation-only and excludes heavy signal history, observation monitoring, and Market Mover rank index.

## Regression

- Final focused regression before deployment: 150/150 PASS.
- Bash syntax, Node syntax, Python compile, diff check, detached exact-SHA validation: PASS.

## Observability limitation

SentinelX cannot read `journalctl` because the agent lacks journal-reading permissions. This did not block closeout: systemd reports `active/running`, `Result=success`, `ExecMainStatus=0`; release parity is 21/21; and independent HTTP/runtime checks passed.

## Deployment pin

This closeout document is intentionally a later docs-only commit. Do not redeploy solely to make production equal to the docs commit. Production remains pinned to exact immutable SHA `39cef3323544bdf27e0e3023af4b9a620c19ebfc` until a future intentional Git-first cutover.
