"""G1B synthetic multi-process Spot IP-weight reservation experiment.

OFFLINE SANDBOX ONLY. Never import from original BS/client/Web. No HTTP,
Binance requests, scheduler, order method, production budget or live permit.
A synthetic reservation is NOT permission to send a request to Binance.
"""
from __future__ import annotations

from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from research.spot_v4_p2a_g1b_ip_weight_budget_v1 import OWNER_CATEGORIES

MODEL = "SPOT_V4_P2A_G1B_SHARED_IP_LOCKED_SANDBOX_V1"
SOFT_PCT = 70
HARD_PCT = 80
HEADER_MAX_AGE_SECONDS = 15
_MAX_REQUEST_ID_LEN = 128


@dataclass(frozen=True)
class SandboxScenario:
    """All caller facts must be fake/synthetic, never copied as an authorization."""

    ip_scope: str
    limit: int
    minute_start: int  # synthetic UTC epoch-second boundary divisible by 60
    used_weight_header: int
    observed_at: int
    evaluated_at: int
    owner_caps: dict[str, int]
    synthetic_only: bool = True

    def error(self) -> str | None:
        if self.synthetic_only is not True:
            return "DENY_LIVE_MODE_NOT_SUPPORTED"
        if not isinstance(self.ip_scope, str) or self.ip_scope != "SYNTHETIC_IP_SCOPE":
            return "DENY_REAL_OR_UNKNOWN_IP_SCOPE"
        fields = (
            (self.limit, "LIMIT"), (self.minute_start, "WINDOW"),
            (self.used_weight_header, "USED_WEIGHT"),
            (self.observed_at, "OBSERVATION_TIME"),
            (self.evaluated_at, "EVALUATION_TIME"),
        )
        for val, label in fields:
            if type(val) is not int or val < 0:
                return "DENY_INVALID_" + label
        if self.limit == 0:
            return "DENY_LIMIT_ZERO"
        if self.minute_start % 60 != 0:
            return "DENY_NON_CANONICAL_MINUTE"
        if not self.minute_start <= self.observed_at < self.minute_start + 60:
            return "DENY_HEADER_OTHER_MINUTE"
        if not self.minute_start <= self.evaluated_at < self.minute_start + 60:
            return "DENY_EVALUATION_OTHER_MINUTE"
        if self.evaluated_at < self.observed_at or self.evaluated_at - self.observed_at > HEADER_MAX_AGE_SECONDS:
            return "DENY_HEADER_STALE_OR_FUTURE"
        if self.used_weight_header > self.limit:
            return "DENY_USED_WEIGHT_ABOVE_QUOTA"
        if not isinstance(self.owner_caps, dict) or set(self.owner_caps) != set(OWNER_CATEGORIES):
            return "DENY_OWNER_CAP_COVERAGE_UNKNOWN"
        if any(type(v) is not int or v < 0 for v in self.owner_caps.values()):
            return "DENY_OWNER_CAP_INVALID"
        if sum(self.owner_caps.values()) > self.limit * SOFT_PCT // 100:
            return "DENY_OWNER_CAP_OVER_SOFT_LIMIT"
        return None


