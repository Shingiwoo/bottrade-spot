"""ONE-SHOT P0.12C root cron owner attribution from EXISTING scanner evidence.

Read-only source metadata only. Does NOT read executable bytes, secrets, env,
protected state or cron command outputs. Does not authorize S8 release.
This is a root operator helper, never imported by runtime trading.
"""
import importlib.util
import json
import os
import re
import stat
import sys
from collections import Counter
from pathlib import Path

EXISTING_ROOT_SCANNER = Path("/root/.spot-s8-affected-writer-map/inspector.py")
EXPECTED_SCANNER_SHA = "3af5f7ec6473cce32c9d1a96d7e71df1c23909aa10db414bd1497ad87b40b822"
S8_NO_GO = True
MAX_JOB_REFS = 30
MAX_UNIQUE_REPORT = 60
SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,100}\.(?:py|sh)$")
CONFIDENTIAL_NAME = re.compile(
    r"key|token|secret|pass(word)?|credential|private|auth",
    re.IGNORECASE,
)

def safe_label(raw):
    """Never reveal arbitrary path, only vetted basename or REDACTED."""
    value = Path(raw).name
    if not SAFE_NAME.fullmatch(value) or CONFIDENTIAL_NAME.search(value):
        return "REDACTED"
    return value

def path_class(raw):
    """Filesystem classes only, no absolute path or file contents."""
    if not raw.startswith("/"):
        return "RELATIVE_UNRESOLVED"
    if raw.startswith("/home/coin_screener_v4_0_0_rc1_1/app/"):
        return "APP_PUBLIC"
    if raw.startswith("/home/coin_screener_v4_0_0_rc1_1/custom_signal/current/"):
        return "CUSTOM_SIGNAL_PUBLIC"
    if raw.startswith("/mnt/spot/"):
        return "MNT_SPOT"
    if raw.startswith("/usr/local/"):
        return "USR_LOCAL"
    if raw.startswith("/root/"):
        return "ROOT_PRIVATE_UNINSPECTED"
    if raw.startswith("/home/"):
        return "OTHER_HOME_UNINSPECTED"
    if raw.startswith("/opt/"):
        return "OPT_UNINSPECTED"
    return "OTHER_UNINSPECTED"

def stat_label(raw):
    if not raw.startswith("/"):
        return "UNRESOLVED_RELATIVE"
    try:
        st=os.lstat(raw)  # Only metadata: no open, readlink or file contents
    except (PermissionError, FileNotFoundError, OSError):
        return "NOT_ACCESSIBLE_OR_MISSING"
    if stat.S_ISLNK(st.st_mode):
        return "SYMLINK_UNRESOLVED"
    if not stat.S_ISREG(st.st_mode):
        return "NOT_REGULAR_SOURCE"
    return "REGULAR_METADATA_ONLY"

def source_summary(body, scanner):
    """One bounded root-cron job; no logging of body or credential values."""
    if scanner.looks_sensitive(body):
        return {"sensitive_uninspected": True, "candidates":[]}
    literal=scanner._GENERIC_SCRIPT_REF
    # Source parser already proved exactly 22 refs across 17 cron jobs.
    refs=[m.group("path") for m in literal.finditer(body)][:MAX_JOB_REFS]
    return {"sensitive_uninspected":False,
            "candidates":[{"basename":safe_label(s),
                           "location":path_class(s),
                           "file_metadata":stat_label(s)}
                          for s in refs]}

def main():
    if os.geteuid()!=0 or len(sys.argv)!=1:
        print(json.dumps({"status":"BLOCKED_ROOT_ONLY_NO_ARGUMENTS",
                          "s8_cutover_authorized":False}))
        return 40
    # Verify original root-owned scanner bytes BEFORE import. This reads only
    # vetted previous source code, never a cron job executable.
    import hashlib
    st=EXISTING_ROOT_SCANNER.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid!=0
        or st.st_mode & 0o022 or st.st_size>200_000
        or hashlib.sha256(EXISTING_ROOT_SCANNER.read_bytes()).hexdigest()
           != EXPECTED_SCANNER_SHA):
        print(json.dumps({"status":"BLOCKED_EXISTING_SCANNER_SOURCE_TRUST",
                          "s8_cutover_authorized":False}))
        return 42
    spec=importlib.util.spec_from_file_location("p012c_existing",EXISTING_ROOT_SCANNER)
    if spec is None or spec.loader is None: return 42
    existing=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(existing)
    counts=Counter()
    uniques=set()
    rows=[]
    try:
        for cron_file in existing.files():
            for body in existing.cron_lines(cron_file):
                counts["cron_jobs"]+=1
                if counts["cron_jobs"]>600:
                    raise RuntimeError("EXCESSIVE_CRON_JOBS")
                if body==existing.SENSITIVE_SKIPPED:
                    counts["sensitive_job_skipped"]+=1
                    continue
                data=source_summary(body, existing)
                if data["sensitive_uninspected"]:
                    counts["sensitive_job_skipped"]+=1
                    continue
                refs=data["candidates"]
                if not refs: counts["job_without_python_shell_script_literal"]+=1
                for entry in refs:
                    counts["script_references"]+=1
                    counts["path_class_"+entry["location"]]+=1
                    counts["source_file_"+entry["file_metadata"]]+=1
                    identity=(entry["basename"],entry["location"],entry["file_metadata"])
                    uniques.add(identity)
        for basename,where,kind in sorted(uniques)[:MAX_UNIQUE_REPORT]:
            # Keep private filenames redacted even in metadata.
            rows.append({"basename":basename,"location":where,"file_metadata":kind})
        prior_cohort_unchanged=(
            counts["cron_jobs"]==17 and
            counts["script_references"]==22 and
            counts["job_without_python_shell_script_literal"]==7
        )
        out={"model":"SPOT_V4_S8_P012C_ONE_SHOT_OWNER_SOURCE_ATTRIBUTION",
             "status":("OWNER_SCRIPT_METADATA_ONLY_NOT_WRITER_ATTESTATION"
                       if prior_cohort_unchanged else
                       "CHANGED_CRON_COHORT_OWNER_EVIDENCE_NOT_COMPARABLE"),
             "prior_cohort_unchanged":prior_cohort_unchanged,
             "counts":dict(counts),
             "unique_script_metadata":rows,
             "unique_metadata_count":len(uniques),
             "script_content_opened":False,
             "script_execution_performed":False,
             "full_writer_graph_closed":False,
             "cron_indirection_resolved":False,
             "s8_cutover_authorized":False,
             "production_mutation":False,
             "live_order_sent":False}
    except Exception as exc:
        out={"model":"SPOT_V4_S8_P012C_ONE_SHOT_OWNER_SOURCE_ATTRIBUTION",
             "status":"BLOCKED_INCOMPLETE_ATTRIBUTION","error_type":type(exc).__name__,
             "full_writer_graph_closed":False,
             "cron_indirection_resolved":False,
             "s8_cutover_authorized":False,
             "production_mutation":False}
    print(json.dumps(out,sort_keys=True))
    return 4

if __name__=="__main__":
    raise SystemExit(main())
