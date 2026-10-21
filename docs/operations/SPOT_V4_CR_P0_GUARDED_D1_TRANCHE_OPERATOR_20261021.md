# Capital Rotation P0 — Guarded D1 Tranche Operator (source-only)

Date: 2026-10-21 (WIB)
Change ID: `SPOT_V4_CR_P0_D1_GUARDED_TRANCHE_OPERATOR_20261021`
Release state: **AUDIT PASS, REPAIR PASS, TEST PASS, DATA WRITER DEPLOY HOLD**.

## Existing owner, sequence and scope

User's sequence: **Audit → Repair → Test → Deploy → Verify** for EACH independently shippable change; any gate failure means HOLD or rollback. This change adds an on-demand guarded operator for a single 1–4 day D1 tranche to the **existing** Capital Rotation market-data owner (#1); it calls the same canonical `scripts/spot_v4_capital_rotation_backfill_v1.py` under a single worker and no REST tail. It creates **no daemon, scheduler, background monitor, collector, new Web page or trading decision**.

Original DQ1B MAX_MISSING_DAYS=4 remains unchanged; the previously constructed 4+4+4+3-day preview is not authorization to execute. This operator requires its own per-tranche 8-day prior continuity, expected historical checkpoint and root protected source gates. An outstanding 15-day backlog must never be offered to the old DQ1B writer as a single request.

## Verified original VPS evidence

- 466 original D1 symbol directories; 406 October partitions closed last on Oct 5; 60 directories with no October partition.
- BTC/ETH each have 8+ causal closed daily candles spanning September and October. Original DQ1B month rollover bug was repaired in source PR #1384.
- At 2026-10-21 15:12 WIB, preview BTCUSDT + ETHUSDT, expected Oct5, end Oct9: symbol continuity **PASS**, `closed_days=4`, resources **FAIL**. Sample: load1 2.31 (max 1.5); free disk about 115.8GiB (minimum 120GiB), RAM >3GiB. Resource values are volatile; recheck at execution is mandatory.
- `/mnt/spot/ext/tmp` stores ~12GiB of mixed historical QA / release candidates from several other system owners. No file deletion was approved by this narrow D1 repair. The existing 3.5GB Capital Rotation events.jsonl is a canonical append-only research history: do not truncate.
- Existing `/app` PAPER source is nonroot-writable; **do not execute a root data writer from there**. The operator specifically checks a protected checkout under `/opt/spot-v4-trusted-releases`, root identity, root-only release directories, exact Git commit, clean tracked source and required canonical imported dependencies.

## Source-only operator contract

`scripts/ops/spot_v4_cr_p0_d1_guarded_tranche_operator_v1.py`:
- Default mode is a read-only preview: no network, no storage changes, no permission to execute even on favorable preview.
- Required symbols 1–10, distinct uppercase USDT. Explicit `expected_last_date` and `tranche_end`: end must be latest *closed* UTC D1 or earlier, 1–4 days after expected. Latest original archive cutoff must match expected exactly; 8 existing consecutive closed candles must exist per symbol.
- `--execute` requires `--ack-research-writes` and exact `--approved-source-sha`, current root EUID, canonical data root, no synthetic `--evaluated-at`, unmodified original limits, and proven immutable root-only release of the existing Git owner.
- Rechecks load1<=1.5, free disk>=120GiB, available RAM>=3GiB and source contiguity *immediately* before running, under a file lock. Existing underlying Binance Spot archive reader only; `--intervals 1d --workers 1 --no-rest-tail`, bounded retries.
- Records before-images of only the affected monthly normalized D1 partition and existing symbol 1d manifest into a protected root backup, checks SHA after copy. On source/protocol/write/closed-bar acceptance failure, restores original bytes, owner UID/GID and mode by atomic replace, or hard-fails for manual inspection if restore verification fails. Backup remains for manual audit.
- Successful outcome requires each symbol reaches exactly `tranche_end` with 8 contiguous closed D1 bars. It does not assert full 390/406 symbol coverage or P1 7D sector readiness.
- No automatic restart, timer, PAPER/READY/BE/Telegram/live order mutations. No paid API.

## Required protected deployment path — NOT YET APPROVED

1. Copy exact reviewed merged source Git to root-owned non-root-accessible release `/opt/spot-v4-trusted-releases/<verified_sha>`. Confirm root-only 0700 trusted ancestry, no writable Git or imported source files, SHA and tracked cleanliness, trusted interpreter, no symlink.
2. Confirm resource PASS **twice** and single writer, then pre-backup hash receipt. No force flag, no threshold reduction and no deletion of other teams' QA/replay candidates to manufacture free space.
3. Start with BTCUSDT then ETHUSDT if practical (smaller symbol batch); verify 4 closed UTC bars of Oct6–9 and stable original manifests. If a batch fails: rollback snapshot; if rollback fails: escalate HOLD, do not proceed.
4. Then individual sequential windows Oct10–13, Oct14–17, Oct18–20, each gated by previous checkpoint. For full-sector 7D readiness separately check member denominator, observed coverage, source as-of and all relevant coin D1 freshness.
5. Production `DEPLOY` and `VERIFY` remain **HOLD** until resources and immutable release checks actually pass. A Git merge is not a live archive backfill.

## Source QA and evidence

51 focused regression tests PASS (new 15 guarded-operator tests plus existing planner/history/DQ1B), including missing/mismatched source, open candle, too many symbols, >=5 days, rollback restoring original byte content, and execution refusal. SHA/source pin and resource gates operate even with SentinelX full sudo/root permissions.

No archive write, network download or service change was performed by this PR. Existing Web 8877 continues to display accurate `STALE/NOT_READY_SOURCE_STALE` and causal read-only RS 1H. No extra cost.
