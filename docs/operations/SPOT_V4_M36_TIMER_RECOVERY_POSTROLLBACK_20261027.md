# Spot V4 M36 — Timer Recovery Post-Rollback

Date: 2026-10-27

Status: PASS_TIMER_RESTORED_STEADY_CADENCE_RECOVERED

## Purpose

Close the operational gap left after the bounded Pure Discovery worker experiment and return focus to the primary business-completeness roadmap.

## Background

PR #1693 introduced the accepted S8 Fresh/Pure refresh stagger.

A later bounded Pure worker experiment changed S8 Pure workers from 12 to 14. Natural evidence did not show a benefit:

    accepted 12-worker Pure scanner wall = 153.854s
    14-worker Pure scanner wall          = 203.310s

PR #1697 therefore restored Pure workers to 12 while keeping the stagger policy.

During the experiment workflow, the existing Unified BS timer was manually stopped. It remained enabled, and the last service invocation itself was successful.

## Runtime recovery

No source or unit change was required.

The existing timer was started and verified:

    spot-v4-unified-bs-v1.timer = active / enabled

Runtime:

    release = 54ea2be55a93ea8ca22b1df7877690e52b760724
    Pure workers = 12
    Fresh workers = 14
    broker MAX_ACTIVE = 16
    stagger = PURE_NEAR_STALE_REFRESH_FRESH_EARLY_V1

## Catch-up cycle

The first cycle after the long timer pause is not a steady-state performance sample.

Evidence:

    Pure age before  = 62.446924m
    Fresh age before = 65.861996m
    Pure refreshed   = true
    Fresh refreshed  = true
    wall             = 478.431s

Both discovery sources were far beyond their 12-minute freshness windows.

## First steady cycle

The immediately following natural cycle is the recovery acceptance:

    Pure age before   = 3.224498m
    Pure refreshed    = false / TRACKER_FRESH
    Fresh age before  = 1.913428m
    Fresh refreshed   = false / SNAPSHOT_FRESH
    service wall      = 127.659s
    M21 latency       = approximately 121.65s

Result:

    PASS_LT_300_SECONDS

## Remaining heavy-cycle debt

The existing heavy-Pure stagger acceptance remains the worst-case reference:

    M21        = approximately 303.629s
    full wall  = 309.242s

The Pure+Fresh collision is closed, but the strict <300-second heavy target is still exceeded by about 3.629s at M21.

No further worker tuning is authorized by this evidence. The 14-worker experiment was slower and has been rolled back.

This residual is retained as engineering debt rather than blocking the main business work.

## Next primary work

1. M11 signed current-stage coverage.
2. M10 1W structural coverage.
3. Conditional closed-1m FAST micro-trigger using existing components after structural coverage is stable.

Receipt:

/mnt/spot/research/ops_audit_receipts/root/m36_timer_recovery_postrollback_20261027.json

Receipt SHA256:

3b3b014ce2d0360be97edb32ca45d56c940a6ecd9e404127de499edd60f5475c
