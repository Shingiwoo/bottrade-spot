#!/usr/bin/env python3
"""One-shot root cron -> affected P0.12B source-reference map.
READ ONLY. No env/credentials or trading state opened. No release authority.
"""
import json, os, re, stat, sys
from collections import Counter
from pathlib import Path

APP=Path("/home/coin_screener_v4_0_0_rc1_1")
DOMAINS=(
    "spot_v4_signal_dev_paper_v1",
    "spot_v4_multi_strategy_paper_v1",
    "spot_v4_canonical_bs_plan_ready_v1",
    "spot_v4_unified_opportunity_v1",
    "spot_v4_unified_attention_sonar_v1",
    "spot_v4_sonar_entry_decision_v1",
    "spot_v4_sonar_fast_qualification_v1",
    "spot_v4_unified_generation_requalification_v1",
    "spot_v4_sonar_generation_entry_timing_v1",
    "spot_v4_micro_sonar_observer_v1",
    "spot_v4_fast_strength_ingress_v1",
    "spot_v4_unified_market_context_v1",
    "spot_v4_unified_final_qualification_v1",
    "spot_v4_final_entry_policy_v1",
    "spot_v4_final_target_exit_plan_v1",
    "spot_v4_weekly_macro_context_v1",
    "spot_v4_bs_pure_discovery_refresh_v1",
    "spot_v4_bs_fresh_rotation_refresh_v1",
)
ROOTS=(APP/"app", APP/"custom_signal"/"current")
PROTECTED="/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1"
LEGACY="/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram"
ALL_SCOPE=DOMAINS+(PROTECTED,LEGACY)
CRON_FILES=("/var/spool/cron/crontabs/root", "/var/spool/cron/root", "/etc/crontab")
MAX_FILES=300; MAX_BYTES=2_000_000; MAX_JOBS=600
SENSITIVE_JOB_RE=re.compile(
    r"(api[_-]?key|secret|token|pass(word)?|private[_-]?key|\.env\b)",
    re.IGNORECASE,
)
SENSITIVE_SKIPPED="__SENSITIVE_CRON_LINE_SKIPPED__"

def looks_sensitive(line):
    return bool(SENSITIVE_JOB_RE.search(line))

def files():
    paths=[]
    for p in CRON_FILES:
        x=Path(p)
        if x.is_file(): paths.append(x)
    d=Path("/etc/cron.d")
    if d.is_dir():
        for x in d.iterdir():
            if x.is_file() or x.is_symlink(): paths.append(x)
    if len(paths)>MAX_FILES: raise RuntimeError("TOO_MANY_CRON_FILES")
    return paths

def cron_lines(path):
    st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode) or st.st_size>MAX_BYTES:
        raise RuntimeError("CRON_FILE_UNSAFE")
    if st.st_uid!=0:
        raise RuntimeError("CRON_NOT_ROOT_OWNED")
    # Skip assignments and never disclose arguments, tokens, cron commands.
    for line in path.read_text(encoding="utf-8",errors="replace").splitlines():
        x=line.strip()
        if not x or x.startswith("#") or re.match(r"^[A-Za-z_][A-Za-z_0-9]*\s*=",x):
            continue
        if looks_sensitive(x):
            yield SENSITIVE_SKIPPED
            continue
        if x.startswith("@"):
            parts=x.split(maxsplit=1)
            if len(parts)<2: continue
            body=parts[1]
        else:
            parts=x.split(maxsplit=(6 if str(path).startswith("/etc/") else 5))
            if len(parts)<6: continue
            body=(parts[6] if len(parts)>6 else parts[5])
        yield body

def source_script(body):
    # Prefix path only. Opaque shell control is deliberately UNRESOLVED.
    if any(x in body[:150] for x in ("-c ", "eval ", "$(", "&&", "||", ";", chr(96))):
        return None
    prefix=body.split(maxsplit=5)[:5]
    paths=[Path(x) for x in prefix if
           x.startswith("/") and x.endswith((".py",".sh"))]
    return paths[0] if len(paths)==1 else None

