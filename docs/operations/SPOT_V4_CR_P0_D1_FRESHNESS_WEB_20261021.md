# Capital Rotation P0 — D1 freshness read-model & 7D honesty

**Date:** 2026-10-21 (WIB)
**Change ID:** SPOT_V4_CR_P0_D1_DATA_QUALITY_WEB_20261021
**Mode:** Read-only presentation, no ingestion/backfill.

## Workflow (must gate PASS)

Audit → Repair → Test → Deploy → Verify. Each independently PASS before proceeding; HOLD/rollback on failure. Deploy small changes as soon as all local gates PASS, even while broader P0/P1 roadmap remains pending.

## Audit

- Existing Capital Rotation research snapshot live schema `1.0.0`; it still refreshes each minute and still has historical memory `2026-10-05T23:59:59.999Z` (about 15 days old).
- Existing dedicated D1 archive `/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/normalized/1d/{BTCUSDT,ETHUSDT}` has last completed UTC D1 bar **2026-10-05**; expected UTC D1 at check time **2026-10-20**; lag 15 days. Last gz entries validated as canonical UTC D1 close times, not file mtime.
- Existing bounded recovery gate `scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py` was built with **MAX_MISSING_DAYS=4**, **load1 <= 1.5**, **disk free >= 120 GiB**, RAM >= 3 GiB, one batch <= 10 symbols. VPS inspected load1=1.83 and disk free 116.6 GiB, so recovery must **HOLD**, no blanket backlog backfill or threshold override.
- Binance data archive/public API reachable, but API accessibility alone does not authorize writing new bars.

## Repair — Web only (no new logical component)

Use existing trusted Web `spot_v4_web/app.py` GET read model to show:
- `data_quality.memory.status / age_days / source_at`.
- `data_quality.daily.{BTCUSDT,ETHUSDT}.last_closed_day / expected_closed_day / gap_days / status`.
- `data_quality.sector_breadth_7d=NOT_READY_SOURCE_STALE` on stale BTC/ETH. For fresh benchmarks, still `UNVERIFIED_UNIVERSE_COVERAGE` rather than claiming 7D sector readiness.
- Existing Capital Rotation page warning immediately below read-only/entry boundary; cache-busted JS v8.
- Reads at most latest two monthly gzip files per benchmark symbol (4 small files total), bounded by compressed size 256 KiB and 450 rows per file. Bad, noncanonical, future/current-day and missing bars must fail closed.
- Absolutely no `/app` writes, Binance requests, collector/scheduler, trading source changes, score updates, or extra Web page/service.

## Test

- Deterministic current/stale/missing/corrupt/noncanonical/future UTC-bar and stale memory tests.
- Capital Rotation UI/RS/replay/private-Web regressions PASS.
- Isolated direct Web GET handler read of actual VPS source PASS (memory age ~15.3 days, BTC/ETH daily gap 15 days, 7D NOT READY, candidate RS still available).
- Exact source hash and protected root-only release with staged import verification.
- Keep original producer authority and return schema unchanged.

## Deploy & verify gate

Deployment limited to trusted `presentation/current` atomic symlink release for existing `fresh-rotation-web.service` (port 8877). Previous root-owned release retained as rollback target; copy from exact currently deployed protected source and replace only approved Web files from the reviewed commit, excluding unrelated Git Web changes. Verify file SHA, root UID/mode, complete candidate/API and JS/HTML HTTP response, data_quality status, 1H RS observation unchanged, original research scoring unchanged, original PAPER source hashes unchanged, no READY/PAPER/BE/LIVE mutation. If any failure, restore old symlink and restart **only Web**.

## Status boundaries

This addition **does not repair data**. Data backfill remains P0 HOLD until existing resource + missing-gap gates are satisfied or a separately reviewed bounded recovery plan replaces obsolete constraints. P1 7D **NOT ACCEPTED**. 1H RS read-only Web observation remains healthy; original producer Live RS remains a distinct HOLD. No paid APIs.
