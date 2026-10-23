# S8 Sonar — UID980 Micro owner preflight deployed and verified

Date: 2026-10-23 around 09:24 WIB.
Source: PR #1510 merged at 6de6353b73e4254e7894d2998975977fe726a62d.
Scope: manual readonly preflight only; this does NOT authorize a real Micro producer or live shared-IP quota.

## Acceptance — Audit → Repair → Test → Deploy → Verify

| Gate | Status | Evidence |
| --- | --- | --- |
| Audit | PASS | S8 PAPER broker accepts UID978, BS UID979; no Micro UID980 socket or attested cross-process real-IP quota. |
| Repair | PASS | Source-pinned Micro UID980 release/state/socket readiness probe. No HTTP/client, child process, timer, state write, or trading authority. |
| Test | PASS | 122 related regression tests under UID994 nonroot. |
| Deploy | PASS | Root-owned, Git-archive immutable release under /opt/bottrade-spot/releases/6de6353b73e4254e7894d2998975977fe726a62d, with Python venv copied from the existing verified S8 runtime. Exactly one isolated systemd unit installed: spot-v4-micro-owner-preflight-s8.service. No timer/OnSuccess. |
| Verify | PASS for negative preflight | Unit ran as spotv4micro UID980, Result=success, ExecMainStatus=0, PrivateNetwork=yes, NoNewPrivileges=yes, AF_UNIX-only. Journald status HOLD_MICRO_BROKER_NOT_APPROVED, producer_admitted=false, global_ip_budget_attested=false, new_market_requests=0, state_mutations=0, trading_mutations=0. |
| Live Micro/Sonar | HOLD | No new market socket, no new producer data. |

## Source and production evidence

- Original BS runner remains at /opt/bottrade-spot/releases/31262d57403dc3b0c34b75dfceecbe7d5494fa63. BS/PAPER services and timers were not modified.
- Deployed Micro preflight file SHA256 a581505284fdf571c2d34675fb11c1e00445aed10dbcd37020f31499123dc165 matches exact Git source.
- Deployed delegated worker file SHA256 7b568eeb80ec6edd04a6453e9fa1c939c10201c01d2ee47f3ff15f9e43df4cad matches Git. Worker is not activated.
- Systemd unit is static/not enabled and ran one time manually. The actual journal receipt at 2026-10-23T02:24:45.130089+00:00 contains the expected HOLD, UID980 and zero mutations. Systemd exit 0 is preflight audit PASS, not Micro producer health.
- Protected Micro snapshot latest size 380927 and epoch mtime 1791690090; legacy Sonar latest size 273989 and epoch mtime 1792623103. Both unchanged by preflight.
- Market sockets BS and PAPER remain active, no Micro socket created. Web Sonar HTTP200 STALE, private Evidence unauthenticated HTTP401.
- Root-only mode 0600 rollback manifest at /opt/bottrade-spot/rollback/sonar-micro-owner-preflight-6de6353b73e4254e7894d2998975977fe726a62d/rollback_manifest.json includes hashes and the real journal receipt.

## Rollback and next independent repair

Rollback only the isolated unit (stop, remove it under change-control, then systemctl daemon-reload). No running service code, data, market quota or existing Web release pointer changed. Keep the immutable Git archive for audit until its own authorized cleanup.

Next milestone requires a reviewed real shared-IP governor across all senders (BS, PAPER, Micro and any same-IP tenants), dynamic REQUEST_WEIGHT, atomic cross-process reservation, real Binance X-MBX-USED-WEIGHT header reconciliation, safe 429/418 retry backoff and uncertain-send handling. Afterwards create a restricted UID980 UDS market-only broker, activate the staged worker with QA and preserve the 954546364-byte Sonar historical backup, 74081 forward-v1 and 40561 forward-v2 IDs, one canonical writer, and source watermark before publishing live.

Verdict: PREFLIGHT_RUNTIME_DEPLOY_PASS / MICRO_BROKER_HOLD / GLOBAL_IP_GOVERNOR_HOLD / SONAR_LIVE_HOLD.
