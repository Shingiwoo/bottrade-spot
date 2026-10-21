"""Read-only PEP 508 wheel dependency graph gate for WATCH v1.1.

Runs *after* the strict 18-wheel binary attestation and source-only installer
plan. Parses wheel METADATA only; never imports wheel code, installs anything,
executes pip, or authorizes a live release.
"""
from __future__ import annotations

import argparse
from collections import deque
from datetime import datetime, timezone
from email.parser import Parser
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from zipfile import ZipFile

import packaging
from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version

from spot_v4_l0_s8_watch_local_wheel_artifact_gate_v1 import audit as attest_wheel_binary
from spot_v4_l0_s8_watch_wheel_lock_reuse_gate_v1 import read_regular

EXPECTED_WHEEL_COUNT = 18
EXPECTED_RECORD_HASH_MIN = 4000
TARGET_PYTHON = "3.14.4"
TARGET_MACHINE = "x86_64"
TARGET_SYS_PLATFORM = "linux"
BLOCK_UNPINNED_MARKER_FIELDS = ("platform_release", "platform_version")
HEX = re.compile(r"[0-9a-f]{64}\Z")


def target_environment() -> dict[str, str]:
    environment = default_environment()
    environment.update({
        "implementation_name": "cpython",
        "implementation_version": TARGET_PYTHON,
        "os_name": "posix",
        "platform_machine": TARGET_MACHINE,
        "platform_python_implementation": "CPython",
        "platform_system": "Linux",
        "python_full_version": TARGET_PYTHON,
        "python_version": "3.14",
        "sys_platform": TARGET_SYS_PLATFORM,
        "extra": "",
    })
    return environment


def _metadata(raw: bytes, *, filename: str) -> dict:
    try:
        meta = Parser().parsestr(raw.decode("utf-8"), headersonly=True)
        name = meta.get("Name")
        version = meta.get("Version")
        if not name or not version:
            raise ValueError("WHEEL_REQUIRED_METADATA_MISSING")
        canonical = canonicalize_name(name)
        if not canonical or canonical.startswith("-"):
            raise ValueError("WHEEL_PACKAGE_NAME_INVALID")
        Version(version)
        py = meta.get("Requires-Python")
        python_constraint = str(SpecifierSet(py)) if py else ""
        provides = [canonicalize_name(x) for x in meta.get_all("Provides-Extra", [])]
        if len(provides) != len(set(provides)):
            raise ValueError("WHEEL_DUPLICATE_EXTRA")
        requirement_texts = meta.get_all("Requires-Dist", [])
        parsed = []
        for req_text in requirement_texts:
            req = Requirement(req_text)
            if req.url is not None:
                raise ValueError("WHEEL_DIRECT_URL_DEPENDENCY_FORBIDDEN")
            if req.marker and any(
                re.search(r"\b" + field + r"\b", str(req.marker))
                for field in BLOCK_UNPINNED_MARKER_FIELDS
            ):
                raise ValueError("UNPINNED_HOST_PLATFORM_MARKER")
            parsed.append(req)
        return {
            "name": canonical,
            "version": version,
            "requires_python": python_constraint,
            "provides_extras": sorted(provides),
            "requirements": parsed,
            "metadata_declared_dependency_count": len(parsed),
            "filename": filename,
        }
    except (UnicodeError, ValueError, TypeError) as exc:
        raise ValueError("UNSAFE_OR_INVALID_WHEEL_METADATA") from exc


