#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(detail or f"git {' '.join(args)} failed")
    return proc.stdout.strip()


def fail(code: str) -> int:
    print(code)
    return 80


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--current-ref", default="origin/main")
    parser.add_argument("--scope-tree", action="append", default=[])
    parser.add_argument("--required-path", action="append", default=[])
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    sha = args.sha.strip()

    try:
        git(repo, "cat-file", "-e", f"{sha}^{{commit}}")
        current = git(repo, "rev-parse", args.current_ref)
    except RuntimeError:
        return fail("SOURCE_PROVENANCE_GIT_LOOKUP_FAIL")

    if current == sha:
        print("SOURCE_MAIN_RELATION=EXACT_CURRENT_MAIN")
        print(f"CURRENT_MAIN_SHA={current}")
        return 0

    ancestor = subprocess.run(
        ["git", "-C", str(repo), "merge-base", "--is-ancestor", sha, current],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if ancestor.returncode != 0:
        return fail("SOURCE_SHA_NOT_ANCESTOR_OF_CURRENT_MAIN")

    for tree in args.scope_tree:
        try:
            source_tree = git(repo, "rev-parse", f"{sha}:{tree}")
            current_tree = git(repo, "rev-parse", f"{current}:{tree}")
        except RuntimeError:
            return fail(f"SOURCE_SCOPE_TREE_LOOKUP_FAIL:{tree}")
        if source_tree != current_tree:
            print(f"SOURCE_SCOPE_TREE_CHANGED:{tree}")
            print(f"SOURCE_SCOPE_TREE_SHA={source_tree}")
            print(f"CURRENT_SCOPE_TREE_SHA={current_tree}")
            return 80

    for path in args.required_path:
        try:
            source_blob = git(repo, "rev-parse", f"{sha}:{path}")
            current_blob = git(repo, "rev-parse", f"{current}:{path}")
        except RuntimeError:
            return fail(f"SOURCE_REQUIRED_PATH_LOOKUP_FAIL:{path}")
        if source_blob != current_blob:
            print(f"SOURCE_REQUIRED_PATH_CHANGED:{path}")
            print(f"SOURCE_REQUIRED_PATH_BLOB={source_blob}")
            print(f"CURRENT_REQUIRED_PATH_BLOB={current_blob}")
            return 80

    print("SOURCE_MAIN_RELATION=ANCESTOR_DEPLOY_SCOPE_IDENTICAL")
    print(f"CURRENT_MAIN_SHA={current}")
    print(f"DEPLOY_SHA={sha}")
    for tree in args.scope_tree:
        print(f"DEPLOY_SCOPE_TREE_IDENTICAL={tree}")
    for path in args.required_path:
        print(f"DEPLOY_REQUIRED_PATH_IDENTICAL={path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
