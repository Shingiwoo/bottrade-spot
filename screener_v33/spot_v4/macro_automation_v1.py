from __future__ import annotations

"""Weekly Macro M9A local automation control plane.

M9A schedules and persists control-plane work. M9D may add guarded local M1
activation work only when SPOT_V4_MACRO_AUTO_PUBLISH is explicitly enabled.
M9D uses at most a bounded localhost presentation verification call; external
market/provider networking remains outside this control-plane tick. All feature
flags default disabled.
"""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import time as monotonic_time
from typing import Any, Iterator, Mapping, Sequence
from zoneinfo import ZoneInfo

AUTOMATION_STATE_MODEL = "SPOT_V4_MACRO_AUTOMATION_STATE_V1"
RUN_MODEL = "SPOT_V4_MACRO_AUTOMATION_RUN_V1"
DUE_JOB_MODEL = "SPOT_V4_MACRO_DUE_JOB_V1"
JOB_STATE_MODEL = "SPOT_V4_MACRO_JOB_STATE_V1"
DEAD_LETTER_MODEL = "SPOT_V4_MACRO_DEAD_LETTER_V1"
SCHEMA_VERSION = "1.0.0"

DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"
WIB = ZoneInfo("Asia/Jakarta")

RUN_STATUSES = {
    "PASS",
    "NOOP_NOT_DUE",
    "WAIT_SOURCE",
    "DEGRADED",
    "RETRY_SCHEDULED",
    "FAIL_CLOSED",
    "DEAD_LETTER",
}
JOB_STATUSES = {
    "PENDING",
    "RETRY_SCHEDULED",
    "PASS",
    "WAIT_SOURCE",
    "DEGRADED",
    "FAIL_CLOSED",
    "DEAD_LETTER",
    "EXPIRED",
}
FEATURE_FLAG_NAMES = (
    "SPOT_V4_MACRO_AUTOMATION_ENABLED",
    "SPOT_V4_MACRO_WEEKLY_AUTO",
    "SPOT_V4_MACRO_EVENT_AUTO",
    "SPOT_V4_MACRO_REACTION_AUTO",
    "SPOT_V4_MACRO_REFORECAST_AUTO",
    "SPOT_V4_MACRO_POSTWEEK_AUTO",
    "SPOT_V4_MACRO_AUTO_PUBLISH",
)


class MacroAutomationError(RuntimeError):
    pass


@dataclass(frozen=True)
class AutomationConfig:
    enabled: bool = False
    weekly_auto: bool = False
    event_auto: bool = False
    reaction_auto: bool = False
    reforecast_auto: bool = False
    postweek_auto: bool = False
    auto_publish: bool = False
    weekly_preflight_wib: str = "17:00"
    weekly_last_retry_wib: str = "23:30"
    tick_bucket_minutes: int = 5
    retry_base_seconds: int = 60
    default_max_attempts: int = 4

    @classmethod
    def from_environ(cls, env: Mapping[str, str] | None = None) -> "AutomationConfig":
        source = dict(os.environ if env is None else env)
        return cls(
            enabled=_env_bool(source, "SPOT_V4_MACRO_AUTOMATION_ENABLED"),
            weekly_auto=_env_bool(source, "SPOT_V4_MACRO_WEEKLY_AUTO"),
            event_auto=_env_bool(source, "SPOT_V4_MACRO_EVENT_AUTO"),
            reaction_auto=_env_bool(source, "SPOT_V4_MACRO_REACTION_AUTO"),
            reforecast_auto=_env_bool(source, "SPOT_V4_MACRO_REFORECAST_AUTO"),
            postweek_auto=_env_bool(source, "SPOT_V4_MACRO_POSTWEEK_AUTO"),
            auto_publish=_env_bool(source, "SPOT_V4_MACRO_AUTO_PUBLISH"),
            weekly_preflight_wib=source.get("SPOT_V4_MACRO_WEEKLY_PREFLIGHT_WIB", "17:00"),
            weekly_last_retry_wib=source.get("SPOT_V4_MACRO_WEEKLY_LAST_RETRY_WIB", "23:30"),
            tick_bucket_minutes=_env_int(source, "SPOT_V4_MACRO_TICK_BUCKET_MINUTES", 5, minimum=1, maximum=60),
            retry_base_seconds=_env_int(source, "SPOT_V4_MACRO_RETRY_BASE_SECONDS", 60, minimum=1, maximum=86400),
            default_max_attempts=_env_int(source, "SPOT_V4_MACRO_DEFAULT_MAX_ATTEMPTS", 4, minimum=1, maximum=20),
        )

    def flags(self) -> dict[str, bool]:
        return {
            "SPOT_V4_MACRO_AUTOMATION_ENABLED": self.enabled,
            "SPOT_V4_MACRO_WEEKLY_AUTO": self.weekly_auto,
            "SPOT_V4_MACRO_EVENT_AUTO": self.event_auto,
            "SPOT_V4_MACRO_REACTION_AUTO": self.reaction_auto,
            "SPOT_V4_MACRO_REFORECAST_AUTO": self.reforecast_auto,
            "SPOT_V4_MACRO_POSTWEEK_AUTO": self.postweek_auto,
            "SPOT_V4_MACRO_AUTO_PUBLISH": self.auto_publish,
        }


