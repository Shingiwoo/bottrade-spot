# M37 Sesi 7 — bounded broker budget for conditional 1m/1W observations (27 October 2026)

Status: **DONE_DEPLOYED_INERT / TIMEOUT_BUDGET_FIXED / ACTIVATION_BLOCKED_BY_EXISTING_G1B_HOLD**.

## Direct blocker fixed

The existing M19 parent gives the final-qualification child 60 seconds. The S8 UDS client has a 12-second socket timeout. S6 allowed up to 3 FAST 1m plus 2 SWING 1W requests, so the optional observation path had a theoretical 5 x 12 = 60 second broker wait before normal processing overhead. Natural M19 runtime with observers OFF was measured around 4.7-8.1 seconds.

The existing M19 owner now caps:
- FAST conditional 1m: **2** symbols;
- SWING conditional 1W: **1** symbol;
- combined maximum: **3** UDS kline requests;
- nominal Binance request-weight bound: **6** per cycle when both observers are enabled.

No timeout was increased. No service, timer, broker, module, state owner, READY rule, strategy rule or trading authority was added.

## Rate-limit fail-close evidence

Effective broker source was exercised with offline fake upstream HTTP 429 and 418 responses carrying Retry-After. Both produced `MARKET_ONLY_DENIED`. The existing observer path then failed closed:
- FAST: `WAIT_1M_FETCH_ERROR`;
- SWING weekly: `WAIT_WEEKLY_FETCH`;
- READY mutation false;
- LIVE order change false.

No real 429/418 was intentionally generated.

## Controlled real-UDS transport probe

A read-only probe ran after the Unified BS writer was inactive, under real `spotv4bs` UID and the existing BS UDS socket. It did not modify production state or flags.

- 3 x 1m + 2 x 1W = 5 real kline requests for measurement only, nominal weight 10;
- total elapsed: **6024.734 ms**;
- 1m: 1071.604 / 999.448 / 1020.593 ms;
- 1W: 1551.877 / 1380.513 ms;
- all five broker responses HTTP 200;
- observed one-minute used-weight values: 56, 58, 64, then 6 and 8 after minute rollover;
- receipt: `/mnt/spot/research/ops_audit_receipts/root/m37_s7_transport_probe_20261027.json`;
- SHA256: `6983d91b3f67d714787f8b9ad97561b7bb573d54896126c268715a3dc12c4930`.

At the sampled production M19 state all 72 contexts had lane `NONE`; therefore this transport probe is not claimed as a real FAST/SWING trading observation.

## Source acceptance

PR #1707 merged as `0fbe6f5e19e4ea983833e40c9e4504fa4413578c`.

- focused regression: **115/115 PASS**;
- owner existing-only governance PASS;
- documentation-sync PASS;
- no runtime file/service/timer added.

## Production deployment and natural acceptance

The existing Unified BS release-pin drop-in was updated in place. Both observational flags stayed OFF.

- active BS release: `0fbe6f5e19e4ea983833e40c9e4504fa4413578c`;
- previous rollback SHA: `4ae15ca3d6e7310005ad114c8eab4fc5303f2459`;
- rollback receipt: `/opt/bottrade-spot/rollback/m37-s7-budget-0fbe6f5e-20261027T022816Z`;
- natural timer cycle start: 2026-10-27T02:30:08Z;
- finish: 2026-10-27T02:32:27Z, about 139 seconds;
- systemd Result=success / ExecMainStatus=0;
- M19 at 02:32:17Z: 72 contexts, no `conditional_timeframe_observations` because flags OFF;
- M21 at 02:32:21Z: 2 canonical READY, `live_order_change=false`;
- Web health FRESH / decision_authority NONE;
- PAPER post-sample: 4 active signals, 1 active position, 104 terminal. No reset was performed.

## DEV activation boundary correction

The effective BS public-market broker is intentionally under the documented development recovery override. G1B full-IP attestation/governor is a separate production-hardening gate and is **not** a dependency of the DEV observer path. The analyzer remains network-isolated and uses the existing public-market UDS broker.

Observer activation must instead pass its own controlled runtime gates: cadence, exact lane identity, bounded UDS request count, 429/418 fail-close, and no M21/PAPER/BE/LIVE authority mutation.

Final: **M19 TIMEOUT BUDGET FIXED AND DEPLOYED; G1B NOT A DEV OBSERVER BLOCKER**.
