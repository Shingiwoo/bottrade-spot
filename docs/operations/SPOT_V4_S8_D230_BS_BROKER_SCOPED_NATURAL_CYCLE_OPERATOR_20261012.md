# S8 Chat B — d230 BS and public broker single isolated-cycle root transaction (2026-10-12)

Status: **immutable release staged, operator transaction source prepared, not yet root-applied**. Scope BS and its credentialless Binance public GET Unix broker **only**, no PAPER, Telegram, BE/LIVE, or legacy timer change.

## Accepted root receipt

Root operator previously staged the exact Git merged release `d23038e1d2cccbdf4d9c22b31df67560f1ce5e73` successfully:

- `result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`
- `source_blob_parity=2839`, 2,839 Git blobs matched.
- `relocated_python_import_smoke=PASS_BS_PAPER_HELP_ONLY`
- `candidate_started=false`, `candidate_units_changed=false`, `paper_cutover=false`, `be_live_change=false`, `telegram_sent=false`.
- SentinelX nonroot readback verified root:root 0755 immutable new release, trusted venv Python SHA256 `52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41`, BS source SHA256 `dd2a62feb1caa6b25a6dbe97ab80f98825fd05a2f2112f44b8242d0d022ebead`, Fresh Rotation SHA256 `6b11bbbfe9cac6cb3fd9d7ca641be90513c775fa591f76e9079b5194a16b78b5`, public broker SHA256 `cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54`.
- BS unit currently inactive/disabled with existing 40-level pointer at `1dfe2c311d9a24af351d9370028224529be1340f`; broker BS `spot-s8-public-market-bs.service` inactive/disabled at `3b433d6758c152d1a01166e0ae2fd08971e51303`. PAPER `spot-s8-signal-dev-paper.service` remains at `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`, disabled/inactive; notifier and PAPER broker similarly inactive. Three legacy timers active/enabled. S8 PAPER cutover guard absent.

Never restage existing d230 release or repeat G1/G2 or previous archive/deployment checks.

## Source reviewed transaction

File `scripts/ops/spot_v4_s8_d230_bs_broker_cycle_v1.py` in this PR, executed as a separately SHA-pinned **root-owned file** from private directory `/root/.spot-s8-d230-cycle`. Do not call it `operator.py` (stdlib shadowing) and use `python3 -I -B`.

Read-only `--preflight` requires true root and checks exactly the existing trusted immutable files, native BS `CUTOVER_AT=2026-10-12T06:19:17Z`, S8 nonroot UID/GID, inactive candidate units, 3/3 active legacy timers, missing PAPER approval guard, BS PrivateNetwork/AF_UNIX/IPAddressDeny, restricted broker owner, and expected old BS/broker/PAPER effective pointers. It rejects conflicting new drop-ins.

Scoped `--run` then exclusively installs:
- `/etc/systemd/system/spot-s8-unified-bs-paper.service.d/50-s8-d230-bs-only-pointer.conf` for **BS only**;
- `/etc/systemd/system/spot-s8-public-market-bs.service.d/30-s8-d230-public-market-bs-only.conf` for the **BS public-data broker only**.

Both override only working directory, executable and exact source environment; no new unit, timer, PAPER override, trusted credential or network rule. The broker stays UID977; the BS stays UID979, `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny=any` and denied capabilities. It briefly starts the public broker, verifies root-owned socket origin and peer group ownership, and runs **one** transient nonroot S8 BS cycle through `systemd-run --wait --collect --pipe`. It stops the broker afterwards and does not start the installed BS unit, which remains guarded by absent PAPER permission marker.

A zero process exit alone is NOT sufficient for acceptance. Both Pure Discovery and Fresh Rotation stages must emit `PASS`; missing stages or failed sidecars are `BLOCKED_*`, with a bounded diagnostic receipt and removal of **only** the two new d230 drop-ins on failure. When Pure/Fresh pass, the helper reports either full downstream PASS (still no inferred canonical READY identity) or downstream-not-yet-verified; absence of naturally eligible candidates must never be replaced by fake READY. Any existing PAPER or legacy drift is a hard failure with rollback.

The former 1dfe isolated BS smoke had Pure `FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH` (native scanner Unix-socket timeout) and Fresh `FAIL_CLOSED_CLIENT_BLOB_MISMATCH`. The merged d230 source fixes serial broker concurrency and correct S8 client provenance, but **this new cycle has not run yet** and upstream Binance latency could still cause a fail-closed error. No PAPER authorization from passing BS alone. Source contract checked against official Binance public-market docs: https://developers.binance.com/en/docs/products/spot/faqs/market_data_only and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market .

## Root operator action

1. Review/merge this PR, then independently verify exact Git commit and the SHA256 of its script from that commit. Stage the bytes into a new private root-owned `0700` directory with a descriptive filename `s8_cycle.py` (never `operator.py`), recheck SHA256, run `--preflight` then `--run`. Never execute code directly from the UID994-uploaded temp directory. Do not substitute a floating branch or run the old 1dfe operator (it will fail because its earlier drop-in already exists).
2. Return the full **bounded JSON** receipt, including Pure/Fresh/downstream status and any fail-closed code. No secrets or raw market state.
3. If preflight or cycle fails, stop. Preserve old release and PAPER; do not bypass check or widen broker to account/trade routes. Keep the staged immutable d230 source for review.

Run format (replace only exact merged commit and independently computed helper SHA256 after merge):

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=<REVIEWED_GIT_COMMIT>; D=/root/.spot-s8-d230-cycle; P="$D/s8_cycle.py"; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main; git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_d230_bs_broker_cycle_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" <EXACT_SHA256> "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" --preflight; /usr/bin/python3 -I -B "$P" --run'
```

## Pending

Shared PAPER cutover remains **NO-GO** until L3/L4 reconciliation and notifier durable journal readiness. Do not enable candidate units or change BE/LIVE.


## Post-merge exact root operator identity

PR #1157 merged into main as **3d9d8d142a5b0b4ec426faca0f9437db4acbebeb**. The exact code file `scripts/ops/spot_v4_s8_d230_bs_broker_cycle_v1.py` SHA256, independently calculated by Git show on VPS, is **e31893381ee14d6e8561d1405c556c1c8a1c0c7110b7f58f889cf1670bb84db7**. Five synthetic stage-status classification cases and scoped unit-render assertions PASS, and UID994 nonroot preflight produced BLOCKED_root_required.

The root execution is **still pending**. Operator may run only a fresh root-owned copy of that exact Git source after verifying the same SHA256, first `--preflight`, then `--run`. The older `/root/.spot-s8-bs-1dfe/s8_bs_cycle.py` must **not** be re-run: it manages a different one-time 40-level pointer and preflight will deliberately block.

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=3d9d8d142a5b0b4ec426faca0f9437db4acbebeb; D=/root/.spot-s8-d230-cycle; P="$D/s8_cycle.py"; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main; git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_d230_bs_broker_cycle_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" e31893381ee14d6e8561d1405c556c1c8a1c0c7110b7f58f889cf1670bb84db7 "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" --preflight; /usr/bin/python3 -I -B "$P" --run'
```

If preflight or cycle reports a BLOCKED result, stop rather than repeating the run or relaxing the sandbox. Returning an unverified `UPSTREAM_PASS_DOWNSTREAM_NOT_VERIFIED` is not equivalent to natural READY or PAPER permission.
