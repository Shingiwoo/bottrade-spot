# Capital Rotation P0 — Production Runner Wiring & Isolated Source Acceptance

Date: 2026-10-21
Change ID: SPOT_V4_CAPITAL_ROTATION_P0_PRODUCER_WIRING_PROOF_20261021
Status: **SOURCE DIAGNOSTIC PASS / PRODUCTION DEPLOY HOLD**

## Frozen system boundary

This is a repair inside existing Market Data & Intelligence / Capital Rotation, with the existing Canonical Signal Dev PAPER consumer as operational scheduler owner. `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` prohibits a replacement or parallel producer, new collector, timer, BUY decision, or new READY/PAPER owner.

The existing root-owned `spot-v4-canonical-signal-dev-paper-v1.service` uses `/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_canonical_signal_dev_paper_v1.py`. Its original `_run_capital_rotation_shadow_sidecar()` invokes `app/scripts/spot_v4_capital_rotation_shadow_v1.py` as a **10-second timeout fail-open subprocess**. The same PAPER owner has a one-minute timer. The sidecar is non-authoritative but **shares an operational launch path with PAPER**; no hot-file replacement or unscheduled re-run of the root PAPER script is authorized in this source-only change.

## Reproduced current production facts

- Existing page and REST `http://127.0.0.1:8877/capital-rotation`, `/api/v2/capital-rotation`, `/health` returned HTTP 200 after 8877 recovered, 390 candidates and 20 sectors, trading decision authority `NONE`.
- Production original runner SHA-256: `5733295ce2f5ce9e7fe4c6222385c9ba0e167cb6858199e7de63da6be1a2a61f`; audited via AST, **does not pass `unified_market_context` into `build_live_context`**.
- Original production source reads Micro Sonar, Unified Attention, Major Mover, Fast Qualification, Entry Decision but omits Unified Market Context. Root original source and runner are dated 2026-10-07.
- Existing Git `main` Capital Rotation source already **contains** strict causal 1H RS adapter, multi-horizon projection, sector multi-horizon breadth, and bounded OI/flow/structure adapters. No new calculator should be built to fix this.
- 69 valid 1H RS symbols at upstream `research/spot_v4_unified_market_context_v1/latest.json`; zero 1H Live RS published in current production Capital Rotation.

## Isolated full runner dry-run

Ran the current Git source from isolated checkout SHA `1f49d8921990de8ac4ab933ebb733bb72c76db8e`, **without** copying/restarting production code and with `--state-root` under:

`/mnt/spot/ext/tmp/cr-p0-dryrun-20261021-Wn1Mi9`

The source checkout was a QA branch whose Capital Rotation runner/module blobs matched inspected current Git sources; this was **not** a production deployment.

Observed from generated JSON (not invented scores):

| Field | Isolated result |
| --- | --- |
| Candidate count / sectors | 390 / 20 |
| Shadow schema / Live Context schema | 1.8.0 / 1.7.0 |
| Taxonomy classified coverage | 100% |
| Source RS 1H available | 69 |
| Candidate Live RS score non-null | **68** (candidate overlap) |
| Structure / Room / Base score non-null | 2 / 6 / 5 |
| OI reservoir / impulse | 6 / 6 |
| Immediate buy-flow score | **0** |
| Flow-source evidence | 304 MISSING / 6 PARTIAL |
| Downstream trading authority | NONE; READY/PAPER/Telegram/BE/live mutations false |

The isolated source can recover RS coverage, but research shadow state may change materially: its `HYPER_ARMED` count at the sample was 1, and its other categories differed from production. **Do not assert exact same-state parity or promote signals to trading authority.**

### Multi-horizon sector source truth

The Git implementation has `breadth_positive_1h/4h/24h/7d` and `sector_excess_vs_btc_*` fields. Isolated source data produced breadth non-null for **17/20 sectors (1H)**, **17/20 (4H)**, **18/20 (24H)**, and **0/20 (7D)**. Coverage for observed sector members was low (1H/4H maximum around 33%, 24H maximum around 37.5%); available values must display their denominator and never be treated as fully representative.

The `daily_return_cache.json` showed **406/406 `STALE_REJECTED`**. Source `capital_rotation_v1/normalized/1d` has monthly files, but the current BTC daily October file was last updated near Oct 6. **7D cannot be repaired by changing a UI label**. Recover freshness using existing shared data owner, then replay with causal closed-bar validation; no new Binance collector.

## One bounded source-only change this PR

Existing on-demand audit `scripts/spot_v4_capital_rotation_p0_runtime_audit_v1.py` now reads the original runner as raw bytes, records SHA-256 and AST-checks whether `build_live_context` is wired to `unified_market_context`. It neither imports nor executes original root code and does not write production state.

New statuses:
- `LEGACY_NO_UMC_WIRING` -> BLOCKER; confirmed on actual VPS original runner.
- `CAUSAL_UMC_WIRED` -> source wiring exists (not evidence of working upstream data).
- `UNREADABLE_OR_MISSING` -> unknown; do not invent a legacy defect.
- `SOURCE_PARSE_ERROR` -> BLOCKER.

Tests include deterministic legacy/wired/missing-source cases and prior RS stale/future and no-authority cases. On exact isolated current checkout, **40 focused tests PASS** (P0, shadow, RS adapter, multi-horizon and scoring).

## Release gate (not satisfied here)

The next source-to-production cutover **must**:
1. Resolve and attest exact Git base/HEAD, all transitive Capital Rotation modules, the original runner, and root-owned active execution path; no broad overwrite of `app/`.
2. Ensure original PAPER source, running service, ledger/READY/Telegram/BE and unrelated mutable state are not altered; source dependency isolation against the active root PAPER runner.
3. Stage only the exact reviewed blobs to a **root-trusted immutable candidate**, with originals backed up plus tested rollback and permission/ownership proof.
4. Run genuine regression, negative causal tests, original producer compatibility and guarded natural-cycle acceptance under existing authority; do **not** disable the PAPER timer without a scoped controlled plan.
5. Verify after any separately authorized cutover: fresh HTTP 200, schema parity, RS non-null for overlapping valid upstream symbols, source provenance, no fabricated 7D and unchanged READY/PAPER/BE/live-order protection.
6. If any preflight cannot be proven by the accessible operator identity, status remains `HOLD_PRODUCTION_DEPLOY`; prepare precise reviewed operator root action, do not use untrusted nonroot code in a root-run service.

## Roadmap status

P0 **partial**: cause proven and current source evidence dry-run PASS; original production integration/deploy HOLD, daily input freshness still STALE. P1 breadth source exists but **not accepted for the full live 390 universe**. P2–P6 remain planned. API budget remains $0; no new timer or collector.
