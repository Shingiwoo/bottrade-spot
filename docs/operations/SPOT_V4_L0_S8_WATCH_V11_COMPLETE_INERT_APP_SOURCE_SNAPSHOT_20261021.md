# L0/S8: full immutable WATCH v1.1 app SOURCE snapshot, not a release

Date: 21 October 2026 WIB. Decision: PASS_ISOLATED_COMPLETE_SOURCE_SNAPSHOT_ONLY / HOLD_EXECUTABLE_RELEASE.

This checkpoint advances the 8 Stage, 14 Pattern, FAST/MEDIUM/SWING roadmap. The current Unified BS owner is still the original root-owned native WATCH schema 1.0 immutable release ae933d84a15888a24151c02f83310042b1e15a3d. Its active bridge source SHA256 is 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542. Bottrade Web 8877 still uses native reader schema 1.0 and remains ACTIVE/FRESH. Webanalisa 8866 is intentionally disabled.

## Exact original full-source fingerprints

- Original immutable app: /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d/app
- File count: exactly 2,958 regular root-owned source/assets, no symlinks, no multi-linked files, no group/world-writable entries or child directories.
- Original full-app fingerprint SHA256: 39ceda87e8e2d7d806750c68220b094558a1d330b426fb81fd19830c08490982. Fingerprint definition: sha256 of compact JSON array of sorted triples [relative POSIX path, raw file SHA256, original numeric file mode].
- Original native WATCH v1.0 SHA256: cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20.
- Prior independently reviewed 21-module inert native WATCH overlay is /mnt/spot/research/ops_audit_receipts/root/staging/l2-watch-v11-overlay-20261021T1518WIB, with WATCH v1.1 SHA256 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e. The other 20 imported Python source files remain byte-identical to original release. No unrelated HEAD Git market, client, egress or telemetry drift is included.

## Implemented exact one-source-delta builder

Added scripts/ops/spot_v4_l0_s8_watch_v11_full_app_source_snapshot_v1.py. This is an explicitly invoked, root-only NONEXECUTABLE source builder. It validates the immutable original full 2,958-file count and exact pinned fingerprint, every root owner, regular-file/no-symlink/non-group-or-world-write check, and the existing 21-module reviewed v1.1 overlay source manifest. It rehashes each original app file and every overlay module, requires exactly ONE changed path (native WATCH builder), and copies into a fresh PRIVATE audit-staging directory outside any executable release root. The copied source is deliberately mode 0600 with root-only directories mode 0700; it cannot accidentally be activated by an executable service path. It does not execute/import the Stage owner, access market data, run pip, create venv, edit active source/bridge or touch systemd/READY/PAPER/BE/LIVE.

Actual new protected source snapshot:
 /mnt/spot/research/ops_audit_receipts/root/staging/l0-s8-watch-v11-full-app-source-20261021T1859WIB

Content:
- app/ : 2,958 root-only private copied files, including the single changed WATCH v1.1 builder.
- S8_FULL_APP_FILES.sha256.json : exact 2,958-path SHA256 manifest, scope FULL_APP_SOURCE_ONLY, mode 0600. SHA256 of the actual manifest JSON is 30137c769fdc34a525c9aa67f8fa1c74f6a22b94897cc395d624e9f3cb60e6d0.
- S8_INERT_APP_SNAPSHOT_RECEIPT.json : explicit output type PASS_ISOLATED_COMPLETE_SOURCE_SNAPSHOT_ONLY, original full tree fingerprint, all source paths and only changed WATCH file, deployment_authorized=false, s8_release_approved=false, no_venv=true, no_executable_release=true.

A separate post-copy audit independently compared all 2,958 copied file bytes to manifest SHA and original active release source bytes: 2,958/2,958 manifest hashes PASS; 2,957 original SHA-identical; ONE intended new builder; no incorrect copied permissions. Copied app payload approximately 35.12 MiB. No secret-bearing filenames were identified in the original app tree's shallow filename screen; this does not prove the source carries no secrets, and it stays root-only.

A new 13-case hermetic source snapshot test file covers positive exact preservation, duplicate output, forbidden /opt destination, changed original file or unexpected added original file, symlink, changed overlay source, undeclared additional overlay file, attempted second imported module delta, forged deployment approval and incorrect WATCH bytes. Tests use small mock source trees in a protected synthetic directory. Live source is never mutated.

## HARD HOLD: this is NOT the required full executable S8 release

The next-stage VENV operator from PR #1408 requires the complete application to be installed at the exact NEW release path:
 /opt/bottrade-spot/releases/b6834f67acda092a53fa57bb9180762a8ad8f3fa

**That path remains absent.** The current staging source snapshot was intentionally NOT placed into /opt, and no real operator approval was created. The inert source snapshot cannot be used to bypass the independently reviewed release admission, OS security policy, credentials and market-only AF_UNIX boundary or rollback gates. The manifest's scope FULL_APP_SOURCE_ONLY is not a signature, and root-owned hashes do not establish an independent reviewer or a valid rollback. New source review must also prove final intended app file modes/ELF/native dynamic linkage and full source execution closure before any runtime promotion.

Before even contemplating future VENV-only execution: independently review source snapshot; prepare and approve a new immutable release staging operator with explicit provenance, owner ACL, mode preservation, full app hash and rollback plan; then separately approve the root VENV-only action. Do not copy old live venv or execute old G2 db637 installer. Revalidate every checksum immediately before any future source release. The existing 18/18 real wheel hashes, 4,360 RECORD hashes and 13/13 active default PEP508 edges PASS only offline dependency-specific gates.

Full S8 kernel/credential/network isolation, actual native and ELF trust, transactional rollback, and independently approved native Bottrade Web 8877 dual-schema reader FIRST are still required. Original WATCH writer remains schema 1.0 and no v1.1 original natural geometry reasons for CUP_AND_HANDLE or SYMMETRICAL_PENNANT have been released. L2 PARTIAL; L3 movement and L4 FAST/MEDIUM/SWING must wait for their own evidence.

Status: L0/S8 SOURCE SNAPSHOT PASS, EXECUTABLE HOLD. No service stop/restart, no pip/venv, no cutover, no Webanalisa 8866 activation, no order.

## Binance API safety scope

The official Binance Spot REST overview was reviewed on 2026-10-21: https://developers.binance.com/en/docs/products/spot/rest-api . Its security model distinguishes public market-data access (NONE) from privileged signed TRADE endpoints. This source snapshot audit makes **NO Binance request of either kind**, changes no endpoint/signature logic and grants no trade credentials. Any future modified exchange integration requires separate current official documentation review and explicit security authorization.


## 2026-10-21 — Follow-up source admission preflight (NO promotion)

Independent root-only source admission preflight PASSes exact full 2,958/2,958 source and 2,957 unchanged file hashes; original source and snapshot unchanged. New source-only atomically publishable operator has 19 synthetic tests PASS but NO separately scoped root approval is present; real stage-source-only was NOT called and no /opt release exists. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_INERT_FULL_APP_RELEASE_ADMISSION_20261021.md.
