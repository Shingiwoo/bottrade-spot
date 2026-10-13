# P1.1 T9 — One-shot run attribution fail-closed gate

Date 2026-10-14 WIB. Parent PR #1192 (T8 head f348f2681c850618ba4bfe936839ffbd5fd0ec7a). Main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. Scope: BS-only source QA; NO root, natural run, service/unit/pointer change, marker, PAPER/LIVE/BE/Telegram, trading or market API mutation.

## Confirmed source risk
T8 prevented a first PRE_GAINER seed from being reported as a Stage transition. However T8 used only V2 ledger before/after and evaluated_at >= reserved_at to return OBSERVED_V2_STAGE_WATCH_ONLY / exit 0. V2 receipts have native 1H causal identity, immutable hashes and chain, but no natural one-shot run_id or trusted process-to-receipt attestation. Another independently approved BS owner could append a genuinely valid transition in the same window and produce a false acceptance success for the particular transient. Source lineage is not process attribution.

## Narrow safe response
- Retain full hash, chain, prefix, source SHA, date, native event and episode parent validations.
- Native transitioned V2 row during window is **UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY** with run_provenance_verified=false, exit **3**; observed native WATCH research event does not imply that the one-shot itself produced it.
- Empty and seed-only states remain exit **3**. Failure and prior legacy OBSERVED_V2_STAGE_WATCH_ONLY now exit **4**. Operator deliberately has **no exit 0 path** until a future independent per-run proof gate.
- No change to Stage V1/V2 writers, schemas, S8 55-second Stage child timeout, immutable staging operators, release unit pointers, READY/PAPER/BE/LIVE/Telegram, Futures or market request code.
- One old T4 synthetic CLI assertion is updated only to reject stale exit-zero status; historical T4 test receipts remain untouched.
- New negative tests prove concurrent-writer-shaped native transition cannot confer positive once outcome, plus mixed seed/transition, seed-only, CLI statuses.

## Next separately authorized gate
Implement a source-reviewed bounded per-run producer attestation: exact systemd transient/cgroup, source SHA, native V2 appended receipt IDs and hashes, child run outcome and root-issued context must match. Bare environment run_id and append timestamp are NOT trusted proof. Independent review must prove concurrent writers cannot spoof it, then revisit the only possible accepted 0 exit after real protected UDS timing, 55-second child budget and natural Stage/Pattern/three-Lane evidence. No merge/release is authorized by source QA alone.

This gate was designed from live Git HEAD/owner writer and one-shot source. The protected UID979 state was not readable as nonroot SentinelX; no natural observation asserted. Frozen T5 older release manifests remain stale and unmodified. Main/PR stack independent reviewer approval and final merged SHA are missing; five candidate S8 services disabled, three legacy timers active, marker absent at read-only VPS check.

Official Binance Spot REST General/Market documentation checked 2026-10-14: https://developers.binance.com/en/docs/products/spot/rest-api and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance endpoint, kline, exchangeInfo, API key or trade change.

**STATUS:** T9_SOURCE_ATTRIBUTION_HOLD / G1_INDEPENDENT_REVIEW_PENDING / G2_FINAL_MANIFEST_PENDING / NATURAL_RUN_UNOBSERVED / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## T9 exact source QA receipt — 2026-10-14 WIB

- Source-tested Git SHA **471e6399c6d21e6c843369d54c5bf9cce59540a9**, base main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6, cumulative **77 changed paths / 2962 regular Git blobs** (script checked).
- **60/60 focused PASS** (new T9, T8, T7, T4, natural one-shot). **1303/1303 integrated PASS**, 11 warnings, 6 subtests, from 65 selected files in 21.29s, at the committed source SHA.
- Four deliberately frozen historical exact-manifest test suites are omitted from the integrated behavioral count. Their old exact SHA and blob requirements must continue denying this changed T9 code. No historical operators or their tests were modified. The old T4 synthetic CLI expectation (success for previously unverified positive status) was updated to exit 4, consistent with the new fail-closed release gate.
- DOCUMENTATION_SYNC=PASS, CANONICAL_GOVERNANCE=PASS against unchanged main. No root, protected owner state reads, natural market invocation, service start, approval marker, S8 candidate pointer/release update, PAPER/Telegram/BE/LIVE or Binance order.
- G1 independent review, exact approved merged-main SHA, new single final release manifest and verifiable per-run native producer attestation remain **BLOCKERS**. These fixture/source QA results are NOT real UDS timing or natural 1H Stage acceptance.
