# Spot V4 Forward Latency Fast-Path V1.2 Lock Hotfix

Date: 2026-09-13
Status: RESEARCH / SHADOW ONLY
Execution effect: `NONE`

## Why this hotfix exists

The first natural post-watermark detection after the V1.1 controlled deployment exposed an operational lock-open defect in the fast-path. The affected candidate was:

```text
symbol=ASTRUSDT
detection_id=DET-3534aa4e0195b9a78dcb7b7c
first_discovered_at=2026-09-13T00:17:26.072342Z
checkpoint_price=0.005803
executable_detection_fill=0.006097
move_consumed_at_detection=+5.06634499396863%
```

Canonical Early Entry registration was available and both Macro Context and Strategy Matrix canonical services completed successfully. The fast-path then stopped at P2 with:

```text
state=FAIL_P2
flock: cannot open lock file /tmp/spot-v4-strategy-matrix-promotion-arbitrator-v2.lock: Permission denied
```

This was not a P2 strategy decision, P3 causal rejection, or room-rule failure. It was an OS-level lock-open failure before P2 could execute.

## Root cause

Runtime inspection showed:

```text
fs.protected_regular=2
/tmp mode=1777
P2/Owner/P3 lock owner=sentinelx:sentinelx
lock mode=0664
fast-path service User=root
PrivateTmp=false
```

V1.1 used util-linux `flock <path> command`. That form opens the pathname before taking the kernel lock. On this host, the sticky-directory `fs.protected_regular=2` policy rejects the relevant open when the existing regular file is owned by another uid.

A direct non-mutating probe proved that the existing inode can be opened read-only and exclusively flocked:

```text
os.open(path, O_RDONLY|O_CLOEXEC)
fcntl.flock(fd, LOCK_EX|LOCK_NB)
=> PASS
```

The lock paths themselves are therefore correct. The defect is only the open mechanism.

## V1.2 repair

V1.2 retains the exact existing P2/Owner/P3 lock paths and coordinates on the same kernel inode as the existing cron jobs.

For an existing lock:

```text
open O_RDONLY | O_CLOEXEC
→ fcntl.flock(fd, LOCK_EX)
→ parent retains fd while child stage executes
→ unlock + close
```

If a lock is absent after a reboot, the coordinator creates it once with `O_RDWR|O_CREAT|O_EXCL`, mode `0664`. If another scheduler wins that creation race, V1.2 reopens the newly existing inode read-only.

Lock waiting remains bounded. A busy lock returns a fail-closed `LOCK_WAIT_TIMEOUT` and the child stage is not started.

No lock path is renamed and no independent fast-path-only lock is introduced.

## Validation before merge

The source was validated against the real VPS lock files without executing P2/Owner/P3 children:

```text
P2 lock   → EXISTING_READ_ONLY / PASS
Owner lock→ EXISTING_READ_ONLY / PASS
P3 lock   → EXISTING_READ_ONLY / PASS
```

Self-test expanded to 15 assertions covering:

- detection identity and forward watermark;
- no replay of pre-watermark detections;
- canonical systemd owner triggering;
- existing read-only lock acquisition;
- missing-lock creation;
- bounded contention timeout without child execution;
- unchanged native-owner watermark;
- READY/LIVE safety firewall;
- host `/tmp` sharing and writable lock path;
- serialized timer cadence.

## ASTR market evidence

The ASTR sample also confirms that the trading gates should **not** be loosened to compensate for this operational defect.

Binance Spot 1m/15m/1h data around the detection showed a local high near `0.006267` before `first_discovered_at`. By the executable detection fill at `0.006097`, approximately `+5.07%` of the move from the immutable checkpoint had already been consumed. The subsequent research sample showed only about `+1.48%` MFE, while Macro Scalp reported insufficient room.

Canonical Early Entry evidence also marked the generation as consumed/late. Therefore:

```text
LOCK BUG = repair
ROOM / ANTI-CHASE / P3 CAUSAL RULES = unchanged
```

The scheduler generation first appeared at approximately `2026-09-13T00:20:10.819933Z`, about 165 seconds after `first_discovered_at`. This remains upstream publication-latency evidence for later analysis and is separate from the lock defect.

## Deployment contract

Git-tracked installer:

```text
deploy/install-spot-v4-forward-latency-fastpath-v1_2-lock-hotfix
```

The installer requires an exact merged 40-character Git SHA and:

1. checks out that exact SHA over Git SSH;
2. runs compile + 15-assertion self-test;
3. stops only the V1.1 fast-path timer during source replacement;
4. backs up the current runner/self-test;
5. replaces only runner/self-test — systemd unit and timer files are unchanged;
6. preserves the existing V1.1 activation watermark exactly;
7. proves source/runtime SHA-256 parity;
8. probes all three real host lock inodes without running child stages;
9. clears only a same-snapshot retry marker when it is proven to originate from the known `FAIL_P2` / `Permission denied` lock-open defect;
10. runs one controlled fast-path service cycle;
11. rejects any recurrence of the lock-open permission failure;
12. restores the timer state;
13. verifies root crontab parity;
14. writes deployment receipt + manifest.

Clearing the known failed-attempt marker is not historical backfill: the activation watermark is unchanged and the candidate can only be reconsidered from the current natural scheduler snapshot under the existing V1.1 selection rules.

## Safety invariants

```text
ACTIVATION_WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
PROMOTION_REGISTRY_MUTATION=NO
P3_CAUSAL_RULE_CHANGE=NO
STRATEGY_THRESHOLD_CHANGE=NO
ROOM_RULE_CHANGE=NO
ANTI_CHASE_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```

This hotfix is operational serialization repair only. Strategy performance remains a separate forward-evidence decision.
