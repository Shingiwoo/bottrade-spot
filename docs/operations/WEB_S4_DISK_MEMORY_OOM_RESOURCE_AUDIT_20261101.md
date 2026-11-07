# M37 Web S4 — Audit disk, memory, OOM, resource guard (1 Nov 2026)

## CURRENT OPERATIONS RECEIPT — 7 Nov 2026 ~20:00 WIB: EXISTING S4 TIMER RESTORED (PASS)

**Verdict:** `INCIDENT_EXCEPTION_APPROVED / EXISTING_TIMER_RESTORED_VERIFIED / CANONICAL_RUNTIME_UNCHANGED`. Operator explicitly clarified on 7 November that hard freeze 24 October should not suppress a narrowly justified solution to a real incident. This is now codified as a **bounded incident addendum** in `docs/canonical/CHANGE_CONTROL.md`; it is not a general new-timer permission. The existing S4 timer was introduced by PR #1855 on 1 Nov and monitored the Oct/Nov disk ~93% / Web memory / USDT.D OOM risks. It is journal-only and does not clean storage, trade or restart services.

**Historical temporary disable and resolution:** At ~19:50 WIB, a too-literal hard-freeze reading caused `systemctl disable --now spot-v4-web-s4-resource-guard.timer` (inactive/disabled). After the operator explicitly reviewed the operational impact and approved restoration, at **13:00:42 CET / 19:00:42 WIB** on 7 Nov 2026 the **same installed timer** was re-enabled (`systemctl enable --now spot-v4-web-s4-resource-guard.timer`) and its existing oneshot invoked once for a read-only receipt (`systemctl start spot-v4-web-s4-resource-guard.service`). Timer `active/waiting/enabled`; oneshot `inactive/dead, Result=success, ExecMainStatus=0` after completion. No files were installed or modified. The earlier disable receipt is history, not current desired state.

**Source/provenance:** The running script `/usr/local/libexec/spot-v4-web-resource-guard-s4.py` and installed `.service`/`.timer` were byte-equal to the Git tracked code at baseline `6a2ff8b1346edc9f6713e44b1faf346d60ba8c20`; SHA256 `2260c95113cdf9112a380988edfe2428badc2d2ce0c39f3886d803132aa0dcf9`, `a259d10f419b01b9bddc13756ecca6c5954d869ceac104916f9f8231c0d5179c`, `00314b3b2e3c0b916a6db9f2fefb431b4737d5087e06975fb0658dbc04efed6d` respectively. Run-as user remains `nobody:nogroup`, with `ProtectSystem=strict`, `PrivateNetwork=yes`, `NoNewPrivileges=yes`. No secret access.

**Real probe receipt:** The first manual read-only post-restore JSON at 19:00:42 WIB emitted `SPOT_V4_WEB_S4_RESOURCE_GUARD_V1`, `status=WARN`, `findings=[WEB_MEMORY_HIGH]`, `read_only=true`; Web cgroup memory `2091462656` bytes (~1.95 GiB); USDTD transport `31399936 / 134217728` bytes, `oom_kill_count=0`; disk `47.68%` by statvfs, around 203 GB available by df. These are warnings, **not proof that memory risks are fixed**; earlier journal has `WEB_MEMORY_CRITICAL`. systemd warns `Special user nobody configured, this is not safe!`, unresolved as separate existing-owner hardening follow-up.

**Dependency/non-duplication:** `spot-v4-storage-housekeeping.timer` remains the sole existing *cleanup/retention scheduler*: enabled/active, most recent observed `Result=success, ExecMainStatus=0` at 12:44:11 CET, with `target_free_shortfall_bytes_after=0`. S4 **only observes** disk and two cgroup metrics; it neither invokes nor replaces housekeeping. `spot-v4-capital-rotation-rolling-health-v1.timer` owns a different data-quality check. Web PID `1168` and S8 dedicated USDT.D transport PID `1174` remained unchanged, BS/PAPER/Macro/storage timers remained active; no trading logic, READY/PAPER ledger, notifier, BE/LIVE, data cleanup or system restart changed.

**Closure:** `S4_TIMER_GOVERNANCE=RESOLVED_APPROVED_INCIDENT_EXCEPTION`, `S4_RUNTIME=RESTORED_VERIFIED`, `HOUSEKEEPING_SEPARATE_AND_ACTIVE=PASS`. Continue to treat the logged memory warning and `nobody` systemd advisory as separately open observations, without creating new monitoring systems.

