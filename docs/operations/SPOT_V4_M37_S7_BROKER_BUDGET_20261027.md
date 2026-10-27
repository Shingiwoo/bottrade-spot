# M37 Sesi 7 — bounded broker budget for conditional 1m/1W observations (27 October 2026)

Status: **SOURCE REPAIR CANDIDATE / OBSERVERS STILL OFF**.

## Direct blocker

The existing M19 parent gives the final-qualification child 60 seconds. The S8 UDS client has a 12-second socket timeout. S6 allowed up to 3 FAST 1m plus 2 SWING 1W requests, so the optional observation path had a theoretical 5 x 12 = 60 second broker wait before normal processing overhead. Current natural M19 runtime with observers OFF was measured around 4.7-8.1 seconds. Therefore the previous cap could exceed the parent deadline under a slow broker.

## Minimal in-place repair

Inside the existing M19 owner only:
- FAST conditional 1m cap: 3 -> 2 symbols;
- SWING conditional 1W cap: 2 -> 1 symbol;
- combined maximum: 3 UDS kline requests per M19 run;
- nominal Binance weight bound: 6 per cycle when both observers are enabled.

No timeout is increased. No service, timer, broker, module, pipeline, state owner, READY rule, strategy rule or trading authority is added.

## Binance and broker evidence

Official Binance Spot documentation states that rate-limit violations return HTTP 429, repeated violations can cause HTTP 418 IP bans, and Retry-After is provided for 429/418. Public market data is available from data-api.binance.vision. The project broker is GET-only and uses that public-market origin.

The effective BS broker is still in temporary direct public-market recovery mode, not full global-IP governed admission. Its own telemetry reports live_quota_governor=false. This pre-existing G1B condition is a separate activation blocker and is not altered by this repair.

Synthetic effective-source checks confirmed:
- HTTP 429 -> MARKET_ONLY_DENIED;
- HTTP 418 -> MARKET_ONLY_DENIED;
- FAST observer -> WAIT_1M_FETCH_ERROR;
- SWING weekly builder -> WAIT_WEEKLY_FETCH;
- READY and LIVE mutation remain false.


## Controlled real-UDS transport probe

A read-only probe ran only after the Unified BS writer was inactive, under the real `spotv4bs` UID and the existing BS UDS socket. It did not modify runtime state or flags.

- 3 x 1m + 2 x 1W = 5 real kline requests, nominal Binance weight 10;
- total elapsed: **6024.734 ms**;
- 1m elapsed: 1071.604 / 999.448 / 1020.593 ms;
- 1W elapsed: 1551.877 / 1380.513 ms;
- all five actual broker receipts were HTTP 200;
- observed 1m used-weight values were 56, 58, 64, then 6 and 8 after the minute boundary;
- no 429/418 occurred in the live probe;
- receipt: `/mnt/spot/research/ops_audit_receipts/root/m37_s7_transport_probe_20261027.json`;
- receipt SHA256: `6983d91b3f67d714787f8b9ad97561b7bb573d54896126c268715a3dc12c4930`.

Current natural M19 had no exact FAST/SWING lanes (all current rows lane NONE), so this is explicitly a transport/performance probe, not fabricated production trading evidence.

## Activation boundary

Both production flags remain OFF. This repair only ensures the optional path cannot consume the entire M19 60-second parent budget by request count alone. Do not enable observers while the full-IP G1B owner attestation/governor remains HOLD.
