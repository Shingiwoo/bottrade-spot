# Spot V4 — Generation Episode Scheduler Bridge V1

Date: 2026-09-17
Status: FORWARD-ONLY / RESEARCH SCHEDULER IDENTITY
Model: `SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1`
Schema: `1.0.0`
Execution effect: `NONE`

## Problem

The active continuation layer intentionally carries one symbol lineage across a rolling ~72h window. Its `first_discovered_at` therefore describes the lineage origin, not necessarily a later V4 generation.

Research Early Entry, however, interprets `first_discovered_at + checkpoint_price` as a fresh detection identity and rejects detections older than 15 minutes. The combination can therefore produce:

```text
old continuation lineage
→ new natural V4 generation
→ scheduler still exports old lineage first_discovered_at
→ Early Entry sees old detection age
→ STALE_SUPPRESSED
```

This is an identity-semantic mismatch. It is not evidence that the 15-minute stale gate should be relaxed.

## Scope

V1 changes **only the point-in-time scheduler ledger payload** consumed by the research Fast-Path. `build_rc1_universe()` still returns the original RC1 rows in the original priority order. Canonical paper qualification is unchanged.

```text
canonical continuation observation
        ↓
build_rc1_universe ranking           UNCHANGED
        ↓
canonical RC1 paper owner            UNCHANGED
        │
        └── scheduler ledger observation
                ↓
          generation episode overlay V1
                ↓
          research Fast-Path / Early Entry
```

## Natural generation source

The bridge consumes the existing natural checkpoint:

```text
research/spot_v4_incremental_generation_paper_owner_canary_v1/checkpoints/<SYMBOL>.json
```

Required fields are the existing:

```text
latest_stage.generation_id
latest_stage.trigger_at
latest_stage.symbol
```

No historical structure is reconstructed and no new Binance request is introduced.

## Forward-only admission

Runtime activation creates an immutable:

```text
research/spot_v4_generation_episode_scheduler_bridge_v1/forward_not_before.txt
```

A generation may receive a fresh scheduler episode identity only if all are true:

1. `trigger_at >= forward_not_before`;
2. the generation trigger is at most 15 minutes old at first scheduler observation;
3. continuation `last_observed_at` is at or after the generation trigger;
4. continuation `last_price` is positive and no older than 10 minutes;
5. bridge state is valid and bound to the same immutable watermark.

Failure leaves the original lineage candidate unchanged. The bridge never makes an old generation look new.

## No backdating

The generation trigger timestamp is provenance, not the new detection timestamp.

```text
generation trigger t0
scheduler first observes generation t1

fresh episode first_discovered_at = t1
NOT t0
```

The price frozen at `t1` is the existing fresh continuation `last_price`. This prevents hindsight entry placement at a trigger that the scheduler had not yet observed.

## Idempotent identity

Bridge state freezes one record per exact generation ID:

```text
generation_id
symbol
trigger_at
first_observed_at
detection_price
source_last_seen_at
```

For the same generation ID, subsequent cycles reuse the exact `first_observed_at + detection_price` pair. Therefore the canonical Early Entry detection key remains stable across scheduler cycles.

A different generation ID creates a different pair only if it independently passes the forward/freshness rules.

## Lineage preservation

When an overlay is active, the scheduler candidate preserves old lineage fields explicitly:

```text
lineage_first_discovered_at
lineage_checkpoint_at
lineage_checkpoint_price
```

and adds:

```text
generation_episode_overlay=true
generation_episode_id
generation_trigger_at
generation_episode_first_observed_at
generation_episode_source=INCREMENTAL_GENERATION_STATE_V1
generation_episode_historical_backfill=false
generation_episode_entry_backdating=false
```

Fast-Path copies the optional generation metadata into its research pending/processed state. The canonical Early Entry registration schema and detection-key formula are not changed in V1.

## Fail-closed state semantics

The bridge falls back to unchanged lineage identity when:

- watermark is missing/invalid;
- state JSON is invalid;
- state watermark differs from the immutable watermark;
- generation identity collides with another symbol/trigger;
- generation is pre-watermark;
- generation trigger is stale;
- source price is stale, missing, or predates the generation trigger;
- no natural generation checkpoint exists.

This fallback may retain the historical `STALE_SUPPRESSED` behavior, but it cannot synthesize a fresh episode.

## Current forensic references

Read-only pre-deploy dry-run with a prospective `2026-09-17T12:29:19Z` watermark returned:

| Symbol | Natural generation | Result |
| --- | --- | --- |
| ONEUSDT | `SG-b6a693f67580aa56ff4c`, trigger `2026-09-17T10:19:59.999Z` | pre-watermark, no overlay |
| AVAUSDT | `SG-86cd3bf89f0572934343`, trigger `2026-09-13T08:24:59.999Z` | pre-watermark, no overlay |
| SAGAUSDT | `SG-f9d38d97b03959043523`, trigger `2026-09-15T23:59:59.999Z` | pre-watermark, no overlay |
| MARSCOINUSDT | no current checkpoint | no overlay |

