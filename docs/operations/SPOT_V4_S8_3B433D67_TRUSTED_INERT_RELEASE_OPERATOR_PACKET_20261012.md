# S8 immutable candidate 3b433d67 — root-operator inert source + dependency stage (2026-10-12)

Status: **EXACT-SHA VERIFIED OPERATOR PACKET PREPARED, ROOT EXECUTION PENDING, S8 PAPER CUTOVER NO-GO.** S8 candidate source remains Git-first; legacy Unified BS and Signal Dev PAPER continue their original root systemd services. The already installed immutable release 044de338988050e0f7628f5c7be5e564e1ae98b1 MUST NOT be modified.

## Completed source and QA gates

- PR #1134 candidate Telegram token-separated durable Unix broker, lifecycle delivery idempotency and canonical Telegram contract: merged into main at 3dd52b9e0382d961de3f3656b70d3f07e8758b7d. No candidate broker service was installed, no remote Telegram/Binance send.
- PR #1135 exact reviewed frozen S7 source-lineage acceptance: **merged at 3b433d6758c152d1a01166e0ae2fd08971e51303**; historical frozen replay JSON and all original negative controls were preserved. Exact merged source re-run: **465/465 PASS, 16 subtests PASS**, doc sync PASS, diff check PASS.
- Existing P0.12B operator real **2,755-file / 1,880,296,133-byte scoped recovery checkpoint and isolated restore PASS**, root checkpoint `/root/.spot-s8-p012b/20261011T182931Z`, all three original timers restored. Do not re-run generic storage census or copy a second checkpoint merely to produce another receipt.

## Deterministic candidate source packet (actual Git object, not arbitrary QA code)

```text
REPO=Shingiwoo/bottrade-spot
SOURCE_SHA=3b433d6758c152d1a01166e0ae2fd08971e51303
SOURCE_TREE_SHA1=c8f35849ad9329c595a41a20e430a23be88ed10e
TRACKED_BLOBS=2818
MODE_100644=2582
MODE_100755=236
GIT_ARCHIVE_FORMAT=tar
GIT_ARCHIVE_PREFIX=app/
GIT_ARCHIVE_SHA256=277085c146d97e71f5c9de8025c568d820053dd1d28ce2073f1cb13736afd170
GIT_ARCHIVE_BYTES=37406720
REQUIREMENTS_SHA256=5e9153df5c7b24f119fabf4f88210a98c517c4cdfb4bfcba533190a20ab9f23e
```

The already reviewed source-only root operator installer `scripts/ops/spot_v4_s8_g1_root_source_install_db637_20261011.sh` was re-pinned to the exact SOURCE_SHA, TREE_SHA, ARCHIVE_SHA and file count above (all four mandatory). Its existing policy requires repository owner/source ancestry, root-owned immutable source, archive hash, no unsafe/symlink files and **no service change**. The source-matched G2 installer `scripts/ops/spot_v4_s8_g2_root_venv_install_db637_20261011.sh` was re-pinned to the same SOURCE_SHA and archive; its embedded exact 18-PyPI-wheel hash lock was independently recalculated from the modified heredoc bytes to `f1fea97951a38d78b4da24830ca5f57239abafa0027301019fed5b24f46e7069`. It uses `pip --require-hashes --only-binary=:all:` and attests source paths/version origins, no legacy Python import. Both scripts were syntax checked using `bash -n` and denied nonroot execution; they have **not** been run as root.

Private QA-stage files (UID994-writable; **NEVER execute directly as root**, never edit source files in installed release):

```text
G1_STAGE=/mnt/spot/ext/tmp/spot-s8-candidate-release-packet-3b433d67-20261012/g1_root_operator_verified.sh
G1_SHA256=a8bb5a1f6d93b4e9f9fe01553946a4dec481d01dbb758fab9300773bede7a02f
G2_STAGE=/mnt/spot/ext/tmp/spot-s8-candidate-release-packet-3b433d67-20261012/g2_root_operator_verified.sh
G2_SHA256=d1d56444b0342cdd6801584a2e65836554ceb8025a4b790d8a11740dbaf42545
```

## Root-operator bounded **inert only** action

Only a true root operator may inspect, SHA256-verify and install each staged script into a private root-owned 0700 directory, compare hash **again after copy**, then execute. Run G1 then G2 in order, stop if either fails. Both root scripts clone/fetch authorized Git objects and may install pinned wheels over HTTPS. They never stop/start/reload systemd services, change timer states, send Telegram signals, place Binance orders, alter legacy research or turn on S8 opt-in. Do not run the scripts if their source/lock/hash does not match exactly, or if their existing release directory is present with different provenance.

The operator should return only `ROOT_SOURCE_INSTALL_PASS`, `SOURCE_SHA`, `ROOT_VENV...` / `WHEEL_LOCK_SHA256`, `S8_OPTIN=NO` and the three PAPER timer status lines; don't publish private credentials or state. Root-installed source `/opt/bottrade-spot/releases/3b433d6758c152d1a01166e0ae2fd08971e51303` remains **INERT**, no `/opt/bottrade-spot/current` symlink or candidate systemd unit is created.

**Do not treat this as S8 PAPER cutover.** Candidate nonroot BS/PAPER service identities, OS direct-network isolation, public-data/Telegram broker service provisioning, transitive child network boundaries, protected UID980 single-owner state projection, legacy Telegram dedup migration and natural actionable request→Generation→Qualification→READY→PAPER have NOT been attested. The existing root legacy services may contain exchange credentials and do not satisfy the required OS LIVE-order boundary. Root source+venv installation alone is intentionally insufficient.

## Outcome

```text
S7_S8_POSTMERGE_REGRESSION=465_PASS_16_SUBTEST_PASS
G1_G2_PACKET_STAGE_VERIFIED=YES
ROOT_RELEASE_INSTALLED_FOR_3B433=NO_PENDING_OPERATOR
PREVIOUS_044DE_IMMUTABLE_RELEASE_UNCHANGED=YES
LEGACY_PAPER_TIMERS=ACTIVE_ENABLED_3_OF_3
S8_CUTOVER_AUTHORIZED=NO
BINANCE_LIVE_ORDER_ACTION=NO
```
