# BS Lifecycle L3 Integrity Preflight — 20 Oktober 2026

Change ID: BS_ROADMAP_L3_INTEGRITY_PREFLIGHT_20261020.
Authority: Operations read-only. Stacked after research R2 PR #1327, NOT a new scanner, stage writer or READY authority. No root action performed, no production mutation.

## Roadmap origin
Canonical owner-approved docs/plans/SPOT_V4_EIGHT_STAGE_FOURTEEN_PATTERN_THREE_LANE_LIFECYCLE_ROADMAP_20261011.md sets L0–L7 and exact 8 stages, 14 named **chart patterns** (different from 14 Strategy Matrix cells) and FAST/MEDIUM/SWING. Existing Phase1 Opportunity source already contains stage replay/receipts; prior PR #1131 and #1153 developed 14 patterns and L3 owner stage/source with release gates. Do NOT build duplicate stage engine.

## Current VPS evidence (read-only)
As of Oct 20 ~03:09 UTC, owner stage receipt diagnostics: status WAIT_SOURCE_PROVENANCE, reason EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED, checked=0. Existing Stage ledger contained 81 / 81 valid JSON+receipt SHA, 79 PRE_GAINER and 2 EARLY_IGNITION, both PRE_GAINER -> EARLY_IGNITION with source timestamps Oct 19, context_snapshot_rollover_verified true, stage_carryover_authorized true. These two genuine original ledger receipts are stronger than outdated Oct13 zero-transition handoff, but do not prove all eight stages are naturally working or current coin per-lane status. Stage state last receipt is historical and MUST NOT be presented as current.

The main Stage ledger is root-owned but readable; private Pattern/Lane ledger and lock are root-owned 0600. SentinelX non-root UID 994 cannot read Pattern/Lane ledger. This **does not itself prove** the actual root producer fails on permissions; current writer's generic error handler catches OSError, ValueError, TypeError and KeyError from more than one path. A root read-only hash/size check and owner runtime/user verification are required to isolate exact error. No chmod/chown, truncate, repair, delete or replay of ledger authorized.

Root-private Pattern/Lane file observed metadata size 7,976,305 bytes (owner existing pre-read limit 8,000,000). It is approaching the limit; its contents/hashes are not independently verified. Do NOT assert size is already exceeded. No unreviewed threshold increase or reset.

## R3 deliverable
scripts/ops/spot_v4_l3_integrity_preflight_readonly_20261020.py is a one-shot *read-only* diagnostic inside existing ops. It checks exact 8 stage names and 14 pattern taxonomy count, original stage receipt SHA-256, duplicate IDs, previous receipt episode/Stage/closed-bar monotonicity and Pattern/Lane receipt hashes, original size and regular-file safety, and latest diagnostic status. Output contains ONLY counts and reason codes; no raw receipt content, token, account or symbol listing. It NEVER alters generation, candidate stage, signal, READY, SL, TP, PAPER, Telegram, BE, LIVE, timers, state files, root UID or scheduler. Exit status HOLD if any source unverified. Does not claim successful per-lane state classification from ledger integrity alone.

### Runbook (requires separate operator authorization)
Do not execute unmerged/unreviewed script as root from a mutable workspace. Once reviewed and pinned to exact Git commit/file SHA, operator can run an isolated root-private copy to READ ONLY the original stage root:
 /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1
Report only the sanitized JSON result. Do not share ledger rows or file contents.

## Next work in roadmap, after diagnostics
1. Determine why current native Pattern/Lane ledger or stage writer returns WAIT_SOURCE_PROVENANCE: root check of hashed native log, size, lock and actual effective writer UID; do not mutate or replay old receipts.
2. Prove real L3 cross-snapshot continuity and observed native current stage/pattern/FAST/MEDIUM/SWING source joins. Pre-existing historical evidence does not imply present source freshness. Correct issue **within existing Opportunity owner** if reproduced, test adversarial duplicate/out-of-order/cross-episode and HOLD on unrelated paths.
3. Add lifecycle current-stage, previous-stage, reason, next-trigger, source freshness in **existing** read models from owner events; per-lane Regime/Location and BTC micro/RS/buyer remain independent evidence with UNKNOWN gaps.
4. Verify L0/S8 protected PAPER-only release gates before any shared deployment. L6 realistic replay ERA/GMX/GTC/AMP/EDU plus losers, holdout, false negatives and economic calibration; L7 reviewed exact-SHA.
5. User intent: eliminate inappropriate READY in ranging/base/demand-in-formation, adapt target and market/WAIT_RETEST/limit suggestion, protect GMX/ERA valid movers; BS NEVER executes exchange orders.