## Scope
S4 is a read-only resource audit of the shared VPS and a small journal-only monitor. It does not change M21 READY, BS producer, M22 PAPER, Telegram, BE/LIVE, Web routes, S1/S2/S3 Web behavior, Binance APIs or trading policies. No disk cleanup or memory-limit change is authorized here.

## Verified inventory, 1 Nov 2026 ~08:34–08:41 CET
- /dev/sda1 ext4 root: 387 GiB capacity, 359 GiB used, 29 GiB available, 93% by df (92.77% by statvfs). Inodes 11% used.
- Host memory 11 GiB, 8.8 GiB available, swap zero; no sustained memory PSI in the instant sample.
- Web service: active, NRestarts=0, memory current 479,301,632 bytes (~457 MiB), peak 512,614,400 (~489 MiB), no finite MemoryMax, current cgroup oom_kill=0; main three HTTP endpoints 200.
- Dedicated spot-v4-s8-usdtd-coingecko-egress-v1.service: 128 MiB cgroup MemoryMax, 103–104 MB current (~77% cap), NRestarts=7. Four kernel cgroup OOM kills on 28,29,30,31 Oct, not the Web and not host-wide memory exhaustion. Its current cgroup OOM counters reset at restart; historical journal evidence persists. Dedicated Unix SO_PEERCRED/UID transport boundary must not be weakened.
- Major root directories: /home 150 GiB, /var 101 GiB, /mnt 49 GiB, /root 22 GiB, /srv 20 GiB, /opt 17 GiB. Specific data: /var/lib/bottrade-spot-s8/bs 84 GiB; /home/coin_screener_v4_0_0_rc1_1/discovery 47 GiB; adjacent research 29 GiB; /root/.spot-s8-p012b 21 GiB. /mnt uses same root filesystem, not extra storage capacity.
- Web release files only about 1.3 GiB in 232 immutable release folders; private Web cache about 3.7 MiB. Deleting Web rollback files is not a material solution. Journald ~1 GiB; logrotate timer active. Docker socket was absent so Docker prune is not justified.
- No evidence-based safe deletion target was approved. No data or backups have been deleted, pruned, compacted, migrated or compressed during S4.

## Read-only resource monitor
Script: scripts/ops/spot_v4_web_resource_guard_s4.py
- Reads statvfs root disk occupancy; systemd cgroup memory.current, memory.peak, memory.max and memory.events for Web and dedicated CoinGecko egress; prints one structured JSON journal event.
- Disk warn >=90%, critical >=95%; bounded-cgroup memory warn >=75%, critical >=95%. If Web has no cgroup memory limit, warn >=1 GiB, critical >=2 GiB. Current oom_kill>0 is critical; missing memory evidence is explicitly WARN, not zero.
- Monitor never calls network APIs, modifies files/retention, changes memory limit, restarts a producer or sends Telegram notifications. WARN/CRITICAL are journal statuses, not direct user alerts.
- Runs as nobody:nogroup in oneshot systemd service with ProtectSystem=strict, ProtectHome=yes, PrivateNetwork, zero capabilities, MemoryMax=96M and TasksMax=16. Separate timer fires after boot and then every ~15 minutes, with <=30s randomized delay.
- Repository units: deploy/systemd/spot-v4-web-s4-resource-guard.service and .timer; installed script planned at /usr/local/libexec/spot-v4-web-resource-guard-s4.py. No permissions or config changes to S1/S2/S3 production Web.
- Initial five unit tests passed, including thresholds, absent cgroup, simulated OOM, and CLI JSON. Direct probe as nobody returned WARN findings DISK_HIGH and USDTD_TRANSPORT_CGROUP_MEMORY_HIGH.
- Production timer activation: PENDING at source-document creation. Confirm actual journal output and next activation before claiming deployed.

## Operator inspection and rollback
Review: systemctl status spot-v4-web-s4-resource-guard.timer; journalctl -u spot-v4-web-s4-resource-guard.service -n 10 --no-pager; df -hT /; systemctl show fresh-rotation-web.service -p MemoryCurrent -p MemoryPeak -p NRestarts; systemctl show spot-v4-s8-usdtd-coingecko-egress-v1.service -p MemoryMax -p MemoryCurrent -p NRestarts.

