"""S8R-4K: passive candidate Python module origin audit (never imports target).

PathFinder.find_spec with explicit candidate search paths inspects path lookup
without executing the inspected package. Neither module origin nor a clean
search path proves interpreter, dependencies, ACLs or order safety.
"""
from __future__ import annotations
import importlib.machinery
from pathlib import Path
from typing import Mapping, Sequence

MODULES = ("screener_v33", "screener_v33.client")

def inspect(code_root: Path, mutable_root: Path, search_paths: Sequence[str],
            cached: Mapping[str, str] | None = None) -> dict:
    code_root, mutable_root = Path(code_root), Path(mutable_root)
    blockers = []
    if not code_root.is_absolute() or not mutable_root.is_absolute():
        blockers.append("ROOT_NOT_ABSOLUTE")
    if code_root.resolve(strict=False).is_relative_to(mutable_root.resolve(strict=False)):
        blockers.append("RELEASE_ALIASES_MUTABLE_ROOT")
    for entry in search_paths:
        p = Path(entry) if isinstance(entry, str) and entry else None
        if p is None or not p.is_absolute():
            blockers.append("EMPTY_OR_RELATIVE_SEARCH_ENTRY")
        elif p.resolve(strict=False).is_relative_to(mutable_root.resolve(strict=False)):
            blockers.append("MUTABLE_RUNTIME_IN_PYTHON_SEARCH_PATH")
        elif p.resolve(strict=False) != code_root.resolve(strict=False):
            blockers.append("ADDITIONAL_IMPORT_ROOT_NOT_ATTESTED")
    origins = {}
    try:
        package = importlib.machinery.PathFinder.find_spec(
            "screener_v33", list(search_paths)
        )
        origins["screener_v33"] = package.origin if package else None
        locations = package.submodule_search_locations if package else None
        client = (importlib.machinery.PathFinder.find_spec(
            "screener_v33.client", locations
        ) if locations else None)
        origins["screener_v33.client"] = client.origin if client else None
    except (ImportError, ValueError, TypeError, OSError):
        origins = {name: None for name in MODULES}
        blockers.append("SPEC_RESOLUTION_UNVERIFIED")
    for module, origin in origins.items():
        if not origin:
            blockers.append("MODULE_ORIGIN_UNAVAILABLE:" + module)
            continue
        p = Path(origin)
        if not p.resolve(strict=False).is_relative_to(code_root.resolve(strict=False)):
            blockers.append("MODULE_ORIGIN_OUTSIDE_RELEASE:" + module)
        if any(x.is_symlink() for x in (p, *p.parents)):
            blockers.append("MODULE_ORIGIN_SYMLINK:" + module)
    for module, origin in (cached or {}).items():
        p = Path(origin) if isinstance(origin, str) else None
        if not p or not p.resolve(strict=False).is_relative_to(code_root.resolve(strict=False)):
            blockers.append("PRELOADED_MODULE_OUTSIDE_RELEASE:" + module)
    return {
        "model": "SPOT_V4_S8_CANDIDATE_IMPORT_ORIGIN_PROBE_V1",
        "module_origins": origins,
        "blockers": sorted(set(blockers)),
        "package_spec_resolved": all(origins.get(x) for x in MODULES),
        "interpreter_and_site_packages_attested": False,
        "acl_and_import_hooks_attested": False,
        "release_installed": False,
        "deployment_authorized": False,
        "verdict": "CANDIDATE_IMPORT_ORIGIN_EVIDENCE_ONLY_NO_DEPLOY",
        "mutates_runtime": False,
        "imports_target_package": False,
    }
