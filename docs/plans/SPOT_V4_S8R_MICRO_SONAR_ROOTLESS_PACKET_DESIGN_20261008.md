# S8R-4N Plan 3 — Rootless Micro Sonar shadow packet design

**Date:** 2026-10-08 (WIB). **Status:** DESIGN ONLY / `BLOCKED_NO_DEPLOY`.
**Review branch:** PR #988 DRAFT. **No deploy, service restart, policy change or live order.**
**Authority:** BS Signal Dev PAPER remains canonical; Micro Sonar is research-only with `DECISION_AUTHORITY=NONE`, `EXECUTION_EFFECT=NONE`. BE owns exchange actions.

## Grounded current behavior

- Root-owned Signal Dev service currently uses `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`, resolved to `/usr/bin/python3.14`. It passes its own interpreter to Micro Sonar with `PYTHONPATH=/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1`.
- The external Micro Sonar worktree and `scripts/spot_v4_micro_sonar_observer_v1.py` are writable by UID 994. Git SHA/clean status does not make root execution safe.
- Micro Sonar wrapper directly imports `screener_v33.spot_v4.micro_sonar_observer_v1`, which obtains public Binance Spot rolling market data. The wrapper currently writes `latest.json` and `state.json` with temporary files and `os.replace` under `.../research/spot_v4_micro_sonar_observer_v1/`, a UID 994-writable directory.
- Candidate S8 `_S8_TRUSTED_ROOT` path already skips untrusted external Micro Sonar. **Do not remove this skip** until a separately reviewed trust boundary is verified.
- Plan 3 source-path auditor: root-owned venv and nonroot-writable metadata inspection over 7,406 `site-packages` entries; no `.pth`, `.egg-link`, startup hooks or symlinks detected; 0 writable by UID994. Service `ExecStart` declarations match the venv link. This is NOT a complete importer/system-binary/hook attestation and does not prove root safety.
- An early auditor version falsely classified the venv Python symlink's displayed mode `0777` as a writable file. Fixed by ignoring mode write bits on symlinks and checking the resolved target and parent permissions. Revised 15/15 stdlib tests PASS.

## Proposed separated data path (not created)

```text
ROOT-CONTROLLED, VERIFIED CODE + DEPENDENCIES
  /opt/bottrade-spot/releases/<EXACT_MERGED_SHA>/app       (future)
  + independently reviewed pinned Micro Sonar code
                        |
             unprivileged observer process
             no shell/privileged worktree execution
             no READY/PAPER/Telegram/BE writes
                        |
                 JSON data packet ONLY
                        v
  /home/.../research/spot_v4_micro_sonar_rootless_candidate/
           + state.json (nonroot writer, research state only)
           + latest.json (nonroot writer, untrusted candidate data)
                        |
               bounded read-only consumer
                 no eval/import/exec of data
                        v
           SHADOW TELEMETRY, not canonical READY
```

### Explicit candidate data contract

Only as a proposed v1 review gate, not currently enforced:

1. Accept **JSON data**, never executable pickle, Python source, dynamic expression or symlink as a packet. Read with dirfd-safe semantics (`O_NOFOLLOW` for opened entry, validated regular-file type and stable inode/size); refuse untrusted path traversal and never trust a filename alone.
2. Suggested maximum latest packet **2 MiB** and maximum **2,000 rows**, bounds to be confirmed from observed actual normal cohort. Oversized, malformed, duplicate symbol, unexpected schema, non-finite numeric, stale/missing timestamp or unknown model must be rejected. Do not truncate and silently treat as PASS.
3. Required packet semantics: model exactly `SPOT_V4_MICRO_SONAR_OBSERVER_V1`; schema_version exactly `1.0.0`; `decision_authority=NONE`; `execution_effect=NONE`; latest row symbol whitelist `^[A-Z0-9]{2,30}$`; `counts.total` consistent with actual rows. No dynamic import/code lookups from `research/` or the old writable external worktree.
4. Track UTC `evaluated_at`, source pinned Git SHA, producer UID, packet digest, invocation identity and collector watermark. A digest alone does **not** provide authenticity: provenance requires nonroot isolation plus independent execution boundary and consumer trust rules; never promote from a writer-provided hash.
5. Suggested freshness limit **120 s** for the Micro Sonar handoff candidate, to be confirmed against the true scheduler cadence. Stale/missing rows become `INCONCLUSIVE`, never `ACTIONABLE`.
6. On failure, **skip/hold S8 shadow**; never silently fall back to a writable root-executed observer; retain legacy scheduler/Telegram behavior until separately approved change control.

### Proposed process isolation (not activated)

- Prefer a dedicated low-privilege `User=` for Micro Sonar, distinct from BS Signal Dev's root identity and with no access to credential envs. `NoNewPrivileges=yes`, restricted filesystem views (e.g. `ProtectSystem=strict`), explicit writable research spool only, `PrivateTmp=yes`, and resource/time limits need tests against actual data locality and permissions.
- Use an exact-reviewed release tree, an independently verified interpreter/environment, `PYTHONNOUSERSITE=1` and sanitized `PYTHON*`/dynamic-linker/shell injection variables. Do **not** assume `-I` plus ambient `PYTHONPATH` will load the intended project module; the import model must be explicit and tested.
- No service file, `User=`, `ReadWritePaths`, `chmod`, `chown`, ACL, cron or timer is changed in Plan 3. The existing output directory remains operational.
- Research packets from a mutable writer are **not** accepted as a root-trusted source or a production decision, even if they contain expected SHA fields or PASS labels.

## Test and promotion ladder

1. **Plan 3 now:** exact-Git-blob static interpreter/dependency audit and synthetic stdlib tests (PASS 15/15). Source and output boundary remain BLOCKED, no candidate activation.
2. **Next S8R-4O:** implement packet validator in isolated test-only/synthetic fixtures, including negative cases for symlink, stale timestamp, malformed data, oversized content, duplicate symbol and wrong authority; paired shadow feasibility check, still no service deploy.
3. **Later separate approval:** root-controlled release exact SHA and dependency manifest, ACL/UID attestation, protected rootless service configuration, independent root-held baseline, complete regression, no order path, and natural Sonar actionable request → exact episode → generation → READY → PAPER proof.
4. No production cutover and no S8R-5 simply because these docs/tests PASS.

```text
PLAN3_DESIGN=GIT_ONLY
SOURCE_TRUST=FAIL_MICRO_SONAR_WRITABLE_UID994
DEPENDENCY_STATIC_NONROOT_INVENTORY=7406_COMPLETE
SITE_STARTUP_HOOKS=0
AUDITOR_WRITABLE_SITE_ENTRIES=0
VENV_PYTHON_LINK=/usr/bin/python3.14
UNRESOLVED=ROOT_ENV_OTHER_UID_ACL_SYSTEM_BINARY_HASH_DEPENDENCY_MANIFEST
ROOTLESS_PACKET_CONSUMER=DESIGN_ONLY
CANDIDATE_DEPLOY=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4O_ROOTLESS_PACKET_VALIDATION_SYNTHETIC_ONLY
```
