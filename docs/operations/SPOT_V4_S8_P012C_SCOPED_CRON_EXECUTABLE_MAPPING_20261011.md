# S8 P0.12C — Scoped root-cron owner indirection mapping, read-only operator step

Date: 2026-10-11 UTC.
Scope: ONLY root-cron executable-source references to the **18 exact**
research state domains protected by successful P0.12B, plus its
protected Micro pair and legacy Telegram directory. No broad host audit.
Existing owner: S8 operational recovery. This is one-shot root-private
nontrading metadata QA; NOT a new engine, scheduler, writer, or release
authorization.

## Verified existing state

Operator-supplied P0.12B:
CHECKPOINT_AND_ISOLATED_RESTORE_PASS__S8_NO_GO;
2,715 files, independent-directory restore true, three timers restored,
failsafe armed and LIVE_ORDER_SENT=false. Exact previous source SHA256:
9d031b33871e47402bb14c9ce3cbe0d483cffda9c45598ee62eac20e31d2296c.
No repeat checkpoint or backup needed.

Main latest SHA at this step:
3a13951063f18d2e63dd6c13df3d8dd08aec0ae8.
Integration branch #1131 source 63e3afa5f916e23f6366cc3d7026840cd90ad4b9
at start of scoped task. Strict S7/selected regression 906 PASS.
Production deployment unchanged; S8_CUTOVER=false.

Previous P0.6 root-only cron/cgroup reader was already executed:
18 cron files accessible, zero direct literal known references and
complete cgroup enumeration at sample. It explicitly cannot rule
out wrappers, cron indirection or unknown subprocesses; repeating
that same scanner does not establish writer closure.

Read-only nonroot source inspection of current systemd ExecStart
and the actually referenced source found potential shared state:
- A2 incremental refresh source references P0.12B domain
  spot_v4_canonical_bs_plan_ready_v1 as the READY_FEED input;
  its own DEFAULT_STATE_ROOT is outside P0.12B snapshot. Mere
  literal reference does NOT prove writer overlap.
- Custom Signal source references
  spot_v4_unified_market_context_v1/latest.json,
  and has its own DEFAULT_ROOT outside P0.12B. Again read-side
  evidence does NOT prove affected-writer overlap.
- Thus neither service is automatically included in maintenance
  drain based solely on a source reference, and neither is
  categorically declared safe until write-side dependencies
  are verified. No Web/A2/FPI timer stopped or modified.

## One-shot targeted root-owner metadata procedure

Git source:
scripts/ops/spot_v4_s8_p012c_affected_writer_cron_map_readonly_v1.py

SHA256:
842b1e5bf14606b1fb6f7b98ed16bd952e34a2df0cd36b614fc817bf7c2d3534

Checks scheduled root-cron executable paths in bounded root spool,
etc/crontab and etc/cron.d sources and prints only counts and safe
source basenames, never raw cron commands or arguments.
Attempts shallow static direct-target mapping ONLY for plain
non-symlink public app/custom_signal .py/.sh source paths within
strict size limits. It never opens .env, API credentials, private
state JSON, keys or tokens. Unknown/private wrappers, script
indirection and downstream imports are explicitly NOT EXONERATED.
It never reads any deployment manifest or active trading position.
It cannot stop timers, perform backup, write active data or
change release flags.

Nonroot invocation returns 40/NO_GO and does not access root cron.
Operator root invocation reports to a private root-owned file.
Its only positive outcome is useful narrower evidence of
affected wrapper candidates. The flags full_writer_graph_closed,
cron_indirection_resolved, s8_cutover_authorized remain FALSE
by construction, even if no direct reference is found.
This is not a source-owner attestation of a future cron cycle.

Operator must run only the SHA-pinned root-owned copy through a
single staged wrapper. The script source in /root is installed
from the exact Git commit and checked with SHA256 before execution.
The user does not need to print cron text or private file contents.

Expected safe output:
- STATUS=PARTIAL_CRON_SOURCE_SCOPE_RECONCILIATION or
  BLOCKED_INCOMPLETE_OWNER_MAPPING.
- CRON_JOB_ENTRIES, DIRECT_SENSITIVE_REFERENCES,
  OPAQUE_OR_NON_SCRIPT_ENTRIES,
  POTENTIAL_SCOPE_INTERSECTION and
  NO_LITERAL_SCOPE_MATCH_BUT_TRANSITIVE_UNPROVEN.
- No READY/PAPER/BE/LIVE mutation, S8 cutover false.
- Exit 4 means read-only evidence-only NO_GO.

Root cron entries marked as credential-bearing are skipped for executable analysis and remain unresolved. No command arguments are displayed.

