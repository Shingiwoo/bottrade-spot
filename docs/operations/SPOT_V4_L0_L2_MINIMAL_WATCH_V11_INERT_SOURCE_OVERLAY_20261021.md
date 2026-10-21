# L0/S8 -> L2: Inert minimal WATCH v1.1 source overlay

Date: 21 October 2026. Decision: PASS_ISOLATED_SOURCE_OVERLAY_ONLY / HOLD_EXECUTABLE_RELEASE.

The prior full Git candidate imported 22 local Python modules versus 21 from the actual original active immutable Stage WATCH release. Three extra changed market/client/egress modules and one optional telemetry import were beyond the L2 change scope. Full Git copy is therefore not approved for an L2-only release.

The original active root-owned BS bridge remains unchanged (SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542), using immutable release ae933d84a15888a24151c02f83310042b1e15a3d. Original WATCH source schema 1.0.0 SHA256 cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20. Reviewed Git source main d50b5921cdd12744a3e12494ebdf8bdfd39a2755 contains source-only future WATCH schema 1.1.0 SHA256 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e.

Added a STRICT source-only, on-demand builder scripts/ops/spot_v4_l0_l2_watch_minimal_overlay_v1.py. It checks the original bridge/five pins, exact reviewed Git HEAD and native WATCH SHA, v1.0 -> v1.1 schema, only one changed existing builder function, one new causal status-reason helper and precisely one additional standard-library re import. It obtains every other imported Python file byte-for-byte from the trusted original immutable release, not from the changed Git market modules.

The isolated output lives ONLY under the protected root-owned /mnt/spot/research/ops_audit_receipts/root/staging tree (70x protected directories; files/manifest mode 0600; exclusive no-overwrite), outside all production release roots, without venv, service, symlink, signed production release plan, research receipt or runnable Stage child. Exactly 21 original imported local Python modules -> 21 private candidate modules; ONLY screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py has a new hash. No dynamic import in the local closure; output manifest lists both source hash cohorts. Protected real artifact: /mnt/spot/research/ops_audit_receipts/root/staging/l2-watch-v11-overlay-20261021T1518WIB/, containing 21 Python source files and 1 descriptive JSON manifest (about 636KB). This is not a deployable executable release or an L0/S8 security signature.

Nine new hermetic stdlib unit tests PASS: positive exactly one change, protection against overwrite, incorrect source commit/hash, unexpected relative/dynamic imports, mutation of legacy helper, invalid production destination and untrusted bridge. Tests run entirely in temporary directories with fake original release and fake local Git, except the original root-only isolated artifact was built on the VPS in a separate manual audit. No Binance call, API key or order.

Still needed BEFORE ANY production release: full immutable candidate with pinned venv/Python native dependencies and complete app assets, independent L0/S8 ACLs/source trust, credential/egress/UDS and rollback acceptance, Bottrade Web 8877 native reader first (schema 1.0.0 + 1.1.0), then separately reviewed Stage bridge cutover. The current active Stage+reader remain on schema 1.0.0 and old source. Webanalisa.service port 8866 remains disabled. AFTER an approved cutover, observe natural CUP_AND_HANDLE and SYMMETRICAL_PENNANT geometry reasons. Roadmap L2 remains PARTIAL; L3/L4 later.

Terminal: SOURCE_ONLY_CHECKPOINT_PASS; EXECUTABLE_RELEASE_HOLD; NO_RUNTIME_OR_SERVICE_CHANGE.


## 2026-10-21 — Virtualenv trust follow-up

Source-only overlay parity is NOT executable virtualenv parity. Corrected read-only venv audit of the active original immutable release found no true wheel RECORD SHA mismatches, but 12 command wrappers and pyvenv.cfg creation command still refer to an older immutable release. Never copy the original venv as-is into a new production Stage candidate. See docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_VENV_RELOCATION_AND_ROLLBACK_GATE_20261021.md for independently required S8 release and rollback gates.
