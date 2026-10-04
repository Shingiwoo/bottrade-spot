# Spot V4 Weekly Macro — MACRO-M5 Live Presentation V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: b0b930668827514bb63f437d55ef0f5ad88aca51

## Scope

M5 exposes the M4 Current Macro Context on the existing Live Monitor surface.

Implemented:
- bounded current_macro_context projection into /api/v3/live-root;
- Window Context fields for macro status, next event, event risk, pre-priced
  state, reaction timing, catalyst state, transmission conflict, BTC path,
  alignment and freshness;
- compact macro annotation on each Primary-4 card;
- explicit AVAILABLE / STALE / UNAVAILABLE presentation state;
- presentation authority validation and fail-open unsafe-source behavior;
- immutable asset version bump for changed root JS/CSS.

Not implemented:
- candidate selection/ranking from macro;
- Quick Lens macro filtering;
- BLOCKER=MACRO;
- macro-driven alert condition;
- READY or execution mutation;
- a new browser/API market fetch;
- M6 alert context.

## Authority boundary

Macro data is read only from the same existing live-root payload. M5 does not
create a fifth selector or new screener.

The following code paths remain macro-free:
- Candidate Reconciliation / Primary-4 selection;
- Quick Lens matching;
- WHY / BLOCKER / NEXT normalization;
- K5/K6 blocker alert specification.

decision_authority=NONE
ready_effect=NONE
execution_effect=NONE

## Missing data

When M4 has no real production weekly baseline, Live displays macro as
UNAVAILABLE and the degradation reason remains visible. M5 does not fabricate
an event, countdown, consensus, actual, reaction or path.

## Source recheck

The current Binance developer documentation was rechecked before M5.
M5 adds no Binance REST/WebSocket endpoint and no browser-side Binance fetch.
Existing BS collectors remain the sole owners of the market data already
projected through Unified Market Context.

## Predeploy acceptance

PY_COMPILE=PASS
NODE_CHECK=PASS
M5_TARGETED=8/8 PASS
M5_PLUS_CURRENT_K2_K3_K4_K6_FUI7_PRESENTATION=32/32 PASS
EXISTING_LIVE_ROOT_ONLY=PASS
NO_BROWSER_MACRO_FETCH=PASS
NO_SELECTOR_MACRO_AUTHORITY=PASS
NO_BLOCKER_MACRO_AUTHORITY=PASS
NO_ALERT_MACRO_AUTHORITY=PASS
