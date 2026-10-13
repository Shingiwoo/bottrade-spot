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


## Owner-ledger adapter and Phase3 snapshot rotation — 2026-10-13

The next research increment introduces
`screener_v33/spot_v4/stage_episode_owner_ledger_v2.py`, still **unwired**
to `scripts/spot_v4_unified_opportunity_v1.py`, the existing Stage
owner. There is **no new cron, systemd service, standalone Stage scanner,
READY publisher, PAPER or exchange client**.

- `seed_from_verified_v1_owner()` obtains the V1 PRE_GAINER receipt
  **from the actual existing owner's append-only V1 JSONL**, under the
  same `.stage_provenance.lock`; verifies the canonical receipt hash,
  unique receipt ID, current owner `latest.json` Opportunity/episode/
  first-seen, source packet Opportunity SHA256, activation watermark,
  exact owner UID and no-follow file/directory guards. It writes the
  **separate V2 JSONL** in append-only mode 0600 with fsync only after
  all conditions pass. Duplicate attempts are idempotent WAIT/NOOP.
  Corrupt/truncated/linked/writable file or owner root fails closed.
  The V1 writer and ledger remain unchanged.
- `review_continuity_from_existing_owner_v2()` reads and verifies the
  existing V2 hash-chain under the same lock, obtains the previous
  row by exact Opportunity+symbol+episode and checks the new current
  owner snapshot. It supplies a trusted protected-ledger digest to the
  pure V2 continuity validator; **no caller-supplied previous Stage
  digest is accepted** and no new Stage is written.
- `propose_native_stage_transition_from_owner_v2()` uses the verified
  prior V2 WATCH state and delegates *only when present* to P1's
  existing `derive_movement_stage_facts_v1` and
  `replay_movement_stages_v1`. It rejects missing/duplicate closed
  1H facts or changed Generation and returns a **research-only
  PRE_GAINER→EARLY_IGNITION proposal**, without creating a receipt,
  V2 follow-up row, or READY plan. The import is lazy so V2 can be
  reviewed separately from P1 #1153.

### Critical Phase3 identity correction

Source review revealed Phase3
`unified_invalidation_research_v1._snapshot_id(Opportunity,MarketContext)`
also rotates each time Market Context ID changes. Requiring equality of
old and new `invalidation_research_id` would have made every natural
cross-snapshot V2 validation fail permanently. The V2 contract now
recomputes and verifies **both** distinct Phase3 IDs against their own
Market Context IDs. It allows the ID to rotate but requires an
**unchanged existing Generation ID/sequence/start** and a
non-weakened (not lower) previously frozen 15M thesis invalidation
anchor, plus current native 1H close strictly above support. A fresh
second-leg Generation remains HOLD until separate parent-generation
proof is designed and approved. No canonical SL is inferred from a
research-only thesis anchor.

### What was actually tested

- **76** tests passed for the pure V2 contract + temporary-file
  protected V2 ledger adapter after correcting Phase3 identity.
- In an isolated source checkout of **P1 #1153**
  `2748d767650b23ac066686e9d56daba4580c8bf1` overlaid with V2
  source, **151** selected tests passed. The integration fixture reads
  a fresh PRE_GAINER seed from a temporary protected JSONL, verifies
  the new MarketContext and Phase3 IDs, uses an independently
  synthesized *closed* 1H breakout Pattern, then calls the existing
  P1 Stage Fact and Replay to observe
  `FIRST_RECLAIM_ACCEPTED → EARLY_IGNITION`. It also rejects
  changed Generation and duplicate source bar.
- Those are **synthetic tests**; they do not establish that a real coin
  progressed or that P1 natural acceptance is complete.
- Existing PR #1153 source files, immutable manifest, root release,
  five disabled S8 units, three active legacy timers and BS/BE
  separation remain untouched.

### Remaining activation/release acceptance

The current code contains an *inert* V2 ledger adapter and a
read-only Stage proposal. It is **NOT** yet a production-wired V2
follow-up Stage ledger writer, and does not persist actual
EARLY_IGNITION/ACTIVE_MOVER progress. Before making it callable by
the protected existing Unified Opportunity owner, approve a separate
integration/release plan, bind every current market/Phase3/Generation
input to protected exact owner snapshots, complete V2 continuation
append/crash replay tests, verify native 55-second child budget and
market-only UDS sandbox, have an independent reviewer approve both
source PRs, then re-pin immutable merged source/file count and
complete root-only inert staging + a newly approved natural BS-only
one-shot (not the consumed Phase78 operator). Preserve WAIT when no
legitimate new closed bar exists. **P1_RUNTIME_HOLD / NO_CUTOVER**.


### Cross-process lock and release stop-gate — 2026-10-13

