# Incident repair: Cloudflare Tunnel + Spot Web UI availability (2026-10-22)

**Scope:** VPS `vmi3305168`; existing `cloudflared-svpsa` connector and existing `fresh-rotation-web` Web presentation only. **Change class:** infrastructure/Web-only; no BS trading-source change, no strategy/qualification adjustment, no PAPER/BE/LIVE/order mutation. This is an **operations receipt/runbook**, not authorization to relax signal validity.

## Goal and evidence

**Goal:** reduce Tunnel disconnect/reconnect problems and prevent TCP `ECONNREFUSED` at `127.0.0.1:8877` during ordinary Web UI process restarts.

Before intervention, non-secret VPS evidence (journal and local Prometheus metrics) established:

- Tunnel `cloudflared 2026.8.2` manually pinned to HTTP/2. The log from 21–22 Oct had 402 `connection with edge closed` entries, 234 retry entries and 237 tunnel registration events. These are log-entry counts, not 402 distinct outages.
- `cloudflared` origin `connect: connection refused`: **168** log entries at **port 8791** (a different ingress route) and **12** at **port 8877** (Spot Web UI). Many entries duplicate one request into two log lines; do not count them as independent user failures. **Port 8791 is NOT repaired by this Web-only change** and remains a separate service-owner issue.
- `fresh-rotation-web` was deliberately stopped/started **34 times** over the observed two-day window; these were orderly restarts rather than a proven application crash. Several port-8877 connection refusals aligned with these restart windows.
- Root disk 67% and available RAM ~8.8 GiB; not evidence for storage/memory exhaustion.
- Cloudflare metrics before intervention included 4 active edge connections, 124–126 proxy-to-origin errors, 100 HTTP 503 responses during the connector lifetime. These are cumulative process counters; do not equate them with a single route without the full request context.
- `/health` may yield HTTP 503 **`DISCOVERY_PROVENANCE_INVALID`** when the application correctly rejects stale/invalid discovery provenance; this is a separate application safety signal. The UI main page `/` can still return HTTP 200. **Do not override the signal/data validity gate to make the health endpoint appear green.**

## Applied fixes and validation

### 1. Pin verified official `cloudflared 2026.10.3`

Official GitHub release **2026.10.3 (published 2026-10-21)** was obtained from the public `cloudflare/cloudflared` release asset `cloudflared-linux-amd64`, with SHA256 verified **before** replacing the executable:

```text
expected SHA256 = 053b80b0a23031a038fdbf3c073f59f82b8f1f152aa67971d7383ffafc0dbab0
installed path   = /usr/local/bin/cloudflared
binary rollback  = /usr/local/bin/cloudflared.rollback-20261022-2026.8.2
old version      = 2026.8.2
new version      = 2026.10.3
result           = PASS; readyConnections=4, cloudflared service active, Web / = 200
```

The existing `cloudflared-svpsa` service, token **file reference** and remote ingress remain unchanged; no credential content was read or logged. On a bounded service restart, four edge connections came back. The original binary is preserved for rollback.

### 2. Replace forced HTTP/2 with Cloudflare automatic protocol fallback

The existing tunnel systemd drop-in:

```text
/etc/systemd/system/cloudflared-svpsa.service.d/40-cloudflared-http2-pilot.conf
```

was changed **only** from `--protocol http2` to `--protocol auto`, preserving `--no-prechecks`, metrics endpoint `127.0.0.1:20241`, token-file reference and all ingress isolation settings. Original stored at:

```text
/etc/systemd/system/cloudflared-svpsa.service.d/.40-cloudflared-http2-pilot.conf.rollback-20261022
```

`systemd-analyze verify` passed; controlled reload/restart passed; subsequently logs showed four registered connections on **QUIC** (`protocol=quic`), and `/ready` returned `readyConnections:4`. Cloudflare explicitly documents `auto` as QUIC-first with HTTP/2 fallback. It does **not** prove underlying network/Cloudflare disruptions can never recur.

### 3. Preserve Web UI listening port during Uvicorn restart

Preflight using the **existing pinned Uvicorn Python environment** independently verified it can serve HTTP from an already-listening socket via `uvicorn --fd`: PASS.

Two **existing-service infrastructure files** were installed (not a new application, signal owner, job scheduler or decision engine):

