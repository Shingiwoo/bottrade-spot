#!/usr/bin/env python3
from __future__ import annotations

"""Fail closed when a material Spot change is missing required documentation.

This checker is intentionally repository-governance only. It does not import or
modify trading/runtime modules. It can be used locally or from GitHub Actions.
"""

import argparse
from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Iterable


VERSION = "SPOT_DOCUMENTATION_SYNC_CHECK_V1"

ALWAYS_DOCS = {"CHANGELOG.md"}

DOC_ONLY_PREFIXES = (
    "docs/",
    ".github/",
)
DOC_ONLY_FILES = {
    "README.md",
    "CHANGELOG.md",
    "RELEASE_MANIFEST.md",
}

CODE_SUFFIXES = {
    ".py",
    ".sh",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
}
CODE_PREFIXES = (
    "screener_v33/",
    "scripts/",
    "tests/",
)
CODE_FILES = {
    "coin_screener_v3_3.py",
    "VERSION",
    "requirements.txt",
    "requirements.lock.txt",
    ".env.example",
}


@dataclass(frozen=True)
class SyncDecision:
    material: bool
    required_docs: tuple[str, ...]
    reasons: tuple[str, ...]


def _is_material(path: str) -> bool:
    if path in DOC_ONLY_FILES or path.startswith(DOC_ONLY_PREFIXES):
        # Workflow/PR-template changes are documentation/governance unless they
        # also change scripts/tests elsewhere in the same diff.
        return False
    if path in CODE_FILES:
        return True
    if path.startswith(CODE_PREFIXES):
        return True
    return Path(path).suffix.lower() in CODE_SUFFIXES


def required_docs(changed_files: Iterable[str]) -> SyncDecision:
    changed = {str(item).strip() for item in changed_files if str(item).strip()}
    material_files = sorted(path for path in changed if _is_material(path))
    if not material_files:
        return SyncDecision(False, (), ("DOC_ONLY_CHANGE",))

    required = set(ALWAYS_DOCS)
    reasons: list[str] = ["MATERIAL_CODE_CONFIG_OR_TEST_CHANGE"]

    lower = {path: path.lower() for path in material_files}

    if any("telegram" in value or "presentation" in value for value in lower.values()):
        required.update({
            "README.md",
            "RELEASE_MANIFEST.md",
            "docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md",
        })
        reasons.append("TELEGRAM_OR_PRESENTATION_CHANGE")

    if any(
        path.startswith("screener_v33/spot_v4/")
        or "spot_v4" in value
        or "generation_rearm" in value
        for path, value in lower.items()
    ):
        required.update({
            "README.md",
            "RELEASE_MANIFEST.md",
            "docs/ARCHITECTURE.md",
            "docs/SPOT_V4_0_0_UPGRADE_PLAN.md",
        })
        reasons.append("V4_STRATEGY_OR_RUNTIME_CHANGE")

    if any(
        "cutover" in value
        or "prepare_spot" in value
        or "run_spot_v4" in value
        or "verify_spot_v4" in value
        for value in lower.values()
    ):
        required.update({
            "README.md",
            "RELEASE_MANIFEST.md",
            "docs/SPOT_V4_RC1_VERSIONED_PAPER_CUTOVER.md",
        })
        reasons.append("RUNTIME_CUTOVER_OR_OWNERSHIP_CHANGE")

    if any("storage" in value or "home_hygiene" in value for value in lower.values()):
        required.update({
            "README.md",
            "RELEASE_MANIFEST.md",
            "docs/SPOT_STORAGE_LAYOUT_V1.md",
        })
        reasons.append("STORAGE_POLICY_CHANGE")

    return SyncDecision(True, tuple(sorted(required)), tuple(reasons))


def _git_changed_files(base: str, head: str) -> list[str]:
    command = ["git", "diff", "--name-only", f"{base}...{head}"]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Check mandatory Spot documentation synchronization")
    parser.add_argument("--base", required=True, help="Base Git ref/SHA")
    parser.add_argument("--head", default="HEAD", help="Head Git ref/SHA")
    args = parser.parse_args()

    changed = _git_changed_files(args.base, args.head)
    decision = required_docs(changed)
    changed_set = set(changed)

    print(VERSION)
    print(f"BASE={args.base}")
    print(f"HEAD={args.head}")
    print(f"CHANGED_FILE_COUNT={len(changed)}")
    print(f"MATERIAL_CHANGE={'TRUE' if decision.material else 'FALSE'}")
    print("REASONS=" + ",".join(decision.reasons))

    if not decision.material:
        print("DOCUMENTATION_SYNC=PASS")
        return 0

    missing = [path for path in decision.required_docs if path not in changed_set]
    print("REQUIRED_DOCS=" + ",".join(decision.required_docs))
    print("MISSING_DOCS=" + ",".join(missing))
    if missing:
        print("DOCUMENTATION_SYNC=FAIL")
        return 2

    print("DOCUMENTATION_SYNC=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
