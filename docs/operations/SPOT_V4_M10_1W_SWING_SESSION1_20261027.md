# M10 closed-1W SWING structural evidence — session 1 (27 October 2026)

Status: **IMPLEMENTATION BRANCH / PENDING ACCEPTANCE / NOT DEPLOYED**.

## Scope
- Add opt-in weekly native structure produced from *closed* Binance Spot 1w candles using existing alternating swings, structure events, and support/resistance owner.
- Project weekly evidence through M10's existing multi-timeframe packet; M37 consumes this via its established read model.
- Restrict the weekly fetch to a context explicitly identified as `SWING` by `canonical_lane` or `lane`. Do not infer lane from price return, scanner rank, or Sonar.
- Retain legacy 1h/4h/1d HTF completeness, no synthetic weekly fallback and no global 1m feed.
- Fail closed for insufficient closed history, future bar, unordered chronology, stale weekly source, fetch failure, invalid S/R / geometry source.

## Safety boundary
This weekly evidence is **observational** and does not gain authority to mutate M19/M21, Primary-4, Telegram, paper execution, BE, or LIVE. It is separate from a canonical structural rule; no decision-policy thresholds change.

## Outstanding before merge or deploy
1. Verify current M09/M10 context exposes an authoritative SWING lane. If none exists, the weekly opt-in remains unavailable; do **not** claim a weekly production rollout.
2. Run targeted test `tests/test_spot_v4_m10_weekly_swing_evidence_20261027.py` and regression with existing native HTF, M10, M37 and four-coin negative fixtures.
3. Verify Binance closed weekly UTC bars / source rate budget, and normal/heavy Unified BS cycle timings on copied state.
4. Exact SHA controlled runtime deploy (only after acceptance), verify M37 weekly availability for eligible SWING, match Git source hash, record receipt and postdeploy Git documentation.

The current main and production runtime remain unchanged until all acceptance gates pass.

## Sesi 3 correction — 27 October 2026

Runtime evidence proves the upstream M10 market-context and invalidation producer do **not** contain a verified FAST/MEDIUM/SWING trading lane. The initial Sesi 1 attempt to read `context.lane` inside M10 therefore cannot issue a production 1W request. Sesi 3 explicitly removes that unreachable branch. Do not infer SWING from return/rank or issue a global weekly fetch. The *same native weekly builder* is instead invoked by an opt-in **post-M19 exact SWING-lane observational owner**, maximum 2 symbols, with M37 read-only cross-cycle/Generation match. M10's baseline 1W remains marked unavailable until verified sidecar evidence exists. No changes to M19/M21/Primary-4 authority. All changes remain integration-branch source-only, not deployed.
