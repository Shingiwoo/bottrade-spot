# Capital Rotation S8 Micro Sonar dependency audit (22 Oct 2026)

## Scope: read-only, fail closed

Production Spot Paper S8 invokes Micro Sonar as a shadow-only upstream dependency.
Capital Rotation Shadow is called only after BOTH Micro Sonar and Major Mover
precursor return PASS. Do not assume older Spot V4 research event timestamp
means the current S8 Paper service stopped: identify the effective unit
WorkingDirectory and mutable runtime root first.

Read-only diagnostic (from reviewed source checkout):

    sudo python3 -I scripts/spot_v4_cr_s8_dependency_audit_v1.py --since-hours 2

The diagnostic reads systemd identity and journald evidence only. Its output
contains status counts, NOT raw trading logs, credentials, or paper payloads.
All outputs set execution_allowed=false, service_restart_allowed=false,
configuration_change_allowed=false. It cannot modify READY, PAPER, BE,
Telegram, trading orders, canonical operators, permissions, or services.

## Verified VPS evidence

The actual service spot-v4-canonical-signal-dev-paper-v1.service has a
root-reviewed S8 override, runs as nonroot spotv4paper (UID 978), and uses
a trusted /opt/bottrade-spot/releases/... checkout. Its target Micro Sonar
runtime principal spotv4micro (UID 980) exists.

The trusted S8 Micro Sonar sidecar source checks os.geteuid() == 0 before
the credential drop to spotv4micro. The caller already runs as spotv4paper.
It consequently returns SKIP_S8_MICRO_PARENT_NOT_ROOT. Major Mover follows
with SKIP_MICRO_NOT_PASS, and Capital Rotation Shadow produces
SKIP_UPSTREAM_NOT_PASS without running.

Initial read-only journald inventory: 133 recent Capital Rotation sidecar
records, all SKIP_UPSTREAM_NOT_PASS for the same reason. Independent
read-only diagnostic tool on the current VPS saw 120/120 recent records
with exactly this reason, invalid records 0.

The legacy /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1
event file is still 3,688,678,590 bytes and last updated at
2026-10-21T23:03:14Z. This is NOT conclusive evidence of Paper S8 service
failure: the effective Paper S8 service uses a different runtime root,
and its parent service is successfully executing its paper consumer.

## Security-preserving remediation, NOT IMPLEMENTED

This is an **architectural privilege contract mismatch**. Never solve it by:
- overriding the current paper service user to root,
- disabling its NoNewPrivileges, ProtectHome, PrivateNetwork, or other sandbox,
- restoring an untrusted UID994-writable external research worktree to
  privileged execution,
- running the missing sidecar manually in production,
- or removing the upstream requirement to produce PASS.

Operator-reviewed approach: separate Micro Sonar into an independently
protected nonroot systemd service as spotv4micro with only specifically
allowlisted read-only source feeds and writable research state. Publish a
provenance-checked result through a protected file or Unix-socket broker.
The Paper S8 consumer, still running as spotv4paper, reads this feed without
needing to perform a credential drop. Major Mover and Capital Rotation must
retain source freshness checks and fail closed on absent/untrusted feed.

The affected S8 service and release are NOT modified by the diagnostic tool.
An independent change request, release boundary review, minimal-permission
data contract, offline tests and exact-SHA S8 operator authorization are
required before activation.

## Separate historical gap gate

Capital Rotation BTCUSDT and ETHUSDT normalized D1 remained 8 bars behind
each; 1H had 390 missing bars each at 2026-10-22T07:37Z. A 96-bar 1H
tranche and 4-bar D1 tranche are valid *read-only previews*.
Event archival storage gate was HOLD at 129.367 GiB available (<130 GiB).
Historical recovery and production event-copy execution remain blocked
pending separately authorized operator release. Shadow authority remains NONE.
