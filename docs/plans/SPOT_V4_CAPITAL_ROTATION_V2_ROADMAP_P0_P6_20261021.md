# Capital Rotation V2 — Roadmap within Frozen BOTTRADE-SPOT Architecture

Date: 2026-10-21 (WIB)
Change ID: `SPOT_V4_CAPITAL_ROTATION_V2_P0_ROADMAP_20261021`
Status: P0 evidence repair in progress; P1–P6 **NOT DEPLOYED** by this change.

## Precedence and scope

- Higher authority: `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `SYSTEM_CONTRACT.md`, `SECTOR_REGISTRY.md`, `CHANGE_CONTROL.md`.
- Existing owner: **#1 Market Data & Intelligence** (Capital Rotation), and **#10 Presentation** for future existing Web UI changes; **#12 Observation & Research** for validation.
- `NO_NEW_LOGICAL_COMPONENTS`: no independent collector, scheduler, data silo, trading engine, separate decision authority, or separate dashboard. Internal functions/files extend **existing Capital Rotation/BS components only**.
- Market Mover/Fresh Rotation owns 1H/4H/24H rank telemetry; Unified Market Context owns causal RS, BTC and regime; Global Taxonomy V2 owns PRIMARY membership; Major Mover/Micro Sonar/Fast Qualification remain their own existing owners. No duplicate data collector or calculator.
- Capital Rotation is research/observability with `decision_authority=NONE` and `execution_effect=NONE`. Existing `ROTATION_POTENTIAL` / `IGNITION_NOW` remain, and new descriptive sector/coin lifecycle states must be kept distinct from BS `WAIT/READY`.

## Product question and evidence boundaries

Operator question: after Coin A pumps, does its continuation have support, has its buying pressure weakened, and **which coin/narrative shows the next observable leadership expansion**?

Rotation links are *correlated leadership transitions*, not proven transfers of the same investors' funds from Coin A to Coin B. Taker-buy is aggressive participation, **not net inflow**. Absence of a destination must surface `NO_CLEAR_DESTINATION`; data insufficiency must surface `UNKNOWN`, never invented money-flow amounts.

## Bounded roadmap

| Gate | Existing owner | Scope | Exit criterion |
| --- | --- | --- | --- |
| P0 | Capital Rotation / Unified Market Context evidence adapter | Runtime parity, source freshness, missing/null semantics, memory policy, evidence coverage, storage retention audit | Source and production exact-SHA parity understood; causal RS join works on sampled valid symbols; replay does not leak outcome; safe rollout separately approved |
| P1 | Capital Rotation sector-map logic + shared market history | PRIMARY-only sector breadth positive-return ratio at 1H/4H/24H/7D, BTC/ALT relative strength, sample coverage and small-N guard | Frozen closed-bar snapshots pass causal tests; missing sectors/horizons fail closed; no duplicate collector |
| P2 | Existing Capital Rotation state/event projection + Market Mover evidence | Observe post-pump continuation, weakening, reacceleration and unknown, with timestamped transitions | False positives/late detections tested on broad rally, BTC shock, low-liquidity and pump-dump fixtures |
| P3 | Existing Capital Rotation research/observation logic | Within-sector / cross-sector suspected and supported leadership shifts, plus no-clear-destination; **not** new engine/service | Causal event order; multiple coin participation; source-destination associations validated against market-wide regime |
| P4 | Existing `/capital-rotation` Web page | Reorganize existing page: market context, sector-flow overview, post-pump states, timeline, evidence detail | GET-only UI; unchanged authority; source-truth and responsive/static/browser/API QA |
| P5 | Existing Historical Replay / Observation & Research | T0 vs later outcomes, precision, lead time, duration, base rate/lift and negative controls | Frozen cohorts, fair denominators, no future values in score, explicit missing periods |
| P6 | Existing optional External Intelligence / Capital Rotation research fields | Fundamental Attractor + Capital Sensitivity using public/zero-cost sources | Research-only explainability, freshness/source citations, null if unavailable; **not** a BUY score |

P0→P3 are the immediate priority. P4/P5/P6 start only after their evidence gates. Existing dual scores, Sonar/BS canonical decisions, and BE authority are not redefined.

## P0 evidence (production sampled 2026-10-21)

The inspected **Git main** source and **production runtime** are not equivalent.

- Inspected Git main (start of audit): `12cb0a165273807ac287095cc2d681502b6c5ecb`.
- Git source module `capital_rotation_shadow_v1.py` schema **1.8.0**, deployed Capital Rotation API/persisted `latest.json` schema **1.0.0**.
- Git source `capital_rotation_live_context_v1.py` schema **1.7.0**, persisted runtime `live_context.json` schema **1.0.0**.
- 390 symbols / 20 classified sectors in Capital Rotation.
- 69 causally valid 1H RS values from `spot_v4_unified_market_context_v1/latest.json`; 0 projected to current Capital Rotation candidates in sample.
- Historical memory anchor **2026-10-05T23:59:59.999Z**, ~15 days behind runtime. Verify intentional frozen-memory policy **before** refreshing: no synthesis of missing history.
- `events.jsonl` ~3.48 GB. No delete/truncate/compress/migrate in P0 audit; assess retention/storage safety separately.
- OI and immediate buy-flow are sparse; don't force derivatives data acquisition for full 390-symbol universe.

**P0 root-cause boundary:** Live RS source **exists** but current Capital Rotation runtime does not project it. Source/runtime mismatch is verified, yet this observation alone does **not** establish which deployment stage or service ownership caused the drift. Do not deploy Git `main` wholesale into production. Identify exact release SHA, dependency closure, scheduler/service source, backups and safe rollback first.

### P0 audit tooling included in this PR

`scripts/spot_v4_capital_rotation_p0_runtime_audit_v1.py` is an **on-demand read-only diagnostic**, not a persistent observer. It consumes existing JSON artifacts and the existing causal RS adapter, checks candidate overlap, evidence coverage, source schemas, memory-anchor age and log size. It neither stores data nor changes scores/states/READY/PAPER/Telegram/BE/live orders.

Run on the existing QA VPS environment with Python dependencies already present:

```bash
cd <isolated-exact-sha-checkout>
/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python scripts/spot_v4_capital_rotation_p0_runtime_audit_v1.py
```

`--strict` returns nonzero only for a blocking P0 finding. Runtime file access remains read-only.

### Change-control and release requirements

- Git-first / source tests / negative controls / causal replay / governance and docs sync, using VPS/local environment; **no paid GitHub CI**.
- Independent repair sessions limited to 20 minutes (freeze); report PENDING honestly when a gate is not closed.
- This PR changes documentation, diagnostics and tests only; no production mutation, scheduler, API, Web UI, strategy, READY, PAPER, Telegram, BE or live orders.
- Exact-SHA deployment must be separately evaluated with true affected dependency surface; root-run source trust, backup/rollback, parity and S7/S8 trade-writer gates must be honored for any trading-sensitive release.
- Do not confuse passing tests or source merge with production acceptance.

## P0 current disposition

**P0 = REPAIR/PENDING.** Diagnostics and evidence are implemented; production integration/deployment is NOT done. P1–P6 remain on the roadmap, not prematurely declared complete.