- Added separate-PID concurrency fixture: two existing-owner-equivalent processes race on the same V1 PRE_GAINER under `.stage_provenance.lock`; exactly **one V2 seed** is appended and the other returns WAIT/noop. The V1 file is unchanged. This validates the lock's inter-process idempotency, not protected live runtime permissions.
- Source V2 suite now **77 PASS, one explicit SKIP** on branch without P1 Stage functions. That exact integration test executes successfully when overlaid on PR #1153; do not count the SKIP as an independently passed main-branch native Stage transition.
- The **existing-owner runtime write gate is NOT installed**. A root-controlled, independently reviewed V2 activation approval must be required before any runtime call to `seed_from_verified_v1_owner`, and current Phase3/Generation/native inputs must be exact protected same-cycle snapshots. Do not enable by a caller-supplied activation watermark alone. The future approved writer must also append audited V2 progression records, crash-replay receipts, and use an entirely new immutable source release manifest with S8 UDS and rollback checks. These remain STOP blockers.

## P1.1 T1/T2 Stage writer acceptance — 2026-10-13 (source-only)

The new `screener_v33/spot_v4/stage_episode_transition_writer_v2.py`
implements **the T1/T2 append-only continuation path** without creating
a separate Stage detector or modifying the existing V1 owner. It is
**NOT imported or called by active BS**, and the root activation approval
file **does not exist on VPS**.

**Writer transaction:** existing owner path → root operator marker →
same original `.stage_provenance.lock` → recheck marker → current
Opportunity latest.json and exact MarketContext/Phase3/Generation sibling
owner rows → validated V2 episode prior and hash-chain → purely native
closed-1H Stage Fact and Stage Replay from P1 #1153 → single V2 JSONL
append 0600 + fsync → categorical/watch-only receipt. V1 file remains
byte-for-byte unchanged. T2 reads the T1 prior by exact episode and
uses its own new MarketContext and recomputed Phase3 ID, while requiring
the same Generation identity/sequence/start and 15M thesis anchor
not weakened.

**Approval model:** exact immutable source release SHA, absolute owner
state path, `P1_STAGE_V2_RESEARCH_WRITER_ONLY` scope, explicit approval
nonce, root-owned immutable-direction `/etc/bottrade-spot-s8/`
marker `APPROVED_STAGE_V2_WRITER.json` with root-controlled
file/directory (no symlink or writable-to-untrusted), bounded approval
start and expiry (≤24h), and a source evaluation no older than 15m.
The marker is **not** created by the code and cannot be supplied using a
user-selected path. The current source is intentionally inactive, and
the *seed helper* is also not active; a future P1 owner integration must
bind **both seed and continuation** to a single approved release gate,
not merely its existing caller-provided activation watermark.
No instructions in this document authorize creating the marker today.

**Persistence contract:** V2 `previous_v2_receipt_id` is a single
append-order global hash chain, while `previous_episode_receipt_id`
points to a strictly earlier closed-bar receipt for the same episode.
The new Stage fields, previous/current Stage, native 1H source close,
Phase3 and Generation provenance and watch-only authority flags are
committed in the SHA256 receipt. Duplicate/stale bars return NOOP under
the same lock. Malformed, interrupted/truncated or tampered JSONL
is **FAIL_CLOSED**; do not silently truncate the ledger. Recovery
requires a separately reviewed root-only backup restore and parity
audit, never automated corruption repair.

**Source-only offline acceptance:** T0 seed PRE_GAINER → native closed
1H T1 FIRST_RECLAIM_ACCEPTED → persisted EARLY_IGNITION → new closed 1H
T2 IMPULSE_CONTINUATION_ACCEPTED → persisted ACTIVE_MOVER. Reload from
a distinct OS process and prove exactly three stored states; retry
after lost acknowledgement and two racing processes append no
duplicate. Wrong Generation, weakened 15M thesis, wrong protected
Phase3 snapshot, rehashed parent corruption and torn ledger tail
all prevent write. No synthetic market event is called real; all test
fixtures are offline.

**Critical release hold:** Although the T1/T2 source writer and
negative tests pass on the ephemeral P1+V2 overlay, **existing
`scripts/spot_v4_unified_opportunity_v1.py` is unchanged**. It does not
call the writer, and this PR must NOT be merged to production alone and
considered a natural Stage fix. V2's native packet is supplied by the
existing owner after future approved UDS provenance; this offline
adapter does not independently fetch/attest public market data.
Still required: independent review of both PRs, explicit activation
guard integration on the owner for *seed AND T1*, exact merged main
immutable manifest and source parity, UDS/55s subprocess budget
verification, root inert staging, backup+rollback, new one-shot
natural BS-only acceptance and actual Pattern/Lane WATCH source proof.
No READY/PAPER/Telegram/BE/LIVE access or cutover.


