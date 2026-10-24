# SPOT V4 Final Qualification Evidence — Bounded Concurrency Production Closeout — 25 Oktober 2026

Status: **REPAIR PASS / TEST PASS / DEPLOY PASS / RUNTIME VERIFY PASS**

## Scope

Repair PR #1618 / merge `f56f86f582727c1281263211f477ea8f8a24a070` mengoptimalkan existing M19 Phase-6 Final Qualification Evidence runtime dengan bounded worker pool. PR #1619 menutup production acceptance. Tidak ada perubahan semantik qualification, Strategy/Lane/Profile, room/risk, invalidation, READY, PAPER, Telegram, BE atau LIVE.

## Architecture

Serial order yang tetap wajib:

```text
M18 entryable candidates
→ exact opportunity_id + generation_id validation
→ prepare exact market-context joins
→ bounded parallel evidence calculation
→ serial identity freeze
→ retained-generation handling
→ deterministic sorting/event classification
→ publication
→ downstream Final Qualification / Parent Thesis / Timing / Target / READY
```

Concurrency hanya berlaku pada independent evidence calculation sebelum identity freeze.

## Runtime limits

- Default workers: 6
- Hard maximum: 8
- Invalid/non-int/out-of-range worker count: fail closed
- Existing shared `BinancePublicClient` tetap owner pacing dan exact-as-of cache semantics
- Existing Phase-6 sidecar timeout tetap 90 detik

## Current deployment

Unified BS current ExecStart:

```text
/opt/bottrade-spot/releases/f56f86f582727c1281263211f477ea8f8a24a070/venv/bin/python
/opt/bottrade-spot/releases/f56f86f582727c1281263211f477ea8f8a24a070/app/scripts/spot_v4_strategy_matrix_shadow_v1.py
--app-root /var/lib/bottrade-spot-s8/bs
```

Current drop-in:

```text
/etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzzz-final-qualification-bounded-parallel-20261024.conf
```

Process owner remains `spotv4bs` UID979/GID973. Release root is root-owned. SentinelX may inspect S8 research via existing read ACL; root is required for release/drop-in/restart/permission changes.

## Verified acceptance

Recorded controlled production smoke:
- 11 entryable candidates
- Final Qualification Evidence runtime 38.114453 seconds
- downstream Final Qualification, Parent Thesis Lifecycle, Lane Entry Timing, Remaining Move, Final Target/Exit and Canonical BS Plan READY continued successfully
- no Binance HTTP 429/418
- no TimeoutExpired

Latest read-only runtime audit after closeout also observed:
- active immutable BS release `f56f86f582727c1281263211f477ea8f8a24a070`
- 8 entryable candidates
- Final Qualification Evidence runtime 30.410317 seconds
- evidence sidecar PASS
- downstream qualification and target/exit sidecars PASS
- final qualification output remained causal/exact-generation and no authority mutation

These runtime numbers are observations, not guaranteed latency SLAs.

## Authority boundary

`SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1` remains `RESEARCH_EVIDENCE_ONLY`. Bounded concurrency does not grant READY. Identity freeze/publication stays serial. Symbol-only joins remain forbidden.

## Current separate runtime observations

Do not mix these with this completed repair:
- Unified BS can still be `activating` for a long cycle; M36 performance observation remains separate. Latest post-closeout audit additionally found `spot-v4-unified-bs-v1.timer` enabled but `inactive/dead` after being stopped at 19:38:19 CEST; last triggered service completed successfully at 19:39:25 CEST. Do not attribute this scheduler state to the completed M19 concurrency repair.
- External Intelligence collector reports fresh source coverage, but a current cycle showed `PermissionError` while `spot_v4_early_evidence_bridge_v1.py` attempted an atomic temp write under its S8 research namespace; downstream forward-validation/Sonar lineage skipped. That is a separate M30/M36 ownership/permission issue.
- Micro UID980 and ETF institutional-flow services remain source-specific failed services in the latest audit.

## Repair access

For M19 latency/qualification issues:
1. read Git/canonical Qualification and exact deployed release;
2. inspect current generation/market-context IDs and Final Qualification Evidence receipt;
3. inspect worker limit/drop-in and shared client behavior;
4. do not increase workers beyond hard maximum or bypass shared pacing;
5. root only for immutable deployment/systemd changes;
6. verify no 429/418/timeout, deterministic output, and downstream continuation.

