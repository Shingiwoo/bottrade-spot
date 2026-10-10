# Spot V4 Macro P1 — Event-Scoped Reaction & Forecast Review

Date: 2026-10-10 WIB.
Scope: macro-only context reconciliation and presentation, no execution authority.

## Verified production issue

- Official Michigan October sentiment preliminary actual 46.3 was observed at 2026-10-09 21:00 WIB.
- Latest captured M3 reaction still belonged to FOMC minutes, 2026-10-08.
- These are different events, so reaction for Michigan is pending; old FOMC snapshot remains valid history.
- Active revision MW-2026-W41-R1-POST-FOMC predates Michigan actual; BTC path requires review without mutating R1.
- Reaction auto, reforecast auto, auto publish remain disabled.

## Implementation

1. M3 matching uses event_id, event_state_id, baseline_id, and causal as_of.
2. Status PENDING_EVENT_REACTION, no guessed cross-market values.
3. Field macro_path_review_status=REVIEW_REQUIRED_NEW_OFFICIAL_ACTUAL if latest actual postdates revision.
4. Presentation API whitelist and UI now flag PERLU REVIEW, with last official event shown.
5. Staging copied from current production release, nonmacro JS identical.
6. Exact Git cutover checks ownership, hash, old release, backs up backend, swaps release atomically and rolls back on failure.

## Acceptance

- Unit tests 12/12 PASS in Spot venv.
- Production state replay PASS read-only. Michigan 46.3, previous FOMC reaction retained.
- Staging Node JS check and Python compilation PASS; unrelated JS byte parity PASS.

This change does not create a Michigan reaction or an approved revised BTC price forecast.
