# S8 G3 Protected Micro State — Operator Closeout

Date: 2026-10-11

The operator's V2 stage execution reported success:
- G3_PROTECTED_STATE_STAGE: /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1
- G3_UID980_WRITE=YES, G3_UID994_WRITE=NO
- LEGACY_MICRO_STATE_UNCHANGED=YES
- S8_OPTIN=NO, SYSTEMD_CHANGE=NO, NATURAL_MICRO_FAST=NOT_PROVEN

The two permission-denied stderr messages were expected negative UID994 touch attempts, not a failure of UID980 write admission.

Independent read-only SentinelX attestation (UID994) verified root-owned protected directory with UID980 rwx named/default ACL and denied UID994 read/write/traverse. Active legacy Micro state files continued updating at 2026-10-11T00:40:05Z, and both services retained the legacy Python interpreter. UID980 real file operations were attested by the operator-run script; UID994 cannot read private staged JSON to independently attest its bytes.

Installer SHA256: 0e2c097193767dbdb8dcf442ab8ba3690639874e5ee06babd6a801cc98d1da99

Audit receipt: /mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/g3_uid980_protected_state_post_stage_readonly_attestation_20261011.json

Receipt SHA256: b7477780b2c02e1a38097b0c1eacb432e2f40dfbfe32227f4eed183d7daa6c20

Final staging verdict: PASS_G3_DORMANT_PROTECTED_STATE_STAGE_S8_NO_GO.

Outstanding gates: release-local Micro writer points to old state path, S8 protected-path producer/consumer handoff untested, natural Micro-to-FAST continuity untested, effective PAPER/LIVE guards and rollback preflight pending. No runtime or trading authority cutover performed.

The older failed-stage quarantine is preserved, not deleted.
