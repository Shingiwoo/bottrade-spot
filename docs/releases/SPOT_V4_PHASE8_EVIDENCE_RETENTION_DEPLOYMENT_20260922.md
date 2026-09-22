# Phase 8 prerequisite identity retention — deployment closeout

Status: PASS_PATCH_DEPLOY / PHASE8C_STILL_WAITING
Date: 2026-09-22
PR: https://github.com/Shingiwoo/bottrade-spot/pull/219
Exact deployed implementation SHA: d31df16c934e8ecd2e5cd06918c4db4de1aa2fe3
Base SHA: 39bc8bbc4ced13f592c77c1866b3acfe44431d63

## Change and deployment

Retain first verified Phase-6 strategy/profile identity across temporary WAIT
and data failures. Repeated binding mismatches remain fail-closed. This repairs
an upstream integrity prerequisite for Phase 8, without changing room/risk
thresholds or promoting READY authority.

Deployment used the pushed PR branch commit; PR remains open and unmerged.
Only screener_v33/spot_v4/final_qualification_evidence_v1.py was replaced,
atomically under the existing evidence-runner lock. Runtime was first checked
against the base Git blob. Backup, pre-deploy evidence, hashes and receipts were
written before replacement. No service restart, timer creation or state reset.

Rollback: restore module.before.py only after checking the current module still
matches the deployed after_sha256. Preserve evidence files and activation
watermarks. Schema 1.0.0 can read the contexts field and ignore the additive
archive, but rollback loses retention protection on subsequent state writes.

## Verification

- Six new regression cases failed before repair.
- Evidence module + runner: 20/20 PASS.
- Phase 1–8 targeted regression: 126/126 PASS across 13 test files.
- Documentation Sync and Canonical Governance: direct repository checks PASS.
- Runtime module Git parity: PASS 1/1.
- Read-only live-input smoke: 4 retained identities, stable repeat, 0 repeat events.
- Natural scheduler: schema 1.1.0, Result=success, ExecMainStatus=0.
- Phase-8 activation watermark preserved; CANONICAL_PENDING retained.
- READY/Paper/Telegram/BE/LIVE mutation guards remain false.

The tests prove persistence and integrity, not trading profitability or Phase
8C complete-plan acceptance.

## Natural cycle

```json
{
  "verified_at": "2026-09-22T13:15:41.489788+00:00",
  "natural_evidence_at": "2026-09-22T13:15:29.476230Z",
  "evidence_schema": "1.1.0",
  "counts": {
    "entryable_candidates": 9,
    "evidence_statuses": {
      "IDENTITY_EVIDENCE_VERIFIED": 6,
      "WAIT_STRATEGY_PROFILE": 3
    },
    "identity_evidence_verified": 6
  },
  "retained_identities": 7,
  "phase8_at": "2026-09-22T13:15:39.527833Z",
  "phase8_counts": {
    "canonical_plan_candidates": 0,
    "opportunities": 70,
    "plan_statuses": {
      "WAIT_TARGET_EXIT_PLAN": 70
    }
  },
  "phase8_activation_preserved": true,
  "phase8_authority": "CANONICAL_PENDING",
  "service_status": "ActiveState=inactive\nResult=success\nExecMainStatus=0\n",
  "mutation_guards": "PASS"
}
```

Phase-6 qualification snapshot:

```json
{
  "opportunities": 70,
  "qualification_statuses": {
    "OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE": 2,
    "WAIT_ENTRY_POLICY": 61,
    "WAIT_ROOM": 5,
    "WAIT_STRATEGY_PROFILE_EVIDENCE": 2
  },
  "qualified_research_candidates": 0
}
```

Archived identities currently waiting in Phase 5:

```json
[
  {
    "symbol": "EGLDUSDT",
    "generation_id": "UG-7fba4371c0d918f2b1e6",
    "status": "WAIT_RETEST"
  }
]
```

## Hosted CI limitation

GitHub Actions runs 35731718239 (Documentation Sync) and 35731718160
(Canonical Governance) failed before executing steps: runner_id=0, steps=[].
They are not reported as passing Actions. The exact checks passed independently
on the VPS; no branch protection or workflow was changed.

## Remaining Phase 8 gate

Natural Phase-8 candidate count is still zero. Five current eligible generations
remain WAIT_ROOM and two WAIT_STRATEGY_PROFILE_EVIDENCE; other rows remain
upstream waits or pre-activation observations. Do not relax gates, reset the
cohort or backfill a candidate to manufacture acceptance.

Phase 8C requires a genuinely post-activation complete plan and stable repeat.
Phase 8D authority cutover and Phase 9 presentation remain pending.

## Receipts

/mnt/spot/ext/tmp/phase8_integrity_deploy_d31df16_20260922

manifest.json SHA256 1ee84de2eca320e352463c7143fd78f4022817454221b714756b69d0731b83fd

natural_cycle.json SHA256 d89b210c63185d29033bab4d79f49b26f3c7aa5082041b34cd4052d4039b2b06

read_only_smoke.json SHA256 0ac0c44805264403de0d97e55b261e0edcd7c3e74504b1c5d6f1f0281e8a3265

module.before.py SHA256 e3b73f2cda5967450b5d6284ae6c05edba85c92e23d7febe5cc0bc25d2fd4419

