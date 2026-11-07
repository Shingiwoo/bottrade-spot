# BOTTRADE-SPOT — Post-Ubuntu-Update Service Audit & SentinelX Agent Maintenance (7 Nov 2026)

**Type:** Documentation-only operational receipt; read-only service audit after the operator's Ubuntu package upgrade.  
**Source baseline:** Git main `8953fc4a9c17ebec6e4cf683fda95afe1a53adfb` (PR #1878).  
**Host:** `vmi3305168` / `control-plane`.  
**Authority:** This receipt does not change M01–M40 canonical owners, trading decisions, services, timers, executable releases, or BE/LIVE isolation. It does not supersede `docs/ARCHITECTURE.md` or canonical sector contracts.

## Completed maintenance

- SentinelX official remote agent update, verified `0.23.28 -> 0.23.59` with `operation=agent_update; result=updated; stage=verify`. A subsequent ping and capabilities check both reported `0.23.59`.
- The operator had already installed Ubuntu upgrades. During this audit `uname -r=7.0.0-38-generic`, `/boot/vmlinuz-7.0.0-43-generic` was present, and `/var/run/reboot-required` existed. **No reboot was executed:** loading the new kernel remains an explicit controlled-maintenance decision.
- Root filesystem sampled `387G total / 185G used / 203G available / 48% used`.
- VPS source checkout `/home/bottrade-spot-sync` was **clean, detached** at the baseline `8953fc4...`; this checkout is not the effective immutable executable release.

## Canonical operational service inspection

- All **15 enabled `spot-v4-*.timer`** were observed **active**, including `spot-v4-unified-bs-v1.timer`, `spot-v4-canonical-signal-dev-paper-v1.timer`, `spot-v4-storage-housekeeping.timer`, Macro, capital-rotation rolling-health and ancillary existing timers.
- `spot-v4-unified-bs-v1.service` last execution: 7 Nov 2026 **10:20:03–10:23:00 CET**, `Result=success / ExecMainStatus=0`. Its `inactive/dead` state between timer triggers is normal for a oneshot service.
- `spot-v4-canonical-signal-dev-paper-v1.service` last execution: **10:23:54–10:24:04 CET**, `Result=success / ExecMainStatus=0`; also a timer-driven oneshot.
- `fresh-rotation-web.service`, restricted Spot public-market broker(s), restricted S8 Telegram notifier and CoinGecko transport were **active/running**. The Web `/health`, `/api/v3/live-root` and `/api/v3/macro-roadmap` returned **HTTP 200**. At the sample Web status was **UPDATING** (not independently claimed FRESH); `live-root` cumulative READY count was **506** (not live orders). Macro roadmap was **PARTIAL** with `decision_authority=NONE` and `execution_effect=NONE`.
- Existing daily Macro and M9E official-event oneshots had `Result=success / ExecMainStatus=0`. This is **not** evidence that all external macro sources are complete.
- **No enabled canonical BS/PAPER timer required start/enable/restart**. Intentional disabled historical services/timers and BE/LIVE were left untouched.

## Failed-unit differentiation (do not blindly restart)

1. `spot-v4-fred-daily-v1.service` was failed with `ExecMainStatus=2`, latest 7 Nov **06:18:33–06:18:34 CET**. Its **timer remained enabled/active** and scheduled the next attempt. Journal from **4–7 Nov** repeatedly showed `WAIT_SOURCE` with four FRED `HTTP 400` series responses: `DCOILWTICO`, `DGS10`, `DGS2`, `DTWEXBGS`. This is an **isolated evidence-only external-source failure predating the Ubuntu upgrade**, not an inactive timer. The exact upstream API rejection reason has **not** been established. No secrets were read, and no manual retry, reset-failed, or untested policy/code change was performed.
2. `systemd-networkd-wait-online.service` was failed, but its last failed execution was dated **24 Oct 2026**, prior to this OS upgrade. This audit saw running public-market transport and Web HTTP 200; the historical failure is **not** attributed to the current update.

## Actions and remaining work

**Completed:** SentinelX agent updated and verified; enabled BS timers audited; canonical producer/PAPER last-result checks, public broker/Telegram/Web basic health and source-checkout preflight.  
**Not required / intentionally not done:** restarting healthy oneshots, enabling disabled legacy/MI/BE timers, reloading trading policy, Telegram resend, modifying permissions or rebooting.  
**Open:**
- Kernel `7.0.0-43-generic` installed but **not loaded**; schedule an explicitly authorized controlled reboot and perform a fresh post-reboot systemd/HTTP/BS→PAPER check.
- FRED `HTTP 400` `WAIT_SOURCE` needs an existing-owner, source/API-contract-specific diagnostic; do **not** treat it as reboot damage or claim source COMPLETE.
- Existing W45 Macro source completeness, Web exact blob provenance, S8 natural compact proof, Capital Rotation stale UI, S4 timer hard-freeze reconciliation and authenticated Performance browser checks remain governed by their original owner/runbooks.

**Verdict:** `SENTINELX_UPDATE=PASS`; `CANONICAL_BS_TIMERS_ACTIVE=PASS`; `LAST_BS_PAPER_EXECUTIONS=PASS`; `NONCRITICAL_FRED_SOURCE=FAILED`; `REBOOT_PENDING=YES`; `TRADING_RUNTIME_MUTATION=NONE`; `BE_LIVE_CHANGE=NONE`. This is not a new full trading-release acceptance or profitability proof.
