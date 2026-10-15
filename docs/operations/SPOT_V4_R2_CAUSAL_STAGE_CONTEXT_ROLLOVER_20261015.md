# R2 Stage — signed same-episode Market Context snapshot rollover (2026-10-15)

**Scope:** existing Unified BS Opportunity Stage WATCH receipt owner. Source-only stacked on PR #1153 (`2748d767650b23ac066686e9d56daba4580c8bf1`). **No production BS/PAPER/Telegram/BE/LIVE cutover**, no scheduler, no new owner or permission change. SOP-ANALISIS-CRYPTO-v2.1 is the evidence requirements reference; v2.2 entry timing remains downstream, not an authority in Stage WATCH.

## Actual observed problem

The running observation ledger had 36 append-only Stage receipts by 2026-10-15: CFGUSDT repeated PRE_GAINER at the **same 1H close** under an unchanged opportunity ID but three different Market Context IDs. The canonical Market Context ID is `_snapshot_id(opportunity_id, observed_at)`; its `observed_at` varies each cycle. The old receipt writer discarded all prior stages whenever the snapshot ID rotated. Result: Stage never legitimately advanced to EARLY_IGNITION/PULLBACK unless two different stage facts occurred with the identical snapshot ID. This is an **identity key mismatch**, not proof of pump, pattern or profitability.

## Narrow source fix

Existing owner now treats the *same Opportunity ID and episode index* as the stable Stage lineage. A changed Market Context ID may cross only with all current gates:

1. Current owner snapshots Opportunity→MarketContext→Phase3→Generation match exact identity, and Native 1H uses the current snapshot as-of.
2. Previous Stage receipt is SHA256-valid, model/status/authority valid, identical symbol, opportunity and episode; its Stage observation has the identical previous context and a legal Stage.
3. Both context IDs recalculate correctly from their respective actual observed_at times, and observed_at strictly increases (no forged context hash). Both previous/current source as-of timestamps remain ordered; old closed candle precedes new 1H closed candle.
4. Signed previous source and Stage evaluated timestamps cannot come from the future. A 24h age limit rejects stale cross-snapshot continuation.
5. Only then, an **observation-only** prior Stage is rebound to the already-attested current Market Context for a fresh Stage fact and legal State transition. Output receipt retains original `previous_market_context_id`, `previous_receipt_id`, `context_snapshot_rollover_verified=True`, `stage_carryover_authorized=True`; all READY/PAPER/BE/LIVE mutation flags stay False. No reuse without a genuinely new closed 1H bar. Original previous receipt is never rewritten. The owner cycle diagnostics now counts `context_snapshot_rollovers_verified`; the receipt source hash list also includes the Market Context ID derivation module.

A different Opportunity ID/episode still resets Stage. Tampered receipt, invalid source chronology, stale predecessor, future candles, broken support or missing Native inputs **fail closed**. Binance Spot public klines remain read-only and no exchange-order API changes occur. The original schema name is retained; the Stage carryover boolean now records **only verified signed same-episode cross-snapshot observation**, not trading authorization. Ledger hash determinism and append-only idempotence remain.

## Verification

- Targeted original owner writer + signed receipt + diagnostics: **33/33 PASS**.
- Wider movement lifecycle, 14-Pattern geometry contract, native 1H/4H/1D, three-Lane WATCH and four-coin as-of: **344/344 PASS** (3 pre-existing NumPy deprecation warnings).
- S8 credential child environment, hotpath opt-in, immutable source-staging negative gates, Phase3/Generation evidence and archive gates: **88/88 PASS**. Total **432 PASS**.
- Positive actual writer test: first PRE_GAINER at original market context, new observed snapshot + genuine newer closed 1H confirmed bullish pattern yields **EARLY_IGNITION** linked to signed first receipt; repeat retry appends **zero** duplicates.
- Negative: rotated snapshot but same close remains blocked; modified previous receipt hash and episode reset blocked; no READY or orders created.

## Remaining R2/3-goal requirements

**SOURCE PATCH ONLY — NOT DEPLOYED.** The current active production Web R1 is correct and untouched. This branch still requires PR #1153 integration with latest main, whole-S8/S7 security regression, new exact merged SHA staging, actual writer-state coherent snapshot and independently verified rollback before any R2 producer cutover. A single natural 1H Stage transition and per-coin Native Pattern packets must be observed, not fabricated. Web R1 currently intentionally hardcodes Stage/Pattern as unavailable; a separate source-truth exact-identity GET bridge must be completed before UI is fully usable. Lane FAST/MEDIUM/SWING still requires exact-generation arbitration and ONLY READY plans can surface Entry/SL/TP. No PR #1203 WAL coupling.

**STATUS:** `R2_SIGNED_SNAPSHOT_CONTEXT_CONTINUITY_SOURCE_TESTS_PASS / R2_RUNTIME_NOT_DEPLOYED / FULL_THREE_OBJECTIVES_NOT_DONE`.
