# Spot V4 Web Performance Foundation V1

Date: 2026-09-26

Status: IMPLEMENTATION CANDIDATE

## Problem

Observation and Signal Performance both consumed the monolithic /api/latest payload.
Production baseline measured about 2.0 MB per request, while the adapter rebuilt
hundreds of persisted Signal Dev rows on every request. Signal Performance also
rebuilt all visible history rows every 30 seconds.

## Change

This presentation-only release introduces:

- generation-aware in-process caching of a fully validated canonical snapshot;
- gzip for compressible Web responses;
- immutable caching for versioned /static assets; API remains no-store;
- /api/v2/observation with server-side filters and pagination;
- /api/v2/performance with server-side period/status/lane filters and pagination;
- Observation and Signal Performance migrated away from /api/latest;
- Signal Performance pagination at 25 rows per page.

Legacy /api/latest remains for compatibility and reuses the same validated-generation cache.

The cache has no TTL stale fallback. Its key is a fingerprint of producer-owned
canonical presentation sources; producer-source changes force fresh adapter validation.

## Authority

CHANGE_TYPE                 = PRESENTATION_ONLY
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_BINANCE_REQUEST         = NO

Redis, Kafka and SQLite are not introduced in V1. Post-change benchmarks decide
whether an external cache/read-model service is actually required.

## Predeploy benchmark

Production-data replay from the isolated worktree:

legacy_first                 0.3231 s   2,005,255 bytes
observation V2 cache-hit     0.0005 s      56,588 bytes
performance V2 cache-hit     0.0005 s      55,032 bytes
observation rows/page        25 / 101 total
performance rows/page        25 / 355 total

Staged HTTP with gzip:

/api/v2/observation          8,305 bytes compressed
/api/v2/performance          8,128 bytes compressed
/static/performance.js       immutable cache

Python compile and JavaScript syntax checks PASS. Targeted static contract tests 3/3 PASS.
