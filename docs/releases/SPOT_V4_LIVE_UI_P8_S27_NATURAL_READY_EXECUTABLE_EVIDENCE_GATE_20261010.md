# BOTTRADE-SPOT P8-S27 — Natural READY vs. Executable Binance Spot Evidence Gate

**Date:** 2026-10-10 WIB. Repair/audit session max 20 minutes.

**Disposition: current natural executable READY = NOT VERIFIED; QA-only validator built, fail-closed unit tests PASS, P8 release BLOCKED, production unchanged.**

## Source and safety boundary

- Repo `Shingiwoo/bottrade-spot`; Draft P3 #1060 source HEAD at session start **`a2874b3a71aa212795717c6e2749295389349efc`**, downstream of P2 Draft #1058 `14471495d91c55b36e201577c5e965bc7f9bde32`, P1 Draft #1057 `d327930a8894b5c59de05d5d58b21aee4ea2f81b`; main `1b589bf4b06f613958e9875bc47627138b9cc4e6`. No force-push, merge to main or deploy.
- Reviewed current Git `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md`, S26 browser acceptance and `tests/test_spot_v4_live_ui_p3_ready_action_failclosed_v1.py`, plus current `spot_v4_web/static/app.js::decisionActionForReady`.
- Immutable authority: **BS selects and constructs the canonical plan; BE only executes authorized immutable plans.** The Web decision board remains read-only and deliberately ends in `WAIT — EXECUTABLE BUY QUOTE NOT VERIFIED`, even when immutable BS/PAPER owner and observational Market Mover price agree. This is an intentional existing fail-closed boundary: a last/mover price is **not** a tradable ask with quantity and market-depth fill feasibility. No application change in S27.
- Official Binance Spot public market data documentation checked: <https://developers.binance.com/en/docs/products/spot/rest-api> (official Spot REST info including market-data-only `https://data-api.binance.vision`), and <https://developers.binance.com/zh-CN/docs/products/spot/testnet/web-socket-streams> (Spot bookTicker fields `a` best ask, `A` ask quantity, depth update IDs; testnet stream docs as shape reference only, not live REST authority). This QA script deliberately uses **Spot** public REST `/api/v3/ticker/bookTicker` and `/api/v3/depth`, never Futures or authenticated endpoints. Public L2 depth is only a cancelable snapshot, not a guaranteed fill.

## Measured VPS snapshot — not a tradable signal

Read-only localhost HTTP GET `http://127.0.0.1:8877/api/v3/live-root`: HTTP **200**. QA probe at `2026-10-10T02:26:36Z` observed:

| Read model | Exact observed value |
|---|---:|
| `ready_pending_positions` | **0** |
| `open_positions` | **0** |
| `candidate_reconciliation.rows` | **86** at probe time (88 in an earlier S27 GET) |
| `candidate_reconciliation.rows[].canonical_ready == true` | **1** |
| `canonical_ready_count` | **2,557**; not the current active READY queue count |
| API health | HTTP 200 |

That one reconciliation row had `current_disposition=PRIORITY_NOW`, `canonical_ready=true`, `plan_status=CANONICAL_READY`, but lacked `current_ready_identity_source`, `canonical_lane` / `canonical_lane_source` and `signal_id` / `plan_hash`, and **had no active PAPER READY peer**. The missing P3 exact fields plus absent READY queue prohibit any `ENTRY NOW`, regardless of a cumulative number, Sonar, WATCH state or coin strength. **Cross-feed inconsistency/gap is observed in different deployment-version surfaces; root cause not yet established.** Do not alter producer, fabricate a READY peer or silently treat reconciliation as a sufficient trade source.

### Source-versus-runtime parity is an independent known boundary

A separate **GET-only** SHA256 attestation of production `/static/app.js`, `/static/index.html` and `/static/candidate-workspace.js` against the same files from P3 Draft exact Git HEAD established **3/3 different bytes, no source hash parity**. This is expected because P3 remains a source-only Draft rather than a production deploy. P3-only `current_ready_identity_source` and canonical Lane fields may not be present in the current older runtime read-model. **Therefore the missing P3 fields cannot yet be attributed to a producer defect**, and `canonical_ready=true` in the runtime reconciliation must not be treated as equivalent to a current P3/PAPER actionable plan. This additional version-skew evidence is a substantive qualifier to the earlier cross-feed observation.