Binance official Spot market API: https://developers.binance.com/en/docs/products/spot/rest-api (no Binance request in R3). Main SOP Library SOP-ANALISIS-CRYPTO-v2.1.md, V2.2 entry timing addendum observational.

Governance: RESEARCH_ONLY=YES; LIVE_TRADING=FALSE; READY_MUTATION=NO; TP_MUTATION=NO; SL_MUTATION=NO; PAPER_MUTATION=NO; TELEGRAM_MUTATION=NO; BE_MUTATION=NO; ROOT_ACTION=NO; DEPLOY=NO; NEW_SCHEDULER=NO.

## QA receipt — exact Git source through SentinelX

- Exact Git blob source SHA1 `62f6e4ce1ff9dcb72e3ae1e0085c98061443f9f6`, test blob `5c9f580bd2f6e0b3ba266431528f4e118dbb26fa`.
- Isolated stdlib unittest from the exact re-fetched Git source: **12 PASS / 0 FAIL**, ResourceWarning treated as error.
- Same exact source executed READ ONLY via SentinelX non-root against owner active Stage root: `status=HOLD`; Stage 81/81 SHA-valid, 79 PRE_GAINER / 2 EARLY_IGNITION, 2 causal stage transitions, 2 context rollovers; private Native Pattern/Lane returned `ACCESS_REQUIRED`; latest cycle `WAIT_SOURCE_PROVENANCE / EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED`, checked 0.
- Root-private native receipt validation and effective production writer identity STILL NOT VERIFIED; generic latest-cycle error alone does not certify underlying ledger corruption.
- This doc-only commit did not change source/test blobs. No runtime source, owner state, permissions, ledger, root, timers, PAPER, READY, TP, SL, Telegram or BE touched.

## Root-level SentinelX verification — 2026-10-20 (updated finding)

**Correction to earlier runbook:** SentinelX `sentinel_script_run(sudo=true)` successfully ran the read-only inspection itself, effective UID 0. Operator does NOT need to execute a manual root command to obtain this report. No persistent permissions were altered.

- Original Stage ledger: 81 signed/hash-valid receipts, 79 PRE_GAINER, 2 EARLY_IGNITION, 2 context rollover Stage transitions; status VERIFIED.
- Original Native Pattern/Lane ledger: 287 signed/hash-valid receipts; status VERIFIED. File size 7,976,305 bytes with existing owner hard limit 8,000,000 bytes. Remaining 23,695 bytes; **smallest** of all 287 historical native records is 27,457 bytes. All previously observed record sizes exceed the remaining budget. No row deleted or printed.
- Source `scripts/spot_v4_unified_opportunity_v1.py`: append checks `os.fstat(fd).st_size + len(payload) > 8_000_000` and raises `ValueError("NATIVE_LEDGER_MAX_BYTES")`, then the enclosing generic handler publishes `EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED`. The observed capacity shortfall provides a **high-confidence explanation if a new native receipt was attempted**. The exact failed stack trace and new payload were not captured, so do not claim certainty about the precise failing statement.
- Latest diagnostic at root read: `WAIT_SOURCE_PROVENANCE`, `EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED`, checked 0. This is NOT evidence that stored hashes are corrupt.
- R3 read-only preflight now distinguishes `NATIVE_REMAINING_SPACE_BELOW_ALL_PREVIOUS_RECEIPTS` from hash or permission failure and accepts the actual owner success string `PASS_RESEARCH_STAGE_RECEIPT_CYCLE` instead of an incorrect exact `PASS` comparison.
- Re-fetched exact Git code and tests: **14 PASS, 0 FAIL**, including warning-as-error, source blob `128767a01ad3520dc4ed5aeef9f25b4367354910`, tests blob `188dbf89ba1b82ad48320da31b7e1123425e3c21`. Root executed same exact Git source read-only and returned both VERIFIED ledgers plus capacity/cycle HOLD.

**Next corrective engineering session:** do NOT truncate, delete, chmod/chown, silently increase cap or overwrite signed native records. Review existing owner for compatible **bounded archival/rotation** preserving exact receipt hashes/IDs, immutable chain, read-only recovery, atomic crash safety, lock/fsync, backup-and-restore, and regression under full ledger including positive GMX/ERA-type opportunity continuity. Keep native watcher fail-closed until policy and source lineage are reviewed. Verify historical archived rows and same-generation owner evidence before any release. No automatic stage promotion, READY, PAPER, TP/SL, BE or LIVE changes.
