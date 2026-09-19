#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Iterable

VERSION = "SPOT_DOCUMENTATION_SYNC_CHECK_V2"

DOC_ONLY_PREFIXES = ("docs/", ".github/", "ops/governance/")
DOC_ONLY_FILES = {
    "README.md","CHANGELOG.md","RELEASE_MANIFEST.md",
    "scripts/check_documentation_sync_v1.py",
}

@dataclass(frozen=True)
class SyncDecision:
    material: bool
    required_docs: tuple[str, ...]
    reasons: tuple[str, ...]

def _is_material(path: str) -> bool:
    if path in DOC_ONLY_FILES or path.startswith(DOC_ONLY_PREFIXES):
        return False
    return True

def required_docs(changed_files: Iterable[str]) -> SyncDecision:
    changed={str(x).strip() for x in changed_files if str(x).strip()}
    material=sorted(p for p in changed if _is_material(p))
    if not material:
        return SyncDecision(False,(),("DOC_OR_GOVERNANCE_ONLY_CHANGE",))

    required={"CHANGELOG.md"}
    reasons=["MATERIAL_REPOSITORY_CHANGE"]

    lower=[p.lower() for p in material]
    if any("cutover" in p or "deploy" in p or "runtime" in p for p in lower):
        required.add("RELEASE_MANIFEST.md")
        reasons.append("RUNTIME_OR_DEPLOYMENT_CHANGE")
    if any("telegram" in p or "presentation" in p for p in lower):
        required.add("docs/canonical/sectors/TELEGRAM.md")
        reasons.append("TELEGRAM_OR_PRESENTATION_CHANGE")

    return SyncDecision(True,tuple(sorted(required)),tuple(reasons))

def _git_changed_files(base: str, head: str) -> list[str]:
    r=subprocess.run(["git","diff","--name-only",f"{base}...{head}"],
                     check=True,capture_output=True,text=True)
    return [x.strip() for x in r.stdout.splitlines() if x.strip()]

def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument("--base",required=True)
    p.add_argument("--head",default="HEAD")
    a=p.parse_args()

    changed=_git_changed_files(a.base,a.head)
    decision=required_docs(changed)
    changed_set=set(changed)

    print(VERSION)
    print(f"BASE={a.base}")
    print(f"HEAD={a.head}")
    print(f"CHANGED_FILE_COUNT={len(changed)}")
    print(f"MATERIAL_CHANGE={'TRUE' if decision.material else 'FALSE'}")
    print("REASONS="+",".join(decision.reasons))

    if not decision.material:
        print("DOCUMENTATION_SYNC=PASS")
        return 0

    missing=[p for p in decision.required_docs if p not in changed_set]
    print("REQUIRED_DOCS="+",".join(decision.required_docs))
    print("MISSING_DOCS="+",".join(missing))
    if missing:
        print("DOCUMENTATION_SYNC=FAIL")
        return 2
    print("DOCUMENTATION_SYNC=PASS")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
