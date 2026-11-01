# M37 Web S4 — Audit disk, memory, OOM, resource guard (1 Nov 2026)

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