def _result(state: str, reason: str, owner: str, weight: int, total: int = 0) -> dict[str, Any]:
    return {
        "model": MODEL, "status": state, "reason": reason, "owner": owner,
        "requested_weight": weight, "synthetic_reserved_total": total,
        "live_request_authorized": False,
        "production_enforcement_installed": False,
        "p2a_four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }


def _checked_int(v: object) -> bool:
    return type(v) is int and v >= 0


class SandboxLedger:
    """File-lock atomic reservation; sandbox temp storage only.

    IMPORTANT: This is an isolated toy coordination algorithm for future review.
    The production client does not call it. There is NO outbound request function.
    The ledger must never be read as source-bound real request-weight telemetry.
    """

    def __init__(self, root: Path):
        self.root = Path(root)
        if not self.root.is_dir():
            raise ValueError("SANDBOX_DIRECTORY_MUST_ALREADY_EXIST")
        if self.root.is_symlink():
            raise ValueError("SYMLINK_SANDBOX_FORBIDDEN")
        target = self.root.resolve()
        temp = Path(tempfile.gettempdir()).resolve()
        if temp not in target.parents or not self.root.name.startswith("p2a-g1b-sandbox-"):
            raise ValueError("SANDBOX_TEMP_DIR_WITH_PREFIX_REQUIRED")
        self.lock_path = target / "reservation.lock"
        self.state_path = target / "reservation.json"

    def reserve(self, *, scenario: SandboxScenario, owner: str,
                weight: object, request_id: str) -> dict[str, Any]:
        if not _checked_int(weight) or weight == 0:
            return _result("DENY", "DENY_WEIGHT_INVALID", owner, -1)
        if not isinstance(owner, str) or owner not in OWNER_CATEGORIES:
            return _result("DENY", "DENY_OWNER_UNKNOWN", str(owner), weight)
        if not isinstance(request_id, str) or not request_id or len(request_id) > _MAX_REQUEST_ID_LEN:
            return _result("DENY", "DENY_REQUEST_ID_INVALID", owner, weight)
        violation = scenario.error()
        if violation:
            return _result("DENY", violation, owner, weight)

        # O_CREAT lock file is intentionally local under a caller-created temp
        # sandbox; file flock serializes independent Python processes.
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "r+b", closefd=False) as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                return self._locked_reserve(scenario, owner, weight, request_id)
        finally:
            os.close(fd)

    def _locked_reserve(
        self, scenario: SandboxScenario, owner: str, weight: int, request_id: str
    ) -> dict[str, Any]:
        data: dict[str, Any]
        if self.state_path.is_symlink():
            return _result("DENY", "DENY_LEDGER_SYMLINK", owner, weight)
        if self.state_path.exists():
            try:
                data = json.loads(self.state_path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                return _result("DENY", "DENY_CORRUPT_LEDGER", owner, weight)
            if not isinstance(data, dict):
                return _result("DENY", "DENY_CORRUPT_LEDGER", owner, weight)
            if data.get("minute_start") != scenario.minute_start:
                # Do not automatically recycle stale permits without a manually
                # verified new sandbox session: prevents PID/restart loopholes.
                return _result("DENY", "DENY_MINUTE_ROLLOVER_UNVERIFIED", owner, weight)
            # Any change in quota, observed IP usage or owner assignments requires
            # a new separate sandbox setup. Historical snapshots aren't merged.
            if any(data.get(k) != v for k, v in (
                ("limit", scenario.limit),
                ("used_weight_header", scenario.used_weight_header),
                ("owner_caps", scenario.owner_caps),
                ("ip_scope", scenario.ip_scope),
            )):
                return _result("DENY", "DENY_SCENARIO_DRIFT", owner, weight)
        else:
            data = {
                "minute_start": scenario.minute_start,
                "limit": scenario.limit,
                "used_weight_header": scenario.used_weight_header,
                "owner_caps": scenario.owner_caps,
                "ip_scope": scenario.ip_scope,
                "reservations": {},
            }
        reservations = data.get("reservations")
        if not isinstance(reservations, dict):
            return _result("DENY", "DENY_CORRUPT_LEDGER", owner, weight)
        for item in reservations.values():
            if not isinstance(item, dict) or item.get("owner") not in OWNER_CATEGORIES or not _checked_int(item.get("weight")):
                return _result("DENY", "DENY_CORRUPT_LEDGER", owner, weight)
        totals_by_owner = {
            x: sum(item["weight"] for item in reservations.values() if item["owner"] == x)
            for x in OWNER_CATEGORIES
        }
        if any(totals_by_owner[x] > scenario.owner_caps[x] for x in OWNER_CATEGORIES):
            return _result("DENY", "DENY_CORRUPT_LEDGER_OWNER_OVER_CAP", owner, weight)
        total = sum(totals_by_owner.values())
        if total > 0 and scenario.used_weight_header + total >= scenario.limit * SOFT_PCT // 100:
            return _result("DENY", "DENY_CORRUPT_LEDGER_OR_GLOBAL_HEADROOM_EXHAUSTED", owner, weight)
        owner_used = totals_by_owner[owner]
        old = reservations.get(request_id)
        if old is not None:
            if old != {"owner": owner, "weight": weight}:
                return _result("DENY", "DENY_REQUEST_ID_COLLISION", owner, weight, total)
            return _result("SIMULATED_RESERVED", "SIMULATION_IDEMPOTENT_DUPLICATE", owner, weight, total)
        if scenario.owner_caps[owner] == 0:
            return _result("DENY", "DENY_OWNER_ADDITIONAL_CAP_ZERO", owner, weight, total)
        if owner_used + weight > scenario.owner_caps[owner]:
            return _result("DENY", "DENY_OWNER_CAP", owner, weight, total)
        if scenario.used_weight_header + total + weight >= scenario.limit * HARD_PCT // 100:
            return _result("DENY", "DENY_HARD_IP_LIMIT", owner, weight, total)
        if scenario.used_weight_header + total + weight >= scenario.limit * SOFT_PCT // 100:
            return _result("DENY", "DENY_SOFT_IP_LIMIT", owner, weight, total)
        reservations[request_id] = {"owner": owner, "weight": weight}
        # Durable replace while lock held to demonstrate independent-process
        # concurrency. No remote calls or privileged files are involved.
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.root,
                                             prefix=".g1b-", delete=False) as tmp:
                tmp_path = Path(tmp.name)
                json.dump(data, tmp, sort_keys=True, separators=(",", ":"))
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_path, self.state_path)
            tmp_path = None
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
        return _result("SIMULATED_RESERVED", "SIMULATION_ONLY_NOT_NETWORK_AUTHORITY",
                       owner, weight, total + weight)
