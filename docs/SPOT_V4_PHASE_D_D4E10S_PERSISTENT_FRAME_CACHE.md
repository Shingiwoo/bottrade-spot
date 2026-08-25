# Phase D D4E10S — Persistent Rolling Frame Cache

## Scope

D4E10S optimizes only repeated SPOT V4 market-frame acquisition.

It does not modify:

- generation detector semantics;
- generation checkpoint schema;
- room policy;
- freshness policy;
- risk policy;
- SMC;
- anti-chase;
- FAIR;
- max-symbol policy;
- Telegram policy;
- live-order policy.

## Cold path

When cache state is absent, unreadable, invalid, regressed, or otherwise
uncertain, the existing canonical `_fetch_frames()` implementation remains
authoritative.

No incomplete delta result can replace a known-good cache.

## Steady path

For a valid cache:

1. load the prior canonical full frame;
2. request only candles overlapping the last cached candle through current
   `end_at`;
3. append and deduplicate by candle identity;
4. sort;
5. trim to the exact existing `start_at - 120h` canonical boundary;
6. feed the reconstructed full frame into the unchanged full-horizon detector.

## Qualification

The implementation must prove:

- real-frame parity against a fresh canonical full fetch;
- detection/generation owner stability;
- full-owner incremental replay remains fallback/error free;
- steady wall time <= 300 seconds.

If the frame cache alone reaches <= 300 seconds, detector incrementalization is
not permitted in this phase.

## Direct bounded steady delta fetch

For warm steady-state cache refreshes, the 5m, 15m, and 1h
delta paths use one bounded `get_klines(..., as_of=end_at)` call
when the required candle limit is at most 1000.

The returned frame is filtered to the identical delta open-time
window before merge and continues through the existing interval,
overlap-conflict, cache-integrity, and full-frame validation.

If the required window exceeds the bounded direct limit, the
implementation falls back to the original paginated request.

The 4h branch remains unchanged.

This optimization does not change the 120-hour canonical context,
full-horizon detector, generation checkpoint schema, room, freshness,
risk, SMC, anti-chase, FAIR, Telegram, max-symbol, or live-order policy.



## Final persistence decision

Phase-D final qualification retains local atomic binary frame-cache
persistence together with direct bounded warm delta fetching.

JSON/gzip remained semantically correct and passed real Binance parity,
but measured steady cycles were 386 and 307 seconds, above the
300-second cadence gate.

Binary persistence plus direct bounded delta fetch previously measured
259 and 269 seconds in consecutive valid steady cycles.

Cache files are runtime-generated local artifacts under the private
runtime cache directory. Writes remain atomic, payload integrity is
validated before deserialization, directory/file permissions are
restrictive, and cache uncertainty fails closed to the canonical fetch.

This persistence choice does not alter the full-horizon detector,
generation checkpoint schema, room, freshness, risk, SMC, anti-chase,
FAIR, Telegram, max-symbol, or live-order policy.

## Bounded cache-scope correction

The production integration passes the exact owner-runtime selection into
the frame-cache installer.

When a symbol is outside that selection, the frame-cache wrapper delegates
immediately to the canonical `_fetch_frames` implementation without cache
hit/miss/write/delta activity.

When bounded canary ownership is active, only the explicit canary
allowlist may use the frame cache. When full-selected-universe ownership
is active, the same runtime selection predicate permits the full selected
scope.

A scope-predicate failure is fail-closed to canonical frame fetching and
is surfaced as a cache error. Strategy, detector, checkpoint, room,
freshness, risk, SMC, anti-chase, FAIR, Telegram, and live-order policies
are unchanged.
