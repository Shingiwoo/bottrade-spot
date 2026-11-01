# M37 Web — Sesi 2 lifecycle and graceful shutdown (1 November 2026)

## Scope and owner
**Status: DEPLOYED / CONTROLLED_RESTART_PASS / LONG_RUNNING_PRODUCTION_TIMEOUT_NOT_REPRODUCED.** Owner is M37 Web read-only service only. M21 immutable READY, M22 PAPER, M23 Telegram, BS producer, BE and LIVE were **not** modified. This follows the S1 canonical snapshot/cache acceptance in `WEB_S1_LIVE_DEPLOY_ACCEPTANCE_20261101.md` and preserves the opt-in private cache `ReadWritePaths` exception.

## Real historical incident evidence
Journald for `fresh-rotation-web.service` on **31 Oct 2026, VPS CET**:
- **01:30:17 → 01:31:47:** graceful stop waited for connections, then background tasks, finally `stop-sigterm timed out` after **90s**, `SIGKILL` PID 1895820, result=timeout.
- **01:42:48 → 01:44:18:** another 90s shutdown timeout, `SIGKILL` PID 1899886.
- **02:05:59 → 02:07:29:** another 90s timeout, `SIGKILL` PID 1908958.

Later Web restarts were already finishing normally, including 1 Nov 04:55 CET, so this is an **intermittent historical** issue rather than proof that every restart hangs. Root cause class is Uvicorn waiting on live connections/background tasks without an explicit graceful cap; a specific offending request was **not** identified. Do not infer that these waits were from a trading request.

## Runtime contract and fix
The active release at S2 preflight was `presentation/releases/web-paper-accounting-alloc-bb52090e-20261101`; no application source or symlink was changed. Web uses systemd socket activation with `fresh-rotation-web.socket` holding loopback 127.0.0.1:8877, `Type=simple`, `KillMode=control-group`, `TimeoutStopSec=90s`, `ProtectSystem=strict` and `ProtectHome=read-only`.

Added **one** systemd service drop-in:
`/etc/systemd/system/fresh-rotation-web.service.d/zzz-web-s2-graceful-20261101.conf`:

```ini
[Service]
ExecStart=
ExecStart=/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python -m uvicorn spot_v4_web.app:app --fd 3 --no-access-log --timeout-graceful-shutdown 45
```

Uvicorn 0.53.0 supports `--timeout-graceful-shutdown`. Setting it to **45 seconds** caps time spent draining in-flight connections/background tasks, while systemd's **90-second** stop timeout remains the independent kill backstop. Shutdown at the bound may cancel work in progress; deployment operators should avoid scheduling stop/restart during important manual intake. No application route, data source, trading gate, cache TTL or other writable path was changed.

Validation:
- `systemd-analyze verify fresh-rotation-web.service` PASS; effective `ExecStart` includes `--fd 3 --no-access-log --timeout-graceful-shutdown 45`.
- Synthetic isolated Uvicorn delayed HTTP request with **3-second** configured graceful limit stopped in **3.13 seconds** and exited via signal. This proves time bounding in the test, **not** successful completion of the interrupted request.
- First guarded production rollout local/public API canary returned HTTP200, but an additional postflight check failed; automatic rollback removed the S2 drop-in and restarted the prior Web configuration. Old worker was gone; no residual process or endpoint outage was observed after rollback.
- Second rollout used explicit per-gate evidence and PASSED: old Web PID 2604284 → new PID **2605111**, Web restart **~1 second**, socket/service active, real process argv includes the 45s flag, no stale old PID, `NRestarts=0`, and local/public `/health`, `/api/v3/live-root`, `/api/v2/market-movers/live` **all HTTP200**.
- No forced SIGKILL was required for the second production restart. The specific rare 90-second hang has **not** been recreated under real long-running production requests; continued observability is appropriate.

## Read-only verification
```bash
systemctl cat fresh-rotation-web.service
systemctl show fresh-rotation-web.service -p ExecStart -p TimeoutStopUSec -p KillMode -p MainPID -p NRestarts -p ActiveState
systemctl show fresh-rotation-web.socket -p ActiveState
journalctl -u fresh-rotation-web.service --since '2026-11-01 06:00' --no-pager
ss -lntp '( sport = :8877 )'
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8877/health
```

## Controlled rollback
If this drop-in triggers service start or lifecycle regressions, **only** remove `zzz-web-s2-graceful-20261101.conf`, run `systemctl daemon-reload`, restart `fresh-rotation-web.service`, then verify local and public health/live-root/movers; confirm the base socket and cache/security drop-ins remain intact. Do **not** remove `90-web-completed-snapshot-s1.conf`, weaken read-only sandbox controls or modify BS/PAPER/Telegram/BE/LIVE. A rollback restores the previous unlimited-Uvicorn-graceful-with-90s-systemd-backstop behavior, which has the original rare stop timeout risk.

## Acceptance boundaries
**S2 scoped change accepted** for CLI support, systemd verification, successful one-second production restart, preserved FD3 socket activation, absence of old worker and read-only endpoint parity. **Not** a claim of long-horizon zero shutdown timeouts or 24h stress-tested cancellation under concurrent user writes. Observe future stop durations and `stop-sigterm timed out` messages before changing the 45s/90s bounds.
