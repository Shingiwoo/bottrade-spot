# S8 P0.12B — Reject Pending Prior Auto-Resume Timer Before Maintenance (2026-10-21)

Change ID: `SPOT_V4_S8_P012B_PRIOR_AUTO_RESUME_ADMISSION_HOLD_20261021`.  
Status: **SOURCE GUARD PASS / LIVE PRECHECK REJECTED / FULL CHECKPOINT HOLD**.

## Real VPS observation

The P0.12B root checkpoint operator uses a transient systemd watchdog
`spot-s8-p012b-resume-YYYYMMDDHHMMSS.timer` to reactivate its reviewed
Unified BS, Signal Dev PAPER and Macro Daily timers when a long-running
maintenance job fails or its shell exits.

The independently protected watchdog from a maintenance attempt begun
**2026-10-21T14:50:04Z** was observed still **active / waiting** after the
three protected owner timers were back **active**. The attempt itself failed
closed due `STATE_STRUCTURE_CHANGED` and produced **no successful full
checkpoint**, as separately documented in the PR #1434 post-drain repair. The new
post-drain manifest logic was integrated and its regression tests PASS, but
it does not cancel or discharge previously armed auto-resume timers.

The stale watchdog is intended as a last-resort restoration measure, but
it can trigger later during a *new* checkpoint and prematurely relaunch
producers during the new snapshot/restore. The P0.12B source from PR #1432
checks other `spot-v4-` timers but did **not** recognize
`spot-s8-p012b-resume-` timers.

We deliberately **did not cancel or disable this recovery watchdog** and
did not start another checkpoint. It is unsafe to claim that a timer
remaining active is harmless merely because its protected writers have
already been resumed.

## Scoped Git-only repair

The existing `assert_no_uncontrolled_spot_timers()` admission check now
enumerates previous `spot-s8-p012b-resume-*.timer` units using the same
`systemctl list-timers --all` read-only response.

Before starting the new independent failsafe, stopping a producer timer, or
copying files, it queries each previous watchdog:
- `active`, `activating`, `deactivating` or `reloading`:
  **`P012B_PENDING_PRIOR_AUTO_RESUME`**.
- Unknown or unreadable state: **`P012B_AUTO_RESUME_STATE_UNKNOWN`**.
- `inactive` or `failed`: does not clear the remaining timer, cron,
  process, and write-root blockers; only this particular admission check
  proceeds.

The gate is conservative and read-only. It neither cancels a previous
systemd timer nor assumes ownership of another operator's rollback
window. The check is an early admission condition, **not** an atomic
multi-session lock or proof that a watchdog cannot be created between
the inspection and the eventual copy.

## Evidence and acceptance

- Fixture tests extended with 6 additional scenarios: live stale watchdog,
  its precedence over other active timers, transient states, unknown state,
  nonactive states, and exact-timer token matching.
- Targeted baseline suite after the initial change:
  **55 pytest PASS plus 12 unittest subtests** after integrating PR #1434.
- On the real VPS the isolated source function `assert_no_uncontrolled_spot_timers()`
  returned `P012B_PENDING_PRIOR_AUTO_RESUME:spot-s8-p012b-resume-20261021145004.timer`
  before it could attempt maintenance.
- Runtime producer/service/timer states, Telegram, ledger, Binance, Web,
  READY, PAPER and immutable release pointers were not changed by this work.

The additional root scheduler/cron transitive write closure, external
Telegram dedup, OS capability isolation, a complete checkpoint and full
isolated rollback of all BS state remain **HOLD**. No WATCH v1.1, BE or LIVE
authority is established. The root-owned *inactive* staged P0.12B version
predating these admission guards retains **DO_NOT_EXECUTE** status.

Reference: `SPOT_V4_S8_P012B_FOREIGN_SPOT_TIMER_PRESTOP_GATE_20261021.md`,
`SPOT_V4_S8_P012B_FOREIGN_TIMER_DECLARED_WRITE_SCOPE_AUDIT_20261021.md`.

**Verdict: SOURCE AND TEST PASS; ACTIVE PRIOR FAILSAFE HOLD; FULL P0.12B
RESTORE NOT VERIFIED; L0/S8 WATCH DEPLOYMENT HOLD.**
