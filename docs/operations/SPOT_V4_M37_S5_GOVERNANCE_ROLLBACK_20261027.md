# M37 Sesi 5 — governance gate, inert deployment attempt, and rollback (27 October 2026)

Status: **ROLLED_BACK_GOVERNANCE_BLOCK / RUNTIME_SAFE / PR1703_NOT_ACTIVE**.

## What happened

PR #1703 was merged as `8aa468daec6e193314f8c9e68340c3a1a57e3dd4` after exact merged targeted QA **114/114 PASS**. A bounded inert deployment was staged with `SPOT_V4_FAST_1M_SHADOW_ENABLED=0` and `SPOT_V4_SWING_1W_SHADOW_ENABLED=0`.

The mandatory local repository governance gate was then run exactly as required by README/CHANGE_CONTROL and failed with `OWNER_20261024_NO_NEW_SYSTEM_MODULE_FEATURE_SERVICE_TIMER` for:
- `screener_v33/spot_v4/fast_conditional_1m_structure_v1.py`
- `screener_v33/spot_v4/swing_conditional_1w_structure_v1.py`
- `spot_v4_web/conditional_structure_projection.py`

Documentation sync independently failed because PR #1703 did not update `CHANGELOG.md`.

## Regression classification

The ten broad-suite failures left unclassified in S4 were rerun side-by-side on pre-PR main `cf68150209bd5ad13b84b1d4dffde7d8ed79d464` and PR #1703 head `3117d44b7c1a9b99df5c5a6f0f61a798e5f3bf6b`. All **10/10 failed identically on both** and are baseline debt, not PR #1703 regressions.

## Runtime deployment and rollback evidence

Before governance failure was discovered:
- exact release `8aa468da...` was staged root-owned;
- exact-source parity for eight critical files PASS;
- Web release switched successfully and returned HTTP 200 for `/`, `/candidate`, and `/api/v3/live-root`;
- PAPER remained continuous at 5 active signals / 0 active positions; no reset;
- one natural timer-owned BS process started at 2026-10-27T01:40:01Z from exact `8aa468da...` and finished success/exit 0 at about 01:43:19Z;
- both 1m/1W shadow flags remained OFF.

Because canonical governance is mandatory, deployment was rolled back after that running cycle finished normally:
- BS effective source restored to `71b1c5f4f5f5d4c35106d616a27a9cec5134c208`;
- Web restored to `web-m36-coherence-5fd40ed9-20261026`;
- Unified BS timer active/enabled;
- no PAPER reset and no LIVE/BE change.

Rollback receipt: `/opt/bottrade-spot/rollback/m37-s1-s4-8aa468da-20261027T013730Z`.

## Decision

Do **not** deploy PR #1703 as authored. Future 1W/1m repair must be implemented **in-place in existing modules/files only**, without adding new runtime modules/services/timers/pipelines, and must pass canonical governance plus documentation-sync before merge/deploy.

Final: **ROLLED_BACK / BLOCKED_WITH_ONE_PROVEN_CAUSE = OWNER_20261024 existing-only governance**.