Machine attestation: `/mnt/spot/ext/tmp/spot-live-ui-p8-s27-20261010/s27_runtime_vs_proposed_p3_asset_parity.json`, with SHA256 values for three assets and `static_parity_to_proposed_p3=false`. No live asset content was modified or committed; no runtime parity claim is made.

Local immutable evidence receipt: `/mnt/spot/ext/tmp/spot-live-ui-p8-s27-20261010/s27_natural_ready_live_root_audit.json` with `verdict=BLOCKED`, `reason=NO_ACTIVE_PAPER_READY`, `be_order_authorized=false`, `natural_ready_executable_verified=false`, process **exit code 2**. No real Binance public quote/depth fetch was attempted because no current eligible plan exists. No order placement, credential handling, user-data access or private API call.

## New QA-only reusable read-only tool

`tests/qa/spot_v4_p8_ready_evidence_probe_v1.py` — **not BS source, no production worker/timer, no BE integration.** CLI defaults to **one localhost GET**, prints limited redacted counts/reason/UTC timestamp, **never emits an `ENTRY NOW` or order authorization**, and **always exits 2** while the P8 evidence/release gate remains pending. Does not print owner IDs/plan hashes or raw server payloads in its standard CLI receipt.

```bash
python3 tests/qa/spot_v4_p8_ready_evidence_probe_v1.py
# expected without a current active READY: status BLOCKED / NO_ACTIVE_PAPER_READY; exit 2
```

Important source-contract checks (all required, no silent fallback):

1. `ready_pending_positions` and `open_positions` must be valid arrays (malformed/missing is UNKNOWN, not empty). Current ready queue must identify exactly one plan, optionally selected with `--symbol` if multiple distinct current plans exist. A plan cannot collide with an OPEN symbol; ambiguous owner/duplicate plan is blocked.
2. The immutable **opportunity ID, generation ID, signal ID and plan hash** must be nonempty, match across the PAPER READY plan and one current canonical BS reconciliation row, with the exact required P3 `current_ready_identity_source`, `canonical_lane_source`, lane, source membership, identity quality and plan authority.
3. BS and owner evaluated-at timestamps must be UTC-aware and no more than five minutes stale. The entry zone must be explicitly frozen and valid relative to reference, structural invalidation and TP1; a terminal/consumed TP cannot be reused.
4. Public Spot book/quote requests are **opt-in**, are only invoked **after** all current READY gates have passed, and require operator-confirmed exact `--order-quote-usdt`, `--max-slippage-bps`, and `--fee-bps` parameters. The fees parameter means the complete round-trip fee budget for the hypothetical net calculation; it is not inferred from account tier or assumed maker execution. The tool supports no authenticated keys and has no non-GET HTTP methods.
5. The optional quote/depth check requires valid matching symbol and positive best ask/ask quantity, valid orderbook update ID, uncrossed bid/ask, top-book coherence, monotonic ask levels, adequate L2 fill for the specified notional, maximum slippage, and **hypothetical net TP1 >= 4% / net RR >= 2**. These extra conservative QA floors are evidence thresholds, **not** an amendment to current canonical READY rules or evidence that BE has approved execution. REST captured-at time is a local request-time receipt; market matching-engine timestamp and cancellation/latency guarantees are not established by this audit.
6. Even with all optional synthetic quote checks passing, result is explicitly `PUBLIC_QUOTE_DEPTH_QA_ONLY`, **`execution_authority=NONE`, `be_order_authorized=false`, `natural_ready_executable_verified=false`**, CLI nonzero. It can never send orders or transition a canonical READY. It cannot be used as the production entry gate without separately authorized BS/BE contract and market-data coherence review.

Companion deterministic tests: `tests/test_spot_v4_p8_ready_evidence_probe_v1.py`; **16/16 PASS**, covering the real false-positive pattern, malformed/incomplete/duplicate/stale/terminal identities, multiple READY symbols with exact selection, explicit user-approved quote sizing missing, synthetic mismatch/insufficient depth/crossed book, slippage, TP1/RR, 5-second snapshot expiry, and strict no authorization even on a positive synthetic L2 geometry. **The public-quote tests use current call-time instead of global import-time**: an early whole-suite run exposed a 5-second fixture-clock bug which was fixed without changing the intended freshness limit.

### Exact full-regression QA receipt and reproducibility

The full repository suite was run twice against the same isolated P3 application sources, with QA-only pandas 3.0.6, isolated pyarrow 26.0.0 and a private Python virtual environment. No test waived, no `--maxfail`, no exclusions, and no frozen S7 fixture change.

