# Chat C L3/L4 source reconciliation against exact S8 main (2026-10-12)

> **CURRENT SOURCE ACCEPTANCE (2026-10-12 17:33 WIB):** L3/L4 integrated
> source now synchronized to Git main 366426170a674b1f62579652525deb5d95e4d6bc.
> The historical S8 pin failure recorded below is SUPERSEDED: pin single-test
> PASS and all targeted regression PASS. No PAPER/runtime cutover is authorized.
>
STATUS: SOURCE_READY_FOR_CHAT_B_REVIEW, DRAFT PR, NO VPS DEPLOYMENT.
Owner: Chat C. Production release, S8 and shared PAPER authority: Chat B.

## Exact source and divergence

- S8 main before integration: 95c978401ce79953ec31b7d3fb882d0ce93f89a3.
- Immutable existing S8 release baseline: 1dfe2c311d9a24af351d9370028224529be1340f.
- Legacy running L3 source: 8ad82e9c216f8f5e262d13e7366b8964795ebbc2.
- Chat C draft #1139 source: d8361dd10edc3fd25c6de01e29dd8bc7fed403b8,
  originally based on stacked Draft #1131. Do NOT blind merge these histories.
- New isolated worktree created directly at main 95c97840; exact final SHA
  appears on this integration PR head (the document cannot include its own containing SHA).

## Exactly eight source files ported, no other product owner modified

1. screener_v33/smc.py — 14 existing SMC detectors (no new patterns).
2. screener_v33/spot_v4/native_htf_structure_v1.py — optional causal
   FAST 15m and original 1h/4h/1d pattern evidence.
3. screener_v33/spot_v4/unified_opportunity_v1.py — eight-stage
   causal Stage facts/receipt, exact identity and continuity review.
4. screener_v33/spot_v4/unified_invalidation_research_v1.py —
   additive Phase3 event provenance.
5. screener_v33/spot_v4/unified_generation_requalification_v1.py —
   additive Generation event provenance.
6. screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py —
   three-lane evidence/watch and Parent Thesis current-Generation attestation.
7. scripts/spot_v4_unified_opportunity_v1.py — same-owner Stage
   receipt writer and sanitized overwritten Stage-cycle diagnostics.
8. scripts/spot_v4_strategy_matrix_shadow_v1.py — one existing-owner
   research Stage invocation post Phase4, no new scheduler/service/READY.

Chat C causal unit tests and two frozen historical Stage research evidence
JSON files accompanied the port. No legacy L3 cutover operator scripts
or new S8 root cron/audit tools have been carried into this integration.

## Security ownership — S8 files preserved byte-for-byte

The integration did NOT replace scripts/spot_v4_bs_fresh_rotation_refresh_v1.py,
scripts/spot_v4_bs_pure_discovery_refresh_v1.py, screener_v33/client.py,
existing S8 operator scripts, S8 public UDS broker, S8 hotpath loader,
network isolation, credential restrictions, protected state, root release
units, PAPER epoch or Telegram journal. These match exact S8 main.

Existing S8 candidate subprocess environment facade remains the sole owner
of child credentials, including one additional Stage research subprocess.
Security test updates assert 27 existing+new calls, exactly ONE Stage-only
call, and its continued use of the S8 sanitized facade, rather than
relaxing environment ownership. Frozen S7 replay fixture remains unmodified;
the exact reviewed Parent Thesis new sha256 is added to a pinned source
allowlist, with negative unapproved-drift checks preserved.

## Targeted test receipts

L3/L4 geometry, provenance, Stage, Parent, FAST 15m, S8 inert-staging:
720 passed, 10 subtests passed; 6480 nonfatal library warnings.
Additional S8 client/UDS, egress, hotpath, S7 and strategy source tests:
193 passed, ONE baseline S8 pin failure.

BLOCKER: scripts/spot_v4_bs_fresh_rotation_refresh_v1.py expects
client Git blob b854d9364525b095bf88fa4557958aec87af88ed
but actual Git hash-object screener_v33/client.py at unchanged
exact main 95c97840 is acb3eddacfddd979abfa72b2be1c02caa05044d0.
This mismatch predates this integration and stays fail-closed.
Chat C did not change expected pin or S8 client. Chat B must review
trusted S8 source and broker before any explicit versioned repin.
Compatibility release gate is BLOCKED until this S8 security control PASS.

The integrated static S8 26-call assertion was fixed by explicit
review/coverage of the single Stage call, and the frozen S7 historical
lineage by pinning the exact additional Parent Thesis hash. These
are source guard updates only, not bypasses.

## Natural Stage evidence: legacy runtime only

Read-only at 2026-10-12 06:41 UTC: 4 actual legacy Stage receipts,
4/4 sha256 canonical receipt hashes verified, all state PRE_GAINER,
all event BASE_CONFIRMED and status PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY.
YGGUSDT appears with different Market Context IDs; GMTUSDT once.
All receipts had authority NONE and READY/PAPER/BE/LIVE mutation False.
This is a real natural baseline Stage receipt, but does not establish
eight-stage continuity, READY, PnL or the S8 release.
Cycle diagnostics file from Chat C source remained absent in active
root runtime; the per-cycle checked, appended and blocker counts
cannot yet be verified.

