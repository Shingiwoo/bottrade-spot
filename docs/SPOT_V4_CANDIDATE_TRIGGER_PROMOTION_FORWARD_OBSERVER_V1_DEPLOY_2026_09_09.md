# Spot V4 Candidate Trigger Promotion Forward Observer V1 — Deploy 2026-09-09

## Deployment

- PR: `#14`
- Merge SHA: `d420434352e82404126f03d293f9123ce1075d6c`
- Runtime: `/home/coin_screener_v4_0_0_rc1_1`
- Classifier Git/runtime blob: `419b216066dd7fa014a4b83cfd391c110b5bc4ff` — parity PASS
- Observer Git/runtime blob: `2094234aada7182fbc3bb0929c3e713872e4ecdf` — parity PASS
- `py_compile`: PASS
- Targeted equivalent replay: PASS

The observer is prospective. Its cursor was initialized at the current discovery frontier rather than backfilling historical cycles. The first actual observer invocation consumed two new discovery runs through `run_20260909T160002Z` and wrote zero shadow records because neither cycle contained a complete geometry-valid candidate. This is expected and no candidate was manufactured.

## Runtime state

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_candidate_trigger_promotion_forward_observer_v1/`

- `cursor.json`
- `events.jsonl`
- `latest.json`

The observer is invoked hourly as a condition-watch. Each invocation scans all discovery directories newer than the stored cursor, so intervening 15-minute producer cycles are consumed even though the observer cadence is hourly.

Root crontab was not modified because SentinelX did not expose `/var/spool/cron/crontabs/root` under its configured file policy. The security policy was not widened for this research observer.

## Safety invariants

- `CANONICAL_READY_MUTATION=NO`
- `STRATEGY_CHANGE=NO`
- `READY_POLICY_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `PAPER_EXECUTION_CHANGE=NO`
- `TELEGRAM_MUTATION=NO`
- `LIVE_ORDER_CHANGE=NO`
- `SENTINELX_POLICY_CHANGE=NO`

Runtime receipt:

`/mnt/spot/ext/tmp/spot_v4_candidate_trigger_promotion_forward_observer_v1.deploy.receipt.txt`