# P0.12C.1: the first operator result found 17 of 17 cron commands
# were non-prefix script invocations. Recover only literal *candidates* from
# bounded trusted public source-root text; NEVER follow/execute shell grammar.
# A candidate path can appear as an argument, not necessarily the executable.
# This classification cannot establish owner, execution or writer closure.
_PUBLIC_SCRIPT_PATTERNS=(
    re.compile(
        r"/home/coin_screener_v4_0_0_rc1_1/"
        r"(?:app|custom_signal/current)/(?:[A-Za-z0-9_.-]+/){0,6}"
        r"[A-Za-z0-9_.-]+\.(?:py|sh)(?![A-Za-z0-9_.-])"
    ),
)
def literal_public_script_candidates(body):
    paths=[]
    for pattern in _PUBLIC_SCRIPT_PATTERNS:
        for m in pattern.finditer(body):
            p=Path(m.group())
            if p not in paths: paths.append(p)
            if len(paths)>=6: return paths
    # Candidate under a literal trusted cwd only; never execute shell.
    match=re.search(
        r"\bcd\s+(/home/coin_screener_v4_0_0_rc1_1/(?:app|custom_signal/current))"
        r"(?=\s|$|[;&|])",
        body,
    )
    if match:
        cwd=Path(match.group(1))
        for script in re.findall(r"(?:\./)?(scripts/[A-Za-z0-9_.-]+\.(?:py|sh))",body):
            candidate=cwd/script
            if candidate not in paths: paths.append(candidate)
            if len(paths)>=6: return paths
    return paths

# The second natural root receipt had 17/17 opaque lines and 0 literal
# paths under current app roots. Extract METADATA SHAPE only from literal
# script references anywhere in a cron command without reading source
# outside the two approved public app roots and without logging arguments.
_GENERIC_SCRIPT_REF=re.compile(
    r"(?<![A-Za-z0-9_.-])"
    r"(?P<path>(?:/(?:[A-Za-z0-9_.-]+/){1,12}|"
    r"(?:\./)?(?:[A-Za-z0-9_.-]+/){0,6})"
    r"[A-Za-z0-9_.-]+\.(?:py|sh))"
    r"(?=$|[\s;|&'\"),])"
)
_SPOT_SCRIPT_NAME=re.compile(
    r"(?:spot_v4_|run_spot_v4_)[A-Za-z0-9_-]+\.(?:py|sh)$"
)

def cron_script_literal_summary(body):
    """Return bounded non-sensitive script metadata, not cron content.

    No path is interpreted as proof that it executes or writes. External
    path bodies, root/private files, symlink targets remain UNREAD.
    """
    summary={
        "external_absolute_script_refs":0,
        "relative_script_refs":0,
        "spot_named_script_refs":0,
        "non_spot_script_refs":0,
        "no_script_refs":False,
    }
    refs=_GENERIC_SCRIPT_REF.findall(body)
    for value in refs[:30]:
        absolute=value.startswith("/")
        summary["external_absolute_script_refs" if absolute
                else "relative_script_refs"]+=1
        label=Path(value).name
        summary["spot_named_script_refs" if _SPOT_SCRIPT_NAME.fullmatch(label)
                else "non_spot_script_refs"]+=1
    summary["no_script_refs"]=not bool(refs)
    return summary


def cron_command_shape(body):
    # Shape ONLY: never return command text, flags or path arguments.
    s=body.lower()
    if any(t in s for t in (" -c ", " -lc ", "eval ", "$(", chr(96))):
        return "INLINE_SHELL_OR_DYNAMIC_UNRESOLVED"
    if any(t in s for t in (" && ", " || ", " | ", " ; ", "> ")):
        return "COMPOUND_SHELL_UNRESOLVED"
    if "flock" in s:
        return "LOCK_WRAPPED_UNRESOLVED"
    if "systemd-run" in s or "systemctl" in s:
        return "SYSTEMD_INDIRECTION_UNRESOLVED"
    if re.search(r"\bpython(?:[0-9.]+)?\s+-m\s+",s):
        return "PYTHON_MODULE_UNRESOLVED"
    if ".py" in s or ".sh" in s:
        return "RELATIVE_OR_WRAPPED_SCRIPT_UNRESOLVED"
    return "NON_SCRIPT_OR_UNKNOWN_COMMAND_UNRESOLVED"