Summary:

```text
overlay_count=0
new_episode_count=0
pre_watermark_count=3
missing_generation_count=1
error_count=0
```

These are forensic references only and must not become official post-deploy evidence.

MARSCOIN remains a separate upstream generation-coverage question; V1 does not invent a generation for it.

## Validation

Source validation before merge:

```text
focused + related pytest = 32 passed
Forward Latency Fast-Path V1.1 selftest = 16 assertions PASS
compile = PASS
git diff --check = PASS
```

Tests explicitly cover:

- missing watermark leaves lineage identity unchanged;
- pre-watermark generation is reference-only;
- fresh generation freezes a new detection pair;
- same generation reuses the pair despite later price changes;
- new generation ID creates a new identity;
- trigger older than 15 minutes is not reissued;
- corrupt bridge state fails closed;
- state watermark mismatch fails closed;
- price observation before generation trigger is rejected;
- canonical `build_rc1_universe()` rows remain unchanged;
- Fast-Path carries optional generation metadata without changing its detection key.

## Deployment contract

Deploy only from merged-main bytes.

1. acquire/coordinate with the existing RC1 owner cycle and Fast-Path timer;
2. backup active `app/scripts/spot_v4_paper_rearm_rc1.py` and Fast-Path `runner.py`;
3. copy exact merged source bytes;
4. create `research/spot_v4_generation_episode_scheduler_bridge_v1/forward_not_before.txt` with the deployment UTC timestamp and mode `0444`;
5. compile and run source selftests;
6. allow the next natural scheduler/Fast-Path cycles to execute;
7. verify existing pre-cutover generations are not overlaid;
8. verify READY/LIVE/BE safety remains unchanged;
9. write immutable deployment receipt and Git post-deploy documentation.

No service restart or VPS restart is required.

## Safety invariants

```text
CANONICAL_UNIVERSE_CHANGE=NO
SCHEDULER_RANKING_CHANGE=NO
HISTORICAL_BACKFILL=NO
ENTRY_BACKDATING=NO
STRATEGY_MUTATION=NO
ROOM_POLICY_CHANGE=NO
RISK_POLICY_CHANGE=NO
READY_MUTATION=NO
TELEGRAM_PRESENTATION_CHANGE=NO
PAPER_EXECUTION_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
```

## V1.1 — Idempotent reuse correction (2026-09-17)

Post-deploy acceptance of V1 produced valid natural fresh episodes for `ONEUSDT` and `INITUSDT`, but review found that the implementation checked trigger/source freshness before consulting the frozen generation state. That meant an already-frozen generation could fall back to the old lineage identity after the freshness window expired.

V1.1 changes only reuse ordering:

1. validate generation identity, symbol, trigger, and immutable watermark;
2. if the exact generation ID is already frozen, reuse the frozen `first_observed_at + detection_price` without reapplying first-observation freshness windows;
3. only unseen generations must satisfy the `<=15m` trigger-age and `<=10m` source-price-age admission checks before freezing.

The first-observation safety gates are unchanged. A generation first seen stale is still not issued. Historical generations are still not backfilled. The canonical RC1 universe/ranking, qualification, READY, Telegram, paper/live execution, and BE authority remain unchanged.

## Deployment closeout — V1.1 (2026-09-17)

V1.1 was deployed from merged main `e485b5496aab37bfd0635ac9d128aa4be073425b` without service/VPS restart and without changing the original forward watermark `2026-09-17T12:38:44Z`. Runtime scheduler source SHA256 is `736c1603fc8e156ed2f359f0911a7c4252b0ba8cc4bd58cfde2481ee3d37b697`.

The first natural scheduler cycle after V1.1 deploy (`2026-09-17T15:45:19.408616Z`) proved the corrected invariant: `overlay_count=6`, `reused_episode_count=6`, `new_episode_count=0`, `error_count=0`. All six reused episode identities mapped to detection IDs already present in Fast-Path processed state, so no duplicate generation reissue occurred.

Post-deploy downstream evidence remained fail-closed: P4 integrity `PASS` with `ready_allowed=false`; P12 integrity `PASS`, status `WAIT_OR_SOFT_BLOCK`, canonical READY/PAPER count `0`, LIVE `HARD_BLOCKED`; P13 integrity `PASS`, status `WAIT_SAMPLE`, canonical READY/PAPER count `0`, LIVE `HARD_BLOCKED`, BE authority `NO_CHANGE`. `paper/ready_feed.json` was confirmed empty after the postdeploy cycle.

Canonical runtime receipt: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_generation_episode_scheduler_bridge_v1/deploy.receipt.latest.txt`, SHA256 `acee72293846035749bdea081d686da862b5354e438cbb30a7e515d2b7e41a5f`.
