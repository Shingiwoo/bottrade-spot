# SPOT V4 — Phase 9A Unified Discovery Ownership V1

**Status:** IMPLEMENTED / PRE-DEPLOY VALIDATION PASS  
**Date:** 2026-09-23

## Scope

Fresh Rotation Top-10 is no longer treated as an operationally independent
candidate system. It becomes an internal discovery module of Unified BS.

The scoring/admission algorithm is unchanged in this cutover. The ownership and
scheduler boundary changes.

```text
PURE BS native discovery ─┐
                          ├→ BS DISCOVERY
Fresh Rotation Top-10 ────┘
                               ↓
                 SPOT_V4_UNIFIED_OPPORTUNITY_V1
                               ↓
                         Phase 2 → Phase 8
```

## Runtime ownership

Before:

```text
fresh-rotation-top10.timer
→ Fresh Rotation snapshot
→ Unified BS later consumes the snapshot
```

After:

```text
Unified BS scheduler
→ SPOT_V4_BS_FRESH_ROTATION_REFRESH_V1
→ Fresh Rotation snapshot
→ SPOT_V4_UNIFIED_OPPORTUNITY_V1
→ Phase 2–8
```

The refresh gate reuses a causally fresh snapshot and refreshes only when it
exceeds the bounded age. This avoids running the expensive scanner every BS
cycle.

## Provenance

Phase 9C completes the physical runtime consolidation. The Fresh Rotation
scanner source is now stored and deployed from the `bottrade-spot` repository:

```text
scripts/spot_v4_bs_fresh_rotation_top10_v1.py
git blob = 4ca127deb4e17307d1e654dd301bbd9fbbd2b958
```

The scanner blob is verified fail-closed before refresh. Unified BS no longer
depends on a separate Market Intelligence runtime worktree for Fresh Rotation.
The imported scanner logic remains byte-identical to the previously frozen
runtime implementation, so this changes ownership/deployment topology rather
than ranking/admission semantics.

## Authority

Fresh Rotation remains discovery only:

```text
READY authority     = NO
Paper authority     = NO
Telegram authority  = NO
BE authority        = NO
Live order effect   = NO
```

Only Unified BS decides whether a discovery candidate becomes an opportunity
and continues through entry, qualification, target/exit, and canonical READY.

## Retirement boundary

After exact-SHA deployment and natural-cycle acceptance:

```text
fresh-rotation-top10.timer
→ DISABLE / RETIRE

Fresh Rotation algorithm
→ KEEP as internal BS discovery module
```

The existing Fresh Rotation Signal Dev sidecar is **not** retained as trading
authority. Its retirement/replacement belongs to the following Phase-9 consumer
cutover, where Signal Dev becomes the paper representation of Canonical BS
READY.

## Validation before deployment

```text
Python compile                  = PASS
Targeted tests                  = 4/4 PASS
Live snapshot/provenance smoke  = PASS
Fresh model                     = FRESH_ROTATION_TOP10_V1_2
Top-N                           = 10
Pinned internal scanner blob    = PASS
External MI runtime dependency   = NO
READY mutation                  = NO
Paper mutation                  = NO
Telegram mutation               = NO
BE mutation                     = NO
Live order change               = NO
```

## Exchange reference check

Official Binance Spot documentation was rechecked before the change. This
ownership cutover does not alter exchange execution mechanics. Public Spot data
continues to be obtained through the existing canonical Spot client; exchange
filters remain enforced in the downstream target/qualification contracts.

## Next boundary

Phase 9 continues with:

1. Canonical BS READY → Signal Dev paper admission;
2. existing Indonesian Telegram presentation preserved;
3. trading Telegram routes fail closed when the explicit topic/thread is
   missing — no fallback to General;
4. legacy Fresh Rotation Signal Dev producer retired;
5. UI switched from legacy DEV authority to Canonical BS / Signal Dev paper
   lifecycle;
6. legacy DEV history retained as archive;
7. BE remains a separate execution consumer and is not connected by this
   presentation cutover.