def scoped_reference(path):
    if not any(path==r or r in path.parents for r in ROOTS):
        return {"result":"UNTRUSTED_OR_PRIVATE_WRAPPER","safe_basename":None}
    # Refuse to open arbitrary private/non-BOTTRADE files, even if they
    # are within a public source tree.
    if not re.fullmatch(
        r"(?:spot_v4_|run_spot_v4_)[A-Za-z0-9_-]+\.(?:py|sh)",path.name
    ):
        return {"result":"NON_SPOT_SOURCE_UNINSPECTED","safe_basename":None}
    st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>1_500_000:
        return {"result":"UNSAFE_WRAPPER_TYPE","safe_basename":None}
    # Reads ONLY public source scripts in approved app folders, never .env,
    # keyfiles, token, private JSON/state, or other non-source payload files.
    content=path.read_text(encoding="utf-8",errors="replace")
    refs=[d for d in ALL_SCOPE if d in content]
    return {"result":("POTENTIAL_SCOPE_INTERSECTION" if refs else "NO_LITERAL_SCOPE_MATCH_BUT_TRANSITIVE_UNPROVEN"),
            "safe_basename":path.name,"reference_count":len(refs)}

def main():
    if os.geteuid()!=0:
        print(json.dumps({"status":"BLOCKED_ROOT_REQUIRED","s8_cutover_authorized":False}))
        return 40
    if len(sys.argv)!=1:
        print(json.dumps({"status":"BLOCKED_ARGUMENTS","s8_cutover_authorized":False}))
        return 42
    counts=Counter(); candidates=[]
    try:
        for p in files():
            for body in cron_lines(p):
                counts["cron_job_entries"]+=1
                if body == SENSITIVE_SKIPPED:
                    counts["sensitive_cron_entries_not_inspected"]+=1
                    continue
                if counts["cron_job_entries"]>MAX_JOBS:
                    raise RuntimeError("TOO_MANY_CRON_JOBS")
                if any(x in body for x in ALL_SCOPE):
                    counts["direct_sensitive_references"]+=1
                found=source_script(body)
                # Literal candidates inside an opaque shell are NOT proof
                # the shell executed this script or that it wrote to state.
                indirect=[] if found is not None else literal_public_script_candidates(body)
                if found is None:
                    counts["opaque_or_non_script_entries"]+=1
                    counts["shape_"+cron_command_shape(body)]+=1
                    meta=cron_script_literal_summary(body)
                    for kind,value in meta.items():
                        if kind == "no_script_refs":
                            if value: counts["opaque_no_generic_script_ref"]+=1
                        else:
                            counts["opaque_"+kind]+=value
                    counts["opaque_with_public_script_literal" if indirect else
                           "opaque_no_public_script_literal"]+=1
                targets=[found] if found is not None else indirect
                for target in targets:
                    try:
                        result=scoped_reference(target)
                    except (OSError,RuntimeError):
                        result={"result":"SCRIPT_NOT_ACCESSIBLE","safe_basename":None}
                    tag=result["result"]
                    label=("LITERAL_CANDIDATE_"+tag if found is None else tag)
                    counts[label]+=1
                    if tag != "NO_LITERAL_SCOPE_MATCH_BUT_TRANSITIVE_UNPROVEN" or found is None:
                        candidates.append({
                            "category":label,
                            "basename":result.get("safe_basename"),
                            "literal_scope_reference_count":result.get("reference_count",0),
                            "proven_executed":False,
                            "proven_writer":False,
                        })
        out={
            "model":"S8_P012B_AFFECTED_ROOT_CRON_TRANSITIVE_MAP_READONLY_ONESHOT",
            "status":"PARTIAL_CRON_SOURCE_SCOPE_RECONCILIATION",
            "counts":dict(counts),
            "review_candidates":candidates[:60],
            "unknown_or_indirect_jobs_not_exonerated":True,
            "classification_never_proves_execution_or_write":True,
            "full_writer_graph_closed":False,
            "cron_indirection_resolved":False,
            "s8_cutover_authorized":False,
            "production_mutation":False,
        }
    except Exception as exc:
        out={"model":"S8_P012B_AFFECTED_ROOT_CRON_TRANSITIVE_MAP_READONLY_ONESHOT",
             "status":"BLOCKED_INCOMPLETE_OWNER_MAPPING","error_type":type(exc).__name__,
             "full_writer_graph_closed":False,"cron_indirection_resolved":False,
             "s8_cutover_authorized":False,"production_mutation":False}
    print(json.dumps(out,sort_keys=True))
    return 4

if __name__=="__main__":
    raise SystemExit(main())
