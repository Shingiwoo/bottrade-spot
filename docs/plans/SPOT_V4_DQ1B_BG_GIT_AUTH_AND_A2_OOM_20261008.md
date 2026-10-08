# DQ1B background launch auth failure + A2 incremental refresh OOM remediation

Date: 2026-10-08 (WIB). One bounded source PR, no producer execution or protected service mutation by the PR.
Repository: Shingiwoo/bottrade-spot. H18 Library context and SOP-ANALISIS-CRYPTO-v2.1 consulted.

## Exact runtime evidence and defects

The owner launched transient service `spot-dq1b-btcusdt-once-20261008.service`, invocation
`22213cbed5944800831cecb3f8e4de34`. At 2026-10-08T09:31:47Z:

- `ActiveState=failed`, `Result=exit-code`, `ExecMainStatus=128`;
- `/var/log/dq1b-btcusdt-20261008.log` said `fatal: could not read Username for 'https://github.com': No such device or address`;
- the root service never reached producer; **BTCUSDT D1 archive remains stale at Oct 5, 2026** (five rows in the Oct partition), no recovery success and no restart.
- Local `/home/bottrade-spot-sync` already contains the pinned Git commit and remote-tracking `origin/main`; `git clone --no-local --no-checkout` of this **local repo** works for unprivileged SentinelX and exact commit object lookup. The owner-root systemd transient service has neither HTTPS credentials nor SSH key. GitHub CLI is authenticated **for sentinelx**, not automatically for root. We do not duplicate tokens, grant root extra GitHub credentials or bypass Git file ownership. Local mirror access and exact SHA verification make a permission exception unnecessary.

Separately, `spot-v4-a2-incremental-refresh-v1.service` is `failed`,
`Result=oom-kill`, `ExecMainStatus=9` at 2026-10-08 11:23:39 CEST.
Service `MemoryMax=268435456` (256 MiB) and `MemoryPeak=268451840`
while the host had ~7 GiB available memory. A2's CPUQuota is 20%, timer active
and code is executed by systemd `User=sentinelx`; this is **service-level OOM**,
not evidence that physical host RAM is exhausted. No A2 script mutation in this PR.

## DQ1B remediation — exact-SHA clone from local mirror

Modified `scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh`:

1. Requires the canonical local Git mirror path
   `/home/bottrade-spot-sync` and the allowlisted GitHub origin URL.
2. Requires `refs/remotes/origin/main` and the requested immutable source SHA
   to be locally present and proves that SHA is an ancestor of fetched origin/main.
3. `git clone --no-local --no-checkout` from local repository to isolated root
   temp tree, then explicit **local-only** `git fetch --no-tags "$SOURCE_MIRROR" refs/remotes/origin/main`
   because Git does not replicate source remote-tracking refs automatically into the new clone.
   The fetched head must byte-match the mirror's origin/main. Checks pinned commit
   ancestry against this fetched head, checks out detached SHA, matches HEAD and
   ensures clean tracked tree. Local clone+fetch+checkout integration PASS on VPS.
4. No root GitHub network authentication, no token propagation, no SSH key setup,
   no mutable repository execution. The existing unprivileged owner does a
   `git fetch origin main` **before** running this root one-off to ensure objects
   and refs exist. If absent, **fail closed** rather than cloning remote as root.
5. Preserves `--wait-until-safe`, owner dual ACK, legacy default load1 limit,
   one symbol and one worker, 60s process cap, the original UTC-2026-10-08
   expiration, protected Unified BS timer checks and bounded 600s wait, global
   604-symbol control hashes, and isolated DQ1B receipt layout.
6. The failed previous unit is not reused or automatically relaunched; any
   subsequent authorized run gets a distinct transient systemd unit name.

## A2 256 MiB OOM — controlled root-only drop-in

New `scripts/spot_v4_a2_incremental_memory_headroom_20261008.sh`:

- `--preview` default, read-only, no sudo requirement.
- `--apply --ack-a2-memory-512m` requires root. Verifies correct exact
  systemd unit fragment path, timer active, `CPUQuotaPerSecUSec=200ms`,
  current `MemoryMax=268435456`, no conflicting drop-in, available host memory
  >=3GiB and disk free >=120GiB.
- Creates **only** root-owned `/etc/systemd/system/spot-v4-a2-incremental-refresh-v1.service.d/50-memory-headroom.conf`:
  ```ini
  [Unit]
  StartLimitIntervalSec=3600
  StartLimitBurst=2

  [Service]
  MemoryHigh=448M
  MemoryMax=512M
  Restart=on-failure
  RestartSec=300s
  RestartPreventExitStatus=2
  ```