Rollback S4 only: disable/stop spot-v4-web-s4-resource-guard.timer, remove its timer/service and installed script only after verifying no other consumers, daemon-reload. Do not remove existing S1/S2 Web drop-ins, S8, PAPER, or execution components.

## Open risks and next authorized work
1. Disk pressure at 93% is NOT solved by monitoring. A separate retention and owner audit must examine canonical/BS generations (84 GiB), discovery (47 GiB), research (29 GiB), /mnt and root backup (~21 GiB); require full backups, restore evidence and owner-specific retention before any deletion.
2. Daily CoinGecko transport OOM should be profiled for memory growth and authenticated socket boundaries; change the 128 MiB limit only in a separately reviewed, reversible, transport-scoped fix. No limit increased in S4.
3. A journald monitor does not send external notifications. Any alert delivery integration requires an explicit sanitized bridge and permission review.
4. Swap remains disabled; do not create a swapfile while disk is already 93% full.

## S4 production acceptance: monitored, risks still OPEN
- Source PR #1855 merged main at b03ee28b59cd26205f5e4804a0debffbb81bea5f. Exact-merge bytes compared for Python probe and both systemd units; targeted regression 5/5 PASS.
- Installed Python probe from main at /usr/local/libexec/spot-v4-web-resource-guard-s4.py (root-owned, mode 0644), and installed the two S4-only systemd units in /etc/systemd/system. systemd-analyze verify PASS.
- Verified execution as nobody (UID65534), read-only probe output with correct schema and WARN classification. First systemd oneshot invocation at 2026-11-01 08:45:42 CET completed with Result=success / ExecMainStatus=0, and its stdout JSON was read back from journald. The actual journal alert: DISK_HIGH, USDTD_TRANSPORT_CGROUP_MEMORY_HIGH; disk 92.77% used with 30,018,736,128 bytes statvfs available; transport 103,718,912 bytes / 134,217,728 bytes (77.28%); Web memory 433,807,360 bytes, cgroup oom_kill=0.
- Enabled timer is active/waiting; first automatic trigger succeeded at 08:45:42 CET; next scheduled at 09:00:56 CET, with 15-minute monotonic interval. Subsequent 24h recurrence was not exhaustively observed during the bounded S4 session.
- Web PID 2653398 and USDT.D transport PID 2216552 remained identical before and after installation. Both services remained active; no BS/PAPER/Telegram/BE/LIVE mutation, no producer restart, no new Web release or socket change.
- WARNING: S4 monitor is JOURNAL-ONLY, not a customer-facing alert, Telegram notification, email, or storage autoremediation. The monitored disk is still >90%, and CoinGecko transport still has historical OOM risk. S4 monitoring deployment PASS; overall VPS resource risk NOT RESOLVED.

## More precise disk inventory for retention handoff
The S8 tree is not mostly logs: /var/lib/bottrade-spot-s8/bs/discovery alone is ~83 GiB; S8 BS research ~648 MiB, state ~60 MiB, logs ~39 MiB. The older /home/coin_screener_v4_0_0_rc1_1/discovery contains many timestamped run_202610... directories; each sampled historical run was roughly 196–224 MiB, with cumulative ~47 GiB. The research tree totals ~29 GiB (including research/sentinelx ~7.9 GiB, capital_rotation ~3.5 GiB, sonar data ~6.6 GiB combined). The root backup archive /root/.spot-s8-p012b is ~21 GiB in three dated groups (Oct11 ~3.0 GiB + ~3.6 GiB, Oct21 ~14 GiB). These numbers are inventory only; they are not evidence of safe deletion. Owner, reference, retention, immutable generation and restore gates need their own audit before removing bytes.

## Exact runtime rollback
Run via sudo if required:
  systemctl disable --now spot-v4-web-s4-resource-guard.timer
  rm -f /etc/systemd/system/spot-v4-web-s4-resource-guard.timer
  rm -f /etc/systemd/system/spot-v4-web-s4-resource-guard.service
  rm -f /usr/local/libexec/spot-v4-web-resource-guard-s4.py
  systemctl daemon-reload
Verify that the S4 timer is gone and Web/transport PIDs and endpoints remain unchanged. Do not remove any existing Web S1/S2 drop-in, S8 data or producer-owned artifacts.
