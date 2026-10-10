# BOTTRADE Spot V4 — Capital Rotation V2 DQ1B Root-Local Operator Handoff

**Date:** 2026-10-08 WIB. **Scope:** one PR, operator procedure only.  
**Source baseline:** Git main 04a7749bdb30c89d8d3f424f46affb85670e1a98.  
**Canonical bounded wrapper pin:** 26a55c057b73dc4a0659682c92db451b434c29e9 (PR #996).  
**Work mode:** research archive maintenance, no trading authority, no runtime cutover.

## Status at last read-only audit

- DQ1B operator proof dated 2026-10-08T05:05:13Z: BTCUSDT, ETHUSDT, ONEUSDT and LSKUSDT eligible; 8 contiguous D1 closes, cutoff Oct 5, target Oct 7; load1 1.088 and resource guard pass **at that instant only**.
- SentinelX latest read-only 2026-10-08T05:26:00Z: load1=1.37, MemAvailable=7,627,560 KiB, archive disk free=214,355,804,160 bytes, no known backfill process; source main had moved to 04a7749bdb30c89d8d3f424f46affb85670e1a98 with unrelated Macro Calendar changes.
- Runtime research output still predates E4/E5B cutover; no fresh D1 archive recovery yet.
- DQ1A diagnostics had 466 folder symbols, 409 stale, 57 missing; prior global producer manifest has 604 symbols. Taxonomy T10 frozen count 390, not interchangeable with archive cohort.

## Exact-SHA root operator procedure

New file: `scripts/spot_v4_capital_rotation_dq1b_operator_bounded_run_20261008.sh`. Operator runs **from owned VPS SSH shell**, fetching the operator shell script from its exact Git **merge SHA** after this PR merges. Example shape (replace MERGE_SHA with confirmed merge SHA):

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch --quiet origin main &&
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_operator_bounded_run_20261008.sh |
  sudo -H bash -s -- --preview
```

`--preview` is the safe default and does not run the producer. For an explicitly
authorized write (separate owner decision), replace the final mode with:

```text
sudo -H bash -s -- --execute --ack-research-writes
```

This **does write research-only D1 archive/manifest files** if and only if all
guards pass. Do not execute it automatically from ChatGPT or SentinelX;
operator's authorized root SSH access is the intended boundary.

### Hard stops and confinement

- Root only; UTC date must equal **2026-10-08**. If the command is run on a later date, stop; this older cutoff should not be reused unreviewed.
- Clones Git into root-owned `/tmp/spot-dq1b-operator-XXXXXXXX`, verifies and detaches exactly commit `26a55c05...`, checks clean tracked working tree, cleans only this temporary directory at exit.
- Imports canonical producer through existing project Python
  `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`; does not install packages.
- Preview requires `eligible_to_execute=true`, `resource_guard.passed=true`,
  exact target `2026-10-07`, and exactly four symbols.
- Explicit execute mode refuses another active canonical producer, snapshots
  hashes of the **global** `control/universe.json` and `control/latest_summary.json` (or their ABSENT state), invokes wrapper in 10-minute timeout with CPU niceness 15.
- Wrapper rechecks load1 <=1.5, MemAvailable >=3GiB, data free >=120GiB immediately before producer, and enforces 1D-only, one worker, isolated `control/dq1b_batches/` receipts, exact SHA, no mixed or missing bars.
- Even if legacy producer exits 0, wrapper checks Oct 7 completed daily cutoff and eight-bar continuity for all four symbols. Any failure is nonzero. No automatic retry.
- Operator script compares global control receipt hashes after producer and hard-fails if altered. This proves nonmutation only for this batch's observed run.
- No scheduler, service, trading orders, READY/PAPER/Telegram/BE/live, E4/E5B cutover or new network collector.
- SUCCESS on **four symbols is not T10 7D recovery**. Do not generalize.

## Test evidence

Initial source HEAD: `79fe798ee0f085c986594f35e3b0beff4fe2a994`.
Isolated SentinelX temporary Git clone:
- Operator shell: 5/5 PASS (`bash -n`, required ACK, nonroot preview refuses, pinned guard wiring, no unconditional service commands).
- DQ1B producer wrapper: 16/16 PASS.
- Exact pinned #996 checkout and canonical producer import with existing project venv: PASS (previous verified).
- **Actual root operator execution: NOT RUN**; **archive writes: NONE**;
  full suite/forward validation: NOT RUN.

## Source documentation and rollback

Previously merged #991/#992/#993/#995/#996 should not be reopened or rerun.
Operator-only runbook added here, source backfill and resource guards unchanged.
Rollback = revert this docs/script/tests-only PR. No runtime rollback needed.
Next step = owner provides preview output or approved bounded execution receipt;
then verify isolated batch control manifest, unchanged global control hash and
four sample `AVAILABLE` readings from 7D consumer. Then T10-wide DQ1
recovery requires its own cohort-safe plan and audit.


## DQ1B preview resource-status clarification — 2026-10-08

The owner preview of 2026-10-08T05:35:49Z evaluated four BTC/ETH/ONE/LSK symbols as eligible but load1=1.638671875 exceeded the fail-closed limit of 1.5. No write occurred; the previous owner runbook produced an unhelpful Python `AssertionError: RESOURCE_GUARD_BLOCKED` from an inline preview parser.

This PR makes the output deterministic and operator-readable. On blocked resources the inline preview validator now emits:

```text
FINAL_STATUS=WAIT_RESOURCE
REASON=LOAD1_ABOVE_1_5
ARCHIVE_WRITES=NO
ACTION=RETRY_PREFLIGHT
```

The validator exits 21, and `set -e -o pipefail` prevents execution. Missing/invalid resource data similarly fails closed with `REASON=RESOURCE_GUARD_BLOCKED`. A passing validator still prints `OPERATOR_PREFLIGHT_PASS=YES`. It does **not** change load/memory/disk thresholds, signal authority, the four-symbol D1 producer, isolated receipt root, pinned SHA, scheduler, or any downstream data.

Testing (isolated SentinelX Git clone at commit `35e637674ad58c382be3330dd150806ffbb50f9e` before doc updates): **30/30 PASS** (8 operator runbook including blocked/missing/pass validation +16 DQ1B +6 DQ1A), `bash -n` PASS. The first test attempt exposed a test-only inline-code extractor error; fixed in subsequent commit and the full relevant suite passed. Full repository regression not run. No root execution, archive write, production deploy, LIVE/READY/PAPER/Telegram/BE change.

Next: run exact merged-SHA runbook in root-owned VPS SSH in `--preview` mode only; do not run `--execute` until a fresh resource PASS and explicit owner approval. If the UTC date changes, the existing date guard requires a new reviewed recovery plan. Four sample symbols do not establish valid T10-wide 7D coverage.


## Follow-up: DQ1B capacity evidence audit (2026-10-08)

A separate research-only PR adds `scripts/spot_v4_capital_rotation_dq1b_capacity_audit_v1.py` to observe host 1m load, 6-CPU headroom, CPU/IO/memory PSI, and service cgroup quota/throttling without authorizing D1 recovery. Point samples showed load1 roughly 0.96–2.04 and CPU PSI some avg60 roughly 21.82–30.32%, sometimes with 60–79% CPU idle; these metrics are **not** a basis for raising the conservative load1<=1.5 guard. Keep owner-only exact SHA and resource/archival fail-closed preflight. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_CAPACITY_AUDIT_20261008.md`. No producer execution, archive writes or runtime cutover.