def _env_bool(env: Mapping[str, str], key: str) -> bool:
    return str(env.get(key, "0")).strip().lower() in {"1", "true", "yes", "on"}


def _env_int(
    env: Mapping[str, str],
    key: str,
    default: int,
    *,
    minimum: int,
    maximum: int,
) -> int:
    try:
        value = int(str(env.get(key, default)).strip())
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(maximum, value))


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _hash(prefix: str, value: Mapping[str, Any], size: int = 24) -> str:
    return prefix + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()[:size]


def _iso(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise MacroAutomationError("TIMEZONE_REQUIRED")
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _parse_ts(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        stamp = value
    elif isinstance(value, str) and value.strip():
        try:
            stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        return None
    return stamp.astimezone(UTC)


def _parse_hhmm(value: str) -> time:
    try:
        hour_raw, minute_raw = str(value).strip().split(":", 1)
        hour, minute = int(hour_raw), int(minute_raw)
    except (TypeError, ValueError) as exc:
        raise MacroAutomationError(f"INVALID_HHMM:{value}") from exc
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise MacroAutomationError(f"INVALID_HHMM:{value}")
    return time(hour, minute)


def local_datetime_to_utc(local_timestamp: str, timezone_name: str) -> datetime:
    """Convert a naive source-local timestamp with ZoneInfo DST semantics."""
    try:
        naive = datetime.fromisoformat(str(local_timestamp))
        zone = ZoneInfo(str(timezone_name))
    except Exception as exc:
        raise MacroAutomationError("LOCAL_TIME_OR_TIMEZONE_INVALID") from exc
    if naive.tzinfo is not None:
        raise MacroAutomationError("LOCAL_TIMESTAMP_MUST_BE_NAIVE")
    return naive.replace(tzinfo=zone).astimezone(UTC)


def week_id_for_wib(now: datetime, *, upcoming_on_sunday: bool = False) -> str:
    if now.tzinfo is None or now.utcoffset() is None:
        raise MacroAutomationError("TIMEZONE_REQUIRED")
    local = now.astimezone(WIB)
    if upcoming_on_sunday and local.weekday() == 6:
        monday = local.date() + timedelta(days=1)
    else:
        monday = local.date() - timedelta(days=local.weekday())
    sunday = monday + timedelta(days=6)
    return f"{monday.isoformat()}/{sunday.isoformat()}"


def _tick_bucket(now: datetime, minutes: int) -> datetime:
    point = now.astimezone(UTC)
    minute = point.minute - (point.minute % minutes)
    return point.replace(minute=minute, second=0, microsecond=0)


def _weekly_schedule_utc(local_day: date, hhmm: str) -> datetime:
    clock = _parse_hhmm(hhmm)
    return datetime.combine(local_day, clock, tzinfo=WIB).astimezone(UTC)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as exc:
        raise MacroAutomationError(f"STATE_JSON_INVALID:{path}") from exc
    if not isinstance(value, Mapping):
        raise MacroAutomationError(f"STATE_JSON_NOT_OBJECT:{path}")
    return dict(value)


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        current = _read_json(path)
        if current is None or _canonical(current) != _canonical(dict(payload)):
            raise MacroAutomationError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def automation_root(state_root: Path | str) -> Path:
    return Path(state_root) / "automation"


@contextmanager
def automation_lock(state_root: Path | str) -> Iterator[Any | None]:
    root = automation_root(state_root)
    lock_path = root / "locks" / "orchestrator.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+", encoding="utf-8")
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield None
            return
        yield handle
    finally:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        handle.close()


def _authority() -> dict[str, str]:
    return {
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


def build_due_job(
    *,
    job_type: str,
    week_id: str | None,
    due_at: datetime,
    not_before: datetime | None = None,
    expires_at: datetime | None = None,
    event_id: str | None = None,
    event_cluster_id: str | None = None,
    checkpoint: str | None = None,
    max_attempts: int = 4,
    source_requirements: Sequence[str] = (),
) -> dict[str, Any]:
    identity = {
        "job_type": str(job_type),
        "week_id": week_id,
        "event_id": event_id,
        "event_cluster_id": event_cluster_id,
        "checkpoint": checkpoint,
        "due_at": _iso(due_at),
    }
    return {
        "schema": DUE_JOB_MODEL,
        "schema_version": SCHEMA_VERSION,
        "job_id": _hash("MAJ-", identity),
        **identity,
        "not_before": _iso(not_before or due_at),
        "expires_at": _iso(expires_at) if expires_at else None,
        "max_attempts": max(1, int(max_attempts)),
        "source_requirements": [str(x) for x in source_requirements],
        **_authority(),
    }


def _initial_job_state(job: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "schema": JOB_STATE_MODEL,
        "schema_version": SCHEMA_VERSION,
        "job_id": job["job_id"],
        "status": "PENDING",
        "attempt": 0,
        "not_before": job["not_before"],
        "last_attempted_at": None,
        "retry_reason": None,
        "error_class": None,
        "error_summary": None,
        "attempt_history": [],
        **_authority(),
    }


def persist_due_job(state_root: Path | str, job: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    root = automation_root(state_root)
    job_id = str(job.get("job_id") or "")
    if not job_id:
        raise MacroAutomationError("JOB_ID_REQUIRED")
    created = _immutable_json(root / "due_jobs" / f"{job_id}.json", job)
    state_path = root / "job_states" / f"{job_id}.json"
    state = _read_json(state_path)
    if state is None:
        state = _initial_job_state(job)
        _atomic_json(state_path, state)
    return created, state


def list_due_jobs(state_root: Path | str, *, now: datetime) -> list[dict[str, Any]]:
    root = automation_root(state_root)
    due: list[dict[str, Any]] = []
    for path in sorted((root / "due_jobs").glob("*.json")) if (root / "due_jobs").exists() else []:
        job = _read_json(path)
        if not job:
            continue
        state = _read_json(root / "job_states" / f"{job['job_id']}.json") or _initial_job_state(job)
        if state.get("status") not in {"PENDING", "RETRY_SCHEDULED", "WAIT_SOURCE"}:
            continue
        not_before = _parse_ts(state.get("not_before") or job.get("not_before"))
        expires_at = _parse_ts(job.get("expires_at"))
        if not_before is None or now.astimezone(UTC) < not_before:
            continue
        if expires_at is not None and now.astimezone(UTC) > expires_at:
            continue
        due.append({**job, "job_state": state})
    return due


def expire_overdue_jobs(state_root: Path | str, *, now: datetime) -> dict[str, Any]:
    """Close jobs after their causal window expires, without fabricating actuals.

    Never changes immutable due-job documents. Preserves attempt history.
    """
    root = automation_root(state_root)
    if now.tzinfo is None or now.utcoffset() is None:
        raise MacroAutomationError("NOW_TIMEZONE_REQUIRED")
    expired_ids: list[str] = []
    for path in sorted((root / "due_jobs").glob("*.json")) if (root / "due_jobs").exists() else []:
        job = _read_json(path)
        if not job:
            continue
        state_path = root / "job_states" / f"{job['job_id']}.json"
        state = _read_json(state_path) or _initial_job_state(job)
        if state.get("status") not in {"PENDING", "RETRY_SCHEDULED", "WAIT_SOURCE"}:
            continue
        cutoff = _parse_ts(job.get("expires_at"))
        if cutoff is None or now.astimezone(UTC) <= cutoff:
            continue
        updated = {
            **state,
            "status": "EXPIRED",
            "expired_at": _iso(now),
            "retry_reason": "EXPIRED_CAUSAL_WINDOW",
            "error_class": "EventSourceWindowExpired",
            "error_summary": "Review original official actual separately; no retroactive official backfill",
        }
        receipt = {
            "schema": "SPOT_V4_MACRO_EXPIRED_JOB_RECEIPT_V1",
            "job_id": job["job_id"],
            "event_id": job.get("event_id"),
            "week_id": job.get("week_id"),
            "expires_at": job.get("expires_at"),
            "expired_at": _iso(now),
            "status": "EXPIRED",
            **_authority(),
        }
        _immutable_json(root / "expired_jobs" / f"{job['job_id']}.json", receipt)
        _atomic_json(state_path, updated)
        expired_ids.append(str(job["job_id"]))
    return {"expired_job_count": len(expired_ids), "expired_job_ids": expired_ids, **_authority()}


def next_due_job_at(state_root: Path | str) -> str | None:
    root = automation_root(state_root)
    stamps: list[datetime] = []
    now = datetime.now(UTC)
    for path in sorted((root / "due_jobs").glob("*.json")) if (root / "due_jobs").exists() else []:
        job = _read_json(path)
        if not job:
            continue
        state = _read_json(root / "job_states" / f"{job['job_id']}.json") or _initial_job_state(job)
        if state.get("status") not in {"PENDING", "RETRY_SCHEDULED", "WAIT_SOURCE"}:
            continue
        expires_at = _parse_ts(job.get("expires_at"))
        if expires_at is not None and now > expires_at:
            continue
        stamp = _parse_ts(state.get("not_before") or job.get("not_before"))
        if stamp:
            stamps.append(stamp)
    return _iso(min(stamps)) if stamps else None


def schedule_retry(
    state_root: Path | str,
    *,
    job_id: str,
    now: datetime,
    reason: str,
    error_class: str | None = None,
    error_summary: str | None = None,
    base_delay_seconds: int = 60,
) -> dict[str, Any]:
    root = automation_root(state_root)
    job = _read_json(root / "due_jobs" / f"{job_id}.json")
    if not job:
        raise MacroAutomationError(f"JOB_NOT_FOUND:{job_id}")
    state_path = root / "job_states" / f"{job_id}.json"
    state = _read_json(state_path) or _initial_job_state(job)
    attempt = int(state.get("attempt") or 0) + 1
    history = list(state.get("attempt_history") or [])
    entry = {
        "attempt": attempt,
        "attempted_at": _iso(now),
        "status": "RETRY_SCHEDULED",
        "retry_reason": str(reason),
        "error_class": error_class,
        "error_summary": error_summary,
    }
    history.append(entry)
    if attempt >= int(job.get("max_attempts") or 1):
        dead = {
            "schema": DEAD_LETTER_MODEL,
            "schema_version": SCHEMA_VERSION,
            "job": job,
            "attempt": attempt,
            "attempt_history": history,
            "dead_lettered_at": _iso(now),
            "retry_reason": str(reason),
            "error_class": error_class,
            "error_summary": error_summary,
            **_authority(),
        }
        _immutable_json(root / "dead_letter" / f"{job_id}.{attempt}.json", dead)
        new_state = {
            **state,
            "status": "DEAD_LETTER",
            "attempt": attempt,
            "last_attempted_at": _iso(now),
            "retry_reason": str(reason),
            "error_class": error_class,
            "error_summary": error_summary,
            "attempt_history": history,
        }
        _atomic_json(state_path, new_state)
        return new_state

    delay = max(1, int(base_delay_seconds)) * (2 ** max(0, attempt - 1))
    new_state = {
        **state,
        "status": "RETRY_SCHEDULED",
        "attempt": attempt,
        "last_attempted_at": _iso(now),
        "not_before": _iso(now + timedelta(seconds=delay)),
        "retry_reason": str(reason),
        "error_class": error_class,
        "error_summary": error_summary,
        "attempt_history": history,
    }
    _atomic_json(state_path, new_state)
    return new_state


def mark_job_pass(state_root: Path | str, *, job_id: str, now: datetime) -> dict[str, Any]:
    root = automation_root(state_root)
    job = _read_json(root / "due_jobs" / f"{job_id}.json")
    if not job:
        raise MacroAutomationError(f"JOB_NOT_FOUND:{job_id}")
    state_path = root / "job_states" / f"{job_id}.json"
    state = _read_json(state_path) or _initial_job_state(job)
    new_state = {
        **state,
        "status": "PASS",
        "last_attempted_at": _iso(now),
        "retry_reason": None,
        "error_class": None,
        "error_summary": None,
    }
    _atomic_json(state_path, new_state)
    return new_state


def classify_overdue_checkpoint(
    *,
    due_at: datetime,
    observed_at: datetime,
    timestamped_source_available: bool | None,
) -> str:
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise MacroAutomationError("OBSERVED_AT_TIMEZONE_REQUIRED")
    if due_at.tzinfo is None or due_at.utcoffset() is None:
        raise MacroAutomationError("DUE_AT_TIMEZONE_REQUIRED")
    if observed_at.astimezone(UTC) <= due_at.astimezone(UTC):
        return "NOT_OVERDUE"
    if timestamped_source_available is True:
        return "RECOVERABLE_WITH_TIMESTAMPED_SOURCE"
    if timestamped_source_available is False:
        return "MISSED_NO_CAUSAL_SNAPSHOT"
    return "UNAVAILABLE"


def recover_pending_jobs(state_root: Path | str, *, now: datetime) -> dict[str, Any]:
    due = list_due_jobs(state_root, now=now)
    return {
        "status": "PASS",
        "recovered_due_job_count": len(due),
        "recovered_job_ids": [str(x["job_id"]) for x in due],
        "next_due_job_at": next_due_job_at(state_root),
        **_authority(),
    }


def _maybe_schedule_weekly_preflight(
    state_root: Path | str,
    *,
    now: datetime,
    config: AutomationConfig,
) -> tuple[int, str | None]:
    if not config.weekly_auto:
        return 0, None
    local = now.astimezone(WIB)
    if local.weekday() != 6:
        return 0, None
    preflight = _weekly_schedule_utc(local.date(), config.weekly_preflight_wib)
    expiry = _weekly_schedule_utc(local.date(), config.weekly_last_retry_wib)
    if now.astimezone(UTC) < preflight:
        return 0, _iso(preflight)
    if now.astimezone(UTC) > expiry:
        return 0, None
    week_id = week_id_for_wib(now, upcoming_on_sunday=True)
    job = build_due_job(
        job_type="WEEKLY_PREFLIGHT",
        week_id=week_id,
        due_at=preflight,
        not_before=preflight,
        expires_at=expiry,
        max_attempts=config.default_max_attempts,
        source_requirements=(),
    )
    created, _ = persist_due_job(state_root, job)
    return (1 if created else 0), _iso(preflight)


def _run_id(now: datetime, config: AutomationConfig) -> tuple[str, datetime]:
    bucket = _tick_bucket(now, config.tick_bucket_minutes)
    identity = {
        "run_type": "ORCHESTRATOR_TICK",
        "bucket_started_at": _iso(bucket),
        "tick_bucket_minutes": config.tick_bucket_minutes,
    }
    return _hash("MAR-", identity), bucket


def automation_tick(
    *,
    state_root: Path | str,
    now: datetime | None = None,
    config: AutomationConfig | None = None,
) -> dict[str, Any]:
    """Run one lightweight local M9 automation tick.

    Disabled mode is intentionally side-effect free. Base M9A scheduling is
    local-only. M9D activation work is invoked only when auto_publish is
    explicitly enabled and remains canary-gated.
    """
    started_perf = monotonic_time.perf_counter()
    point = now or datetime.now(UTC)
    if point.tzinfo is None or point.utcoffset() is None:
        raise MacroAutomationError("NOW_TIMEZONE_REQUIRED")
    cfg = config or AutomationConfig.from_environ()

    disabled = {
        "schema": AUTOMATION_STATE_MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "DISABLED",
        "enabled": False,
        "network_call_count": 0,
        "external_work_executed": False,
        "pointer_mutation": False,
        "feature_flags": cfg.flags(),
        **_authority(),
    }
    if not cfg.enabled:
        disabled["duration_ms"] = round((monotonic_time.perf_counter() - started_perf) * 1000.0, 3)
        return disabled

    root = automation_root(state_root)
    with automation_lock(state_root) as handle:
        if handle is None:
            return {
                **disabled,
                "status": "NOOP_LOCK_HELD",
                "enabled": True,
                "duration_ms": round((monotonic_time.perf_counter() - started_perf) * 1000.0, 3),
            }

        run_id, bucket = _run_id(point, cfg)
        run_path = root / "runs" / f"{run_id}.json"
        prior = _read_json(run_path)
        if prior is not None:
            return {
                **prior,
                "idempotent": True,
                "duration_ms": round((monotonic_time.perf_counter() - started_perf) * 1000.0, 3),
            }

        expired_work = expire_overdue_jobs(state_root, now=point)
        jobs_created, scheduled_at = _maybe_schedule_weekly_preflight(
            state_root, now=point, config=cfg
        )
        due = list_due_jobs(state_root, now=point)
        status = "PASS" if jobs_created or due else "NOOP_NOT_DUE"
        if status not in RUN_STATUSES:
            raise MacroAutomationError(f"RUN_STATUS_INVALID:{status}")
        control_week_id = week_id_for_wib(point)
        for due_job in due:
            if due_job.get("job_type") == "WEEKLY_PREFLIGHT" and due_job.get("week_id"):
                control_week_id = str(due_job["week_id"])
                break

        activation_work: dict[str, Any] = {
            "status": "AUTO_PUBLISH_DISABLED",
            "week_id": control_week_id,
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }
        event_work: dict[str, Any] = {
            "status": "EVENT_AUTO_DISABLED",
            "week_id": control_week_id,
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }
        if cfg.auto_publish:
            try:
                from .macro_activation_verifier_v1 import automation_activation_tick
                activation_work = automation_activation_tick(
                    state_root=state_root,
                    expected_week_id=control_week_id,
                    now=point,
                    auto_publish_enabled=True,
                    allow_loopback_fetch=True,
                    auto_rollback_hard_failure=True,
                )
            except Exception as exc:
                activation_work = {
                    "status": "FAIL_OPEN",
                    "week_id": control_week_id,
                    "error_type": type(exc).__name__,
                    "error_summary": str(exc)[:500],
                    "pointer_mutation": False,
                    "external_work_executed": False,
                    "network_call_count": 0,
                    **_authority(),
                }

        if cfg.event_auto:
            try:
                from .macro_event_dispatcher_v1 import automation_event_tick
                event_work = automation_event_tick(
                    state_root=state_root,
                    now=point,
                    event_auto_enabled=True,
                    retry_base_seconds=cfg.retry_base_seconds,
                    default_max_attempts=max(cfg.default_max_attempts, 8),
                )
            except Exception as exc:
                event_work = {
                    "status": "FAIL_OPEN",
                    "week_id": control_week_id,
                    "error_type": type(exc).__name__,
                    "error_summary": str(exc)[:500],
                    "pointer_mutation": False,
                    "external_work_executed": False,
                    "network_call_count": 0,
                    **_authority(),
                }

        activation_status = str(activation_work.get("status") or "")
        event_status = str(event_work.get("status") or "")
        if activation_status.startswith("FAIL_CLOSED") or event_status.startswith("FAIL_CLOSED"):
            status = "FAIL_CLOSED"
        elif activation_status == "FAIL_OPEN" or event_status == "FAIL_OPEN":
            status = "DEGRADED"
        elif (
            activation_status.startswith("WAIT_")
            or event_status.startswith("WAIT_")
        ) and status == "NOOP_NOT_DUE":
            status = "WAIT_SOURCE"
        elif (
            activation_status in {"PUBLISHED_WAIT_NATURAL_CYCLE", "PASS_ACTIVATION_VERIFIED"}
            or event_status in {"PASS", "OFFICIAL_ACTUAL_PUBLISHED", "EVENT_JOBS_SCHEDULED"}
        ):
            status = "PASS"

        run = {
            "schema": RUN_MODEL,
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "run_type": "ORCHESTRATOR_TICK",
            "started_at": _iso(point),
            "completed_at": _iso(point),
            "tick_bucket_started_at": _iso(bucket),
            "status": status,
            "week_id": control_week_id,
            "baseline_id": activation_work.get("baseline_id"),
            "revision_id": None,
            "event_id": event_work.get("next_event_id"),
            "checkpoint": "T0" if event_work.get("jobs_processed") else None,
            "input_hashes": {
                "candidate_id": activation_work.get("candidate_id"),
            },
            "output_hashes": {
                "baseline_content_hash": activation_work.get("baseline_content_hash"),
                "activation_id": activation_work.get("activation_id"),
                "event_state_id": (
                    (event_work.get("processed") or [{}])[-1].get("event_state_id")
                    if event_work.get("processed")
                    else None
                ),
            },
            "source_cutoff": _iso(point),
            "attempt": 1,
            "retry_reason": None,
            "error_class": None,
            "error_summary": None,
            "jobs_created": jobs_created,
            "due_job_count": len(due),
            "due_job_ids": [str(x["job_id"]) for x in due],
            "weekly_preflight_due_at": scheduled_at,
            "network_call_count": (
                int(activation_work.get("network_call_count") or 0)
                + int(event_work.get("network_call_count") or 0)
            ),
            "external_work_executed": bool(
                activation_work.get("external_work_executed")
                or event_work.get("external_work_executed")
            ),
            "pointer_mutation": bool(
                activation_work.get("pointer_mutation")
                or event_work.get("pointer_mutation")
            ),
            "activation_work": activation_work,
            "event_work": event_work,
            "feature_flags": cfg.flags(),
            **_authority(),
        }
        _immutable_json(run_path, run)

        latest = {
            "schema": AUTOMATION_STATE_MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "HEALTHY",
            "observed_at": _iso(point),
            "week_id": control_week_id,
            "baseline_id": activation_work.get("baseline_id"),
            "active_revision_id": None,
            "current_macro_status": activation_work.get("status"),
            "next_event_id": event_work.get("next_event_id"),
            "next_due_job_at": next_due_job_at(state_root),
            "expired_job_count": expired_work["expired_job_count"],
            "reforecast_required": False,
            "postweek_audit_status": "NOT_SCHEDULED_M9A",
            "last_successful_run_id": run_id,
            "degraded_components": (
                ["M9D_ACTIVATION_WORK"]
                if activation_status.startswith("FAIL_")
                else []
            ),
            "network_call_count": (
                int(activation_work.get("network_call_count") or 0)
                + int(event_work.get("network_call_count") or 0)
            ),
            "external_work_executed": bool(
                activation_work.get("external_work_executed")
                or event_work.get("external_work_executed")
            ),
            "pointer_mutation": bool(
                activation_work.get("pointer_mutation")
                or event_work.get("pointer_mutation")
            ),
            "activation_work_status": activation_work.get("status"),
            "event_work_status": event_work.get("status"),
            "feature_flags": cfg.flags(),
            **_authority(),
        }
        _atomic_json(root / "latest_automation_state.json", latest)
        _atomic_json(root / "latest_weekly_run.json", run)

        return {
            **run,
            "idempotent": False,
            "duration_ms": round((monotonic_time.perf_counter() - started_perf) * 1000.0, 3),
        }


__all__ = [
    "AUTOMATION_STATE_MODEL",
    "RUN_MODEL",
    "DUE_JOB_MODEL",
    "JOB_STATE_MODEL",
    "DEAD_LETTER_MODEL",
    "SCHEMA_VERSION",
    "AutomationConfig",
    "MacroAutomationError",
    "automation_root",
    "automation_lock",
    "automation_tick",
    "build_due_job",
    "persist_due_job",
    "list_due_jobs",
    "next_due_job_at",
    "schedule_retry",
    "mark_job_pass",
    "classify_overdue_checkpoint",
    "recover_pending_jobs",
    "local_datetime_to_utc",
    "week_id_for_wib",
]
