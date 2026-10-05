from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import re
import tempfile
import uuid
from typing import Any, Mapping

MODEL = "SPOT_V4_FOCUSED_POSITION_REGISTRY_V1"
SCHEMA_VERSION = "1.0.0"
POSITION_TYPES = {"WATCH_ONLY", "ACTIVE_MANUAL_POSITION"}
POSITION_STATUSES = {"ACTIVE", "STOPPED"}
MODES = {"SCALP", "HOLD", "SCALP_HOLD"}
MAX_ACTIVE_FOCUSED_POSITIONS = 12

_SYMBOL_RE = re.compile(r"^[A-Z0-9\u0080-\uffff]{2,32}USDT$")
_POSITION_ID_RE = re.compile(r"^FP-[A-Z0-9._-]{8,96}$")
_LINK_RE = re.compile(r"^[A-Za-z0-9._:-]{1,160}$")

_ADD_KEYS = {
    "position_type",
    "symbol",
    "actual_entry",
    "entry_at",
    "mode",
    "quantity",
    "initial_invalidation",
    "targets",
    "note",
    "manual_tag",
    "linked_opportunity_id",
    "linked_generation_id",
    "linked_signal_id",
    "linked_plan_hash",
}
_EDIT_KEYS = {
    "actual_entry",
    "entry_at",
    "mode",
    "quantity",
    "initial_invalidation",
    "targets",
    "note",
    "manual_tag",
    "linked_opportunity_id",
    "linked_generation_id",
    "linked_signal_id",
    "linked_plan_hash",
}
_STOP_KEYS = {"manual_close_price", "manual_close_at", "close_note"}


class FocusedPositionValidationError(ValueError):
    pass