## P1.1 seed root-approval parity repair — 2026-10-13 (source-only, subsequent to T1/T2 writer)

**Finding:** T1/T2's source writer required a trusted, root-owned exact-release approval marker, while direct `seed_from_verified_v1_owner()` calls still relied on a caller-supplied `activation_watermark`. This was a release-authorization gap even though that seed helper had no deployed caller. The gap is now addressed **in source** without creating the approval marker or activating an owner.

The existing seed function now imports the same approval validator used by T1/T2 lazily, tests the root-scoped exact release approval **before acquiring the original Stage lock**, checks approval bound to the original hash-verified V1 `evaluated_at` **under the Stage lock**, and re-checks immediately before V2 append/fsync. A missing, expired, mismatched or revoked marker returns a bounded `WAIT_OWNER_V2_SEED` with no V2 write. Source receipt issued outside the approved operator window cannot be retroactively enrolled even with a favorable caller watermark. This approval file is **never created by the research module**.

**Negative controls:** absent approval => zero V2 ledger file and original V1 bytes unchanged; unapproved V1 evaluated time => reject; revoked approval before append => reject. Positive fixture tests monkeypatch the marker validator **only in test files**, not within source or VPS runtime. T1/T2's existing exact owner-snapshot, cross-process lock, hash-chain and close-time controls remain intact.

**Source candidate manifest, NOT root staging authority:** current PR #1183 delta versus `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` remains **exactly eight paths**: `CHANGELOG.md`; this operations runbook; `stage_episode_continuity_v2.py`, `stage_episode_owner_ledger_v2.py`, `stage_episode_transition_writer_v2.py`; and their three matching `tests/test_spot_v4_stage_episode_*_20261013.py` test files. Review must compare the exact final PR HEAD, the independent P1 #1153 dependency HEAD, and the latest main to create a **new immutable merged-release** allowlist and hash manifest. Neither the historical 45-file #1153 manifest nor consumed Phase78 once-only operator can be reused for V2; no root deployment digest can be claimed from this source-only delta.

**Still required for P1 runtime:** connect seed and subsequent writer to the same *existing* Opportunity owner (not a new producer); prove trusted same-cycle native 1H UDS source, original Generation/Phase3, subprocess 55-second budget, bounded root operator approval, isolated consistent backup/recovery, independent reviews, exact merged-SHA inert stage and authorized natural BS-only acceptance. Current Pattern and FAST/MEDIUM/SWING natural data remain unverified, and no production Stage transitions may be inferred from synthetic fixtures. `P1.1_SOURCE_GUARD_IMPLEMENTED / QA_PENDING_EXACT_FINAL_HEAD / P1_RUNTIME_HOLD / NO_CUTOVER`.

## Exact SHA source QA and existing-owner lock boundary — 2026-10-13

**Evidence source, prior to this docs-only checkpoint:** V2 PR #1183 commit `12d9708455a389e5db0df031cc838815bc3b85c2`; P1 dependency PR #1153 commit `2748d767650b23ac066686e9d56daba4580c8bf1`; baseline `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`. The isolated checkouts were placed in `/mnt/spot/ext/tmp/bs-p1-v2-source-qa-20261013/{v2,p1}`; exactly 3 V2 modules + 3 V2 tests were copied into the isolated P1 checkout, not into production.

**QA actually executed:**

- **V2-alone:** 81 pytest PASS + 12 expected SKIP. These SKIP cases explicitly depend on P1 native source not present on the V2-only base.
- **V2 + exact P1 overlay:** 506/506 pytest PASS, 0 SKIP, targeting V2 seed+T1/T2, 8 Stage / 14 Pattern / 3 Lane source, legacy owner, S8 public-market UDS/broker, credential/effect boundaries, rollback and live-order-denial.
- **P1 historical immutable Stage-release safety:** 27/27 PASS on the P1 tree with main-base Git history fetched for verification. This retained the original #1153 45-path/2930-tree allowlist, ten pinned S8 sensitive paths and five Social Radar pins; it was **not broadened** to permit V2 deployment.
- **V2 original-HEAD canonical governance:** PASS; Documentation Sync: PASS; exact 8 changed paths against `aaa0fb2b...`.
- **Harness corrections only:** an initially over-broad pytest invocation encountered missing FastAPI/web dependencies in the research virtualenv; a second explicit selection failed solely because long `tmp_path` names exceeded Linux `AF_UNIX` socket length; selected suite passed when `--basetemp=/tmp/p1v2q` was used. First immutable-release test run required fetching the **read-only Git ancestor**, after which 27/27 passed. None of these harness corrections changed the source or runtime.

