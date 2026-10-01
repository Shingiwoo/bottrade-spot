# SPOT V4 — SonarV2 / CoinSonar V2 Integration

Date: 2026-10-01
Status: SOURCE COMPLETE / PREDEPLOY

## Purpose

Rename the separate External Intelligence page from Live Monitor V2 to SonarV2 and add CoinSonar V2 as a public micro-acceleration source.

Primary route:

    /sonar-v2

Backward-compatible alias:

    /live-v2

Read-only API:

    /api/v2/external-intel

The page remains presentation-only and does not create trading authority.

## CoinSonar V2 source

Source:

    https://t.me/s/CoinSonarV2

Source key:

    COINSONAR_V2

Family:

    MICRO_ACCELERATION

Relevance:

    BS = HIGH
    BF = MEDIUM

Normalized event:

    MICRO_ACCELERATION

Additional evidence fields:

    micro_window_seconds
    micro_price_change_pct
    micro_volume_usdt
    buy_volume_usdt
    sell_volume_usdt
    dominant_side
    dominant_pct
    alerts_this_hour

CoinSonar V2 messages are treated as micro momentum / persistence evidence.
They are not BUY or SHORT signals.

## Telegram timestamp and dedupe repair

Schema is raised from 1.0.0 to 1.1.0.

Telegram published timestamps are recovered from the public message block even
when the HTML time element occurs after the text element.

New field:

    observed_at_source =
      TELEGRAM_PUBLISHED_AT
      or FETCHED_AT_FALLBACK

Stable identity uses source key plus Telegram post id when available.

This prevents the same Telegram post from being re-counted on every Unified BS
collector cycle.

Existing state is migrated in-memory by stable message identity. Duplicate prior
rows collapse to one event before the new snapshot/state are written.

## SonarV2 presentation

The page remains deliberately simple:

1. compact feed/event/internal-match KPIs
2. External Radar
3. Source Health
4. correlation legend
5. recent events

CoinSonar persistence is exposed without adding a new wide table:

    MICRO ACCEL
    BUY/SELL dominance
    alerts per hour
    micro flow volume

Existing visual baseline remains unchanged.

## Runtime cadence

No new scheduler is introduced.

External Intelligence continues to run from the existing Unified BS cycle as a
fail-open research sidecar.

## Safety

    decision_authority = NONE
    execution_effect = NONE
    automatic_promotion = false
    ready_mutation = false
    paper_mutation = false
    telegram_mutation = false
    be_mutation = false
    live_order_change = false

CoinSonar V2 is evidence-only. Entry still requires the canonical
Sonar/FAST-strength plus Binance/raw structure/flow/retest analysis.


## Exact-SHA presentation cutover

Cutover helper:

    deploy/sonar_v2_coinsonar_v1/cutover.sh

The script requires root plus one exact Git SHA, verifies its own Git blob,
stages only spot_v4_web from that SHA, checks stage/release parity, validates
External Intelligence schema 1.1.0 and CoinSonar source health, performs an
atomic presentation symlink switch, restarts only fresh-rotation-web.service,
runs /sonar-v2 and API acceptance, and writes an automatic rollback script.

No Unified BS, Signal Dev, BE, PAPER, Telegram, or LIVE execution service is
restarted or mutated by this presentation cutover.
