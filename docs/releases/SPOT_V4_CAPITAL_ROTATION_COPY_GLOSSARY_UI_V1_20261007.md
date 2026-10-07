# Spot V4 Capital Rotation — Copy All + Arti Istilah UI V1

Date: 2026-10-07

## Scope

Presentation-only enhancement for the Capital Rotation page. No scoring, taxonomy, candidate ordering, decision authority, READY, PAPER, Telegram, BE, or LIVE-order semantics are changed.

## Candidate Detail — Copy All

Candidate Detail now has a Copy All button. The copied payload is human-readable plain text, not raw JSON, and is grouped into identity/state, score, rotation context, 4x30D memory, live confirmation, structure, downstream authority, and an explicit boundary note.

The button is disabled until a candidate detail row exists.

## Historical Replay — Copy All

Historical Replay now has an independent Copy All button. The copied text includes T0 metadata, no-lookahead boundary, counts, Top Rotation at T0, post-T0 evaluation source/horizon, and per-symbol +5/+10/+20 plus MFE/MAE 72H and maturity when present.

The button is disabled until a replay snapshot exists. Post-T0 outcome remains evaluation-only and never feeds scoring.

## Arti Istilah

A Capital Rotation-specific Arti Istilah modal was added. It documents Rotation Potential, Ignition Now, Final Priority, Confidence, rotation states, Sector Strength, RS30 Acceleration, Live RS, Rank Velocity, Volume Acceleration, Price Persistence, OI Reservoir/Impulse, Immediate Buy Flow, Flow Evidence, Base Structure, Structure Trigger, Trigger Accepted, Room Score, No-lookahead, MFE, MAE, Fast Qualification, Canonical READY, and Authority NONE.

The modal repeats the architecture boundary: Capital Rotation is research/presentation only; entry authority stays downstream in BS and exchange execution remains BE.

## UX behavior

- Modal closes using Close, backdrop, or Escape.
- Opening the modal prevents background body scrolling.
- Copy All uses Clipboard API with a textarea fallback.
- Success feedback changes the button to Copied.
- Desktop/mobile responsive behavior is preserved.
- Capital Rotation JS/CSS cache-busters advance from v5 to v6.

## Validation

- JavaScript syntax: PASS.
- Focused UI/deploy tests: 15/15 PASS.
- Broader Capital Rotation non-FastAPI regression: 77/77 PASS.
- git diff --check: PASS.
- The live cutover script now asserts Copy All, glossary modal, and human-readable copy builders over HTTP.

Authority remains NONE. READY/PAPER/Telegram/BE/LIVE-order mutation: NO.
