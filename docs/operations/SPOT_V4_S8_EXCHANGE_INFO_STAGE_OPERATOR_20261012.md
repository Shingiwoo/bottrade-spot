# S8 BS — exact-Git immutable release staging after exchangeInfo optimization

Date: 2026-10-12. Owner: Chat B. Scope: **inert root release staging only**.

The original native d230 cycle concluded `BLOCKED_DISCOVERY_FAIL_CLOSED` and its protected BS/public-broker systemd overrides were cleanly rolled back, confirmed by UID994 read-only VPS inspection. Existing protected canonical PAPER remains at `51f13`, S8 BS unit at `1dfe`, BS broker unit at `3b433`, all disabled/inactive; three original Spot timers active/enabled.

The root cause is that the complete public Binance `exchangeInfo` JSON was **17,744,052 bytes**, which exceeds S8's 16 MiB max public-market body; the Binance-documented `showPermissionSets=false` reduces it to **6,750,332** bytes without filtering any symbols or excluding fields used for canonical Spot tradability. This source fix is isolated to `screener_v33/spot_v4/s8_public_market_uds_client_v1.py`. `screener_v33/client.py`, Fresh Rotation S8 pin and the prior accepted bounded/concurrent broker are unchanged. See `SPOT_V4_S8_EXCHANGE_INFO_BOUNDED_UDS_20261012.md` for direct VPS evidence and security tests.

## Source-only helper

`scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py` is a root-only **inert** stage routine derived from the previously accepted d230 immutable staging pattern, but with:
- `OLD_SHA=d23038e1...` and `BASE_MAIN=56ce7939...`, narrow allowed changed paths and mandatory changes to UDS client/test + stage helper;
- 2,839 exact old Git blobs plus new tracked Git blobs verified by SHA1, file mode and root ownership;
- extra binary Git blob equality gate forbidding any modification of `screener_v33/client.py`, S8 Fresh Rotation pin or the public BS broker relative to d230;
- tested root-owned venv clone, original immutable releases untouched, fresh stage directory and atomic publish into `/opt/bottrade-spot/releases/<new-exact-merged-SHA>`;
- `--help` smoke only for BS/PAPER entrypoints with explicitly disabled live mode and trusted S8 environment. **No candidate unit pointer, enable/start, PAPER guard, BE/LIVE or Telegram mutation**.

The stage source expects a **new exact Git SHA** passed as one argument and requires that commit to be descended from fixed `56ce7939...`, with all changed paths in its reviewed five-file allowlist. It rejects an existing destination, inactive legacy timer, active candidate service, unexpected current BS/PAPER/broker pointer, missing PAPER guard, unsafe existing root-owned venv or Git mode/ownership mismatch. Failure deletes only newly created stage/published tree and leaves existing releases and services unchanged. The source is part of the new immutable release tree and must be fetched from the **exact merged Git SHA**, not from a mutable working directory or from a floating branch name.

## Root operator action (pending merge)

After reviewing/merging the PR, independently pin the exact resulting Git merge commit and operator script SHA256, then stage only from a *new*, root-owned private directory (0700) with `/usr/bin/python3 -I -B`. Operator should report the JSON `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`, exact tracked blob parity and root-owned source attestation; any `BLOCKED_*` output is STOP, do not bypass. **Never rerun the old d230 one-shot BS cycle operator**, which was already executed and rolled back correctly.

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=<REVIEWED_MERGED_SHA>; HASH=<PINNED_OPERATOR_SHA256>; D=/root/.spot-s8-exchangeinfo-stage; P="$D/stage_s8.py"; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main; git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" "$HASH" "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" "$C"'
```

**The placeholders are mandatory**, and cannot be used until after Git merge and SHA verification. This stages only the new immutable source+venv. A separate reviewable BS and broker pointer/cycle operator (built against that exact immutable new SHA) is required later. PAPER and Chat C shared cutover remain NO-GO until L3/L4 reconciliation, notifier durable journal and independently verified natural Generation→READY→PAPER evidence.

## Status

```text
SOURCE_FIX=EXCHANGEINFO_DEFAULT_PERMISSIONSETS_OPT_OUT
LEGACY_CLIENT_BLOB=acb3eddacfddd979abfa72b2be1c02caa05044d0_UNCHANGED
S8_FRESH_CLIENT_PIN=UNCHANGED
S8_RESPONSE_CAP=16_MIB_UNCHANGED
ROOT_STAGE=PENDING_OPERATOR_AFTER_MERGE
S8_NATURAL_CYCLE=NOT_RERUN
PAPER_CUTOVER=NO
TELEGRAM_SENT=NO
BE_LIVE_CHANGE=NO
```

## Final Git-merged stage operator identity and VPS readback

PR #1158 merged as exact SHA **35482f0e27368db836f1047cec9fe6b50ee728b4**. Independent SentinelX nonroot VPS `git show` of that commit computed exact stage-helper SHA256 **94d72eb16e5f0ec5ea571c8a2581f54f5a83973856ccd73d661079af19841164**, observed **2,844** source Git blobs, unchanged canonical `client.py` Git blob `acb3eddacfddd979abfa72b2be1c02caa05044d0`, and S8 UDS source blob `d2b7b7ec7e77aad4dc4e0cbc49af0a00123a18d2`. Branch source test suite **207/207 PASS**. The merged release path is **ABSENT**. BS, broker, PAPER, notifier are inactive/disabled; BS pointer `1dfe`, broker pointer `3b433`, PAPER pointer `51f13`; 3/3 original Spot timers active/enabled; PAPER approval guard absent.

The true-root operator can stage **only** this exact immutable source+venv release with the following command. **Do not rerun the old 1dfe/d230 one-shot cycle operator or re-run this one-time stage after success.**

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=35482f0e27368db836f1047cec9fe6b50ee728b4
D=/root/.spot-s8-exchangeinfo-stage
P="$D/stage_s8.py"
test ! -e "$D"
git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" 94d72eb16e5f0ec5ea571c8a2581f54f5a83973856ccd73d661079af19841164 "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" "$C"
'
```

Expected receipt: `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT` with 2,844 blobs, candidate units unchanged and not started, and `paper_cutover=false`. Any `BLOCKED_*` means STOP. This command does not run a BS cycle or validate READY; later scoped BS-only cycle requires a separate exact-source root transaction and is **not approved by this stage receipt alone**.
