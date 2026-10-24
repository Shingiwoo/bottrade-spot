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


## 2026-10-24 — Production repair: S8 Telegram collector egress/freshness

Status: **PRODUCTION VERIFIED (two natural cycles)**. Existing-only operational
repair to the deployed `a5ce67a3995ba555c8dd113470c0a82358d1acd1`
immutable code release; no source code or strategy changes and no added
service, timer, gateway, feeder, or READY/PAPER/BE/LIVE authority.

### Failure

The existing Unified BS cycle invoked
`spot_v4_external_intelligence_shadow_v1.py` as a fail-open sidecar, but
`PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, and
`IPAddressDeny=any` prevented HTTP(S)/DNS to its nine public `t.me/s/*`
sources. The previous default output root was also the legacy `/home`
research tree, inaccessible to hardened S8 writers. Web
`/api/v2/external-intel` remained on the legacy 2026-10-21 snapshot
and reported `STALE`. A manually successful collector without the
systemd sandbox was **not** proof of production health.

### In-place service configuration repair

Existing S8 unit drop-in:
`/etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzz-m11-stage-provenance-acl-20261024.conf`.
It now includes:

```ini
Environment=SPOT_V4_RESEARCH_ROOT=/var/lib/bottrade-spot-s8/bs/research
Environment=SPOT_V4_EXTERNAL_INTEL_ROOT=/var/lib/bottrade-spot-s8/bs/research/spot_v4_external_intelligence_shadow_v1
PrivateNetwork=no
RestrictAddressFamilies=AF_UNIX AF_INET
IPAddressDeny=any
IPAddressAllow=127.0.0.53/32 149.154.167.99/32
```

This is an explicitly scoped **S8 network policy exception**, not a
declaration that Unified BS is universally network-airgapped. The
unprivileged `spotv4bs` process has only the local DNS stub and the
verified 2026-10-24 `t.me` IPv4 address allowed, while all other IPv4
and IPv6 destinations remain denied by systemd's cgroup IP filter.
It does **not** grant general Internet access, credentials, order
execution, or new decision authority. IP changes can fail closed and
require evidence-based operator revalidation; never add broad egress to
mask a source outage.

The existing Web unit drop-in,
`/etc/systemd/system/fresh-rotation-web.service.d/90-canonical-presentation.conf`,
maps the active S8 External Intelligence directory read-only onto its
legacy read path with:

```ini
BindReadOnlyPaths=/var/lib/bottrade-spot-s8/bs/research/spot_v4_external_intelligence_shadow_v1:/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_external_intelligence_shadow_v1
```

The writer directory and its ledger are owned by `spotv4bs`; Web still
only reads the existing API source. No old scheduler was enabled and
`spot-v4-unified-bs-v1.timer` stays the sole collector cadence owner.

### Actual VPS acceptance

- Focused tests: 14 PASS across
  `test_spot_v4_external_intelligence_shadow_v1.py`,
  `test_spot_v4_external_intelligence_unified_bs_sidecar_v1.py`, and
  `test_spot_v4_live_monitor_v2_external_intel_v1.py`.
- `systemd-analyze verify`: PASS for both existing units.
- Natural Unified BS cycle on 2026-10-24 at
  `2026-10-24T13:41:50.726581Z`: existing
  `external_intelligence_shadow_sidecar.json` receipt
  `status=PASS`, `returncode=0`.
- S8 `latest.json` generated at
  `2026-10-24T13:41:49.341731Z`: `sources_fresh=7/9`,
  `sources_error=0`, `events_15m=20`.
- Existing `GET /api/v2/external-intel`: `status=FRESH`,
  source age ~46 seconds at `2026-10-24T13:42:35Z`.
- Second natural Unified BS cycle, `2026-10-24T13:47:18.572178Z`:
  existing sidecar receipt `PASS/0`; S8 snapshot
  `2026-10-24T13:47:16.895056Z` has 7/9 fresh sources,
  0 source errors, 12 events in the last 15m. Between first and second
  verified snapshots the refresh gap is ~328 seconds (under the Web
  420-second freshness threshold). At `2026-10-24T13:48:22Z`,
  `/api/v2/external-intel` remains `FRESH` (age ~65 s),
  `/sonar-v2` is HTTP 200, BS/Web/PAPER timers or services remain active,
  and all evidence-only authority/mutation flags remain unchanged.
- No alteration to canonical READY, PAPER, Telegram delivery,
  BE, or LIVE orders.
- Runtime code SHA remains `a5ce67a3995ba555c8dd113470c0a82358d1acd1`;
  these are **configuration** changes and not a claim of a new Git-code
  release.

### Existing rollback

Backups retained on VPS under
`/home/spot-v4-hotfix-backups/sonar-v2-stale-fix-20261024/` as
`bs.s8-egress.before` and `web.s8-egress.before`.
Restore these onto the exact respective drop-in paths, run
`systemctl daemon-reload`, restart only the Web service, and allow the
existing Unified BS cycle to complete before any controlled BS restart.
Restore Web's legacy source selection with the backup; never
overwrite S8 ledgers from a stale historical copy. Roll back if
S8's network restriction unexpectedly widens, feeds fail, or relevant
production acceptance regresses.