- **On OOM/systemd failure only**, systemd waits 5 minutes before retrying.
  Start rate is limited to **2 starts per 3600s** (normally the initial start
  and at most one retry in that window). Exit status `2` represents the
  application's `STALE_ERROR` and is explicitly excluded to prevent an
  invalid-data retry loop. The pre-existing A2 exclusive `flock` prevents
  concurrent refresh runs; dataset JSONL and cursor are written through
  atomic replacements. These files are not an all-or-nothing database
  transaction across artifacts: audit manifest/cursor coherence after failures.
- Reloads systemd unit definitions and verifies `MemoryHigh=469762048`,
  `MemoryMax=536870912`, `Restart=on-failure`, `RestartSec=300s`,
  `StartLimitBurst=2`, `StartLimitIntervalSec=3600`,
  `RestartPreventExitStatus=2`, original CPU quota unchanged and timer active.
  Clears **only A2's failed marker**, without immediately starting or restarting
  A2, Unified BS, any producer, or timer.
- Idempotent if the exact override and restart settings are already active.
  Unknown unit drift, changed quotas, filesystem mismatch or insufficient
  memory fail closed. The 512 MiB ceiling is an **initial bounded increase**,
  not a guarantee against a future OOM. If a second OOM occurs, the start
  limit stops further automatic retries in that window. Check MemoryPeak,
  service Result, dataset/manifest and cursor after the **next natural
  A2 timer cycle**; consider memory chunking if it still OOM-kills.
- No LIVE/READY/PAPER/Telegram/BE changes and no A2 pipeline algorithm changes.

## Commands for owner SSH after exact PR merge SHA is known

No caller-level `set -e` or `set -o pipefail`; do not stream a remote script
directly into root bash. Download from pinned Git commit to an on-disk local file,
check `git show` command exit status, verify Bash syntax, then run.

```bash
SHA=<THIS_PR_EXACT_MERGE_SHA>
git -C /home/bottrade-spot-sync fetch --quiet origin main
git -C /home/bottrade-spot-sync show "$SHA:scripts/spot_v4_a2_incremental_memory_headroom_20261008.sh" > /tmp/spot-a2-memory-20261008.sh
bash -n /tmp/spot-a2-memory-20261008.sh
bash /tmp/spot-a2-memory-20261008.sh --preview
# Only if preview passes:
sudo -H bash /tmp/spot-a2-memory-20261008.sh --apply --ack-a2-memory-512m
```

Read-only DQ1B local mirror preview (same Git SHA, UTC-Oct8 only):

```bash
git -C /home/bottrade-spot-sync show "$SHA:scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh" > /tmp/spot-dq1b-local-git-20261008.sh
bash -n /tmp/spot-dq1b-local-git-20261008.sh
sudo -H bash /tmp/spot-dq1b-local-git-20261008.sh --preview BTCUSDT "$SHA"
```

A new DQ1B background `systemd-run` execute is a **separate owner-authorized**
research archive write action. Do not reuse old failed unit
`spot-dq1b-btcusdt-once-20261008.service` and do not mistake
`Running as unit` for success. Check `ExecMainStatus`, log, actual
UTC D1 partitions, eight-bar continuity, exact SHA and global control hashes.

## Verification receipt and pending

In disposable Git/host tests:
- New owner fix tests cover Bash syntax, local checkout invariant, A2 no-auto-restart
  and preview, nonroot and missing-ACK vetoes.
- Existing DQ1B one-off operator / bounded wait / capacity / wrapper / microbatch
  regression suite run.
- Local unprivileged `git clone --no-local --no-checkout` and original
  SHA lookup validated on actual host.
- No producer run, no archive write, no systemd mutations by PR.
- A2 systemd drop-in **not applied** until owner runs explicit root command.
- DQ1B BTC D1 still unrecovered, E4/E5B and 390-symbol 7D not cut over.

Binance docs verified in prior DQ1B session: canonical Spot public D1 archive
2025+ timestamp microseconds https://github.com/binance/binance-public-data ;
Spot REST Klines ms default https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md .
No market source or Binance data transform was changed in this PR.

Rollback: git revert source/docs PR; A2 runtime override, if applied separately,
can be removed by owner-root from the one named drop-in and
`systemctl daemon-reload`; never stop services unannounced.
