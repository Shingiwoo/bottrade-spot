# S8 Phase 7–8 protected input binding — source-only repair (2026-10-13)

**Status:** `SOURCE_ONLY / CANDIDATE / NOT MERGED / NOT DEPLOYED / NOT CANONICAL READY`  
**Project:** `Shingiwoo/bottrade-spot`  
**Base Git main checked:** `419a371144aa1995321b74e707808b2cbbb75f01`  
**Natural S8 failure source:** `c4ede52ea40b041528158a6e33daccfefe4b7c70`  
**Existing forensic receipt:** `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_LATE_STAGE_FORENSICS_20261012.json`

## Scope and source ownership

The single Unified BS runner `scripts/spot_v4_strategy_matrix_shadow_v1.py` already owns
Phase 2–8 subprocess calls. This change extends its existing **S8-only**
`_S8_PHASE_INPUTS` allowlist and passes the matching flags to six existing
sidecars. No new scanner, scheduler, strategy, readiness engine, PAPER owner,
Telegram action or exchange order path is introduced.

| Existing child | Explicit S8 inputs | Data owner |
|---|---|---|
| Parent Thesis | generation, final qualification, qualification evidence | protected BS Phase 4/6 |
| Lane Entry Timing | final qualification, qualification evidence, parent thesis | protected BS Phase 6 + parent |
| Lane Regime/Remaining Move | timing, market context, qualification evidence, qualification | protected BS stages |
| Final Target/Exit | final qualification, **optional target/exit evidence**, parent, timing | protected BS Phase 6/7 |
| Lane-native Target/Exit | regime S7, final target/exit Phase 7, qualification evidence | protected BS read-only research |
| Canonical BS Plan | final target/exit, qualification, market, opportunity, parent, timing, authority, consumer | protected BS Phase 1–8 |

**Important:** Final Target/Exit `--evidence-state` remains
`spot_v4_final_target_exit_inputs_v1/latest.json` (optional), not
`spot_v4_final_qualification_inputs_v1/latest.json`. Its required
`--qualification-state` is independently bound to Phase 6.

The Canonical Plan candidate's `--authority-state` is a **BS-private**
`research/spot_v4_ready_authority_v1/authority.json`, **not** the shared
legacy authority file under `/home`. Missing or invalid authority cannot
be fabricated or promote READY: `CANONICAL_PENDING` remains required.
Consumer state is also BS-private and optional.

Only `SPOT_V4_S8_TRUSTED_CODE_ROOT` opt-in uses these paths. Non-S8 calls
continue to receive an empty additional CLI argument list and retain all
existing legacy defaults. Exact protected root
`/var/lib/bottrade-spot-s8/bs` remains hard-checked; source pin, sanitized
child environment, `ProtectHome=yes`, PAPER/BE/LIVE blocks remain unchanged.

## Evidence and limitations

Source reading confirmed the original runner dispatched Parent and Target/Exit
with only `--state-root`. Child CLI defaults referenced the legacy `/home`
runtime. The previous natural receipt had 9/9 pre-Phase-7 stages PASS,
Parent `FAIL_OPEN` rc=1, Target/Exit `FAIL_OPEN` rc=1,
Timing/Canonical `SKIP_UPSTREAM_NOT_PASS`. It did **not** expose the child
exception. The path hypothesis is therefore strong but **not a confirmed
historical exception**.

Strategy Forward `scripts/spot_v4_strategy_forward_validation_v1.py` exists
in the current Git tree. The protected S8 `preregister.json` has **not**
been proven present or missing: SentinelX non-root cannot inspect protected
BS state. No synthetic preregistration was written or accepted.

## Offline QA performed on isolated Git branch clone (SentinelX non-root)

1. `python -m unittest discover -s tests -p test_s8_phase7_8_protected_inputs.py`: **10 PASS**.
2. Targeted Phase 7/8, Lane, code-root, child credential, market egress,
   rollback-fixture, legacy tests: **253 PASS, 23 pytest subtests PASS**.
3. Phase 2–6, Strategy Forward unit contracts, Canonical Plan and READY
   compiler unit tests: **175 PASS**.
4. **Combined counted pytest: 428 PASS, 0 FAIL**, plus 23 reported subtests.
   The second suite reports **6,469 DeprecationWarnings** from NumPy/pandas
   fixture timedelta handling; not test failures.
5. The isolated source-dispatch AST fixture was adjusted to supply a
   **test-only no-execution** input stub. This is necessary because its
   `tmp_path` is deliberately not the real protected S8 root; strict real
   root rejection remains independently tested. No production guard relaxed.

Offline tests do not prove the presence/freshness/correct Generation of
protected runtime state or natural candidate READY. Full governance/docs sync
and source pin/negative release gates must still pass before merge/deploy.

## Second session — root-only preflight prepared (2026-10-13)

- Refreshed main remains `419a3711...`, PR branch 5 commits ahead and
  zero behind at opening of this session. Verified through VPS:
  **all five S8 services disabled/inactive**, three legacy timers active,
  PAPER activation marker absent, `sentinelx` cannot traverse protected BS root.
- Supplemental targeted S7/S8 frozen/authority/UDS/broker/rollback tests:
  **156 PASS, 6 subtests PASS**. Prior 428 pytest PASS remain.
- Added root-only source probe (no service/runtime mutation), 9 additional
  unit tests PASS; inspection of 15 fixed BS-private inputs and sanitized,
  exclusive SentinelX-readable receipt. The probe's absence/freshness results
  are **not** a natural pipeline PASS, nor do they prove old child stderr.
