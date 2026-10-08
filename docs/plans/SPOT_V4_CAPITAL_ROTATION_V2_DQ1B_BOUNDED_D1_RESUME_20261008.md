# Capital Rotation V2 — Session DQ1B: Bounded D1 Producer Resume Gate

Date: 2026-10-08 WIB. Work unit: 1 PR, <=20-minute session.
Base main: 3bbf8bf7e704e8584730f6eecdc658aac3cf1f36.
**This is SOURCE-ONLY PREPARATION, not an executed archive repair.**

## DQ1A operator evidence (captured at 2026-10-08T04:32:37.457780Z)

- Archive folder exists; scanned USDT folder universe including 4 fixed sample symbols: 466.
- Status counts: 409 STALE_REJECTED, 57 MISSING, AVAILABLE=0.
- 406 most recent bar cutoffs 2026-10-05T23:59:59.999Z.
- 3 most recent bar cutoffs 2026-09-03T02:59:59.999Z; outliers require separate investigation, not automatic backfill.
- BTCUSDT, ETHUSDT, ONEUSDT and LSKUSDT have 8 consecutive historical UTC daily close cutoffs but source age 189157.458 seconds (>36h=129600 seconds).
- Prior backfill universe control: generated_at 2026-10-06T01:16:47.739501Z, archive_end=2026-10-05, start=2025-09-01, source_git_sha=240a300982026d278517c16c4f4a0409fc1f5a14, intervals 1h and 1d, symbol_count=604.
- No obvious matching systemd timer or root crontab fingerprint; **scheduler_provenance_verified=false**. Absence of matches is not proof no external producer.
- 466 archive folders, 604 producer universe symbols, and frozen taxonomy 390 are distinct denominators; neither 409/466 nor 0/390 should be transferred to another cohort without a join.

Finding: D1 archive not refreshed beyond 5 October for majority of covered symbols; therefore current consumer correctly rejects stale 7D data. Specific reason the producer stopped is not confirmed; scheduler ownership remains unresolved.

## DQ1B bounded recovery preflight

New script: scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py.
The script requires explicit uppercase unique USDT symbols, 1 to 10 per batch, plus the operator-observed expected latest existing UTC D1 date.
It scans the local normalized D1 monthly gzip partitions using standard-library only, checks canonical day-close timestamps, valid close data, eight contiguous historical closes, and determines exact missing fully closed days against yesterday UTC.

Policy gates:

- Default: **preview only**, no network, no producer invocation, no archive or manifest writes.
- **Reject if any symbol is missing, too old, mismatched cutoff, has broken preceding eight daily cutoffs, or requires >4 closed days**.
- Enforce homogeneous observed last date across a batch so one start date cannot inadvertently overwrite unrelated history.
- When explicitly authorized in a *future* operations session, code may delegate only to existing scripts/spot_v4_capital_rotation_backfill_v1.py with --intervals 1d --workers 1 --start <observed cutoff date> --archive-end <yesterday UTC> and exact source SHA. It does **not** introduce any new network collector or timer.
- Explicit execution requires --execute, --ack-research-writes, exact git source SHA matching HEAD, clean worktree, canonical /mnt/bottrade-data root. Manual scheduling and resource/provenance approval are separate from this PR.
- After a successful producer exit, verify that every targeted symbol now has the intended final completed UTC D1 cutoff and eight consecutive closes. Exit code 0 from the producer alone is NOT sufficient.
- Data 57 MISSING and 3 September outliers are excluded from this bounded flow; research their history separately. Do not zero-fill or change 36h freshness threshold.

## Operator command — PREVIEW ONLY, no writes

**Do not execute a production write yet.** Once this PR is merged, insert its verified exact merge SHA into the first line below. On the owner VPS SSH terminal:

```bash
git -C /home/bottrade-spot-sync fetch --quiet origin main
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py | sudo python3 - --symbols BTCUSDT ETHUSDT ONEUSDT LSKUSDT --expected-last-date 2026-10-05
```

This is a source-pinned read-only preflight. It never calls the backfill producer without explicit execute flags, and prints only freshness metadata/guard verdicts. Stop if any symbol is BLOCKED.
Do not use stdin piping for live execution; explicit execution must be from a clean, audited exact-SHA checkout, and a separate operations approval is required.

## Binance source references

- Binance Public Data: daily archives normally available the next day; timestamps in Spot historical files after 2025-01-01 are microseconds and the existing history module normalizes to milliseconds.
  https://github.com/binance/binance-public-data/blob/master/README.md
- Binance Spot GET /api/v3/klines supports 1d, UTC timeZone default 0, startTime/endTime, limit <=1000, weight 2; existing code already uses it for recent tail. Do not change market source or add concurrent collectors here.
  https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md

## Test receipt and remaining work

Initial tests SHA: 4a9e1eedc53f41222caf5c6743ff048dfacf551e.
10 unit tests PASS / 0 FAIL; stdlib CLI no-write check PASS; Python syntax PASS; isolated SentinelX /tmp checkout. This does **not** constitute a full repository regression or a real producer recovery run.

DECISION_AUTHORITY=NONE; EXECUTION_EFFECT=NONE; READY/PAPER/Telegram/BE/LIVE mutations=NO.
RUNTIME_DEPLOY=NO; ARCHIVE_WRITES=NO; SCHEDULER_CHANGES=NO; NEW_COLLECTOR=NO.
Rollback: revert this PR merge; no runtime rollback required.

NEXT: separate operator-approved, single-symbol or <=10 symbol dry-run proof on the owner VPS; then an independently authorized bounded producer execution with post-run cutoff validation and T10 coverage remeasurement. Producer scheduler design only after verifying provenance and resource guards. E4/E5B source remains not cutover.


## Subsequent DQ1B resource-gate hardening (2026-10-08)

Production recovery remains **NOT RUN**. The operator preflight showed four sample symbols eligible, but SentinelX observed load1 1.55 then 2.16. A separate follow-up PR adds resource safety limits to the DQ1B wrapper (load1 <= 1.5, MemAvailable >= 3 GiB, disk free >= 120 GiB) and rechecks immediately before producer execution; fail-closed and no threshold override. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_RESOURCE_GUARD_20261008.md`. No archive writes, runtime restart, service mutation or data promotion.


## DQ1B control-plane receipt isolation correction (2026-10-08)

Backfill CLI defaults to global producer state-root even if called for a four-symbol batch. Bounded DQ1B wrapper now explicitly passes a deterministic cohort-specific receipt folder under `control/dq1b_batches/` so neither global `control/universe.json` nor global `control/latest_summary.json` is overwritten. Existing /usr/bin/python3 lacks pandas; root operator should use the existing project venv Python when separately authorized. Refer to `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_ISOLATED_BATCH_RECEIPT_20261008.md`. No producer run in this source PR.