class FocusedPositionStoreError(RuntimeError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _float(value: Any, *, name: str, optional: bool = False) -> float | None:
    if value in (None, "") and optional:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise FocusedPositionValidationError(f"{name}_INVALID") from None
    if not math.isfinite(number) or number <= 0:
        raise FocusedPositionValidationError(f"{name}_INVALID")
    return number


def _iso(value: Any, *, name: str, optional: bool = False) -> str | None:
    if value in (None, "") and optional:
        return None
    raw = str(value or "").strip()
    if not raw:
        raise FocusedPositionValidationError(f"{name}_INVALID")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise FocusedPositionValidationError(f"{name}_INVALID") from None
    if parsed.tzinfo is None:
        raise FocusedPositionValidationError(f"{name}_TIMEZONE_REQUIRED")
    return raw


def _symbol(value: Any) -> str:
    symbol = str(value or "").strip().upper()
    if not _SYMBOL_RE.fullmatch(symbol):
        raise FocusedPositionValidationError("SYMBOL_INVALID")
    return symbol


def _position_id(value: Any) -> str:
    position_id = str(value or "").strip()
    if not _POSITION_ID_RE.fullmatch(position_id):
        raise FocusedPositionValidationError("FOCUSED_POSITION_ID_INVALID")
    return position_id


def _link(value: Any, *, name: str) -> str | None:
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if not _LINK_RE.fullmatch(raw):
        raise FocusedPositionValidationError(f"{name}_INVALID")
    return raw


def _text(value: Any, *, name: str, limit: int) -> str | None:
    if value in (None, ""):
        return None
    raw = str(value).strip()
    if len(raw) > limit:
        raise FocusedPositionValidationError(f"{name}_TOO_LONG")
    return raw


def _targets(value: Any, *, actual_entry: float | None) -> list[float]:
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        raise FocusedPositionValidationError("TARGETS_INVALID")
    if len(value) > 10:
        raise FocusedPositionValidationError("TARGET_COUNT_INVALID")
    normalized = [_float(item, name="TARGET") for item in value]
    values = [float(item) for item in normalized if item is not None]
    if values != sorted(values) or len(set(values)) != len(values):
        raise FocusedPositionValidationError("TARGET_GEOMETRY_INVALID")
    if actual_entry is not None and any(item <= actual_entry for item in values):
        raise FocusedPositionValidationError("TARGET_MUST_BE_ABOVE_ENTRY")
    return values


def _reject_unknown(raw: Mapping[str, Any], allowed: set[str], *, prefix: str) -> None:
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise FocusedPositionValidationError(f"{prefix}_UNKNOWN_KEY_{unknown[0]}")


def _new_position_id(symbol: str, now: str) -> str:
    day = now[:10].replace("-", "")
    suffix = uuid.uuid4().hex[:10].upper()
    return f"FP-{day}-{symbol}-{suffix}"


def _empty_registry() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "EMPTY",
        "updated_at": None,
        "positions": [],
        "decision_authority": "MANUAL_ADVISORY",
        "execution_effect": "NONE",
        "canonical_bs_mutation": False,
        "canonical_signal_dev_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _validate_authority(payload: Mapping[str, Any]) -> None:
    expected = {
        "decision_authority": "MANUAL_ADVISORY",
        "execution_effect": "NONE",
        "canonical_bs_mutation": False,
        "canonical_signal_dev_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    for key, value in expected.items():
        if payload.get(key) != value:
            raise FocusedPositionStoreError(f"REGISTRY_AUTHORITY_INVALID_{key.upper()}")


def _normalize_new_position(raw: Any, *, now: str) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise FocusedPositionValidationError("POSITION_MUST_BE_OBJECT")
    _reject_unknown(raw, _ADD_KEYS, prefix="POSITION")

    symbol = _symbol(raw.get("symbol"))
    position_type = str(raw.get("position_type") or "").strip().upper()
    if not position_type:
        position_type = "WATCH_ONLY" if raw.get("actual_entry") in (None, "") else "ACTIVE_MANUAL_POSITION"
    if position_type not in POSITION_TYPES:
        raise FocusedPositionValidationError("POSITION_TYPE_INVALID")

    actual_entry: float | None = None
    entry_at: str | None = None
    mode: str | None = None
    quantity = _float(raw.get("quantity"), name="QUANTITY", optional=True)
    invalidation: float | None = None
    targets: list[float] = []

    if position_type == "ACTIVE_MANUAL_POSITION":
        actual_entry = _float(raw.get("actual_entry"), name="ACTUAL_ENTRY")
        entry_at = _iso(raw.get("entry_at") or now, name="ENTRY_AT")
        mode = str(raw.get("mode") or "").strip().upper()
        if mode not in MODES:
            raise FocusedPositionValidationError("MODE_INVALID")
        invalidation = _float(raw.get("initial_invalidation"), name="INITIAL_INVALIDATION", optional=True)
        if invalidation is not None and actual_entry is not None and invalidation >= actual_entry:
            raise FocusedPositionValidationError("INVALIDATION_MUST_BE_BELOW_ENTRY")
        targets = _targets(raw.get("targets"), actual_entry=actual_entry)
    else:
        if quantity is not None:
            raise FocusedPositionValidationError("WATCH_ONLY_QUANTITY_NOT_ALLOWED")
        if raw.get("actual_entry") not in (None, ""):
            raise FocusedPositionValidationError("WATCH_ONLY_ACTUAL_ENTRY_NOT_ALLOWED")
        if raw.get("entry_at") not in (None, ""):
            raise FocusedPositionValidationError("WATCH_ONLY_ENTRY_AT_NOT_ALLOWED")
        if raw.get("mode") not in (None, ""):
            raise FocusedPositionValidationError("WATCH_ONLY_MODE_NOT_ALLOWED")
        if raw.get("initial_invalidation") not in (None, ""):
            raise FocusedPositionValidationError("WATCH_ONLY_INVALIDATION_NOT_ALLOWED")
        if raw.get("targets") not in (None, "", []):
            raise FocusedPositionValidationError("WATCH_ONLY_TARGETS_NOT_ALLOWED")

    position = {
        "focused_position_id": _new_position_id(symbol, now),
        "position_type": position_type,
        "symbol": symbol,
        "status": "ACTIVE",
        "actual_entry": actual_entry,
        "entry_at": entry_at,
        "mode": mode,
        "quantity": quantity,
        "initial_invalidation": invalidation,
        "targets": targets,
        "note": _text(raw.get("note"), name="NOTE", limit=500),
        "manual_tag": _text(raw.get("manual_tag"), name="MANUAL_TAG", limit=64),
        "linked_opportunity_id": _link(raw.get("linked_opportunity_id"), name="LINKED_OPPORTUNITY_ID"),
        "linked_generation_id": _link(raw.get("linked_generation_id"), name="LINKED_GENERATION_ID"),
        "linked_signal_id": _link(raw.get("linked_signal_id"), name="LINKED_SIGNAL_ID"),
        "linked_plan_hash": _link(raw.get("linked_plan_hash"), name="LINKED_PLAN_HASH"),
        "created_at": now,
        "updated_at": now,
        "stopped_at": None,
        "manual_close_price": None,
        "manual_close_at": None,
        "close_note": None,
        "authority": "USER_MANUAL_POSITION_ADVISORY",
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "canonical_ready": False,
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    return position


def _validate_position_record(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise FocusedPositionStoreError("POSITION_RECORD_INVALID")
    position_id = _position_id(raw.get("focused_position_id"))
    symbol = _symbol(raw.get("symbol"))
    position_type = str(raw.get("position_type") or "").strip().upper()
    if position_type not in POSITION_TYPES:
        raise FocusedPositionStoreError("POSITION_RECORD_TYPE_INVALID")
    status = str(raw.get("status") or "").strip().upper()
    if status not in POSITION_STATUSES:
        raise FocusedPositionStoreError("POSITION_RECORD_STATUS_INVALID")

    decision_authority = raw.get("decision_authority")
    if decision_authority != "NONE_CANONICAL" or raw.get("execution_effect") != "NONE":
        raise FocusedPositionStoreError("POSITION_RECORD_AUTHORITY_INVALID")
    for key in (
        "canonical_ready",
        "automatic_promotion",
        "ready_mutation",
        "paper_mutation",
        "canonical_telegram_signal_mutation",
        "be_mutation",
        "live_order_change",
    ):
        if raw.get(key) is not False:
            raise FocusedPositionStoreError(f"POSITION_RECORD_MUTATION_FLAG_INVALID_{key.upper()}")

    if position_type == "ACTIVE_MANUAL_POSITION":
        actual_entry = _float(raw.get("actual_entry"), name="ACTUAL_ENTRY")
        mode = str(raw.get("mode") or "").strip().upper()
        if mode not in MODES:
            raise FocusedPositionStoreError("POSITION_RECORD_MODE_INVALID")
        _iso(raw.get("entry_at"), name="ENTRY_AT")
        invalidation = _float(raw.get("initial_invalidation"), name="INITIAL_INVALIDATION", optional=True)
        if invalidation is not None and actual_entry is not None and invalidation >= actual_entry:
            raise FocusedPositionStoreError("POSITION_RECORD_INVALIDATION_GEOMETRY_INVALID")
        _targets(raw.get("targets"), actual_entry=actual_entry)
    else:
        if raw.get("actual_entry") is not None or raw.get("mode") is not None or raw.get("entry_at") is not None:
            raise FocusedPositionStoreError("WATCH_ONLY_RECORD_TRADE_FIELDS_INVALID")

    _iso(raw.get("created_at"), name="CREATED_AT")
    _iso(raw.get("updated_at"), name="UPDATED_AT")
    if status == "STOPPED":
        _iso(raw.get("stopped_at"), name="STOPPED_AT")
    return deepcopy(dict(raw))


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
            temp_path = Path(handle.name)
        os.replace(temp_path, path)
        temp_path = None
        try:
            dir_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    _atomic_write_text(path, text)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError("jsonl row must be object")
            rows.append(value)
        return rows
    except (OSError, json.JSONDecodeError, ValueError):
        raise FocusedPositionStoreError(f"{path.name.upper().replace('.', '_')}_UNAVAILABLE") from None


def _write_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    text = "".join(
        json.dumps(dict(row), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        for row in rows
    )
    _atomic_write_text(path, text)


class FocusedPositionStore:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.registry_path = self.root / "registry.json"
        self.latest_path = self.root / "latest.json"
        self.events_path = self.root / "events.jsonl"
        self.history_path = self.root / "history.jsonl"
        self.audit_path = self.root / "audit.json"
        self.lock_path = self.root / ".registry.lock"

    def _load_registry(self) -> dict[str, Any]:
        if not self.registry_path.exists():
            return _empty_registry()
        try:
            payload = json.loads(self.registry_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raise FocusedPositionStoreError("REGISTRY_UNAVAILABLE") from None
        if not isinstance(payload, dict):
            raise FocusedPositionStoreError("REGISTRY_INVALID")
        if payload.get("model") != MODEL or payload.get("schema_version") != SCHEMA_VERSION:
            raise FocusedPositionStoreError("REGISTRY_SCHEMA_INVALID")
        _validate_authority(payload)
        positions = payload.get("positions")
        if not isinstance(positions, list):
            raise FocusedPositionStoreError("REGISTRY_POSITIONS_INVALID")
        normalized = [_validate_position_record(row) for row in positions]
        active_symbols = [row["symbol"] for row in normalized if row["status"] == "ACTIVE"]
        if len(active_symbols) != len(set(active_symbols)):
            raise FocusedPositionStoreError("REGISTRY_DUPLICATE_ACTIVE_SYMBOL")
        if len(active_symbols) > MAX_ACTIVE_FOCUSED_POSITIONS:
            raise FocusedPositionStoreError("REGISTRY_ACTIVE_LIMIT_EXCEEDED")
        out = deepcopy(payload)
        out["positions"] = normalized
        return out

    def _locked(self):
        self.root.mkdir(parents=True, exist_ok=True)
        handle = self.lock_path.open("a+", encoding="utf-8")
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        return handle

    def _persist(
        self,
        registry: dict[str, Any],
        *,
        event: Mapping[str, Any],
        history_snapshot: Mapping[str, Any],
    ) -> None:
        positions = list(registry.get("positions") or [])
        active = [deepcopy(row) for row in positions if row.get("status") == "ACTIVE"]
        registry["status"] = "ACTIVE" if active else "EMPTY"
        registry["updated_at"] = event["at"]

        latest = {
            "model": "SPOT_V4_FOCUSED_POSITION_LIST_V1",
            "schema_version": "1.0.0",
            "status": "ACTIVE" if active else "EMPTY",
            "updated_at": event["at"],
            "active_count": len(active),
            "rows": active,
            "decision_authority": "MANUAL_ADVISORY",
            "execution_effect": "NONE",
        }

        events = _read_jsonl(self.events_path)
        history = _read_jsonl(self.history_path)
        events.append(deepcopy(dict(event)))
        history.append(deepcopy(dict(history_snapshot)))

        audit = {
            "model": "SPOT_V4_FOCUSED_POSITION_AUDIT_V1",
            "schema_version": "1.0.0",
            "updated_at": event["at"],
            "event_count": len(events),
            "history_count": len(history),
            "active_count": len(active),
            "last_event": deepcopy(dict(event)),
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
        }

        _atomic_write_json(self.registry_path, registry)
        _atomic_write_json(self.latest_path, latest)
        _write_jsonl(self.events_path, events)
        _write_jsonl(self.history_path, history)
        _atomic_write_json(self.audit_path, audit)

    @staticmethod
    def _event(action: str, position: Mapping[str, Any], *, at: str, changes: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_EVENT_V1",
            "schema_version": "1.0.0",
            "event_id": f"FPE-{uuid.uuid4().hex}",
            "action": action,
            "at": at,
            "focused_position_id": position["focused_position_id"],
            "symbol": position["symbol"],
            "position_type": position["position_type"],
            "status": position["status"],
            "changes": deepcopy(dict(changes or {})),
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "canonical_telegram_signal_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }

    @staticmethod
    def _history_snapshot(action: str, position: Mapping[str, Any], *, at: str) -> dict[str, Any]:
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_HISTORY_V1",
            "schema_version": "1.0.0",
            "action": action,
            "at": at,
            "focused_position_id": position["focused_position_id"],
            "symbol": position["symbol"],
            "snapshot": deepcopy(dict(position)),
        }

    def add(self, raw: Any) -> dict[str, Any]:
        now = _now_iso()
        position = _normalize_new_position(raw, now=now)
        lock = self._locked()
        try:
            registry = self._load_registry()
            active = [row for row in registry["positions"] if row["status"] == "ACTIVE"]
            if any(row["symbol"] == position["symbol"] for row in active):
                raise FocusedPositionValidationError("DUPLICATE_ACTIVE_SYMBOL")
            if len(active) >= MAX_ACTIVE_FOCUSED_POSITIONS:
                raise FocusedPositionValidationError("ACTIVE_FOCUSED_POSITION_LIMIT_REACHED")
            registry["positions"].append(position)
            event = self._event("ADD", position, at=now)
            snapshot = self._history_snapshot("ADD", position, at=now)
            self._persist(registry, event=event, history_snapshot=snapshot)
            return deepcopy(position)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            lock.close()

    def edit_metadata(self, focused_position_id: str, patch: Any) -> dict[str, Any]:
        position_id = _position_id(focused_position_id)
        if not isinstance(patch, Mapping):
            raise FocusedPositionValidationError("EDIT_MUST_BE_OBJECT")
        _reject_unknown(patch, _EDIT_KEYS, prefix="EDIT")
        if not patch:
            raise FocusedPositionValidationError("EDIT_EMPTY")

        now = _now_iso()
        lock = self._locked()
        try:
            registry = self._load_registry()
            position = next((row for row in registry["positions"] if row["focused_position_id"] == position_id), None)
            if position is None:
                raise FocusedPositionValidationError("FOCUSED_POSITION_NOT_FOUND")
            if position["status"] != "ACTIVE":
                raise FocusedPositionValidationError("FOCUSED_POSITION_NOT_ACTIVE")
            if position["position_type"] != "ACTIVE_MANUAL_POSITION":
                allowed_watch = {"note", "manual_tag", "linked_opportunity_id", "linked_generation_id", "linked_signal_id", "linked_plan_hash"}
                if set(patch) - allowed_watch:
                    raise FocusedPositionValidationError("WATCH_ONLY_TRADE_METADATA_EDIT_NOT_ALLOWED")

            changes: dict[str, Any] = {}
            old_entry = position.get("actual_entry")
            new_entry = old_entry
            if "actual_entry" in patch:
                new_entry = _float(patch.get("actual_entry"), name="ACTUAL_ENTRY")

            for key in patch:
                old = deepcopy(position.get(key))
                if key == "actual_entry":
                    value = new_entry
                elif key == "entry_at":
                    value = _iso(patch.get(key), name="ENTRY_AT")
                elif key == "mode":
                    value = str(patch.get(key) or "").strip().upper()
                    if value not in MODES:
                        raise FocusedPositionValidationError("MODE_INVALID")
                elif key == "quantity":
                    value = _float(patch.get(key), name="QUANTITY", optional=True)
                elif key == "initial_invalidation":
                    value = _float(patch.get(key), name="INITIAL_INVALIDATION", optional=True)
                elif key == "targets":
                    value = _targets(patch.get(key), actual_entry=new_entry)
                elif key == "note":
                    value = _text(patch.get(key), name="NOTE", limit=500)
                elif key == "manual_tag":
                    value = _text(patch.get(key), name="MANUAL_TAG", limit=64)
                elif key == "linked_opportunity_id":
                    value = _link(patch.get(key), name="LINKED_OPPORTUNITY_ID")
                elif key == "linked_generation_id":
                    value = _link(patch.get(key), name="LINKED_GENERATION_ID")
                elif key == "linked_signal_id":
                    value = _link(patch.get(key), name="LINKED_SIGNAL_ID")
                elif key == "linked_plan_hash":
                    value = _link(patch.get(key), name="LINKED_PLAN_HASH")
                else:
                    raise FocusedPositionValidationError("EDIT_KEY_UNSUPPORTED")
                if old != value:
                    position[key] = value
                    changes[key] = {"old": old, "new": deepcopy(value)}

            if not changes:
                raise FocusedPositionValidationError("EDIT_NO_CHANGE")

            entry = position.get("actual_entry")
            invalidation = position.get("initial_invalidation")
            if invalidation is not None and entry is not None and invalidation >= entry:
                raise FocusedPositionValidationError("INVALIDATION_MUST_BE_BELOW_ENTRY")
            position["targets"] = _targets(position.get("targets"), actual_entry=entry)
            position["updated_at"] = now

            event = self._event("EDIT_METADATA", position, at=now, changes=changes)
            snapshot = self._history_snapshot("EDIT_METADATA", position, at=now)
            self._persist(registry, event=event, history_snapshot=snapshot)
            return deepcopy(position)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            lock.close()

    def stop_monitoring(self, focused_position_id: str, payload: Any | None = None) -> dict[str, Any]:
        position_id = _position_id(focused_position_id)
        payload = {} if payload is None else payload
        if not isinstance(payload, Mapping):
            raise FocusedPositionValidationError("STOP_PAYLOAD_MUST_BE_OBJECT")
        _reject_unknown(payload, _STOP_KEYS, prefix="STOP")

        now = _now_iso()
        close_price = _float(payload.get("manual_close_price"), name="MANUAL_CLOSE_PRICE", optional=True)
        close_at = _iso(payload.get("manual_close_at"), name="MANUAL_CLOSE_AT", optional=True)
        if close_price is not None and close_at is None:
            close_at = now
        close_note = _text(payload.get("close_note"), name="CLOSE_NOTE", limit=500)

        lock = self._locked()
        try:
            registry = self._load_registry()
            position = next((row for row in registry["positions"] if row["focused_position_id"] == position_id), None)
            if position is None:
                raise FocusedPositionValidationError("FOCUSED_POSITION_NOT_FOUND")
            if position["status"] != "ACTIVE":
                raise FocusedPositionValidationError("FOCUSED_POSITION_NOT_ACTIVE")

            changes = {
                "status": {"old": "ACTIVE", "new": "STOPPED"},
                "stopped_at": {"old": None, "new": now},
            }
            position["status"] = "STOPPED"
            position["stopped_at"] = now
            position["updated_at"] = now
            if close_price is not None:
                position["manual_close_price"] = close_price
                position["manual_close_at"] = close_at
                changes["manual_close_price"] = {"old": None, "new": close_price}
                changes["manual_close_at"] = {"old": None, "new": close_at}
            if close_note is not None:
                position["close_note"] = close_note
                changes["close_note"] = {"old": None, "new": close_note}

            event = self._event("STOP_MONITORING", position, at=now, changes=changes)
            snapshot = self._history_snapshot("STOP_MONITORING", position, at=now)
            self._persist(registry, event=event, history_snapshot=snapshot)
            return deepcopy(position)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            lock.close()

    def read_active(self) -> list[dict[str, Any]]:
        registry = self._load_registry()
        return [
            deepcopy(row)
            for row in registry["positions"]
            if row["status"] == "ACTIVE"
        ]

    def read_all(self) -> list[dict[str, Any]]:
        return deepcopy(self._load_registry()["positions"])

    def get(self, focused_position_id: str) -> dict[str, Any]:
        position_id = _position_id(focused_position_id)
        registry = self._load_registry()
        position = next((row for row in registry["positions"] if row["focused_position_id"] == position_id), None)
        if position is None:
            raise FocusedPositionValidationError("FOCUSED_POSITION_NOT_FOUND")
        return deepcopy(position)

    def read_history(self, focused_position_id: str | None = None, *, limit: int = 200) -> list[dict[str, Any]]:
        if focused_position_id is not None:
            position_id = _position_id(focused_position_id)
        else:
            position_id = None
        limit = max(1, min(int(limit), 1000))
        rows = _read_jsonl(self.history_path)
        if position_id is not None:
            rows = [row for row in rows if row.get("focused_position_id") == position_id]
        return deepcopy(rows[-limit:])

    def read_events(self, focused_position_id: str | None = None, *, limit: int = 200) -> list[dict[str, Any]]:
        if focused_position_id is not None:
            position_id = _position_id(focused_position_id)
        else:
            position_id = None
        limit = max(1, min(int(limit), 1000))
        rows = _read_jsonl(self.events_path)
        if position_id is not None:
            rows = [row for row in rows if row.get("focused_position_id") == position_id]
        return deepcopy(rows[-limit:])


__all__ = [
    "FocusedPositionStore",
    "FocusedPositionStoreError",
    "FocusedPositionValidationError",
    "MAX_ACTIVE_FOCUSED_POSITIONS",
    "MODEL",
    "MODES",
    "POSITION_TYPES",
    "SCHEMA_VERSION",
]