```text
/etc/systemd/system/fresh-rotation-web.socket
/etc/systemd/system/fresh-rotation-web.service.d/zz-socket-activation-20261022.conf
```

- The socket is owned by systemd, `ListenStream=127.0.0.1:8877`, `Accept=no`, `Backlog=512`, enabled/active.
- The `fresh-rotation-web.service` preserves its existing environment, source, service ownership and other drop-ins. Only `ExecStart` is overridden to run the **same pinned Python/Uvicorn app** using `--fd 3` rather than independently binding `--host 127.0.0.1 --port 8877`.
- `systemd-analyze verify` PASS; service/socket active, `TriggeredBy=fresh-rotation-web.socket`; main Web UI page returned HTTP 200.
- A controlled `systemctl restart fresh-rotation-web` returned 0; concurrent local HTTP sampling recorded `{ "200": 8 }`, **zero observed `ECONNREFUSED`**. This is a short acceptance smoke test, **not proof of zero downtime for all future deploys**.
- Root-authored, SentinelX-readable receipt: `/mnt/spot/research/ops_audit_receipts/root/web_socket_20261022.txt`, SHA256 `8f1a647f5b782d3da9f28c3b7d033eb998b900231c0505d673dadc446e5f414d`.

**Important for future releases:** keep the matching `.socket` active and preserve `--fd 3` when updating the pinned Web Python venv. Do not overwrite the `zz-socket-activation` drop-in with an older direct `--port 8877` command; that would compete for the same listener. Web releases can restart `fresh-rotation-web.service` without stopping the socket.

## Post-change verification and limitations

At the immediate 22 Oct verification snapshot:

```text
cloudflared                    = 2026.10.3 / active / QUIC / readyConnections=4
Web presentation service      = active
fresh-rotation-web.socket     = active
127.0.0.1:8877                = listening, systemd + uvicorn FD ownership
GET http://127.0.0.1:8877/   = 200
Tunnel request_errors counter = 0 after connector restart (counter reset, NOT a long-term rate improvement)
Web /health                   = 200 at final snapshot; earlier 503 DISCOVERY_PROVENANCE_INVALID observed
trading/READY/BE/LIVE         = NOT CHANGED
```

**Remaining verification:** compare Tunnel `cloudflared_tunnel_request_errors`, edge retries/registration churn and Web user-facing errors across a natural 24h observation window; error counters reset on restart. Any recurring `port 8791` refusals require an independent review of that route's actual origin owner. A DNS/routing or Cloudflare account incident cannot be inferred from this host-only evidence.

## Rollback (operator controlled; Web-only or Tunnel-only)

**Web socket rollback** (use only if the new socket path fails; causes one short port transition):

```bash
sudo systemctl stop fresh-rotation-web.service
sudo systemctl disable --now fresh-rotation-web.socket
sudo rm -f /etc/systemd/system/fresh-rotation-web.service.d/zz-socket-activation-20261022.conf /etc/systemd/system/fresh-rotation-web.socket
sudo systemctl daemon-reload
sudo systemctl start fresh-rotation-web.service
curl -fsS http://127.0.0.1:8877/ >/dev/null
```

**Tunnel protocol-only rollback**: restore the root-owned backup file `.40-cloudflared-http2-pilot.conf.rollback-20261022` to `40-cloudflared-http2-pilot.conf` with original ownership/mode; `systemctl daemon-reload` and restart only `cloudflared-svpsa.service`. Verify its four live connections and Web root HTTP 200.

**Tunnel binary rollback** (only if the new release itself fails): copy the preserved versioned executable `/usr/local/bin/cloudflared.rollback-20261022-2026.8.2` atomically back to `/usr/local/bin/cloudflared`, restart only `cloudflared-svpsa`, and confirm `cloudflared --version`, `/ready`, origin and external reachability. Do not expose token/secret content or modify unrelated services.

References:
- [Cloudflare Tunnel troubleshooting](https://developers.cloudflare.com/tunnel/troubleshooting/)
- [Cloudflare Tunnel run parameters](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/run-parameters/)
- [systemd socket activation](https://www.freedesktop.org/software/systemd/man/latest/systemd.socket)
- [Bottrade Spot Change Control](../canonical/CHANGE_CONTROL.md)
