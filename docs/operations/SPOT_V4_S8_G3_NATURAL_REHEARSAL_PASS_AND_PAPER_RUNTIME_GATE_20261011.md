# S8 G3 two-round natural acceptance and PAPER-safety root preflight — 2026-10-11

**Status: G3 controlled two-round natural public-data rehearsal PASS; G3 sustained candidate scheduling NOT PROVEN; PAPER cutover NO-GO.**

## Operator outcome (root-controlled two-cycle rehearsal)

Exact tested installed source: `db63782bb5658ef19440df016475489493fd12c3`. Root operator ran the reviewed and SHA-verified Git PR #1078 script, temporarily pausing the existing legacy Signal Dev timer, observing old producer natural drain, running two direct UID980 protected Micro writes, reading each packet with the release-local FAST into private QA state, and then restoring the timer.

Actual operator output:

| Sample | Protected Micro evaluated at UTC | FAST evaluated at UTC | Micro age reported by FAST | Micro rows | FAST active |
|---|---|---|---:|---:|---:|
| 1 | 2026-10-11 03:40:38.117002 | 2026-10-11 03:40:40.144040 | 2.027 seconds | 326 | 6 |
| 2 | 2026-10-11 03:41:30.277768 | 2026-10-11 03:41:32.316147 | 2.038 seconds | 317 | 9 |

User-supplied operator result: `G3_TWO_NATURAL_MICRO_FAST_SAMPLE=PASS`, `LEGACY_TIMER_PAUSED_FOR_REHEARSAL=YES`, `LEGACY_PRODUCER_DRAINED=YES`, `PROTECTED_MICRO_UID980_TWO_WRITES_VERIFIED=YES`, `FAST_QA_OUTPUT_NOT_PRODUCTION=YES`, `LEGACY_TIMER_RESTORED=YES`, `S8_OPTIN=NO`.

Root-private candidate receipt:
`/root/spot_s8_g3_db637_single_owner_rehearsal_receipt.json`.

SHA256 supplied by root operator: `2de389e7d57d759b39d861cf56ddbeb460d710f9f0d195631b00022f3b394351`.

**Integrity boundary:** SentinelX UID994 cannot open `/root` or the protected UID980 state. The operator's receipt SHA is recorded but has not yet been independently revalidated by root inspection during this documentation session.

## Post-rehearsal runtime verification

Immediately afterward SentinelX UID994 verified:
- `spot-v4-canonical-signal-dev-paper-v1.timer`: **active**; `spot-v4-unified-bs-v1.timer`: **active**.
- Both actual service ExecStart paths still reference legacy `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`, not the new root-owned release. No S8 opt-in observed.
- Legacy Micro and FAST continued to produce fresh sequential packets at approximately `2026-10-11T03:42:34Z`, with FAST reporting Micro age **0.692 seconds** and FRESH.
- Protected state remains UID994-inaccessible by design. Its sustained update after controlled test is **NOT PROVEN**.

No historical CHIP event was replayed or promoted as active demand. Its retained data is exclusively forensic.

## Previous complete gates unchanged

- G1 source/root and G2 trusted Python/dependencies: PASS for db637.
- Strict frozen S7 source_manifest and 18 test regressions: PASS.
- Existing S8 read-only root-env/preflight/hotpath/code-root gate tests: **81/81 PASS** with the trusted G2 interpreter.
- Distinct new read-only G3 post-rehearsal receipt & PAPER gate tests: **10/10 PASS**; combined targeted root-env + preflight + new G3 test cohort **46/46 PASS**.
- No strategy, WAIT/READY/risk, Telegram, BE, LIVE/order interface changed.

## Root-private closure probe (not yet run with privilege)

New script:
`scripts/ops/spot_v4_s8_g3_post_rehearsal_paper_gate_readonly_db637.py`

QA-staged file:
`/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g3_post_rehearsal_root_paper_gate.py`

SHA256: `7a9d9a71d055f4c331bd15ca2c9f4ff03b8582a2ccd0ae7217d71f17fcdca165`.

Design: root-only, **no writes**, no source deployment, no service action. It verifies exact SHA and two distinct real-timestamp protected Micro/FAST pairs from the private root receipt, their age threshold and unchanged source constraints. It calls the existing reviewed root environment attester from the immutable release to check **per-service declared** FAST/PAPER flags without printing environment secrets. Separately, it samples **actual running process** expected mode flags if the PID exists; an absent PID is `INCONCLUSIVE`, not PASS. It checks that the Signal Dev timer remains active and reports protected latest timestamp. Outputs only non-secret statuses.

A successful receipt does **not** prove sustained single-owner scheduled candidate operation; declared environment matches do **not** prove downstream exchange-order incapability. The script explicitly returns exit code **4** and `BLOCKED_NO_S8_PAPER_CUTOVER` regardless of diagnostics. This is intentional and must not be interpreted as an executable cutover authorization.

Nonroot test returned `BLOCKED_ROOT_REQUIRED` exit 40 as designed. Static inspection of existing Signal Dev entrypoint found its two `requests.post` sites point to Telegram send/edit routes, not Binance order endpoints, but **complete transitive signed-order capability is NOT ATTESTED**, especially inherited subprocess environment or external children. Do not treat a source-local grep or entrypoint flag as an end-to-end order safety proof.

## Remaining blockers

1. Read-only root receipt checksum/provenance and effective per-service declared/process environment evidence from the new pinned root probe.
2. Full **transitive** LIVE-order blocking and PAPER-only admission attestations on exact candidate interpreter, including inherited credentials in subprocesses, and verified rollback unit/state/ledger contract.
3. Actual S8 **scheduled** single owner vs current legacy producer, with repeated natural protected writes across timer cycles and explicit FAST reader consumption, no duplicate producer.
4. New genuinely actionable Sonar → Generation Request → Generation → Qualification → READY → PAPER with matching identities, fresh source timestamps and normal WAIT suppression, **without** synthetic CHIP historical promotion.

**Decision: `G3_TWO_ROUND_NATURAL_REHEARSAL_PASS; S7_PASS; PAPER_RUNTIME_AND_SCHEDULER_NO_GO`.**
