# L0/S8: WATCH v1.1 PEP 508 wheel dependency-graph gate

Date: 2026-10-21. Result: PASS DEFAULT DEPENDENCY GRAPH / HOLD EXECUTABLE RELEASE. Source-only read of verified 18 wheel archives; no wheel code imported or installed.

## Inputs and verified facts

Original active Unified BS native WATCH remains on schema 1.0.0, root-owned immutable release ae933d84a15888a24151c02f83310042b1e15a3d. Original Bottrade Web port 8877 reader is schema 1.0-only; Webanalisa port 8866 stays disabled. The inert 21-Python-source v1.1 overlay, including exactly one changed native WATCH builder, and the 18-wheel offline install PLAN from PR #1401 remain non-executable.

The source-only install plan is under /mnt/spot/research/ops_audit_receipts/root/staging/l0-s8-watch-v11-install-plan-20261021T1710WIB. Its JSON SHA256 is 9826991850c5d9943b5253b3cc5d74139dfb5f2596ab1d9a2e163e8cd6076367 and 18-hash requirement list SHA256 is 23349bddfed5ded94158d7887417f47ecd2dc43a5fd9f81c9f46c689bd3ff921. The G2 historical executable installer remains bound to OLD release db63782bb5658ef19440df016475489493fd12c3, not WATCH v1.1.

New read-only script scripts/ops/spot_v4_l0_s8_watch_v11_wheel_dependency_graph_v1.py verifies those exact source-plan pins, repeats actual 18-wheel SHA256/ZIP/RECORD integrity attestation (4,360 internal hash files), then reads each wheel's METADATA without importing wheel code. Parses all Requires-Dist, Requires-Python, and Provides-Extra using packaging 26.3 and explicit target CPython 3.14.4 Linux x86_64. Uses PEP 508 environment-marker evaluation with NO optional extras requested by the plan. Requires full set closure, satisfactory pinned package versions and Requires-Python; rejects missing packages, wrong versions, unsupported extras, direct-URL imports, untrusted platform-release/version markers and malformed metadata. If future direct or transitive extras are requested, their dependency graph must be independently resolved.

## Actual original VPS result

Protected root-only JSON audit (0600):
/mnt/spot/research/ops_audit_receipts/root/l0_s8_watch_v11_wheel_pep508_dependency_graph_20261021T1051Z.json

Result PASS_18_WHEEL_DEFAULT_PEP508_GRAPH_REVIEW_ONLY. Precisely 18 wheel metadata packages, 128 Requires-Dist declarations; 13 active mandatory dependency edges for target CPython 3.14.4 Linux x86_64, 115 optional/conditional inactive evaluations, ZERO absent required packages, ZERO incompatible pinned versions, ZERO implicitly requested extras. Relevant packages: pandas -> numpy, python-dateutil, pytz, tzdata; pytest -> iniconfig, packaging, pluggy, pygments; python-dateutil -> six; requests -> certifi, charset-normalizer, idna, urllib3. Again 18/18 external wheel SHA256 and 4,360 RECORD hashes PASS. The audit never runs pip, starts a runtime, fetches Binance or grants deployment.

17 new focused hermetic unittest methods PASS: Linux/CPython marker boundaries, optional extras off by default, explicit and transitive requested extras, incompatible Requires-Python, missing/conflicting dependencies, direct-URL/invalid metadata, unpinned host markers, forged plan digest and no-execution protections.

Sources: https://packaging.python.org/en/latest/specifications/dependency-specifiers/ ; https://packaging.python.org/en/latest/specifications/core-metadata/ ; https://pip.pypa.io/en/stable/topics/secure-installs/

## Important limitations / next gate

A static Requires-Dist graph for the exact default 18-wheel set DOES NOT demonstrate the full runtime dependency closure including ELF/native shared libs, conditional extras not requested, wheel publisher attestation, interpreter security, root path ACL, OS network isolation, safe market-only AF_UNIX broker, original 55-second parent execution budget, or rollback.

Before any new executable release: independently reviewed final-path offline installer, rebuilt root-trusted venv with correct launchers and complete native dependency/credential/egress and rollback tests. The current installer PLAN remains read-only; pip is not run. Deploy a compatible Bottrade Web native schema 1.0/1.1 reader on port 8877 FIRST under its own S8 gates before considering writer 1.1. Keep Webanalisa service on port 8866 disabled. Only future genuine original signed v1.1 receipts may support natural CUP_AND_HANDLE and SYMMETRICAL_PENNANT geometry evidence, then L3 movement and L4 three lanes.

Status: L0/S8 EXECUTABLE HOLD; L2 PARTIAL; no READY/PAPER/BE/LIVE/order or original service changes.
