# Spot V4 Forward Latency Fast-Path V1.1

Date: 2026-09-13
Status: SOURCE / CONTROLLED DEPLOYMENT CANDIDATE
Model: `SPOT_V4_FORWARD_LATENCY_FASTPATH_V1_1`
Schema: `1.1.0`
Execution effect: `NONE`

## Why V1.1 exists

V1 correctly diagnosed the natural QTUMUSDT/C98USDT latency pattern, but its first implementation called the Early Entry `register_new()` function directly from a second coordinator process. Runtime validation showed the canonical Early Entry systemd cycle can remain active for roughly 50 seconds. A second process writing the same Early Entry index/registration root would therefore create an unnecessary writer race.

V1 was not activated autonomously after this issue was found.

V1.1 keeps the diagnosis but replaces the orchestration primitive. The repair follows patterns already used by the sibling projects:

- **Bottrade-execute:** systemd service remains the canonical execution owner; orchestration triggers the service instead of reimplementing its writer.
- **Bottradefuture:** Git-first exact-SHA deployment, bounded file scope, source/runtime parity, forward cutover, autonomous-cycle proof, retained receipt and safety assertions.

## Verified latency diagnosis

Natural post-P2/P3-repair evidence remains:

| Symbol | first discovered | first scheduler-ledger publication | early registration | P2 observation | owner registration |
| --- | --- | --- | --- | --- | --- |
| QTUMUSDT | 2026-09-12T16:02:34.524Z | 2026-09-12T16:05:13.117833Z | 2026-09-12T16:09:00.012958Z | 2026-09-12T16:10:56.209620Z | 2026-09-12T16:11:01.616682Z |
| C98USDT | 2026-09-12T18:17:34.437411Z | 2026-09-12T18:25:35.769869Z | 2026-09-12T18:25:47.620710Z | 2026-09-12T18:30:57.007551Z | 2026-09-12T18:31:02.364488Z |

The two distinct latency layers are still:

1. discovery → scheduler-ledger publication;
2. independent downstream scheduler phases after publication.

P2 → native-owner handoff itself was about five seconds and is not the bottleneck. P3 remains correctly fail-closed and is not relaxed.

## V1.1 ownership model

```text
scheduler_selection_v1.jsonl
        ↓
Fast-Path V1.1 detects new post-watermark detection
        ↓
start canonical Early Entry systemd service
        ↓
canonical Early Entry owns index + registration writes
        ↓
start canonical Macro Context systemd service
        ↓
start canonical Strategy Matrix systemd service
        ↓
P2 under existing /tmp P2 cron lock
        ↓
Native Owner under existing /tmp owner cron lock
        ↓
P3 under existing /tmp P3 cron lock
```

The coordinator does not import or call Early Entry writer internals.

## Why `PrivateTmp=false` is mandatory

The existing root cron entries serialize P2, owner and P3 with host lock files under `/tmp`:

```text
/tmp/spot-v4-strategy-matrix-promotion-arbitrator-v2.lock
/tmp/spot-v4-strategy-owner-native-provenance-v1-1.lock
/tmp/spot-v4-causal-provenance-gate-v1-1.lock
```

A systemd unit with `PrivateTmp=true` receives a private `/tmp` namespace. Its lock files would not be the same kernel-visible paths as the cron lock files, defeating cross-scheduler serialization.

V1.1 therefore explicitly uses:

```text
PrivateTmp=false
```

and invokes `/usr/bin/flock` on the exact existing cron lock paths.

## Canonical service triggering

The coordinator uses the already-installed constrained helper:

```text
/usr/local/sbin/sentinelx-botctl start <spot-v4-*.service>
```

for:

- `spot-v4-early-entry-shadow-v1.service`;
- `spot-v4-macro-context-shadow-v1.service`;
- `spot-v4-strategy-matrix-shadow-v1.service`.

This preserves each systemd unit as the single writer and lets systemd serialize an already-active oneshot service instead of launching a second writer process.

## Forward-only contract

V1.1 requires an installer-created immutable `ACTIVATION_WATERMARK`. The runner fails closed if it is absent or malformed.

Rules:

- detection timestamp must be at or after the V1.1 watermark;
- historical detections are never replayed;
- one detection is attempted at most once per producer snapshot;
- processed detections are not selected again by V1.1;
- native owner retains the existing P2/P3 watermark; V1.1 does not reset it;
- no CHoCH/BOS history is reconstructed;
- existing five-minute services/crons remain fallback owners.

## Safety invariants

```text
CANONICAL_SERVICE_OWNERSHIP=PRESERVED
SHARED_HOST_CRON_LOCKS=YES
PRIVATE_TMP=NO
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
PROMOTION_REGISTRY_MUTATION=NO
P3_CAUSAL_RULE_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```

No strategy threshold, promotion cell, room/risk rule, 15M CHoCH/BOS rule, 5M refinement rule, P4 cohort or P4 watermark changes in this repair.

## Deployment policy

The Git-tracked installer is:

```text
deploy/install-spot-v4-forward-latency-fastpath-v1_1
```

It requires an exact 40-character merged Git SHA and performs:

1. exact-SHA Git checkout over SSH;
2. source self-test;
3. backup of any prior V1.1 files;
4. runtime/service/timer install;
5. source/runtime SHA-256 parity;
6. `systemd-analyze verify`;
7. first forward-only oneshot;
8. timer enablement;
9. autonomous timer-cycle proof;
10. root-crontab hash parity;
11. deployment receipt + manifest.

The activation watermark is created only on the first V1.1 install and is preserved on redeploy so a redeploy cannot reset the forward cohort.

## Source validation

`spot-v4-forward-latency-fastpath-v1_1.selftest` covers:

- canonical detection identity;
- pre-watermark exclusion;
- publication-lag calculation;
- per-snapshot deduplication;
- processed-detection deduplication;
- explicit watermark requirement;
- constrained systemd helper invocation;
- shared cron-lock command construction;
- existing owner watermark preservation;
- READY/live safety firewall;
- `PrivateTmp=false` requirement;
- serialized `OnUnitInactiveSec=60s` timer cadence.

## Acceptance after activation

For each new natural detection compare:

```text
first_discovered_at
→ scheduler-ledger source_observed_at
→ canonical Early Entry registration
→ P2 observation
→ native owner registration/state
→ P3 state
```

V1.1 is successful only if post-ledger phase stacking falls materially without increasing duplicate writers, lock collisions, historical reconstruction, READY mutation or order authority. Producer publication lag remains a separately measurable upstream issue.
## 2026-09-17 — Generation Episode Scheduler Bridge V1 metadata

Fast-Path may now receive a scheduler candidate whose canonical `first_discovered_at + checkpoint_price` pair was frozen from a new post-watermark natural V4 generation. Optional `generation_episode_id`, `generation_trigger_at`, source, and preserved lineage metadata are copied into Fast-Path research pending/processed state for audit. The Fast-Path detection-key formula, Early Entry registration schema, P2/P3 safety firewall, shared-lock contract, and execution effect remain unchanged. See `SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1.md`.