**Blocking owner wiring discovery:** existing `scripts/spot_v4_unified_opportunity_v1.py::_record_stage_receipts()` already holds `.stage_provenance.lock` across the V1 native loop. `seed_from_verified_v1_owner()` and `persist_native_stage_transition_v2()` independently open and acquire the same owner lock; **never invoke them from inside that V1 critical section**. A reviewer-approved owner integration must have one explicit lock/transaction design (e.g., release V1 lock and call V2 using the same in-memory closed-1H evidence, then re-attest protected Opportunity/MarketContext/Phase3/Generation snapshots under the V2 lock), without a second unbounded network fetch or default receipt migration. Crash between V1 append and V2 seed must fail closed/retry idempotently, and only a V1 receipt actually issued during the pre-existing root-approved release window may enroll.

The source QA is **not** evidence that real current market data will produce Stage transitions, that protected S8 UDS calls complete inside the existing 55s Stage child deadline, or that the existing owner currently invokes V2. Independent APPROVED review, new exact merged-SHA immutable manifest and root inert stage are not complete. No root approval marker, service, timer, READY/PAPER/Telegram/BE/LIVE or production code was modified.

**Verdict:** `P1.1_SOURCE_QA_PASS / P1_EXISTING_OWNER_V2_WIRING_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.


## P1.1-WIRE-01 — Conditional Existing Owner Wiring (2026-10-13, source-only)

**Stacked integration branch:** `research/p1-stage-v2-existing-owner-wire-20261013`, based on protected P1 PR #1153 commit `2748d767650b23ac066686e9d56daba4580c8bf1`, with the 6 V2 source/test files pinned to PR #1183 `1e6323eb48b57711967f5dfa0cbf3c462de96f0e` prior to wiring. This branch is **NOT** the existing P1 45-file immutable release, is **NOT** a replacement for PR #1183's standalone source review, and is not deployment approved.

### Implemented
- Existing `scripts/spot_v4_unified_opportunity_v1.py::_record_stage_receipts` retains the V1 closed-1H market packet, validated V1 receipt, original Stage owner flock, fsync and metrics. On the **successful V1 path only**, releases the flock before calling an optional exact-SHA-root-marker-gated `_dispatch_stage_v2_after_owner_unlock` using the very same cached native packet, not a new scanner or Binance query. Unavailable/revoked marker remains V1-only.
- New optional `--stage-v2-source-release-sha` stays **absent from existing S8 subprocess invocation**; no marker is created, so current production behavior is unchanged. A separate reviewed root release must explicitly supply the exact staged SHA together with independently approved bounded operator marker to activate this path.
- Seed re-attests the original V1 receipt hash, Opportunity episode/first_seen and all protected current Opportunity/MarketContext/Phase3/Generation packets and reused native 1H hash **inside the fresh V2 lock**. If any snapshot changed after V1 release: WAIT, no V2 append. T1/T2 repeats its own live protected joins under lock and uses native P1 Stage Fact + Replay unchanged.
- **V1 crash → retry:** if duplicate same closed bar, the original matching fsynced V1 receipt ID is reused for a fresh V2 seed attempt. It is accepted only inside the original root marker approval window and strict V2 first-seed source identity; no historical backfill. Corrupt/missing V2 history refuses append without unwinding V1.
- V2 seed and transition append to distinct, chained owner-only 0600 fsync JSONL. Pure WATCH/decision-authority NONE, no new scheduler, no READY/PAPER/Telegram/BE/LIVE.
- New `tests/test_spot_v4_stage_v2_existing_owner_wiring_20261013.py`: root approval absent/revoked, nonblocking owner-unlock, V1 crash/fsync/retry idempotent, post-release protected snapshot drift, independent two-process replay to three persisted states, source child 55s timeout/UDS source static contract.
- **QA pre-documentation code checkout:** 513/513 selected integrated P1+V2+S8 tests PASS, 7 new wiring cases included; 27/27 baseline P1 immutable safety cases PASS **before the new integration code is committed**. The historical P1 exact 45-file operator/manifest will no longer apply to the new integration commit and MUST NOT be widened or reused. The new exact-SHA manifest/new root staging has NOT been executed. No measured natural 55s UDS execution: existing 55s subprocess timeout was verified statically; actual broker latency and release root guard not accepted.

### Hold and next
Source integration alone does **not** prove natural Stage T0/T1/T2 or runtime operation. Independent review of PR #1153, PR #1183 and this stacked integration, an exact merged-SHA fresh immutable manifest, inert root stage, UDS child deadline test, rollback simulation and one new natural BS-only cycle still required. No effect on final qualification, canonical READY, PAPER, Telegram, BE/LIVE, Futures or UI.

`P0_PASS / P1.1_WIRE_SOURCE_QA_PASS / P1_RUNTIME_HOLD / P2_P5_PENDING / NO_CUTOVER`