def resolve_graph(
    packages: dict[str, dict],
    *, initial_extras: dict[str, set[str]] | None = None,
) -> dict:
    """Fail closed if any active PEP 508 dependency/version/extra is unresolved."""
    if len(packages) != EXPECTED_WHEEL_COUNT:
        raise ValueError("WHEEL_METADATA_SET_NOT_18")
    env = target_environment()
    initial_extras = initial_extras or {}
    for key, extras in initial_extras.items():
        if key not in packages:
            raise ValueError("EXTRA_REQUESTED_FOR_ABSENT_PACKAGE")
        if extras - set(packages[key]["provides_extras"]):
            raise ValueError("UNDECLARED_TOP_LEVEL_EXTRA")
    for name, item in packages.items():
        if name != item["name"]:
            raise ValueError("NONCANONICAL_PACKAGE_INDEX")
        if item["requires_python"] and not SpecifierSet(
            item["requires_python"]
        ).contains(TARGET_PYTHON, prereleases=False):
            raise ValueError("REQUIRES_PYTHON_INCOMPATIBLE")
    # Default install includes all 18 hash-pinned base distributions; requested
    # extras are explicitly identified and propagated to their provider.
    queue = deque((name, "") for name in sorted(packages))
    for name, extras in sorted(initial_extras.items()):
        queue.extend((name, extra) for extra in sorted(extras))
    visited: set[tuple[str, str]] = set()
    edges: dict[tuple[str, str, str, str], dict] = {}
    total_declarations = sum(
        item["metadata_declared_dependency_count"]
        for item in packages.values()
    )
    inactive: set[tuple[str, str, str]] = set()
    activated_extras = set()
    while queue:
        name, extra = queue.popleft()
        if (name, extra) in visited:
            continue
        if len(visited) > 1000:
            raise ValueError("UNBOUNDED_EXTRA_DEPENDENCY_EXPANSION")
        item = packages[name]
        if extra and extra not in item["provides_extras"]:
            raise ValueError("REQUIRED_EXTRA_NOT_PROVIDED")
        visited.add((name, extra))
        ctx = dict(env, extra=extra)
        for req in item["requirements"]:
            try:
                enabled = req.marker is None or req.marker.evaluate(
                    environment=ctx, context="metadata"
                )
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError("UNRESOLVED_WHEEL_MARKER") from exc
            dest = canonicalize_name(req.name)
            if not enabled:
                inactive.add((name, extra, str(req)))
                continue
            if dest not in packages:
                raise ValueError(f"REQUIRED_PACKAGE_ABSENT:{name}->{dest}")
            got = packages[dest]
            if req.specifier and not req.specifier.contains(
                got["version"], prereleases=False
            ):
                raise ValueError(f"REQUIRED_VERSION_UNSATISFIED:{name}->{dest}")
            expanded = sorted(canonicalize_name(x) for x in req.extras)
            if set(expanded) - set(got["provides_extras"]):
                raise ValueError(f"UNSATISFIED_TRANSITIVE_EXTRA:{name}->{dest}")
            edge_key = (name, dest, str(req.specifier), str(req.marker or ""))
            edges[edge_key] = {
                "source": name,
                "target": dest,
                "version_specifier": str(req.specifier),
                "declared_marker": str(req.marker or ""),
                "target_version": got["version"],
                "requested_target_extras": expanded,
            }
            for requested in expanded:
                activated_extras.add(f"{dest}[{requested}]")
                queue.append((dest, requested))
    return {
        "wheel_count": len(packages),
        "metadata_requires_dist_declarations": total_declarations,
        "active_resolved_edge_count": len(edges),
        "inactive_marker_evaluations": len(inactive),
        "active_edges": sorted(edges.values(), key=lambda x: (
            x["source"], x["target"], x["version_specifier"]
        )),
        "requested_optional_extras": sorted(activated_extras),
        "missing_required_packages": [],
        "version_conflicts": [],
        "target": {
            "python_full_version": TARGET_PYTHON,
            "sys_platform": TARGET_SYS_PLATFORM,
            "platform_machine": TARGET_MACHINE,
            "implementation": "CPython",
            "initial_extras": {
                key: sorted(val) for key, val in sorted(initial_extras.items())
            },
        },
        "packaging_parser_version": packaging.__version__,
        "marker_extras_not_enabled": True,
    }