| Test evidence | Observed result |
|---|---|
| Initial full test run | **5,021 passed / 4 failed / 0 errors** (three S27 synthetic-quote clock-fixture failures plus strict historical S7 mismatch) |
| Call-time quote-fixture correction | Corrected `datetime.now(timezone.utc)` being captured at test invocation, not imported globally, for the 5-second captured-price check; **production code unchanged** |
| New explicit stale quote negative control | Rejects quote snapshot whose GET-capture age exceeds 5s |
| **Final full `pytest -q --tb=line tests`** | **5,025 passed / 1 failed / 0 errors**, 6 warnings and 41 passed subtests, 79.86 seconds, **exit code 1** |
| Only failing full test | `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly` — same immutable archived source hash as S26 |
| Probe unit tests | **16/16 PASS** |
| S27 probe + existing P3 READY fail-closed UI contract tests | **23/23 PASS** |
| Web JS syntax and probe Python compile | **PASS** |
| Real localhost live-root audit | **BLOCKED / NO_ACTIVE_PAPER_READY**, nonzero exit 2 as designed |
| Proposed-P3 versus currently deployed static bytes | **3/3 unequal**, proving no P3 release parity |

**Interpretation:** the new validator did not introduce any continuing regression. The full suite is **NOT all-green** because the S7 archival source provenance check intentionally remains exact and FAIL; this must not be silenced to claim release readiness.

Retained logs: `/mnt/spot/ext/tmp/spot-live-ui-p8-s27-20261010/s27_full_regression_after_clock_fix.log`, `probe_targeted_clock_fix.log`, `s27_focus_contract_final.log`, and two read-only machine receipts named earlier. QA raw inputs are not required in Git.


## Remaining P8 blockers / bounded next action

1. **Natural READY executable: no active queue plan sampled.** Follow up read-model reconciliation `canonical_ready=true` vs empty PAPER READY **on a like-for-like approved exact deployed SHA**, not by imposing P3-specific fields on an older runtime. Distinguish legitimate archival/discovery semantics and version skew from a producer/adapter defect using upstream receipts; do not weaken the P3 guard.
2. Real-time executable ask/quantity/depth is not bound to an approved immutable READY owner. The QA script supplies a **read-only, operator-only audit** for a future naturally eligible plan; it does not grant live execution and cannot replace a BE integration contract.
3. **Frozen S7 historical exact source/fixture hash remains a hard failing release gate** (S26 most recent P3 full suite: **5,009 PASS / 1 FAIL**). The three-source Sonar provenance drift must have owner-approved successor independent holdout before any revised acceptance gate. Never rewrite old fixture or waive gate.
4. P1/P2/P3 still Draft. Chromium S26 **100/100 PASS** on GET-only staging, but source/runtime parity on deployed final commit, production cutover/rollback, release approval, and natural economic/forward evidence remain unverified.

## Change-control receipt

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S27_READY_EXECUTABLE_EVIDENCE_QA_20261010
PLAN=P8_SOURCE_ONLY_NATURAL_READY_EVIDENCE_AUDIT
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_QA_AND_CANONICAL_READY_EVIDENCE
CHANGE_TYPE=ADD_READ_ONLY_P8_QA_PROBE_AND_NEGATIVE_REGRESSION_FIXTURES
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=TEST_ONLY_READY_EVIDENCE_PROBE_AND_ITS_PYTEST_FILE,RELEASE_DOC
INDIRECTLY_AFFECTED=P8_READY_EXECUTABLE_RELEASE_ACCEPTANCE_EVIDENCE
EXPLICITLY_UNCHANGED=BS_READY,BE,PAPER_RUNTIME,TELEGRAM,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,PROD_WEB,RESEARCH,S7_PR916_FROZEN_FIXTURES
INPUT_CONTRACT_CHANGE=NO_PRODUCTION_CONTRACT_CHANGE
OUTPUT_CONTRACT_CHANGE=NO_PRODUCTION_CONTRACT_CHANGE
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=READ_ONLY_REAL_LIVE_ROOT_PLUS_SYNTHETIC_NEGATIVE_TESTS_NOT_TRADING_OUTCOMES
HOLDOUT=NOT_COMPLETED
FORWARD_VALIDATION=NOT_COMPLETED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=a2874b3a71aa212795717c6e2749295389349efc
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: S27 QA probe and real source gap VERIFIED; no natural executable READY, no trade signal/activation, P8 release BLOCKED.**
