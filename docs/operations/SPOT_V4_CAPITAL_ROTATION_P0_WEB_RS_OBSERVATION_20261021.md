# Capital Rotation P0 — Web-only causal 1H RS observation
Date: 2026-10-21 (WIB)
Change ID: `SPOT_V4_CR_P0_WEB_RS_OBSERVATION_20261021`
Status: **SOURCE TESTED; TRUSTED PRESENTATION RELEASE GATE PENDING**

## Why incremental Web first

The existing PAPER/Capital Rotation producer is a root-run sidecar and cannot be safely changed under current writable original `/app` source ancestry. The Web 8877 process, in contrast, already runs from a **root-only trusted immutable presentation release** via `presentation/current`, with a trusted Python venv. This PR adds a **read-only presentation observation** to the same existing Capital Rotation Web owner (not a new component, daemon, collector, scheduler, or trading authority).

The original producer `latest.json`, scores (`ROT`, `IGN`), `HYPER_ARMED` state, history replay, READY, PAPER, Telegram, BE and live orders are **untouched**.

## Data contract
- Existing source: `research/spot_v4_unified_market_context_v1/latest.json` (no new request).
- Verify per-symbol observed_at / market_data_as_of time is timezone-aware, in past, and at most 900 sec old; verify causal_boundary_verified=true; both coin and BTC closed bar cutoff times <= market_data_as_of; finite 1H `coin_vs_btc_1h_pct_points`.
- Prefer latest **valid** source for duplicated symbol; reject any stale, future, missing or unverified source with explicit code.
- New presentation-only `candidate.live_context.rs_observation` fields include raw 1H RS vs BTC **percentage points** (`rs_1h_vs_btc_pp`), status, source time, closed-bar cutoffs, `used_for_scoring=false`, `display_only=true`. No producer live_rs_score overwrite.
- New `rs_ui_observation` summary reports coverage in `/api/v2/capital-rotation`, `/candidates`, and candidate detail. It is an **as-of-query observation**, never T0 future outcome. Replay remains unchanged.
- UI: candidate table RS column shows RS 1H/BTC (+/- pp), candidate detail and Copy Detail shows separate producer Live RS score and Web RS observation/status/time. Cache bust JS v7. Empty data shown as dash, never zero.
- No claim of direct capital-flow tracing; relative-strength is not true net inflow.
- Same market root and trust owner. Web route is GET only; no writer.

## Gates
1. **Audit:** Verified Web service runs from protected `presentation/current` root-only release; root-owned source modes readonly; vetted venv; existing GET endpoints. Original canonical PAPER remains outside this scope.
2. **Repair:** Isolated Git source changes to Web read adapter, existing app read routes, same CR JS/HTML and regression test. No duplicate market data collection.
3. **Test:** deterministic future/stale/invalid-causality tests; JS syntax, UI regression, direct existing FastAPI handlers with real UMC and unchanged score/state/authority; checks must pass at exact proposed source SHA.
4. **Deploy:** root operator stages current Web release copy in a new root-owned nonroot-nonwritable `presentation/releases/<unique>`. Replace only reviewed file bytes with exact checked hashes, syntax/handler tests in staged release, confirm `presentation/current` unchanged since source audit, atomically update `presentation/current` and **restart only** `fresh-rotation-web.service`. Never restart PAPER or deploy from writable checkout.
5. **Verify:** HTTP 200 `/capital-rotation`, `/api/v2/capital-rotation`, `/api/v2/capital-rotation/candidate/...`, `/health`. New RS coverage > 0 when real upstream supports it, UMC timestamps and status causal, root code trust check passes, old scores/states/authority and PAPER/live orders unchanged. If a gate fails, atomically revert symlink and restart Web, then verify baseline.

## Caveats and limits
A successful Web observation is **not completion of P0 producer integration**. Original CR scoring pipeline still has Live RS missing until separate source-trust and compatibility deployment. Daily 7D source remains stale; P1 not accepted. Avoid marketing current RS as money inflow.

All data sources free; zero paid API/CI required.
