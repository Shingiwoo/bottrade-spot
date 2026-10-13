# P1 Stage Continuity V2 — New causal contract (research-only)

**Date:** 2026-10-13 WIB  
**Owner:** existing Unified Opportunity BS Stage writer (future opt-in only)  
**Basis:** Library `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13.md`, P1.1 and P1.4; existing P1 PR [#1153](https://github.com/Shingiwoo/bottrade-spot/pull/1153), `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`.  
**Result:** `V2_SOURCE_CONTRACT_TESTED / V1_UNCHANGED / NO_LEDGER_WRITER_INTEGRATION / P1_RUNTIME_HOLD`.

## Exact source-corroborated blocker

`unified_market_context_v1._snapshot_id(Opportunity,observed_at)` changes on
each natural market refresh. Existing P1 Stage owner
`_record_stage_receipts`, pure Stage-facts builder and
`build_stage_provenance_receipt_v1` insist on identical Market Context
ID before reuse of previously accepted Stage. The original V1
`stage_carryover_authorized=false` prevents silent historical progression;
do **not** weaken it.

Previous frozen four-coin T0 replay already reported zero natural Stage
transitions; it cannot prove the Stage timeline is viable. The
source-only later-1H negative control in PR #1153 confirms rejection
`EPISODE_OR_SNAPSHOT_ROTATED_NO_CARRYOVER`. This is a **causal identity
contract gap**, not evidence that the market never moves.

## V2 source-only implementation

New `screener_v33/spot_v4/stage_episode_continuity_v2.py`
adds **two inert pure functions**: `seal_new_stage_seed_v2()` and
`verify_stage_episode_continuity_v2()`. **Nothing
calls it from active BS**, there is no service, scheduler, persistence,
exchange client, READY writer, order path, Telegram or new canonical
authority. This is kept on a separate research PR based on current
`main=aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` so that P1 PR
#1153's reviewed 45-file/2930-blob release manifest remains unchanged.

**Fresh V2 enrollment (also inert):** `seal_new_stage_seed_v2()`
accepts only a **new initial PRE_GAINER** V1 receipt with one transition,
`previous_stage=UNAVAILABLE`, no previous V1 receipt, and an externally
verified protected V1 ledger digest. It verifies V1 receipt hash,
source packet hashes, exact timestamp-derived original MarketContext,
`evaluated_at >= activation_watermark`, freshness and no READY/order
authority. It returns a fresh V2 proposal containing original V1 receipt
hash without modifying either ledger. Any existing historical V1
progression is rejected, even when a synthetic test re-seals its hash.
**This is not evidence of a trusted live ledger**; the future existing
owner must independently enforce the activation gate and trustworthy
storage and must not read or publish V2 under current runtime.

Requirements to authorize *only an observational prior Stage bridge*:

1. Previous receipt has explicit new
   `SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2` model and independent
   **protected append-only ledger digest**. Check canonical JSON SHA256
   against BOTH saved receipt ID and externally verified ledger anchor.
   A self-supplied digest is not a signature and does **not** prove
   authentic protected ledger provenance. A V1 receipt cannot be silently
   relabeled V2; no retroactive PRE_GAINER promotion.
2. Same Opportunity ID, symbol, episode_index, immutable first_seen.
   Both Market Context IDs are recomputed from Opportunity ID and their
   *distinct* observed times: previous and current must be individually
   valid, not equal, and current MarketContext owner must be
   `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1`.
3. Monotonic previous observed/evaluated → next observed/evaluated,
   strictly newer closed 1H candle, never future or duplicated. Bounded
   observation gap (24h) and close freshness (2h). Native HTF
   `1h` closed cutoff and top-level cutoff must match the claimed
   source candle; no caller-provided timestamp alone.
4. Exact existing current Generation ID and Generation sequence/start
   (no silent requalification/rotation); frozen Phase3 invalidation
   research ID, causal 5m/15m cutoffs, THESIS (not canonical SL), valid
   price above its confirmed 15M structural anchor.
5. Current 1H native structure cannot show an untimed/future BOS,
   CHoCH or a bearish structural invalidation between the observed
   bars. Caller must separately attest original V2 receipt source packet
   hashes. Wrong-source, stale, future, invalidation or trade authority
   anomalies → `WAIT_EPISODE_CONTINUITY`.
6. On PASS, return only a **whitelisted copy** of the prior Stage state
   rebound to current Market Context ID for future pure Stage evaluation;
   the actual previous protected receipt and its hash are **never
   mutated**. Result remains `decision_authority=NONE`,
   `execution_effect=NONE`, and every trading mutation false.

The first version is deliberately strict: **new Generation / second-leg
requalification remains WAIT**, pending an independently approved
parent-generation attestation contract. This means the helper alone
does not complete eight natural Stage transitions; conservative denial
is safer than false continuity. A pure V2 seed proposal exists, **but no V2 seed issuance or Stage ledger
writer is installed**; owner-side attestation and append-only persistence
remain pending. Any future owner integration must validate fresh
V2 seed issuance only *after* a reviewed activation watermark, without
grandfathering the historical V1 PRE_GAINER rows.

## Source tests and honest completion boundary

`tests/test_spot_v4_stage_episode_continuity_v2_contract_20261013.py`
has **49** deterministic source-only synthetic fixture checks for both\nfresh V1→V2 seed and V2 prior→next closed-bar continuity: valid
fresh episode, tampered ledger receipt, V1 schema refusal, wrong
Opportunity/episode/first_seen, wrong MarketContext hash, stale/future
closed 1H, Generation/Phase3 drift, absent provenance, broken support,
bearish BOS, and no payload leakage. No live candles are fabricated
or presented as current market evidence. Independent
`stage_carryover_authorized=false` remains fixed.

**P1 complete only when**:
- independent review of this V2 contract, revised integrated owner and
  exact merged source SHA; no owner collision or new Stage scheduler;
- new V2 seed/append-only **owner** writer and V2 continuation flow
  integrated behind an explicit rollout guard, with safe lock, crash
  replay/idempotency, trusted ACL+ledger anchor and no V1 migration;
- frozen as-of T0/T1 real-source parity (including failed/reversal
  transition) plus negative fixtures; current 14 native Pattern and
  three-Lane WATCH joined at exact Opportunity/Generation/MarketContext;
- re-pin **new** immutable release manifest to the final main SHA and
  file count, root-only inert staged SHA/venv/owner checks,
  independently approved bounded BS-only natural operator/receipt,
  rollback and protected-paper isolation; and
- truthful `RUNTIME_TRANSITION_UNOBSERVED` when the market does not
  produce a legitimate event. No READY/PAPER/Telegram/BE/LIVE change.

Never reuse consumed Phase78 operators or run root natural cycle from
this source-only PR. `P1_RUNTIME_HOLD` persists.

### QA checkpoint — 2026-10-13

The seed + V2 continuity tests pass **49/49** on source HEAD `bf2a7c834877899ff099267d3a1a7252e9712a59` (before this documentation edit). Exact final PR head governance/doc sync and additional S8 tests are recorded in the PR acceptance comment. No root access was used and there is no source writer integration.
