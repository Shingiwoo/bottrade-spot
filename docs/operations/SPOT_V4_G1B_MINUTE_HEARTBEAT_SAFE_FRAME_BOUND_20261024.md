# G1B minute heartbeat original BS protocol frame bound

Date 2026-10-24 WIB. After source PR #1565 deployment, a single opt-in original BS UDS exchangeInfo diagnostic did not return an accepted heartbeat before timeout (approximately 10 seconds). Exact cause not yet established: valid socket kernel peer was later independently verified UID977/GID973 and actual active BS systemd PID; prior 20 minute BS journal contained six natural genuine exchangeInfo HTTP200 and many KLINES HTTP200. Therefore do NOT falsely attribute this to Binance outage or failed policy enforcement.

Review identified a definite potential protocol mismatch: original BS UDS uses MAX_RESPONSE_BYTES=16*1024*1024 plus 2048 bytes envelope, whereas the new heartbeat reader capped the full singleflight JSON response at 4MiB. Align the reader bound to the original broker's reviewed output cap. This cannot authorize any additional network request or quota; it prevents rejection solely from large legitimate response size. Preserve NO-retry, fixed public exchangeInfo, PID/UID check and default HOLD timer.

Four focused offline tests PASS with explicit original BS maximum frame parity. Deploy source-pinned immutable heartbeat-only overlay and repoint only existing inactive heartbeat service unit, with root0600 rollback and no test retries to Binance. Until an actual governed-mode 200 response with real Binance rateLimits is observed, heartbeat remains OFF and LIVE governor remains HOLD. Do not treat this change as a proven fix for the earlier diagnostic uncertainty.

## Runtime acceptance

PR #1566 source merged at 0f8b2f49c5efd4f264cb9f70a06eab078838c016, exact one-source frame bound change deployed by separate static Web/BS/PAPER-unrelated heartbeat service source override. New pinned source imports and unit systemd-analyze verify PASS, root-only 0600 rollback saved. Disabled heartbeat timer and service default HOLD remain unchanged.

Single original BS UDS diagnostic with the new code returned MARKET_ONLY_DENIED from original BS broker; despite independently confirmed correct kernel UID/GID/MainPID and naturally occurring exchangeInfo HTTP200 in live BS journal, no successful diagnostic or live governor response was observed. This does not prove the frame cap was the cause. Refrain from enabling heartbeat automatically pending broker denial attribution, then live quota policy/cutover acceptance.
