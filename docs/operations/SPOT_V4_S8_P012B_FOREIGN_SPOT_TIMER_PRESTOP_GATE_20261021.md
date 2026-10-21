# S8 P0.12B — Foreign Spot Timer Pre-Stop Gate (2026-10-21)

Status: **SOURCE REPAIR PASS / LIVE PRECHECK HOLD / MAINTENANCE NOT STARTED**.  
Scope: existing scoped PAPER 31-root checkpoint/isolated-restore operator ONLY.

## Problem confirmed on real VPS

The P0.12B checkpoint operator `spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py`
originally took responsibility for only two timers:

- `spot-v4-unified-bs-v1.timer`
- `spot-v4-canonical-signal-dev-paper-v1.timer`

The existing housekeeping timer is deliberately inactive and not resumed.
However, a root read-only `systemctl list-timers --all` and independent
`systemctl show` inspection at 2026-10-21T14:22–14:24Z found **five
additional ACTIVE / ENABLED Spot timers**:

| Additional timer | Timer state | Maintenance owner verified |
|---|---|---|
| `spot-v4-custom-signal-healthcheck.timer` | active | NO |
| `spot-v4-custom-signal-v1.timer` | active | NO |
| `spot-v4-etf-institutional-flow-v1.timer` | active | NO |
| `spot-v4-fred-daily-v1.timer` | active | NO |
| `spot-v4-macro-daily-0700-v1.timer` | active | YES, PR #1430 |

PR #1430 subsequently added **Macro Daily** as a third scoped writer timer,
so **four timers remain outside the reviewed maintenance scope**.

Their individual services may be *inactive between runs* (or failed);
that does not prove a timer will not launch another process during a long
checkpoint. The read-only evidence has NOT attributed their writes to any
specific checkpoint root. They MUST NOT be stopped indiscriminately or
assumed independent without explicit state-boundary verification.

The checked production still has Unified BS/Signal Dev PAPER timers active;
other Spot timers were not modified. Canonical Source P0.12B already has
31 research domains, protected Micro pair and legacy Telegram migration
data, but transitive writer/scheduler closure was and remains incomplete.

## Change

In the existing P0.12B operator we added
`assert_no_uncontrolled_spot_timers()` **after canonical timer baseline
validation and before file inventory, failsafe arming, timer stop and copy**.

It enumerates loaded Spot timer names from systemd and queries effective
active state for every timer outside the three explicitly scoped owners and
disabled housekeeping. Any extra timer in `active`, `activating`,
`deactivating`, or `reloading` is now a hard
`OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER` blocker. Unknown states or a missing
primary timer in enumeration fail closed as well. The guard does not start,
stop, disable or modify any unit; it only reads service-manager metadata.

It does **NOT** claim to close root cron, another user's cron, systemd units
with non-Spot prefixes, `at` queue, external orchestration, child-process
indirection, or non-observed future writers. Other safety gates remain
required. It is intentionally conservative: it blocks even a possibly
independent active Spot timer until its scope is established.

## Acceptance

- Dedicated hermetic gate QA: **11/11 PASS** (all five real observed names;
  single timer; inactive and failed safe; activating/deactivating blocked;
  unknown state; missing primary; exact matching; gate ordering).
- Combined P0.12B owner/timer/checkpoint compatibility regression:
  **45 tests + 7 unittest subtests PASS**.
- Real VPS `systemctl` metadata-only invocation of this source function:
  `HOLD_P012B_TIMER_OWNER_CLOSURE` with four currently unscoped active
  timers; Macro Daily is now controlled by the upstream PR #1430. No timer was stopped, no failsafe armed, no copy/rollback.
- An older *inactive* root-owned P0.12B script staged by prior PR #1429 at
  `/opt/bottrade-spot/rollback/p012b-31roots-inactive-286892fad37340dc2ca819b57be682c83c9dbe02/checkpoint.py`
  is **SUPERSEDED for maintenance purposes** by this Git guard. It remains
  mode 0600 with `DO_NOT_EXECUTE.json` and **must NOT be invoked** to
  bypass the new timer admission gate.
- Existing Native WATCH real-only snapshot and isolated replay
  (PR #1427, 1,182 receipts) remain valid; this guard does NOT turn them
  into a complete 31-root recovery.

## Remaining before a full checkpoint

Map the four remaining unscoped timer service entrypoints and **their transitive
state outputs** to the 31 included roots, then add a reviewed scheduler
quiescence policy that does not interrupt unrelated macro or custom-signal
jobs, including handling of cron/at/foreign owners and a timed recheck.
Test multiwriter drain and restore including external Telegram/side effects
before any actual maintenance window. The complete / 31-root recovery
operator is still **NO-GO**.

No BS trading decision, ENTRY, READY, Telegram, BE, Binance, LIVE,
Signal Dev or Web behavior has changed. Zero paid GitHub Actions.

**Final gate verdict: source/test PASS, runtime precheck HOLD, L0/S8 HOLD,
L2 PARTIAL, original services unchanged.**
