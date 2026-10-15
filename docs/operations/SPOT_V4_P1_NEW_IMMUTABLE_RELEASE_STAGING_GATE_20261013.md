# P1.4 — NEW S8 immutable release, inert staging operator and natural acceptance gate

**Date:** 2026-10-13 WIB.  
**Scope:** existing S8 Unified BS Stage/Pattern/Lane source from PR #1153.  
**Owner:** existing BS and S8 operator, NOT a second scanner, research authority, UI proxy, BE executor, Telegram or READY publisher.  
**Status:** `P1_INERT_OPERATOR_SOURCE_VERIFIED / PR_REVIEW_REQUIRED / CROSS_SNAPSHOT_STAGE_CONTINUITY_BLOCKED / ROOT_NOT_RUN / NO_CUTOVER`.  
**Baseline main SHA:** `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` (PR #1182 Social Radar included).  
**Original prior immutable code+venv:** `0e90dfb0889684d185f97d5e8097c054d04e7258`.  
**Operator:** `scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py`.

## A. Reviewed source delta and immutability

Compared to exact baseline main, PR #1153 contained 42 paths (8 application/source files) *before* adding this new inert operator and tests. Exact changed source modules:

- `screener_v33/smc.py`;
- `screener_v33/spot_v4/{lane_parent_thesis_lifecycle_v1,native_htf_structure_v1,unified_generation_requalification_v1,unified_invalidation_research_v1,unified_opportunity_v1}.py`;
- `scripts/{spot_v4_strategy_matrix_shadow_v1,spot_v4_unified_opportunity_v1}.py`.

The reviewed pre-operator P1 head was `d5e56481893b86a67ee9153a3d0850b1e4a49649`. It contained exactly **2922** recursive regular Git-tree entries. This new operator, its test, and this runbook add three expected regular blobs, so the earlier approved candidate file count was **2925** before Social Radar; the new source branch after main #1182 has **2930** Git blobs, while original immutable source `0e90df…` had **2888**. There is no acceptable reason to weaken the previously consumed Phase78 operator's exact allowlist/count. Its historical one-shot stage/natural scripts stay byte-identical to baseline and must **NEVER be replayed**.

SHA1 blob parity was confirmed between baseline main and PR head on 10 independently frozen code identities: Binance public client, Fresh and Pure BS refreshers, native process runner, unified Market Context, public-market UNIX broker, S8 UDS client, historical Phase78 immutable stage and natural once-only helpers, and PAPER executor. The new operator independently tests this high-risk set against `0e90df…` before publishing a new immutable release. **Not** an audited root receipt yet.

## B. New inert stage operator contract

The P1 operator is a *separate new file*, NOT a reconfigured copy of an already consumed operator. It preserves the trusted Phase78 staging algorithm with strict new checks:

1. Must run as root from a root-owned, private SHA256-confirmed operator file; requires 40-hex **exact reviewed merged main commit**, with `git HEAD == origin/main == --source-sha` and a clean Git checkout. **Draft PR HEAD is rejected.**
2. Fixed `BASE_MAIN`, fixed previous immutable source release `0e90df…`, explicit **45-file P1 delta allowlist** against main `aaa0fb2b…` (including test/docs and this operator); five new Social Radar files are part of main, not P1 delta, mandatory P1 8-stage/14-pattern/three-Lane source files; **any unexpected changed file fails closed**.
3. Whole original 2888 blob Git archive parity, owner/mode checks and venv trust are revalidated; new **2930** blobs are checked against full Git hashes after archival copy into root-private immutable staging.
4. Assert all five S8 services `inactive/disabled`; original three timers `active/enabled`; PAPER cutover marker absent; effective BS pointer `1dfe2c…`, PAPER pointer `51f13d…`, broker pointers `3b433d…` unchanged. No unit or effective code pointer edit.
5. Copy the preexisting immutable Python venv under root mode checks. Candidate BS/PAPER `--help` smoke and relocated Python prefix check ONLY; **never executes the scanner, the market loop, Stage receipt builder or historical natural operator**.
6. Atomic publish `/opt/bottrade-spot/releases/<exact-merged-source-SHA>/{app,venv}` if all checks pass. On failure, cleanup is restricted to its own new staging and new target path; never delete old immutable releases. No PAPER, BE, live order, Telegram, cron, systemd unit start/stop or approval marker changes.

### Root-only command: NOT AUTHORIZED UNTIL MERGE + INDEPENDENT REVIEW

**NOT EXECUTABLE AS-IS.** Values must be replaced by the reviewed final merge SHA and the script's SHA256 confirmed on that same commit. Both must be recorded before any root staging. If source head drifts or more files appear, **re-review and re-pin the manifest and tests**; never bypass the deny gate.

```bash
sudo bash -euo pipefail <<'P1_NEW_INERT_STAGE'
umask 077
SHA='<P1_REVIEWED_MERGED_MAIN_40_HEX_SHA>'
OP_SHA256='<P1_REVIEWED_OPERATOR_SHA256>'
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || exit 2
[[ "$OP_SHA256" =~ ^[0-9a-f]{64}$ ]] || exit 2

D="$(mktemp -d /root/s8-p1-inert.XXXXXX)"
trap 'rm -rf "$D"' EXIT
git clone --quiet --branch main https://github.com/Shingiwoo/bottrade-spot.git "$D/repo"
test "$(git -C "$D/repo" rev-parse HEAD)" = "$SHA"
test "$(git -C "$D/repo" rev-parse refs/remotes/origin/main)" = "$SHA"

SRC="$D/repo/scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py"
install -m 0700 "$SRC" "$D/operator.py"
printf '%s  %s\n' "$OP_SHA256" "$D/operator.py" | sha256sum --check --status

env -i PATH=/usr/bin:/bin HOME=/root PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  /usr/bin/python3 "$D/operator.py" --source-sha "$SHA" --repo-root "$D/repo"
P1_NEW_INERT_STAGE
```

Root stage is **inert code publishing**, not natural source evidence, candidate service activation, or canonical READY. With draft PR, **do not invoke this command**.

## C. P1.4 QA and natural evidence acceptance boundary

- Source P1 before the inert operator: 1069 selected pytest PASS; 74 new contract tests cover 14 Pattern × 5 timeframes → `UNAVAILABLE` without closed candles and no authority. Historic Stage replay explicitly has `natural_confirmed_stage_transitions=0`; no invented further Stages.
- New offline operator suite `tests/ops/test_spot_v4_s8_p1_immutable_stage_inert_20261013.py`: exact immutable pins, changed-file allowlist, blob parity on 10 sensitive components, nonroot denial, draft/source SHA rejection, dirty repo denial, and no forbidden service-start/once-only execution.
- Release acceptance is gated by independent human/source review of *current exact PR SHA*, postmerge tests+governance+docs sync, inert root blob/venv/unit parity, and **a separate newly reviewed one-shot BS-only natural owner runbook/operator** (NOT this stager and NOT the old consumed Phase78 operator). A natural Stage event may be legitimately UNOBSERVED depending on as-of candles.
- Only publish *observed* Stage, per-coin Pattern with exact TF/closed-bar provenance, and independent three-Lane WATCH with exact Opportunity/Generation/MarketContext identity. Maintain `UNAVAILABLE` / `PARTIAL` if inputs absent; do not synthesize 14 current per-coin pattern packets or replay stale cohort as live.
- Difference to master Pattern statuses: current detector states are `FORMING/CONFIRMED/FAILED/UNAVAILABLE`; `CONFIRMING/INVALIDATED` not source-implemented as independent statuses. This must be reconciled with UI semantics later, not coerced to production truth in this release.
- No BP/BE/Telegram/PAPER/LIVE activation, no new scheduler and no false READY or admission-gate relaxation.

## D. Checkpoint

| Date WIB | Source branch | Test | VPS | Release | Status |
|---|---|---|---|---|---|
| 2026-10-13 | PR #1153 integrated draft | 1069 baseline source PASS; new operator+P1+S8 security 275 PASS | five S8 units inactive, original timers active, no PAPER approval | inert operator source/test/runbook prepared, no root stage | `P1_OPERATOR_PREPARED / REVIEW_PENDING / RUNTIME_HOLD` |

**Next:** finish exact-source operator tests and governance/docs sync on PR HEAD; request independent PR review. Do **not** merge solely because source tests pass. After approved merge, stage inert from exact Git SHA in an explicitly authorized root session. Only then design/run the **new** bounded BS-only natural acceptance, with rollback and a unique receipt; do not replay historical one-shot.


### 2026-10-13 11:33 WIB — source-only QA receipt

- Draft PR current source has precisely 45 changed Git files and 2925 regular Git tree blobs; previous inert S8 source 0e90df had 2888.
- Current operator standalone SHA256: `e9116a06fd6d20596289955d5ea9ab3800fc9e08daa46e2cc754a77c792bcda6` (reconfirm against exact future merged Git bytes; do not treat this as deployment authorization).
- 21 operator tests PASS; combined P1 source/safety subset 275 pytest PASS, including old S8 UDS, broker, credential, hotpath, rollback guards. New external canonical GitHub origin/main check rejects forged local refs and untrusted remote before any release write.
- Five S8 candidate units confirmed disabled/inactive; three legacy timers active. Release `0e90df.../app` and `/venv` owner root and 0755. No root staging performed, no unit changes.
- **P1.4 still HOLD:** PR #1153 Draft, no independent approval, no exact merged SHA, no new natural BS-only one-shot reviewed operator/receipt.

## E. Main advanced — Social Radar source preservation (13 October 2026)

**Change after P1.4 baseline:** Git `main` advanced from `816c680c…` to
`aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` by merging PR #1182.
Its five files, preserved byte-for-byte after safe merge into #1153, are:

1. `docs/SPOT_SOCIAL_INTELLIGENCE_SOURCE_RADAR_SHADOW_V1_20261013.md`
2. `screener_v33/spot_v4/public_social_source_radar_v1.py`
3. `scripts/ops/run_public_social_source_radar_shadow_v1.sh`
4. `scripts/spot_v4_public_social_source_radar_v1.py`
5. `tests/test_spot_v4_public_social_source_radar_v1.py`

**Git proof:** zero changed Social Radar files relative to new main;
reviewed **P1 delta still 45 paths**, but full Git tree now **2930
regular blobs** (was 2925). Operator `BASE_MAIN` and both source
count assertions now match this new main. Each of the five Social Radar
blobs is fixed in `SOCIAL_RADAR_BLOBS` and verified before root staging;
unexpected Social Radar modification produces
`BLOCKED_social_radar_main_blob_drift`. These source files remain an
independent **research shadow**; no new Social Radar scheduler/service,
canonical admission, Telegram or READY authority authorized here.

**Test receipt:** root-staging operator plus actual new Social Radar
tests, P1 Pattern/Stage/Lane, existing UDS/broker/credential/hotpath
negative guards all passed (**223 pytest** on the synchronized commit),
with new 55-second Stage subprocess skip/success/timeout contracts
tested separately (**82 pytest** in the relevant contracts/security suite).
Current P1 integration SHA and final runbook are still subject to
exact-head PR review and canonical governance/documentation sync.

### Distinct P1 natural BS-only operator specification (NOT yet executable)

This is the acceptance contract for a **new** one-shot operator, not
an invitation to execute consumed S8 historical Phase78 helpers.

- **Source / scope:** after independent PR review and exact approved merge,
  perform inert root staging using the SHA256-verified private operator.
  Independently inspect the root receipt for 2930 Git blobs, uid=0,
  ownership/modes, relocated venv, candidate service pointers, release
  immutability and untouched prior release. The natural operator must
  then name that exact staged SHA, use a **new exclusive receipt path**,
  and refuse an existing receipt or already-used run token.
- **Systemd / security:** one existing BS owner in a bounded transient
  nonroot `spotv4bs` context, `ProtectHome=yes`, `NoNewPrivileges=yes`,
  `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`,
  `IPAddressDeny=any`. Public market broker gets distinct
  `spotv4market` context and bounded UNIX socket. Never give the BS
  child exchange keys, permit direct Binance-signed requests, or attach
  BE/PAPER/Telegram. Check socket permissions and UDS client behavior
  before the scan. No new permanent scheduler or independent scanner.
- **Budget:** the newly added
  `_run_unified_opportunity_stage_receipt_sidecar` runs the **same
  Opportunity owner** with `--stage-receipts-only` only after
  Generation PASS. It has `subprocess.run(timeout=55)`, and on
  timeout or nonzero result reports `FAIL_CLOSED_STAGE_RESEARCH_ONLY`,
  with `decision_authority=NONE` and no trade side effect.
  The new one-shot must budget **the whole parent cycle plus that
  55-second child**, verify actual cgroup timeout and SIGKILL policy,
  and not reuse the historical 1020-second execution budget
  uncritically. Research receipt failure cannot promote an entry.
- **Stage provenance:** evaluate closed-bar T0 only, exact Opportunity +
  MarketContext + episode + Generation lineage, bounded up to five
  eligible coins per owner cycle. Preserve append-only idempotent
  `stage_provenance_receipts.jsonl`, cycle diagnostics and lock.
  Confirm `receipts_appended`, distinct source-close stamps,
  `stage_carryover_authorized=false` and no artificial Stage
  after archived PRE_GAINER. A zero valid transition is **UNOBSERVED**,
  not an automatic FAIL or synthetic Stage.
- **Pattern / Lane:** collect allowed per-coin geometry pattern labels
  and statuses only from real closed 5m/15m/1h/4h/1d sources. Retain
  `UNAVAILABLE`/PARTIAL when absent, no Spot short. Lane WATCH is
  independent for FAST/MEDIUM/SWING and requires exact current
  Opportunity/Generation/MarketContext identities; cannot backfill
  Lane from symbol-only joins or inherit neighboring TF.
- **Rollback and cleanup:** before run, independently snapshot hashes
  of all five candidate units, three legacy timers, exact scoped
  pointers, source release and mutable state. After bounded cycle,
  terminate only transient BS+broker and remove only new scoped
  dropins, verify old unit pointers/timers, release sha, PAPER approval
  absence, no protected credentials/position changes. Preserve raw
  privileged receipt under owner-only ACL; publish only sanitized
  categorical scalar proof.
- **Go/no-go:** Stage observation, Lane WATCH, Pattern evidence and
  integrity are separate; if the market legitimately creates no Stage
  transitions, report `RUNTIME_STAGE_TRANSITION_UNOBSERVED`. Never
  fake a signal/entry or mark P1 natural acceptance PASS purely from
  source pytest or a process exit 0.

**As of this update:** new natural operator not authored, reviewed or
run; inert root stage not executed; PR #1153 awaiting independent
approval. This runbook specifies bounded acceptance, not runtime
authorization.


### Independent review gate — 2026-10-13 source QA closeout

- On exact source SHA `9c7bca850d9e3d103c37ffc60116ad11f3adcfd1` against base `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`: `1112 pytest PASS`, 11 warnings; canonical governance PASS, documentation sync PASS; no paid CI.
- Manifest 45 P1 changed files, total 2930 blobs, five Social Radar preserved and hash-pinned, current new helper SHA256 `5b7ef7cda0b0c02c6475f8611598994c9ef905d3d3519dcbebd589217406fdbf` (this is source SHA256, **not a staging authorization**).
- GitHub PR #1153 moved **Draft → Ready for Review**, but the source author/assistant is not an independent reviewer. A separate APPROVED review on the **current final HEAD** is required by this release runbook. If new docs or tests advance HEAD, verify approval freshness and test the final HEAD again.
- **NO MERGE BY THIS SESSION** until independent approval. Do not run the root command before the exact reviewed merge SHA is known. Existing Stage/Phase78 natural one-shot operators remain consumed.


## F. P1 Stage continuity blocker — natural transition structurally unavailable under V1

**New exact-source finding (2026-10-13):** Existing
`screener_v33/spot_v4/unified_market_context_v1.py::_snapshot_id()`
calculates the Market Context ID from `Opportunity ID + observed_at`.
Every new natural market snapshot therefore changes the ID even if the
Opportunity and episode survive. The Stage owner script
`scripts/spot_v4_unified_opportunity_v1.py::_record_stage_receipts()`
currently discards the prior receipt when
`prior.market_context_id != current.market_context_id`.
The Stage receipt builder also rejects an explicitly passed previous
receipt with a different context as
`EPISODE_OR_SNAPSHOT_ROTATED_NO_CARRYOVER`; the
`replay_movement_stages_v1` and Stage facts builder have their own
exact-context gates. With no prior Stage, an EARLY_IGNITION / SECOND_LEG
continuation cannot be simply inferred; the only initial
`BASE_CONFIRMED` event yields PRE_GAINER.

This is an **intentional historical anti-carryover safety rule**, but
under the current timestamp-derived Market Context identity it is
also a **functional blocker for P1's requested natural cross-cycle
PRE_GAINER→later Stage timeline**. The prior reported
`natural_confirmed_stage_transitions=0` must NOT be represented as
solely caused by market conditions. Actual cross-snapshot continuity
is not yet implemented or accepted.

### Executable proof (no synthetic market promotion)

The existing
`test_context_rotation_forbids_stage_carryover` already pins the
no-carryover policy. New
`test_fresh_next_hour_snapshot_cannot_continue_pre_gainer_without_new_continuity_contract`
constructs a later 1H closed-bar cutoff, a legitimately new
`_snapshot_id(opportunity, next_asof)` and matching current
Phase3/Generation/Native contexts, yet the prior hashed PRE_GAINER
receipt is rejected. This is a **negative test documenting the
current barrier**, not a validation of a completed transition. This
and inert manifest tests PASS on candidate source.

### Required separate design/approval before natural release acceptance

Introduce an explicitly versioned **episode-continuity envelope**
under the existing Opportunity owner, *not* by reusing a prior
Market Context ID or disabling exact identity. Evidence should include:

1. Exact same Opportunity ID + symbol + episode ID/index; verify old
   and new Market Context IDs against each observed timestamp and
   distinct source packet hashes. Require monotonic observed_at and
   1H/15M/5M closed-bar time, with zero lookahead.
2. Verify the prior receipt hash plus ledger ownership/append-only
   order; stable or independently requalified Generation ID and
   frozen Phase3 invalidation/thesis continuity. If thesis resets,
   Generation changes unexpectedly, stale data, wrong side, bearish
   structure, or one-to-many symbol conflict, **reset to WAIT**, not
   Stage continuation.
3. Version the Stage lineage receipt explicitly (V2 or similarly
   approved), so V1 `stage_carryover_authorized=false` is not
   silently reinterpreted and no historical PRE_GAINER rows are
   automatically upgraded.
4. Test actual paired as-of T0/T1 cases: PRE_GAINER→EARLY_IGNITION,
   ACTIVE_MOVER→HEALTHY_PULLBACK→SECOND_LEG_REACCELERATION and
   invalidation to FAILED_IGNITION, including wrong episode, changed
   Generation, stale/future close, broken market context join,
   duplicate bar and idempotent crash retry.
5. Independent review and Git-first new exact immutable merged
   release manifest are required for any source behavior change.
   Do not root-stage the existing draft and run the historical
   once-only operator hoping to get a transition.

**Go/no-go update:** P1 Stage source labels/fixtures PASS; **Stage
cross-snapshot continuity gate BLOCKED** and natural P1 acceptance
**NOT PASS**. Inert staging remains prepared but **release to natural
cycle is NO_GO** pending this source design/review and root evidence.
No READY/PAPER/BE/LIVE changes.

## 2026-10-15 — latest main reconciled (R2 source-only)

- Git main now `e3ce7ba82ce2d45f2eef1ad58eed65fff244af79`, including operational R1 Web PR #1202 and the single-owner release policy **for R1 only**. Those main files are **not** part of P1 change scope. PR #1204 signed same-episode Stage rotation fix was merged into PR #1153 before the main sync. Historical prior baseline `aaa0fb2b…`, 45 delta, 2930 tree descriptions above refer exclusively to 2026-10-13 checkpoints; **do not stage using those older identifiers**.
- The existing inert S8 P1 operator now explicitly pins new baseline main `e3ce7ba82ce2d45f2eef1ad58eed65fff244af79`, exactly **46 remaining changed paths** (including the 2026-10-15 causal Stage receipt runbook), and **2933 regular Git blobs**. Old trusted baseline `0e90df…` keeps **2888** blobs; ten high-risk S8 source Git blobs and five Social Radar blobs remain pinned to their trusted hashes. Test failure on the old 45/2930 manifest was expected and corrected by an exact re-attestation, **not by disabling the gate**.
- No code merged to production S8; root inert staging must operate on a future exact **merged main** Git commit with clean source, verified hash and the unchanged S8/PAPER/Broker pointers, active original timers, disabled candidate services and explicit rollback. The existing S8 candidate Stage root remains inactive. For full UI goal, Stage/Pattern read model needs current as-of closed-bar proof, zero fabricated BUY/READY, and a new bounded BS-only natural acceptance.

## 2026-10-15 — first actual merged-main inert operator preflight FAIL CLOSED (no cutover)

- Prior exact merged-main commit: `f9380dd0ced49c8140d7327c127a6a928cde6316`. Root-owned source release path did **not** exist after the attempted inert stage; S8 candidates stayed disabled/inactive, legacy timers stayed active, PAPER cutover marker absent.
- First attempt under a temporary filename `operator.py` collided with Python standard library module `operator` during interpreter startup; no operator code ran. A second attempt under `s8_p1_inert_stage.py` did run with hash-verified exact source but returned `BLOCKED_unexpected_git_tree_count` during old-source parity verification. This is NOT a market or administrative restriction.
- Root cause: `verify_tree` previously hardcoded the candidate tree count 2,933 even when verifying original immutable 2,888-tree source. New code requires `expected_count=2888` for prior immutable source and `expected_count=2933` for new candidate, with a mandatory role-specific count and test coverage. All other source identity and trading safety guards are preserved. Re-run only under a **new merged-main exact SHA** after tests/governance; no force or override of a deny gate.
