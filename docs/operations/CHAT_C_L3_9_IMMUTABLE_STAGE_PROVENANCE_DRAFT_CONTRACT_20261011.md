# Chat C L3.9 — Immutable Stage Provenance Draft Contract

Date: 2026-10-11 UTC.
Status: SOURCE ONLY / DRAFT — NOT APPROVED BY CHAT B S8.
Parent: Chat C PR #1124, SHA 2e424c234361de74380fc75f64791e9aaa7eeba1.

This is a proposal for future immutable Stage evidence, NOT a producer,
ledger writer, engine, scheduler, stage migration, entry rule, or production
deployment. The only executable code added is two optional pure source
functions inside the existing Unified Opportunity research module:
movement_stage_provenance_digest_v1 and
validate_movement_stage_provenance_draft_v1.

## 1. Reason this is required

The actual Oct 10–11 event T0/T1 audit of STRK, MBL, CHIP and LUMIA
reconstructed complete historical Spot market candle/RSI/flow inputs,
but not the original prior movement Stage source. Existing production
owner archives contain changed-state events, not immutable historical
L3 Stage snapshots with exact Phase2/Phase3/Generation identity.
Main has not merged the source-only L3 code. Therefore real Stage
carryover cannot be declared for those episodes. Neither a historical
winner nor a rehashed synthetic Stage fixture can replace evidence.

## 2. Proposed immutable Stage receipt version 0.1.0-DRAFT

| Field | Contract requirement |
|---|---|
| model/schema_version | Fixed immutable receipt model and explicit draft schema version |
| episode | Exact owner-issued symbol, Opportunity ID and episode_index, stable across two consecutive Stage receipts |
| snapshot | New real Phase2 market_context_id derived using existing owner snapshot hash, plus observed_at and market_data_as_of |
| previous_receipt_sha256 | SHA256 content linkage to a separately supplied previous Stage receipt and its prior snapshot |
| source_manifests | Immutable source as-of and SHA256 for Opportunity, Phase2, Phase3, Native HTF, Generation; Phase2/Phase3/Generation use same CURRENT snapshot ID |
| closed_bar_cutoffs | 5M/15M/1H/4H/1D/BTC fully closed-bar UTC cutoffs at the source, not at later outcome evaluation |
| stage | Existing canonical L3 movement event and allowed transition, source closed price/time, previous stage state, first-leg high, confirmed base support, invalidation and accepted closed reclaim |
| intervening_structure | Interval after prior Stage source close through current source close, claimed complete 15M/1H bar coverage, immutable source archive digest and confirmed adverse BOS/CHoCH/support events |
| generation | Fresh, active owner Generation ID, parent linkage, and started_at between prior and current source close for second leg |
| receipt_sha256 | Deterministic sorted compact JSON internal integrity digest excluding this field |
| non-authority | decision_authority=NONE; execution_effect=NONE; READY, PAPER, Telegram, BE and LIVE change fields always false |

All timestamps must remain causal: previous close <= previous snapshot
< current snapshot <= evaluation, and new closed-bar source
must be after previous close but no later than current source cutoff.
Phase2 snapshot IDs may ROTATE while the owner Opportunity episode
remains stable, without rewriting prior Stage identity.

The proposed stage transition rules reuse the actual L3.1 matrix
and special BASE_CONFIRMED to HEALTHY_PULLBACK reset. A confirmed
bearish BOS/CHoCH or support breach within a bullish-continuation
interval blocks a positive proposal. Thesis invalidation must remain
unbreached. A reclaim requires a confirmed bullish CLOSED candle
and previously right-confirmed pivot; symmetric patterns require
an accepted bullish breakout direction. New second-leg Generation
must not be expired, reused or detached from the old owner generation.

## 3. Critical limits and fail-closed verdicts

The pure validator can review the submitted schema, UTC chronology,
canonical transitions, owner SHA256 field formatting, its own receipt
hash, cross-episode/symbol joins and interval coverage claims.
It CANNOT prove that a claimed SHA256 belongs to a genuine
archived producer file, that all bearish changes are actually
included, or that a Stage was produced on the stated date.
Internal hash consistency is NOT source authenticity.

On internally consistent synthetic receipt:
status=PASS_DRAFT_SCHEMA_ONLY_UNVERIFIED_PRODUCER
schema_consistent=true
producer_authenticity_verified=false
intervening_history_independently_verified=false
stage_carryover_authorized=false
transition_applied=false

On missing original prior Stage receipt:
status=UNAVAILABLE_PRIOR_OWNER_RECEIPT.
Invalid prior hash chain, altered payload, fake snapshot, cross-symbol,
changed episode, future source, missing owner manifest, missing 15M/1H
coverage, confirmed bearish structure, false reclaim or stale Generation
is rejected. All outputs remain nontrading even on an internally
coherent positive input.

The existing L3.5 validator is NOT changed and still returns
stage_carryover_authorized=false. L3.6 independent review and
the source-only movement replay are NOT rewired. Stage receipt
schema review is NOT a new canonical READY/admission gate.

## 4. Owner S8 approval checklist — NOT IMPLEMENTED

1. Chat B and source owners reconcile latest main/S7/S8 and approve
   a single actual Stage evidence owner and event sequencing.
2. Choose a minimally invasive immutable write-once receipt store with
   durable exact archived ORIGINAL producer bytes and SHA256;
   independent external byte attestation is mandatory. Do not
   permit after-the-fact self-rehashed JSON as authenticity proof.
3. Capture every relevant closed bar, right-confirmed 5M/15M/1H
   structural event, adverse failed reclaim, BTC regime, relative
   strength/flow, invalidation, original Generation lineage and
   required USDT.D as-of source if available.
4. Verify contiguous historical event coverage and independent
   negative holdout before L3 stage carryover can be considered.
5. Test L3.5 exact identity, L3.6 causal source review and existing
   movement replay separately. No inheritance by snapshot ID alone.
6. Require full repository test/owner S8 release review and authorized
   deployment before ANY writer, migration or execution integration.

The user SOP-ANALISIS-CRYPTO-v2.1 remains the analysis master and
its timing addendum is separate from Stage observation. No new
entry trigger, target, anti-chase policy, market-regime rule,
capital allocation or live order policy is added by this draft.

## 5. Testing and rollback

60/60 new deterministic synthetic source tests PASS; 811/811
selected combined L1–L3, Native HTF, Opportunity, Generation,
SMC, S8 source-safety regressions PASS (5,270 warnings).
This is NOT a full-repository test suite or natural proof.
The tests validate both coherent and hostile receipts,
including 4 original T1 missing-prior cases.
These are contract tests, NOT natural full Stage replay acceptance.
The branch adds no new scheduler/engine/writer and does not alter
prior executable L3.1–L3.6 helpers. Rollback is a source-only
reversion to parent SHA; production rollback is not applicable.

NEW_UNIT_TESTS=60_PASS
SELECTED_REGRESSION=811_PASS
OWNER_S8_APPROVAL=NOT_RECEIVED
NATURAL_FULL_STAGE_PROOF=0_OF_4
SOURCE_ARCHIVE_AUTHENTICITY=NOT_VERIFIED
INTERVENING_EVENT_COMPLETENESS=NOT_INDEPENDENTLY_ATTESTED
STAGE_CARRYOVER_AUTHORIZED=FALSE
PRODUCTION_STAGE_WRITER=NONE
READY_PAPER_BE_LIVE_MUTATION=NO
MAIN_MERGE=NONE
DEPLOYMENT=NONE
