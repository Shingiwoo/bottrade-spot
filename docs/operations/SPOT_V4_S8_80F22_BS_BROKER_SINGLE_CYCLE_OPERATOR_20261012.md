# S8 BS — 80f22E immutable release: one scoped natural UDS validation

Date 2026-10-12. Operator: Chat B, S8 BS isolated, Git-first. **Root not yet executed.**

## Accepted immutable source staging

True-root receipt: `result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`, `source_git_sha=80f22e9ab00776d017f25d38b360307877e691f1`, `source_blob_parity=2845`, `s8_exchange_info_bounded_uds_integrated=true`, `client_git_blob_pin_unchanged=true`, `relocated_python_import_smoke=PASS_BS_PAPER_HELP_ONLY`. No candidate started, unit mutated, PAPER, Telegram or BE/LIVE change.

SentinelX read-only verified the new release directory is root-owned 0755 and all five key file SHA256:
- BS source `dd2a62feb1caa6b25a6dbe97ab80f98825fd05a2f2112f44b8242d0d022ebead`
- Fresh Rotation wrapper `6b11bbbfe9cac6cb3fd9d7ca641be90513c775fa591f76e9079b5194a16b78b5`
- corrected exchangeInfo UDS client `6c58d776d83050808b91c73ad0831a5043fa7c60ca916b983bbd3324b685087e`
- credentialless bounded market broker `cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54`
- root-owned Python venv binary `52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41`

Independent VPS readback: effective candidate BS pointer `1dfe2c311d9a24af351d9370028224529be1340f`, public BS broker `3b433d6758c152d1a01166e0ae2fd08971e51303`, PAPER `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`, PAPER public broker and Telegram notifier `3b433...`, all five inactive/disabled. 3/3 original Spot legacy timers active/enabled. Root PAPER cutover approval marker absent, old d230 one-shot drop-ins absent.

Historical failure at d230: native Pure and Fresh both returned `FAIL_CLOSED` because Binance unfiltered Spot `exchangeInfo` upstream default JSON was 17,744,052 bytes, above S8 broker 16MiB. New immutable `80f22` UDS transport defaults only public `exchangeInfo` to documented `showPermissionSets=false`; measured 6,750,332 bytes while preserving all 3,724 symbol eligibility fields and exact existing canonical client Git pin. New fix has passed source/offline tests, **not** a post-fix live S8 BS cycle. Public Binance reference: https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md#exchange-information .

## One-cycle root helper — distinct from historical operators

New reviewed Git utility `scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py` changes **only** two inactive systemd candidate pointer drop-ins for a temporary broker-fed BS cycle:

- `spot-s8-unified-bs-paper.service.d/50-s8-80f-bs-only-pointer.conf`: exact new BS source, venv, environment, no direct Internet; BS service remains disabled/inactive because PAPER approval marker remains absent.
- `spot-s8-public-market-bs.service.d/30-s8-80f-public-market-bs-only.conf`: only the credentialless Binance public GET UDS broker; no order/auth/Telegram endpoints.

Preflight requires true root, matching trusted old pointers/BS epoch, unit sandbox `PrivateNetwork=yes`, Unix-only BS and `IPAddressDeny=any`, UID/GID peer restrictions, no unexpected 50/30 drop-ins, fixed accepted 40-level historical BS pointer hash, trusted new-release files and local Python; all 3/3 legacy timers active/enabled, all S8 services inactive/disabled, no PAPER authorization marker.

The operator starts **only the BS public market broker** (UID 977), confirms Unix socket identity, runs exactly one isolated transient `spotv4bs` (UID 979) systemd unit capped at 360 seconds, with `BLOCK_LIVE_ORDER=true` and `LIVE_TRADING=false`. Installed candidate BS service is not started. It stops the market broker when finished. It parses natural Pure, Fresh Rotation, Opportunity, Market Context, Generation/Requalification and Final Qualification stage receipts. A zero outer process exit is never treated as stage success. If Pure or Fresh return `FAIL_CLOSED`, if any stage receipt is missing or cycle exits nonzero, print bounded output and fail closed, stop temporary broker and return only the new two drop-ins to old pointers; neither PAPER nor BE/LIVE or legacy timers are touched. Partial downstream evidence may be reported as partial **without claiming READY** and does not grant PAPER cutover.

**No prior root command is reusable.** The old `/root/.spot-s8-d230-cycle/s8_cycle.py` is a one-shot artifact for a different SHA and should never be rerun, nor should anyone edit the installed immutable release or re-stage `80f22`.

## Separate root handoff after review/merge

The new root-only cycle helper itself must be fetched from its **future exact merged Git SHA** into a **new 0700 root-owned directory** with separately verified script SHA256. Run its `--preflight` first, and only if PASS run `--run`. Failure is STOP; report stage categories and do not weaken broker response-size, public-endpoint/peer UID, or BS network isolation.

Pseudocode (**placeholders deliberately unexecutable until merge**):

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=<EXACT_REVIEWED_MERGE_SHA>; D=/root/.spot-s8-80f-bs-cycle; P="$D/s8_cycle.py"; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main; git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" <EXACT_OPERATOR_SHA256> "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" --preflight; /usr/bin/python3 -I -B "$P" --run'
```

## Exit criteria

**PASS candidate data plane requires** Pure=PASS, Fresh=PASS, broker healthy and both client/transport hash pins intact. Separately inspect natural downstream receipts and canonical READY identity; partial candidate cycle may not trigger promotion. PAPER entry, notifier, full Stage/L3/L4 continuity and BE/LIVE trade execution **remain NO-GO**. A repeat cycle would require a new reviewed protocol, not silent retry.
