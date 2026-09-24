# Spot V4 Signal Dev Trigger Sonar + Evaluation V1

Status: **IMPLEMENTED_CANDIDATE — FORWARD BASELINE HARDENED**
Date: 2026-09-24

## Purpose

A later Canonical READY for a symbol with an economically active PAPER position
remains trigger-only and opens no additional position. This release makes the
repeat-confirmation count visible as Trigger x2, Trigger x3, Trigger x4, and so
on, and creates a forward-only evaluation plane.

## Trigger multiplier

The initial admitted READY is confirmation x1.

initial owner READY       -> x1
first trigger-only READY  -> x2
second trigger-only READY -> x3
third trigger-only READY  -> x4

The multiplier is presentation/evaluation evidence. It does not add capital,
average the entry, alter the immutable owner plan, or create a new PAPER
position.

## Telegram behavior

When a trigger-only READY arrives, Signal Dev edits the existing owner message.
The owner card gains a Trigger: xN line.

No second Signal Dev entry card is sent. Trigger Telegram edit failure is
fail-open to the already-persisted PAPER/trigger evidence and is recorded in the
trigger event.

## Forward evaluation

Each cycle joins append-only trigger events to the current owner position by
exact owner_signal_id.

For each xN bucket it records sample count, decisive count, TP1 count, INVALID
count, unresolved WAIT count, TP1 rate among decisive rows, and
trigger-to-position-close minutes when available.

The evaluation is written to:

research/spot_v4_signal_dev_paper_v1/trigger_evaluation/latest.json

This is forward observational evidence only. It has no automatic promotion and
no decision/execution authority.

The evaluator creates an activation watermark on first use and freezes every
trigger already present at that moment as baseline-only. Baseline triggers are
excluded from the xN outcome cohort. No pre-activation trigger is retrospectively
assigned a multiplier or outcome.

## Safety boundaries

additional capital       = 0
new PAPER position       = NO
owner entry/SL/TP        = IMMUTABLE
Canonical READY mutation = NO
BE mutation              = NO
LIVE order change        = NO
automatic promotion      = false

The Binance Spot exchange contract remains unchanged; this feature introduces
no exchange order type, filter, quantity, price, or account-operation change.
