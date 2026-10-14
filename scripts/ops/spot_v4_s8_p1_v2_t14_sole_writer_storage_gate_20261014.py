#!/usr/bin/env python3
"""T14 read-only root-only V2 storage preflight. Inert; NOT a writer/signer.

A true single-writer broker requires a separate root-owned ledger. The
existing Stage owner/UID979 ledger cannot prove sole-writer exclusivity.
Checking restrictive storage is necessary, not sufficient: privileged writers,
pre-open file descriptors, mount replacement and actual root broker semantics
need independent review. No services, files, keys, or approvals created here.
"""
from __future__ import annotations

import os
from pathlib import Path
import stat
from typing import Any

STORE_ROOT = Path("/var/lib/bottrade-spot-s8/stage_v2_root_writer_v1")
LEDGER_NAME = "stage_episode_continuity_v2.jsonl"
LOCK_NAME = ".root_writer.lock"
MAX_LEDGER_BYTES = 8_000_000
ROOT_UID = 0
BS_UID = 979


class SoleWriterBoundaryRejected(ValueError):
    """Storage ownership cannot isolate the BS process from native V2 writes."""


def _directory_metadata(fd: int, *, expected_uid: int, private: bool) -> os.stat_result:
    st = os.fstat(fd)
    if (not stat.S_ISDIR(st.st_mode)
            or st.st_uid != expected_uid
            or st.st_mode & 0o022
            or (private and (st.st_mode & 0o777) != 0o700)):
        raise SoleWriterBoundaryRejected("NOT_TRUSTED_ROOT_DIRECTORY")
    return st


def _file_metadata(dirfd: int, name: str, *, expected_uid: int, max_bytes: int) -> os.stat_result:
    fd = -1
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC,
                     dir_fd=dirfd)
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode)
                or st.st_uid != expected_uid
                or (st.st_mode & 0o777) != 0o600
                or st.st_nlink != 1 or st.st_size > max_bytes):
            raise SoleWriterBoundaryRejected("BROKER_FILE_NOT_PRIVATE")
        return st
    except OSError as exc:
        raise SoleWriterBoundaryRejected("BROKER_FILE_MISSING_OR_SYMLINK") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def _audit_private_store_fd(dirfd: int, *, expected_uid: int) -> dict[str, Any]:
    """Fixture-testable inspect of a *trusted already-open* directory FD.

    Internal expected_uid is ONLY for synthetic permission fixtures.
    NEVER expose it on the real public root-only preflight.
    """
    if type(expected_uid) is not int or expected_uid < 0:
        raise SoleWriterBoundaryRejected("BAD_EXPECTED_UID")
    directory = _directory_metadata(dirfd, expected_uid=expected_uid, private=True)
    ledger = _file_metadata(dirfd, LEDGER_NAME, expected_uid=expected_uid,
                            max_bytes=MAX_LEDGER_BYTES)
    lock = _file_metadata(dirfd, LOCK_NAME, expected_uid=expected_uid, max_bytes=4096)
    if directory.st_dev != ledger.st_dev or directory.st_dev != lock.st_dev:
        raise SoleWriterBoundaryRejected("BROKER_FILES_DIFFERENT_DEVICE")
    return {
        "model": "SPOT_V4_P1_STAGE_V2_ROOT_STORAGE_PREFLIGHT_V1",
        "status": "ROOT_STORAGE_PREREQUISITE_ONLY",
        "ledger_device": ledger.st_dev,
        "ledger_inode": ledger.st_ino,
        "ledger_size": ledger.st_size,
        "broker_store_owner_uid": directory.st_uid,
        "broker_ledger_owner_uid": ledger.st_uid,
        "legacy_bs_uid": BS_UID,
        "root_signer_enabled": False,
        "run_provenance_verified": False,
        "exclusive_writer_proven": False,
        "receipt_append_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }


def require_root_only_store_preflight() -> dict[str, Any]:
    """Audit pinned future root broker storage path; NEVER trigger activation.

    The root-only preflight has no caller-supplied override for root or UID.
    It rejects the currently BS-owned native ledger by construction.
    """
    if os.geteuid() != ROOT_UID:
        raise SoleWriterBoundaryRejected("ROOT_SUPERVISOR_NOT_RUNNING")
    pieces = STORE_ROOT.parts
    if pieces[:1] != ("/",) or any(part in (".", "..", "") for part in pieces[1:]):
        raise SoleWriterBoundaryRejected("INVALID_ROOT_STORE_PATH")
    fd = -1
    try:
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        _directory_metadata(fd, expected_uid=ROOT_UID, private=False)
        for index, component in enumerate(pieces[1:], start=1):
            nextfd = os.open(component, os.O_RDONLY | os.O_DIRECTORY
                             | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = nextfd
            _directory_metadata(fd, expected_uid=ROOT_UID,
                                private=(index == len(pieces)-1))
        return _audit_private_store_fd(fd, expected_uid=ROOT_UID)
    except OSError as exc:
        raise SoleWriterBoundaryRejected("ROOT_STORE_UNAVAILABLE_OR_SYMLINK") from exc
    finally:
        if fd >= 0:
            os.close(fd)
