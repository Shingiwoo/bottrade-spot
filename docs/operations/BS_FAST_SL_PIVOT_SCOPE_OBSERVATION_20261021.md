# FAST SL causal pivot-scope diagnostic — October 21, 2026

**Scope and disposition:** REPAIR IN GIT / 11 TARGETED TESTS PASS / DEPLOY HOLD. Previous PR #1402 annotation placement is superseded by this hash-isolation correction. Existing Phase-6 owner only; annotation does not change entry, stop, target, READY, PAPER, Telegram, BE or LIVE. No runtime files, timers, services or order actions were modified.

## AUDIT
Previous four-coin conditional historical first-hit proxy: GMX TP1-first; GTC, AMP and EDU SL-first. Original `BS_FAST_SL_FIRST_CAUSAL_FORENSIC_20261017.md` explains AMP/EDU pivot-touch stops, GTC buffered-loss, and GMX positive even though the stop is above deeper 15m thesis. These outcomes are **not actual fill or economic profit evidence**. A wider universal SL would be unsupported.
SOP ANALISIS CRYPTO v2.1 is canonical. Entry timing v2.2 remains shadow. Binance Spot market klines and exchange `PRICE_FILTER` must be revalidated before economic SL decisions.

## REPAIR
Added source-only `_sl_pivot_scope_observation` inside existing `screener_v33/spot_v4/final_qualification_research_v1.py`. **Original PR #1402** attached `sl_pivot_scope_observation` to `invalidation_selection`; this was unsafe for plan-hash isolation because Phase-7 and Phase-8 copy that selection into the immutable READY plan. **Corrected source** computes the same FAST diagnostic on the final selected stop but places it at the **top-level Phase-6 row** (`sl_pivot_scope_observation`), explicitly outside the canonical selection. The existing SNR stop selector and its output remain byte-for-byte equivalent at the AST level. It distinguishes `UNBUFFERED_SWING_TOUCH`, below/above 5m execution pivot, and deeper 15m thesis scope. Missing, unverified, future 5m pivot remains UNKNOWN. Numeric equality means the exact preexisting source price, not tolerance derived from an unknown tick size. No widening, requalification, new gate or claimed buffer safety. Existing support status retains its narrow original meaning and is not a comprehensive swing-buffer safety guarantee.

## TEST
`tests/test_spot_v4_fast_sl_pivot_scope_observation_v1.py` — 11 standalone stdlib causal function tests: GMX/GTC/AMP/EDU, future confirmed pivot, missing causal pivots, existing SNR reselection, and non-LONG. Exact corrected Git candidate in-memory on VPS: **11/11 PASS**. Added protection for frozen AST hash of original `_support_safe_invalidation`, isolated Phase-6 metadata, and absence of this diagnostic field in Phase-7/8 consumer source. No paid GitHub Actions were used. Not full regression, live natural-cycle verification, or verified PnL.

## DEPLOY / VERIFY — HOLD
Git main prior source = Phase6 schema 1.11.0 / SHA256 `61f363e05155c958bf5ae020eedc3e0b936236a03eeaff620e6754af5f2420f5`.
Production original `/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/final_qualification_research_v1.py` = schema **1.10.0** / SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`.
Exact difference includes Git Sonar lineage fields and event provenance missing in active file. This is **production source drift**, not an authorization to copy whole Git source; file/ancestors are writable under SentinelX identity, which by itself does not pass root-trust or controlled release gates.
Before any production cutover: reconcile original source/version, hash-pinned exact release and dependency/owner provenance; targeted plus full regression; certified rollback and stopped affected writer, natural verified original cycle, exact count parity, and unchanged READY/BE/LIVE. No deployment was attempted.

**Audit=PASS; Repair=PASS (source and Phase-8 hash isolation); Test=11/11; Deploy=HOLD; Verify=runtime untouched.**

## Follow-up integration correction and cutover blocker (same day)
The active Unified BS `spot-v4-unified-bs-v1.service` is a **root** service and current Phase-6 active source is UID 994 / mode **0660** at `/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/final_qualification_research_v1.py`. It remains writable to non-root. Runtime `SOURCE_GIT_SHA` and `ACTIVE_OWNER.json.source_git_sha` report `851e6ed825f59e2dd470e81956a220a84fe9269d` from August, not exact active file provenance. No R2 root-trusted immutable release, scoped writer drain, rollback and natural-cycle acceptance is proven for the corrected branch. **NO direct file replacement, git checkout over active app, sudo from agent, service pause, READY replan, PAPER reset or live order change**. Verify trust and release packaging under the existing R2 procedure before attempting deployment. Root commands remain operator-owned when genuinely needed.

