# DQ1B storage-first capacity shadow — read-only comparison

Date: 2026-10-08 WIB. One PR, zero trading authority.

## Why this analysis was requested

The owner observed that VPS appears operational and disk capacity is a more
meaningful safety concern than an absolute load1 threshold on a 6-vCPU host.
Prior H14 measured 30/31 samples above legacy DQ1B load1 <=1.5, even while
the protected Unified BS cycles continued successfully.
Merged #1015 added an owner-only 60-second one-symbol microbatch, but its
original resource gate remains pinned to the reviewed #996 source.
The owner preview at 2026-10-08T08:00:36Z reported
BTCUSDT 8 D1 bars and two missing closed days as eligible, while
load1=3.4575 blocked execution. Archive writes were NO.

## VPS storage and I/O evidence (read-only, 2026-10-08 ~08:19Z)

- Root/data filesystem: `/dev/sda1` ext4; archive data root
  `/mnt/bottrade-data` shares this root filesystem.
- `df -hT`: 387 GiB filesystem size, 188 GiB used (~49%), 200 GiB
  available; reserve threshold remains 120 GiB.
- Inodes: 2,715,931 used of 50,050,560 (~6%), ~47,334,629 free.
- `/mnt/bottrade-data/market/binance/spot/capital_rotation_v1`:
  ~246 MiB (no archive deletion or cleanup performed).
  A separate runtime research folder was ~258 MiB.
- October 2026 D1 compressed partitions: 406 current files,
  total approximately 152,531 bytes across those files;
  this is only one-month one-interval sample, **not** total data usage.
- I/O PSI `some avg60`=0.61%, `full avg60`=0.46%;
  sampled sda disk util ~2.3–4.7%, CPU iowait <=0.51%.
- System performance remained healthy on these snapshots. The result
  does not establish zero queueing in future or prove safe scheduling
  against Unified BS. Do not alter protected services or cron.

## New source-only shadow comparison

`scripts/spot_v4_capital_rotation_dq1b_storage_first_shadow_v1.py`

- Python standard library only; no network, writes, service actions, sudo,
  nor user-controlled arbitrary filesystem scans.
- Checks `os.statvfs` free bytes, free inodes, read-only filesystem flag,
  root/data shared device, available RAM, host load1 and allowed CPU count,
  1-second `/proc/stat` CPU busy, CPU PSI some avg60, and I/O PSI some avg60.
- **Canonical load1 <=1.5 and 120GiB/3GiB floors are not changed.**
  Old pass is displayed side-by-side with nonauthoritative experimental
  profile, with explicit `execution_authorized=false`,
  `resource_policy_changed=false`, and
  `quiet_window_authorized=false`.
- Research thresholds to evaluate, **not** approved hard gates:
  load1/allowed CPU <=0.75, CPU PSI some avg60 <=25%,
  I/O PSI some avg60 <=5%, CPU busy <=65%.
  Retain disk free >=120GiB, RAM >=3GiB, filesystem writable,
  free inode count >0. The rationale is hypothesis-testing against
  observed host capacity; validation across more protected service
  cycles and actual recovery cost is needed before considering approval.
- Missing metrics or readonly/low-disk/no-inode fails shadow closed.
  `RESEARCH_CANDIDATE_PASS` is **never** permission to run producer.
- One live SentinelX read-only snapshot on this source:
  load1=2.1909, six allowed CPUs, CPU busy=47.98%,
  CPU PSI some avg60=23.64%, I/O PSI some avg60=0.41%,
  free disk=214,204,416,000 B, free inodes=47,333,572;
  original load gate FAIL, experimental research profile PASS,
  execution authority NONE. This is a **single 1-second utilization**
  sample and does not establish protected scheduler safety.

## Tests / provenance

Branch initial test SHA `5500d2097e60f8f1b5de29559f41fbc72979fc1d`:
7/7 new tests PASS (original load disagreement, all storage vetoes,
readonly/zero-inode/low-disk, missing telemetry, PSI parsing,
statvfs unit tests, invalid durations), 7/7 old capacity audit tests
PASS, 16/16 canonical DQ1B wrapper tests PASS: **30/30 PASS**.
Python compile PASS. Full repo regression not run.

No archive backfill, no scheduler change, no service restart,
no E4/E5B cutover, no LIVE/READY/PAPER/Telegram/BE mutation.
The active one-symbol operator path at #1015 remains untouched and
still FAIL-CLOSED under load1 >1.5. This PR does not deploy a new
runtime execution policy.

Read-only command after merge (owner SSH terminal, no `set -o pipefail`,
no sudo, no shell exit-on-error):

```bash
git -C /home/bottrade-spot-sync fetch --quiet origin main
git -C /home/bottrade-spot-sync show <EXACT_MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_storage_first_shadow_v1.py | python3 -
echo "Probe exit status: ${PIPESTATUS[*]}"
```

**Next separate session:** collect enough paired shadow/legacy samples
through several Unified BS cycles and test bounded resource impact in
an isolated research environment. If an alternative policy is ever
approved, implement it as a distinct reviewed resource-gate PR
with protected scheduler checks, no implicit root shortcut, explicit
operator action and postrun receipts. Until then load1<=1.5 stays
the production-side canonical guard.

Official Binance sources checked separately:
https://github.com/binance/binance-public-data (daily archives next day,
2025+ Spot microsecond timestamps);
https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
(spot klines API and units).
Kernel PSI: https://docs.kernel.org/accounting/psi.html.
