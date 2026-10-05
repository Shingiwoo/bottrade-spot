# Telegram Lifecycle Semantics VNext

Date: 2026-10-05
Status: IMPLEMENTED / PRE-DEPLOY VALIDATION

## Scope

Presentation-only correction for Signal Dev lifecycle identity, PRE-TP1 terminal visibility, TP1 economic close versus post-exit observation, and Custom Signal non-canonical authority visibility.

## Signal Dev

- `🔥 SIGNAL BARU · DEV/PAPER`
- `📘 SIGNAL AKTIF · MENUNGGU TP1`
- `🟠 PRE-TP1 FAILURE · DITUTUP`
- `✅ UPDATE TP1 · POSISI DITUTUP`
- `📊 OBSERVASI PASCA-EXIT · TPn`
- `🛑 SIGNAL DITUTUP · INVALID`

`FULL_TP1_V1` closes PAPER exposure at TP1, so `RUNNER AKTIF` is forbidden once the position state is `CLOSED_TP1`.

## Custom Signal

Custom Signal must lead with `NON-CANONICAL` and `BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY`. The prior `SIGNAL · BS ENTRY` wording is retired and replaced by `CUSTOM ALERT · BS READY · NON-CANONICAL`.

## Invariants

One episode remains one Telegram message; lifecycle changes edit that message. No BS strategy/qualification, Canonical READY, entry, invalidation, SL, targets, hit detection, PAPER settlement, BE, or LIVE-order logic changes.

Production acceptance and exact merge SHA will be appended after cutover.

## Active-only migration

Presentation revision refresh is limited to active Signal Dev (`READY`/`OPEN`) cards and active Custom Signal notifications. Historical terminal cards are not mass-rewritten. This prevents deployment from generating a large edit burst while still correcting currently actionable surfaces.