## Handoff to Chat B and acceptance boundaries

1. Chat B can independently test immutable 1dfe S8 BS in isolation.
   CUTOVER_AT is BS bootstrap marker, NOT PAPER permission.
2. Chat B must resolve/review the preexisting Fresh Rotation client
   blob pin and S8 public-only broker security before shared PAPER.
3. Chat B must stage and attest the exact integrated SHA, immutable
   hash manifest, unit source/runtime parity, S8 network/credential
   boundary, Telegram journal, paper epoch continuity and rollback.
4. Once new runtime source is approved, Chat C reads the original
   Stage cycle diagnostics and actual receipt append, distinguishes
   NO_CAUSAL_NEW_STAGE_EVENT from writer not running or identity miss,
   then validates natural FAST 15m, MEDIUM 4h/1h, SWING 1d/4h.
   No Stage carryover, READY promotion, parallel owner or synthetic
   Stage events. Outcomes remain separate forward L6 work.
5. Chat A retains UI Pattern/Stage/Lane display ownership.

L3_L4_S8_COMPATIBILITY=BLOCKED
EXACT_INTEGRATED_SHA=GITHUB_INTEGRATION_PR_HEAD
TARGETED_REGRESSION=L3L4_720_PASS_10_SUBTESTS;S8_193_PASS_1_BASELINE_PIN_FAIL
RUNTIME_MUTATION=NO
STAGE_CARRYOVER_AUTHORIZED=FALSE
CANONICAL_READY_CHANGE=NO
BE_LIVE_CHANGE=NO
TELEGRAM_CHANGE=NO
PAPER_CHANGE=NO
SOURCE_ROLLBACK=GIT_REVERT_INTEGRATION_PR
RUNTIME_ROLLBACK=NOT_APPLICABLE_SOURCE_ONLY

## 2026-10-12 17:33 WIB — exact main 36642617 pin separation acceptance

**Baseline merge; previous Stage historical receipt preserved:**

- Current remote main resolves exactly to
  366426170a674b1f62579652525deb5d95e4d6bc.
- The existing PR1153 Git branch was cleanly merged with this main.
  New S8 staging and bounded exchangeInfo UDS changes were retained.
- Current main has distinct Fresh Rotation pins:
  legacy EXPECTED_CLIENT_BLOB=b854d9364525b095bf88fa4557958aec87af88ed;
  S8 S8_EXPECTED_CLIENT_BLOB=acb3eddacfddd979abfa72b2be1c02caa05044d0.
  Actual git hash-object screener_v33/client.py equals the S8 pin.
  Both pins, client.py, public market transport, UDS broker and allowlist
  are unchanged by Chat C.
- Exact S8-main bytes parity PASS for client.py, Fresh Rotation,
  Pure BS, S8 hotpath, public UDS client and immutable staging operator.
- Previously failing test_internal_scanner_blob_is_pinned: 1/1 PASS.
  The test also independently asserts the legacy pin is not modified.
  No pin was weakened or replaced.
- Integrated L3/L4 and S8 inert source suite: 730 PASS plus 10 subtests,
  6480 nonfatal library warnings.
- Extended S8 credential boundary, public UDS/broker, Fresh Rotation,
  S7 immutable replay, bounded concurrency and exchangeInfo operator
  targeted suites: 214 PASS, zero failures.
- Source tests used the Spot Python venv in the isolated Git worktree,
  not active S8 timers, PAPER or live trading.
- Read-only legacy natural Stage ledger reconfirmed at
  2026-10-12 10:32:59 UTC: 4 valid hashed PRE_GAINER WATCH receipts,
  0 corrupt, and no positive later stage or cycle diagnostics JSON.
- Chat B remains the sole release owner for exact SHA, S8 broker/network,
  immutable stage, BS-only cycle, PAPER epoch/Telegram continuity, and
  controlled cutover. CUTOVER_AT is BS bootstrap only, never PAPER approval.
  No runtime mutation was performed by Chat C.

PR1153_BASE=LATEST_MAIN_366426170a674b1f62579652525deb5d95e4d6bc
S8_CLIENT_PIN=PASS
S8_TARGETED_REGRESSION=PASS_214_214
L3_L4_INTEGRATION=SOURCE_READY_730_PASS_10_SUBTESTS
L3_NATURAL_RECEIPTS=4_VALID_PRE_GAINER
STAGE_TRANSITION_NEXT=NOT_YET_PROVEN
RUNTIME_MUTATION=NO
STAGE_CARRYOVER_AUTHORIZED=FALSE
CANONICAL_READY_CHANGE=NO
BE_LIVE_CHANGE=NO
