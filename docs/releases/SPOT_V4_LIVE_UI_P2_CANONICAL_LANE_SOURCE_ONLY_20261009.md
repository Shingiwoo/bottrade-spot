# Spot Live UI P2 — Canonical Lane filter (source-only, stacked after P1)
Date: 2026-10-09 WIB.

## Provenance / evidence
- Parent PR #1057 (P1) is Draft, base of P2 branch; no P1 browser QA / Web runtime cutover accepted yet.
- Git main as inspected: `89c1f33ddfb54557c859159d33e94d76ef935e85`; production Web release remains `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`.
- Read-only runtime inspection of `spot_v4_canonical_bs_plan_ready_v1/latest.json`: 73 canonical contexts; seven rows with explicit Lane FAST, exact opportunity+generation, `authority_mode=CANONICAL_ACTIVE`, and `decision_authority=SPOT_V4_CANONICAL_BS_PLAN_READY_V1` (sample snapshot only).
- Candidate Reconciliation current root had 82 rows and did not project Lane; prior 10 rotation candidates only sample, not all 73 contexts. No cross-cohort division.
- Source authority: `docs/canonical/sectors/LANE_STRATEGY.md` (exact-generation Lane; Strategy/Profile null unless promoted). Existing `HOLD` refers to operator urgency, not SWING.

## Source-only change
1. Add `canonical_lane` and `canonical_lane_source` to existing `candidate_reconciliation.rows` only when currently listed Unified opportunity matches exact active canonical BS context by opportunity ID, symbol, generation ID, authority and non-shadow flags. If generation is overwritten/mismatched, lane is null. No new route, producer, sidecar or timer.
2. Board selector uses `decisionLane=ALL|FAST|MEDIUM|SWING`, displaying SCALPING / DAY TRADING / SWING TRADING as human aliases only. Legacy internal `decisionMode` remains urgency/horizon for expected-start ranking, not Lane. No HOLD or ROTATION Lane.
3. Rotation candidate to reconciliation link requires exact `opportunity_id` plus symbol and verified provenance; no symbol-only lane enrichment. READY Lane uses exact plan `opportunity_id`+`generation_id`. Null Lane shown as BELUM TERKLASIFIKASI under ALL; lane-specific empty filter never pads.
4. No change to `ENTRY NOW` authority, market quote freshness, action filter, Strategy/Profile, or Candidate Detail. Those remain P3 and are NOT claimed complete.

## Gate, test, rollback
- P2 is stacked source-only behind unaccepted P1. Browser/visual tests pending; P0/P1 acceptance remains independent and mandatory.
- QA exact checkout `4ec0463d1314e48080529d878b430f8ea763e947`: Python compile PASS; Node syntax PASS; **51/51 parameterless deterministic tests PASS** across seven relevant test files (including P2 negative Lane identity/authority tests). No full pytest or browser visual acceptance; production unchanged.
- No source deployed, no restart. Rollback = close/drop P2 branch without impact to P1 or production.
- READY/PAPER/Telegram/BE/LIVE mutations = NO.
- NEXT = P1 visual acceptance; P2 deterministic negative suite & source QA; P3 exact READY+price freshness after P2 acceptance.
