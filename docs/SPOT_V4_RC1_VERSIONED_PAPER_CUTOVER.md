# SPOT V4 RC1 Versioned Paper Cutover

## Current status

The V4 RC1 strategy remains the active PAPER decision owner. RC1.1 remains the runtime family, and Telegram Monitoring Context V5 is a **presentation-only successor** that may preserve the existing strategy cohort after exact-SHA validation.

```text
ACTIVE_RUNTIME_FAMILY = 4.0.0-rc1.1-paper
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
ACTIVE_RUNTIME        = /home/coin_screener_v4_0_0_rc1_1
STRATEGY_CUTOVER_AT   = 2026-08-13T08:08:14Z
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
```

## Historical strategy and presentation chronology

```text
2026-08-13T08:08:14Z
V4 RC1 became discovery / WATCH / ARMED / PAPER READY / settlement owner.

2026-08-13T09:53:46Z
RC1.1 presentation-only hotfix restored the compact Indonesian Telegram contract.
```

The strategy cohort clock remains immutable across presentation-only patches:

```text
STRATEGY_COHORT_CUTOVER = 2026-08-13T08:08:14Z
```

A presentation activation must record its own timestamp separately and must never rewrite the strategy cohort clock.

## Telegram Monitoring Context V5 cutover contract

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION     = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
RUNTIME_PATCH         = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

V5 changes only the user-facing pre-READY monitoring context:

- immutable detection price and detection timestamp;
- latest observation price/time;
- move since checkpoint;
- opportunity age;
- presentation lifecycle;
- optional lane/strategy/profile when causally present;
- optional CHoCH/BOS/trigger provenance when causally present;
- explicit unavailable state when causal provenance is absent;
- human-readable waiting reason and not-entry warning.

`🔥 SIAP ENTRY` remains on the existing canonical READY formatter and keeps the same entry/SL/TP/risk/R:R/trigger geometry.

## Safety continuity

A V5 activation is valid only if all of the following remain true:

```text
STRATEGY_CHANGE         = NO
READY_POLICY_CHANGE     = NO
COHORT_RESET            = NO
RISK_CHANGE             = NO
ROOM_CHANGE             = NO
SMC_CHANGE              = NO
ANTI_CHASE_CHANGE       = NO
PAPER_SETTLEMENT_CHANGE = NO
LIVE_ORDER_CHANGE       = NO
```

The active PAPER owner remains V4 RC1. V5 does not promote any timing, scheduler, dynamic-higher-low, direction-filter, exit-management or live-order research policy.

## Runtime layout

```text
/home/bottrade-spot-sync
    mutable Git preparation workspace

/home/coin_screener_v4_0_0_rc1_1
    active frozen runtime family
    app/
    .venv/
    .env
    VERSION
    STRATEGY_VERSION
    SOURCE_GIT_SHA
    APP_MANIFEST.sha256
    ACTIVE_OWNER.json
    CUTOVER_AT
    PRESENTATION_CUTOVER_AT
    state/
    discovery/
    paper/
    logs/

/mnt/spot/ext/tmp
    deployment/test staging

/mnt/spot/backup
    retained rollback/config/deployment evidence
```

Git source changes do not mutate the active runtime. V5 must be deployed from an exact reviewed SHA and verified by file/runtime hash parity.

## Active scheduling ownership

A presentation-only V5 activation must not alter the existing discovery/rearm schedules or owners.

Expected active RC1.1 schedules continue to target:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/run_spot_v4_discovery_rc1.sh
/home/coin_screener_v4_0_0_rc1_1/app/scripts/run_spot_v4_paper_rearm_rc1_1.sh
```

No old RC1 or v3.3.35 decision owner may be reactivated as part of V5.

## V5 verifier contract

The runtime verifier remains:

```bash
bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/verify_spot_v4_rc1_1_paper_runtime.sh
```

For V5 it additionally verifies:

```text
owner.presentation_contract == INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
owner.presentation_version  == SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
status.telegram_presentation_contract == V5 contract
status.telegram_presentation_version  == V5 version
adapter.PRESENTATION_CONTRACT          == V5 contract
adapter.PRESENTATION_VERSION           == V5 version
adapter.BASE_PRESENTATION_VERSION      == HM_TELEGRAM_INDONESIAN_SIMPLE_V4
high_mover base presentation           == HM_TELEGRAM_INDONESIAN_SIMPLE_V4
strict firewall                        == HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

The inherited `high_mover_telegram` base presentation remains V4 by design. V5 is layered in the Spot V4 adapter so canonical READY and the strict firewall are not silently rewritten.

## Deployment gates

Before activation:

1. exact branch/main source SHA is frozen;
2. targeted V5 tests pass;
3. existing Telegram/READY regressions pass;
4. documentation-sync checker passes;
5. staging import/presentation probe passes against the runtime Python;
6. backup is retained;
7. V5 source files and verifier are installed from the exact reviewed SHA;
8. runtime ownership metadata is updated only for presentation version/contract/provenance;
9. application manifest is regenerated and `APP_SNAPSHOT_INTEGRITY=PASS`;
10. full runtime verifier passes;
11. Telegram presentation probe passes;
12. deployment receipt records exact SHA, hashes and activation timestamp.

If any gate fails, do not activate V5; preserve the current runtime and rollback evidence.

## Metadata mutation allowed for V5

Only presentation/provenance metadata may change. For example:

```text
ACTIVE_OWNER.json
  presentation_contract
  presentation_version
  presentation_patch
  presentation_source_git_sha

paper/stream_status.json
  telegram_presentation_contract
  telegram_presentation_version
  telegram_presentation_patch
```

Strategy version, strategy cohort timestamp, READY owner and live-order flags must remain unchanged.

## Application manifest rule

Because the active runtime is frozen, replacing presentation source files invalidates the previous `APP_MANIFEST.sha256`. A controlled V5 activation must regenerate the manifest from the post-overlay application tree and then verify every manifest entry.

This manifest refresh records the new presentation snapshot; it is not a strategy cohort reset.

## Rollback

Before writing active runtime files, retain backups of at least:

- `screener_v33/spot_v4/telegram_presentation.py`;
- `scripts/verify_spot_v4_rc1_1_paper_runtime.sh`;
- `ACTIVE_OWNER.json`;
- `paper/stream_status.json`;
- `APP_MANIFEST.sha256`;
- `SOURCE_GIT_SHA` or presentation-specific provenance file if changed.

The new module `telegram_monitoring_context_v5.py` must be removable on rollback.

Rollback is explicit. Previous runtime/cron ownership must not be restored through ad-hoc edits.

## Post-deploy evidence

The retained receipt must include at minimum:

```text
DEPLOY_SHA=<exact reviewed SHA>
DEPLOYED_AT=<UTC timestamp>
ACTIVE_RUNTIME=/home/coin_screener_v4_0_0_rc1_1
PRESENTATION_VERSION=SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
RUNTIME_HASH_PARITY=PASS
APP_SNAPSHOT_INTEGRITY=PASS
VERIFY_TELEGRAM_PRESENTATION_CONTRACT=PASS
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
```

## Documentation rule

Every future cutover, rollback, owner change, cohort change or presentation activation must synchronize this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, architecture/upgrade documentation and the Telegram presentation contract in the same reviewed change set.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).