def audit(
    *, installer: Path, installer_sha: str,
    original_lock: Path, original_lock_sha: str,
    overlay_manifest: Path, wheels: Path,
    install_plan: Path, expected_plan_sha: str,
    hash_requirements: Path, expected_hash_requirements_sha: str,
) -> dict:
    report = {
        "model": "SPOT_V4_L0_S8_WATCH_V11_WHEEL_METADATA_DEPENDENCY_GRAPH_V1",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "result": "HOLD_PEP508_WHEEL_DEPENDENCY_GRAPH_UNVERIFIED",
        "read_only": True, "pip_executed": False,
        "installed": False, "venv_created": False,
        "trading_effect": "NONE", "production_modified": False,
        "release_approved": False, "deployment_authorized": False,
    }
    try:
        if (not HEX.fullmatch(expected_plan_sha)
            or not HEX.fullmatch(expected_hash_requirements_sha)):
            raise ValueError("EXPLICIT_PLAN_AND_REQUIREMENTS_DIGEST_REQUIRED")
        plan_bytes = read_regular(install_plan, 200_000)
        hashes = read_regular(hash_requirements, 50_000)
        if (hashlib.sha256(plan_bytes).hexdigest() != expected_plan_sha or
            hashlib.sha256(hashes).hexdigest() != expected_hash_requirements_sha):
            raise ValueError("SOURCE_ONLY_INSTALL_PLAN_BYTES_CHANGED")
        plan = json.loads(plan_bytes)
        if (plan.get("status") != "PASS_OFFLINE_INSTALLER_PLAN_ONLY_NO_EXECUTABLE_RELEASE"
            or plan.get("deployment_authorized") is not False
            or plan.get("pip_executed") is not False
            or plan.get("venv_created") is not False
            or plan.get("wheel_hash_requirements_sha256") != expected_hash_requirements_sha
            or plan.get("wheel_file_count") != EXPECTED_WHEEL_COUNT):
            raise ValueError("INERT_PLAN_SCOPE_OR_IDENTITY_INVALID")
        binary = attest_wheel_binary(
            installer=installer, installer_sha=installer_sha,
            old_lock=original_lock, old_lock_sha=original_lock_sha,
            overlay_manifest=overlay_manifest, wheels=wheels,
        )
        if (binary.get("result") != "PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY"
            or binary.get("wheel_files_sha_verified") != EXPECTED_WHEEL_COUNT
            or binary.get("internal_record_hashes_verified", 0)
               < EXPECTED_RECORD_HASH_MIN
            or binary.get("release_approved") is not False):
            raise ValueError("REAL_WHEEL_BYTE_ATTESTATION_FAILED")
        if plan.get("wheel_sha256_by_filename") != {
            x["filename"]: x["sha256"] for x in binary["wheel_files"]
        }:
            raise ValueError("INSTALL_PLAN_WHEEL_SET_DIFFERENT")
        names_in_lock = {
            line.split("==", 1)[0].strip().lower().replace("_", "-")
            for line in hashes.decode("utf-8").splitlines() if line.strip()
        }
        verified_names = {x["package"] for x in binary["wheel_files"]}
        if names_in_lock != verified_names or len(names_in_lock) != 18:
            raise ValueError("INSTALL_PLAN_REQUIRES_WHEEL_SET_MISMATCH")

        packages = {}
        for checked in binary["wheel_files"]:
            path = wheels / checked["filename"]
            with ZipFile(path) as archive:
                m = [x for x in archive.namelist() if x.endswith(".dist-info/METADATA")]
                if len(m) != 1:
                    raise ValueError("METADATA_COUNT_DIFFERENT_FROM_BINARY_AUDIT")
                item = _metadata(archive.read(m[0]), filename=checked["filename"])
            if item["name"] in packages or item["name"] != checked["package"]:
                raise ValueError("WHEEL_PACKAGE_INDEX_IDENTITY_MISMATCH")
            if item["version"] != checked["version"]:
                raise ValueError("WHEEL_PACKAGE_INDEX_VERSION_MISMATCH")
            packages[item["name"]] = item
        graph = resolve_graph(packages)
        report.update(graph)
        report["source_only_install_plan_sha256"] = expected_plan_sha
        report["reviewed_hash_requirements_sha256"] = expected_hash_requirements_sha
        report["real_archive_sha_count"] = binary["wheel_files_sha_verified"]
        report["real_archive_record_hashes"] = binary["internal_record_hashes_verified"]
        report["result"] = "PASS_18_WHEEL_DEFAULT_PEP508_GRAPH_REVIEW_ONLY"
    except (OSError, ValueError, TypeError, KeyError, UnicodeError,
            json.JSONDecodeError, RuntimeError, ImportError) as exc:
        report["result"] = "HOLD_WHEEL_PEP508_GRAPH_INTEGRITY_OR_CONSTRAINTS"
        report["error_class"] = type(exc).__name__
        # No environment secrets, source script or wheel paths exposed on failure.
    return report


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for key in (
        "installer", "installer-sha", "original-lock", "original-lock-sha",
        "overlay-manifest", "wheels", "install-plan", "expected-plan-sha",
        "hash-requirements", "expected-hash-requirements-sha", "output"
    ):
        p.add_argument("--" + key, required=True)
    a = p.parse_args()
    report = audit(
        installer=Path(a.installer), installer_sha=a.installer_sha,
        original_lock=Path(a.original_lock),
        original_lock_sha=a.original_lock_sha,
        overlay_manifest=Path(a.overlay_manifest),
        wheels=Path(a.wheels), install_plan=Path(a.install_plan),
        expected_plan_sha=a.expected_plan_sha,
        hash_requirements=Path(a.hash_requirements),
        expected_hash_requirements_sha=a.expected_hash_requirements_sha
    )
    out = Path(a.output)
    if out.is_symlink() or not out.parent.is_dir():
        p.error("PROTECTED_EXISTING_AUDIT_DIRECTORY_REQUIRED")
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    print(json.dumps({
        "result": report["result"],
        "wheel_count": report.get("wheel_count"),
        "active_dependencies": report.get("active_resolved_edge_count"),
        "release_approved": False,
    }))
    return 0 if report["result"] == "PASS_18_WHEEL_DEFAULT_PEP508_GRAPH_REVIEW_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
