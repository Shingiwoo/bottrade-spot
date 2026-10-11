"""S8 P0.12A: pure synthetic writer-drain/snapshot transaction model.

NO filesystem, process, timer, credential, network, or exchange effects.
This module is deliberately NOT an operator executable or a cutover gate.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Mapping

PHASES = (
    "baseline", "pause_reviewed_schedulers", "natural_drain",
    "quiescence_attestation", "snapshot", "hash_manifest",
    "isolated_restore", "restore_verification",
    "restore_original_schedulers", "post_resume_audit",
)
CORE_DOMAINS = frozenset({
    "unified_opportunity", "market_context", "canonical_generation",
    "canonical_ready_plan", "signal_dev_objects", "signal_dev_triggers",
    "signal_dev_trigger_evaluation", "signal_dev_events",
    "signal_dev_telegram_messages", "signal_dev_public_ids",
    "signal_dev_telegram_route", "paper_ledger",
    "sonar_state_and_journals", "protected_micro_latest",
    "protected_micro_state",
})
CONDITIONAL_DOMAINS = frozenset({
    "legacy_migration_telegram", "legacy_paper_telegram",
    "s8_generation_request", "other_live_state",
})
SHA = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Writer:
    name: str
    source_sha256: str
    scheduler: str
    principal: str
    covers: frozenset[str]
    verified: bool
    can_drain: bool
    scope_closed: bool


@dataclass(frozen=True)
class Artifact:
    domain: str
    path: str  # relative archive path, never a production absolute path
    sha256: str
    epoch: str
    size: int
    link_count: int = 1
    regular_file: bool = True


def safe_manifest(files: tuple[Artifact, ...], required: frozenset[str], epoch: str) -> tuple[str, ...]:
    """Validate a hypothetical isolated backup manifest without reading files."""
    errors: list[str] = []
    covered = set()
    seen = set()
    if not epoch:
        errors.append("MISSING_EPOCH")
    for f in files:
        p = PurePosixPath(f.path)
        if (not f.path or f.path.startswith("/") or
                any(x in (".", "..") for x in f.path.split("/")) or
                f.path in seen or str(p) != f.path):
            errors.append("UNSAFE_OR_DUPLICATE_PATH")
        seen.add(f.path)
        if not f.regular_file or f.link_count != 1 or f.size < 0:
            errors.append("UNSAFE_FILE_TYPE_OR_LINK")
        if not SHA.fullmatch(f.sha256):
            errors.append("BAD_FILE_HASH")
        if f.epoch != epoch:
            errors.append("CROSS_EPOCH")
        covered.add(f.domain)
    if not required.issubset(covered):
        errors.append("MISSING_REQUIRED_DOMAINS:" + ",".join(sorted(required-covered)))
    return tuple(sorted(set(errors)))


def owner_coverage(writers: tuple[Writer, ...], required: frozenset[str]) -> tuple[str, ...]:
    errors = []
    owned = set()
    if not writers:
        errors.append("NO_WRITERS")
    for w in writers:
        if not (w.verified and w.can_drain and w.scope_closed and
                w.scheduler and w.principal and SHA.fullmatch(w.source_sha256)):
            errors.append("UNVERIFIED_WRITER:" + w.name)
        else:
            owned.update(w.covers)
    if not required.issubset(owned):
        errors.append("UNOWNED_DOMAINS:" + ",".join(sorted(required-owned)))
    return tuple(sorted(set(errors)))


def capacity_errors(*, active_bytes: int, temp_bytes: int,
                    free_bytes: int, growth_reserve: int, reserve: int,
                    copy_count: int = 2) -> tuple[str, ...]:
    """Two-copy budget; caller must prove physical destination is trusted and separate."""
    if min(active_bytes, temp_bytes, free_bytes, growth_reserve, reserve) < 0 or copy_count < 2:
        return ("INVALID_CAPACITY_INPUT",)
    need = (active_bytes + temp_bytes + growth_reserve) * copy_count + reserve
    return () if free_bytes >= need else ("INSUFFICIENT_CAPACITY",)


@dataclass(frozen=True)
class Trial:
    """All flags describe TEST FIXTURES ONLY, never actual production assertions."""
    git_sha: str
    timer_before: Mapping[str, bool]
    writers: tuple[Writer, ...]
    artifacts: tuple[Artifact, ...]
    epoch: str
    quiescent: bool
    cron_wrappers_closed: bool
    destination_independent: bool
    restore_from_real_copy: bool
    external_emissions_reconciled: bool
    required: frozenset[str] = CORE_DOMAINS


def simulate(t: Trial, *, fail_at: str | None = None) -> dict:
    """Pure in-memory state machine. All outcomes remain production NO-GO."""
    failures = list(owner_coverage(t.writers, t.required))
    failures += list(safe_manifest(t.artifacts, t.required, t.epoch))
    if not SHA.fullmatch(t.git_sha):
        failures.append("SOURCE_SHA_NOT_PINNED")
    if not t.timer_before:
        failures.append("NO_TIMER_BASELINE")
    if not t.cron_wrappers_closed:
        failures.append("SCHEDULER_WRAPPER_GAP")
    if not t.quiescent:
        failures.append("WRITERS_STILL_ACTIVE")
    if not t.destination_independent:
        failures.append("BACKUP_NOT_INDEPENDENT")
    if not t.restore_from_real_copy:
        failures.append("REAL_RESTORE_NOT_PROVEN")
    if not t.external_emissions_reconciled:
        failures.append("EXTERNAL_EMISSION_RECONCILIATION_MISSING")
    if failures:
        return {
            "verdict": "SYNTHETIC_BLOCKED", "reasons": sorted(set(failures)),
            "timer_states_restored": True, "no_concurrent_writer": False,
            "ledger_rewind_allowed": False, "production_authorized": False,
            "executed_phases": [],
        }
    if fail_at is not None and fail_at not in PHASES:
        raise ValueError("UNKNOWN_FAILPOINT")
    visited = []
    for phase in PHASES:
        visited.append(phase)
        if phase == fail_at:
            return {
                "verdict": "SYNTHETIC_ABORT", "reasons": [phase + "_FAILED"],
                "timer_states_restored": True, "no_concurrent_writer": True,
                "ledger_rewind_allowed": False, "production_authorized": False,
                "executed_phases": visited,
            }
    return {
        "verdict": "SYNTHETIC_PASS_ONLY",
        "reasons": [],
        "timer_states_restored": True, "no_concurrent_writer": True,
        "ledger_rewind_allowed": False, "production_authorized": False,
        "executed_phases": visited,
    }


if __name__ == "__main__":
    print("NO_GO_SYNTHETIC_ONLY_NOT_AN_OPERATOR_CONTROLLER")
    raise SystemExit(4)