QA: 18/18 exact P0.12B domain names in helper and checkpoint
source match; offline parser/negative tests 5/5 PASS, shell syntax
and Python compile PASS. No operator root result yet. Scoped combined S7/P0.12B/P0.12C/safety regression: 77/77 PASS.

## Acceptance boundary and next step

After receiving the operator's sanitized counters, reconcile ONLY
reported root-cron wrappers with the 18 domains and actual
write-side calls, using existing Git owner scripts and current
runtime metadata; no unrelated A2/FPI/Web blanket freeze.
If unknown wrapper remains, retain NO_GO and provide only
the missing exact source ownership evidence. Never mark an
unknown static mapping as proven closed. Once the actual
affected writer graph and protected UID980/rollback compatibility
are established, evaluate existing PAPER-only release gate.
Do not modify P0.12B script hardcoded false flags as a shortcut.

P012B_SCOPED_BACKUP_RESTORE=PASS_OPERATOR
P012C_LOCAL_SOURCE_SCOPE_PARITY=18_OF_18_PASS
P012C_UNIT_TESTS=5_PASS
P012C_ROOT_MAP=OPERATOR_ACTION_PENDING
S8_WRITER_GRAPH_CLOSED=NO
S8_CUTOVER=FALSE
SOURCE_RECONCILIATION=PASS
PRODUCTION_DEPLOYMENT=NONE
LIVE_ORDER_CHANGE=NO


## 2026-10-11 — Actual root result: 17 opaque; exact same-parser repair

Operator ran the first SHA-pinned P0.12C root-private mapping.
Sanitized actual output:
- STATUS=PARTIAL_CRON_SOURCE_SCOPE_RECONCILIATION
- CRON_JOB_ENTRIES=17
- DIRECT_SENSITIVE_REFERENCES=0
- OPAQUE_OR_NON_SCRIPT_ENTRIES=17
- SENSITIVE_CRON_ENTRIES_NOT_INSPECTED=0
- POTENTIAL_SCOPE_INTERSECTION=0
- UNTRUSTED_OR_PRIVATE_WRAPPER=0
- NO_LITERAL_SCOPE_MATCH_BUT_TRANSITIVE_UNPROVEN=0
- SCRIPT_NOT_ACCESSIBLE=0
- ROOT_SCRIPT_EXIT=4 (expected evidence-only NO_GO)
- FULL_WRITER_GRAPH_CLOSED=False
- CRON_INDIRECTION_RESOLVED=False
- S8_CUTOVER_AUTHORIZED=False
- LIVE_ORDER_SENT=False
- PRODUCTION_DEPLOYMENT=NONE

These counts prove only that the FIRST P0.12C PREFIX-ONLY parser
failed to classify any of 17 commands: not that none were writers.
No raw cron commands, private state or root manifest were disclosed.

Fix (same existing S8 P0.12C research-only tool, not a new engine):
- Source-script prefix extraction remains strict; also categorize
  opaque commands by broad safe SHAPE (shell string, compound/pipe,
  lock wrapper, module, systemd indirection, unknown) WITHOUT
  reporting command content, flags or environment variables.
- Recover only bounded literal public Spot .py/.sh script
  CANDIDATES from the cron command text, including a simple
  static working-directory + relative scripts reference.
  An embedded path can appear as an argument; it DOES NOT
  prove script execution or file writes.
- Open only source text whose basename matches the first-party
  spot_v4_ or run_spot_v4_ prefixes under existing approved
  public application roots; never inspect other/private path
  contents, .env, tokens, keys or protected state. Skip cron
  entries with credential indicators entirely.
- The classifier ALWAYS treats transitive ownership as
  UNRESOLVED; no changes to timer, source app, root cron,
  P0.12B checkpoint, Stage carryover or release flags.

QA on updated exact Git source: 11/11 parser tests PASS,
83/83 P0.12B/P0.12C/S7/S8 relevant tests PASS.
Source SHA256:
daf31c084d695bebf8fb027ed7976f7092ccc6660207ae2d7d0f5d36774dda2e.

NEXT: one SHA-pinned rerun of SAME read-only P0.12C tool
from root-private installation. Examine only new bounded
safe counters and public source basenames, not raw
cron files. No automatic cutover even if all candidates
are categorized; actual write-side provenance remains
independently required.

P012C_FIRST_ROOT_RESULT=17_OF_17_OPAQUE
P012C_PREFIX_ONLY_CLASSIFICATION=INCOMPLETE
P012C_SAME_SCANNER_FIXED=YES
P012C_REGRESSION=83_PASS
P012C_SECOND_ROOT_RESULT=PENDING
S8_CUTOVER_AUTHORIZED=FALSE
PAPER_DEPLOYMENT=NONE
