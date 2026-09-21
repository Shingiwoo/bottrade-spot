from __future__ import annotations

"""Stable short public IDs for BOTTRADE-SPOT presentation.

This registry is presentation-only. Canonical signal_id / generation identity
remain unchanged and authoritative for research, audit, BS->BE handoff and
runtime state.

Public IDs are monotonically allocated as BS#NNNNNN and never reused.
"""

from copy import deepcopy
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_PUBLIC_SIGNAL_ID_V1"
SCHEMA_VERSION = "1.0.0"
PREFIX = "BS#"
INITIAL_SEQUENCE = 400001


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deepcopy(default)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(dict(payload), handle, ensure_ascii=False, sort_keys=True, indent=2, default=str)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def is_short_public_id(value: Any) -> bool:
    text = str(value or "")
    if not text.startswith(PREFIX):
        return False
    suffix = text[len(PREFIX):]
    return suffix.isdigit() and len(suffix) >= 6


class PublicSignalIdStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock_path = self.path.with_suffix(self.path.suffix + ".lock")

    def _blank(self) -> dict[str, Any]:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "prefix": PREFIX,
            "initial_sequence": INITIAL_SEQUENCE,
            "next_sequence": INITIAL_SEQUENCE,
            "assignments": {},
        }

    def _state(self) -> dict[str, Any]:
        raw = _load_json(self.path, self._blank())
        if not isinstance(raw, Mapping):
            return self._blank()
        state = dict(raw)
        assignments = state.get("assignments")
        state["assignments"] = (
            {str(k): dict(v) for k, v in assignments.items() if isinstance(v, Mapping)}
            if isinstance(assignments, Mapping)
            else {}
        )
        try:
            next_sequence = int(state.get("next_sequence") or INITIAL_SEQUENCE)
        except (TypeError, ValueError):
            next_sequence = INITIAL_SEQUENCE
        state["next_sequence"] = max(INITIAL_SEQUENCE, next_sequence)
        state["model"] = MODEL
        state["schema_version"] = SCHEMA_VERSION
        state["prefix"] = PREFIX
        state["initial_sequence"] = INITIAL_SEQUENCE
        return state

    def _lock(self):
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = self.lock_path.open("a+", encoding="utf-8")
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        return handle

    @staticmethod
    def _row(
        *,
        public_signal_id: str,
        signal_id: str,
        assigned_at: Any,
        symbol: Any,
        strategy_id: Any,
    ) -> dict[str, Any]:
        return {
            "public_signal_id": str(public_signal_id),
            "signal_id": str(signal_id),
            "assigned_at": str(assigned_at or _iso_now()),
            "symbol": str(symbol or "").upper() or None,
            "strategy_id": str(strategy_id or "") or None,
        }

    def get(self, signal_id: str) -> str | None:
        row = self._state()["assignments"].get(str(signal_id))
        if not isinstance(row, Mapping):
            return None
        value = str(row.get("public_signal_id") or "")
        return value if is_short_public_id(value) else None

    def public_mapping(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for signal_id, row in self._state()["assignments"].items():
            value = str(row.get("public_signal_id") or "")
            if is_short_public_id(value):
                result[str(signal_id)] = value
        return result

    def resolve(self, public_signal_id: str) -> str | None:
        wanted = str(public_signal_id or "")
        for signal_id, row in self._state()["assignments"].items():
            if str(row.get("public_signal_id") or "") == wanted:
                return str(signal_id)
        return None

    def ensure(
        self,
        signal_id: str,
        *,
        assigned_at: Any = None,
        symbol: Any = None,
        strategy_id: Any = None,
    ) -> str:
        canonical = str(signal_id or "")
        if not canonical:
            raise ValueError("PUBLIC_SIGNAL_ID_CANONICAL_SIGNAL_ID_MISSING")
        lock = self._lock()
        try:
            state = self._state()
            assignments = state["assignments"]
            existing = assignments.get(canonical)
            if isinstance(existing, Mapping):
                value = str(existing.get("public_signal_id") or "")
                if not is_short_public_id(value):
                    raise RuntimeError("PUBLIC_SIGNAL_ID_EXISTING_ASSIGNMENT_INVALID")
                return value

            used = {
                str(row.get("public_signal_id") or "")
                for row in assignments.values()
                if isinstance(row, Mapping)
            }
            seq = int(state.get("next_sequence") or INITIAL_SEQUENCE)
            while True:
                public_id = f"{PREFIX}{seq:06d}"
                if public_id not in used:
                    break
                seq += 1

            assignments[canonical] = self._row(
                public_signal_id=public_id,
                signal_id=canonical,
                assigned_at=assigned_at,
                symbol=symbol,
                strategy_id=strategy_id,
            )
            state["next_sequence"] = seq + 1
            state["updated_at"] = _iso_now()
            _atomic_json(self.path, state)
            return public_id
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            lock.close()

    def bootstrap(self, rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        normalized = []
        for row in rows:
            signal_id = str(row.get("signal_id") or "")
            if not signal_id:
                continue
            normalized.append(
                {
                    "signal_id": signal_id,
                    "decision_at": str(row.get("decision_at") or ""),
                    "symbol": row.get("symbol"),
                    "strategy_id": row.get("strategy_id"),
                }
            )
        normalized.sort(key=lambda row: (row["decision_at"], row["signal_id"]))

        lock = self._lock()
        created = 0
        try:
            state = self._state()
            assignments = state["assignments"]
            used = {
                str(row.get("public_signal_id") or "")
                for row in assignments.values()
                if isinstance(row, Mapping)
            }
            seq = int(state.get("next_sequence") or INITIAL_SEQUENCE)
            for row in normalized:
                signal_id = row["signal_id"]
                if signal_id in assignments:
                    continue
                while True:
                    public_id = f"{PREFIX}{seq:06d}"
                    if public_id not in used:
                        break
                    seq += 1
                assignments[signal_id] = self._row(
                    public_signal_id=public_id,
                    signal_id=signal_id,
                    assigned_at=row["decision_at"] or _iso_now(),
                    symbol=row.get("symbol"),
                    strategy_id=row.get("strategy_id"),
                )
                used.add(public_id)
                seq += 1
                created += 1
            state["next_sequence"] = seq
            state["updated_at"] = _iso_now()
            state["bootstrap_count"] = int(state.get("bootstrap_count") or 0) + created
            _atomic_json(self.path, state)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            lock.close()

        mapping = self.public_mapping()
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "created": created,
            "total_assignments": len(mapping),
            "next_sequence": self._state()["next_sequence"],
        }


__all__ = [
    "INITIAL_SEQUENCE",
    "MODEL",
    "PREFIX",
    "PublicSignalIdStore",
    "SCHEMA_VERSION",
    "is_short_public_id",
]