- Operator command, script SHA256 pin and root-only output:
  [S8 Phase78 Protected Root Operator Preflight](SPOT_V4_S8_PHASE78_PROTECTED_ROOT_OPERATOR_PREFLIGHT_20261013.md).
- This second-session receipt **has NOT been executed** on the protected
  root. Strategy Forward preregistration ownership remains unverified.
  **No merge, immutable stage, natural cycle or PAPER/BE/LIVE change.**

## Root preflight actual operator result (2026-10-13 00:42 UTC)

The authorized user executed the one-shot root-only metadata probe and
SentinelX independently read the exact sanitized receipt:

`/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_ROOT_PREFLIGHT_20261013_R1.json`

| Source | Verified state | Freshness / note |
|---|---|---|
| Unified Opportunity | JSON_OBJECT | 487.41 minutes old |
| Unified Market Context | JSON_OBJECT | mtime 486.93 minutes old; source uses `observed_at`, probe only reads `evaluated_at`, so generic evaluated_at flag is not a market data defect |
| Unified Generation | JSON_OBJECT, 63 contexts | 486.26 minutes old / freshness=false |
| Final Qualification | JSON_OBJECT, 63 contexts | 486.16 minutes old / freshness=false |
| Final Qualification Evidence | JSON_OBJECT, 0 contexts | 486.20 minutes old / freshness=false |
| Parent Thesis | ABSENT | no Parent `latest.json` |
| Target/Exit | ABSENT | no Target `latest.json` |
| Timing, Regime, Native Exit, Canonical Plan, Strategy Forward preregister | PARENT_ABSENT_OR_UNTRUSTED | probe intentionally does not distinguish absent parent directory from an untrusted one |
| Optional target evidence, BS-private authority, Phase9 consumer | PARENT_ABSENT_OR_UNTRUSTED | **not** an error on their own, **not** proof of secret access |

`FINAL_QUALIFICATION_EVIDENCE` has 0 contexts: the source implementation
`build_qualification_evidence_registry()` selects only Phase-5
`ENTRYABLE_RESEARCH_CANDIDATE` rows. The existing 0 rows therefore cannot
be read as 0 market opportunities or a proven crash. Final Qualification's 63
contexts may include WAIT/nonqualified outcomes; the receipt contains no
qualification-status counts. Do **not** infer actionable candidates from 63.

All available downstream sources are at least eight hours old; they must
be replaced by a **fresh natural BS-only cycle** under a reviewed new
immutable Git SHA. No partial manually rerun of Phase7/8 may borrow the stale
Generation or Qualification artifacts.

**Result:** `PASS_READ_ONLY_PROTECTED_ROOT_EVIDENCE / HOLD_FRESH_NATURAL_PHASE7_PHASE8`.
The report proves file status and fixed-path JSON parsing only, not their full
causal integrity or old child stderr. `natural_ready_verified=false`,
`runtime_mutation=false`, `paper_be_live_access=false`,
`secret_exported=false`, and `raw_state_exported=false`. No permission
changes or live trading operations occurred.

## Third session — inert staging and BS-only natural operator prepared (2026-10-13)

- Root preflight receipt already **PASS READ-ONLY**, but Generation /
  Qualification are stale and previous Parent/Target outputs are missing.
- Added an inert **exact merged Git SHA** stage helper, derived from the
  previously audited c4ede root operator; old immutable release c4ede is
  the source/venv base. The new stage checks Git file-change allowlist, all
  source blob SHA1/owner/mode parity, trusted copy and --help-only imports.
  It does **not** change service pointers or run PAPER.
- Added a **new one-shot BS-only** operator with 13 required stage PASS
  receipts (nine pre-Phase7 + Parent, Timing, Final Target/Exit, Canonical Plan).
  Phase8 also requires a fresh exact-model `CANONICAL_PENDING` artifact
  with READY/PAPER/BE/LIVE false and empty ready_registry, then restores
  all scoped BS/broker pointers and verifies original timers.
- Never reuse c4ede/b8fc root one-shot scripts or archived receipts.
  No Phase7/8 partial rerun against stale stored Generation.
- Exact SHA root commands, separate inert-stage and natural cycle sessions:
  [Phase78 Release Operator Runbook](SPOT_V4_S8_PHASE78_RELEASE_OPERATOR_RUNBOOK_20261013.md).
- This section records **source-only preparation**, not proof that either
  privileged operator was run. No new release is claimed staged or active.
- Scope: 20-minute sessions; live market/spot Binance API semantics are not
  changed. Source S7 and natural rollback acceptance remain separate gates.

## Remaining gates — DO NOT CLAIM PASS

- Run actual repo canonical governance and documentation sync against the
  **exact PR head**, with the real PR body, before merging.
- Root operator **read-only** inspection of protected S8 latest files, child
  stderr and exact-generation/freshness; do not expose secrets or loosen ACL.
- Confirm `preregister.json` existence and real cohort owner if needed.
- New immutable release SHA + a **new** guarded one-shot BS-only operator,
  backup/rollback verification and one natural cycle. Do not rerun c4ede/b8fc
  operators or overwrite forensic receipts.
- Verify Phase 7/8 statuses from the new receipts; subprocess rc=0 is not
  sufficient to assert any Canonical READY candidate.
- Stage/Pattern L3/L4 and UI P1–P3 remain independent acceptance gates,
  requiring causal closed-candle transitions and exact Opportunity/Generation.
- No PAPER, BE, LIVE or Telegram cutover is authorized by this source patch.

**Source-only verdict:** `S8_PHASE7_PHASE8_INPUT_BINDING_SOURCE_TESTS_PASS_RUNTIME_NOT_TESTED`.
