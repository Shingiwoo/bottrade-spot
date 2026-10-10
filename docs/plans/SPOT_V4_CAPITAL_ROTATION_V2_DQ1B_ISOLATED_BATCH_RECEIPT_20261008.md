# Capital Rotation V2 — DQ1B isolated batch control receipts

Date: 2026-10-08 (WIB). One bounded source-only PR following resource guard PR #995.
Base Git main: 6a2943cfa4c4333d5c67bc370d5ed4c5e88e1c01.

## Operator evidence and latest host checkpoint

- Owner-root dry-run 2026-10-08T05:05:13Z: BTCUSDT, ETHUSDT, ONEUSDT, LSKUSDT each last closed UTC D1 2026-10-05, 8 bars contiguous, 2 missing days, target UTC 2026-10-07, `eligible_to_execute=true` and `resource_guard.passed=true`; load1=1.088.
- SentinelX recheck 2026-10-08T05:06:31Z: load1=1.68 (above <=1.5), no backfill running. The operator's earlier resource pass is NOT a permanent authorization; wrapper gates again immediately before producer.
- Production global archive control/universe.json from DQ1A: symbol_count=604, archive_end=2026-10-05. Folder universe=466 with 409 stale and 57 missing at DQ1A. Taxonomy T10 eligible=390 in earlier frozen cohort; denominators differ.
- Official Binance public archive docs: next-day daily data, spot archive timestamps since 2025 use microseconds; existing canonical importer converts microseconds to milliseconds. https://github.com/binance/binance-public-data/

## Critical control-manifest collision found

The existing `scripts/spot_v4_capital_rotation_backfill_v1.py` unconditionally writes `universe.json` and `latest_summary.json` to `--state-root` (default global `market/binance/spot/capital_rotation_v1/control`). Running the four-symbol bounded DQ1B repair WITHOUT an explicit alternate state-root would replace a global 604-symbol universe/control receipt with a four-symbol batch, misrepresenting producer scope.

**Fix:** The DQ1B wrapper now passes an explicit isolated receipt root:

`/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/control/dq1b_batches/{target_day}-{deterministic_batch_hash}/`.

The hash uses sorted symbols + old cutoff + target cutoff + exact source SHA, avoiding receipts for different batches overwriting each other. The canonical producer continues to write intended D1 normalized partitions and per-symbol manifests ONLY if separately executed by an authorized operator. The global control/universe.json and global latest_summary.json are left untouched by the bounded batch path. Existing >1.5 load, <3GiB memory, <120GiB disk and data/cohort fail-closed gates remain unchanged.

## Python environment gotcha

- Host system `/usr/bin/python3` lacks pandas and cannot import `screener_v33.config`, which is required by the canonical historical producer. Do **not** install pandas systemwide.
- Existing `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python` imports pandas 2.3.3 and the exact-SHA `capital_rotation_history_v1` producer on an isolated Git clone. The DQ1B wrapper must be executed with that venv Python if future operator execution is approved. The wrapper delegates producer using `sys.executable`, preserving that interpreter.

## Test receipt

- Exact test head SHA before docs: `3da4e578c97caf4e637c8f8baf3b38642c142278`.
- 16 DQ1B unittest PASS, including state-root isolation and deterministic distinct batch receipts; 6 DQ1A unittest PASS; Python compile PASS; canonical producer import PASS using project venv.
- Tests on disposable SentinelX /tmp Git clone, **no Binance download, root command, archive write, scheduler restart or deployed runtime changes**.
- Full repository regression NOT RUN. No claim of recovered 7D.

## Next safe operator step — separate session

Prepare a clean exact-merge-SHA checkout in a private root-owned temporary directory; verify exact Git SHA and dependencies using the existing project venv, rerun read-only preflight and resource gate. Once both gates pass at execution and under explicit approval, one D1-only/one-worker four-symbol batch can run. Require post-run D1 cutoff date 2026-10-07 and eight-bar continuity for each symbol. Inspect batch-specific control receipt; verify that the global control/universe.json still records its original producer cohort. Do not expand to 466 folders or 390 T10 without a separate data-coverage audit.

DECISION_AUTHORITY=NONE; EXECUTION_EFFECT=NONE; LIVE/READY/PAPER/Telegram/BE unchanged.
PRODUCTION_ARCHIVE_WRITE=NO; PRODUCER_EXECUTION=NO; SCHEDULER_CHANGE=NO.
Rollback source: revert this PR merge; no production rollback needed.


## Owner-only runbook after receipt isolation (2026-10-08)

PR follow-up adds `scripts/spot_v4_capital_rotation_dq1b_operator_bounded_run_20261008.sh` and `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_OPERATOR_ROOT_RUNBOOK_20261008.md`. It defaults to read-only preview. With explicit operator approval, it prepares a root-owned exact #996 source checkout and refuses on wrong UTC date, resource guard failure, data scope mismatch, or global control receipt mutation. It uses the existing venv and 10-minute low-priority capped execution; no production archive write was performed when preparing the runbook. Do not infer T10 7D availability from four symbol samples.
