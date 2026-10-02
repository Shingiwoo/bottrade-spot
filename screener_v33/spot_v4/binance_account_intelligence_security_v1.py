from __future__ import annotations

"""Strict read-only Binance Account Intelligence security gate.

P6/A1 only. This module may verify API-key permissions, but it has no order,
transfer, withdrawal, balance-history, or trading methods. No downstream
Account Intelligence ingestion is allowed until this gate passes.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import hmac
import os
import time
from typing import Any, Mapping
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

MODEL = "SPOT_V4_BINANCE_ACCOUNT_INTELLIGENCE_SECURITY_V1"
SCHEMA_VERSION = "1.0.0"
BASE_URL = "https://api.binance.com"
PERMISSION_PATH = "/sapi/v1/account/apiRestrictions"
SERVER_TIME_PATH = "/api/v3/time"
DEFAULT_RECV_WINDOW_MS = 5000
TIMEOUT_SECONDS = 10

API_KEY_ENV = "BINANCE_ACCOUNT_INTELLIGENCE_API_KEY"
SECRET_KEY_ENV = "BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY"
AUTH_SCHEME_ENV = "BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME"
SUPPORTED_AUTH_SCHEME = "HMAC_SHA256"

REQUIRED_TRUE_FIELDS = {"enableReading"}
ALLOWED_TRUE_PERMISSION_FIELDS = {
    "enableReading",
    "enableFixReadOnly",
}
FORBIDDEN_TRUE_FIELDS = {
    "enableWithdrawals",
    "enableInternalTransfer",
    "enableMargin",
    "enableFutures",
    "permitsUniversalTransfer",
    "enableVanillaOptions",
    "enableFixApiTrade",
    "enableSpotAndMarginTrading",
    "enablePortfolioMarginTrading",
}
REQUIRED_PERMISSION_FIELDS = (
    REQUIRED_TRUE_FIELDS
    | FORBIDDEN_TRUE_FIELDS
    | {"enableFixReadOnly", "ipRestrict"}
)

SAFETY = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "order_create": "FORBIDDEN",
    "order_cancel": "FORBIDDEN",
    "transfer": "FORBIDDEN",
    "withdraw": "FORBIDDEN",
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "balance_ingestion_enabled": False,
    "history_ingestion_enabled": False,
}


@dataclass(frozen=True, slots=True)
class AccountIntelligenceCredentials:
    api_key: str
    secret_key: str
    auth_scheme: str = SUPPORTED_AUTH_SCHEME

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self.api_key.encode("utf-8")).hexdigest()[:12]


class CredentialConfigurationError(RuntimeError):
    pass


class PermissionContractError(RuntimeError):
    pass


def utc_iso(value: datetime | None = None) -> str:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(UTC).isoformat().replace("+00:00", "Z")


def load_credentials_from_env(
    env: Mapping[str, str] | None = None,
) -> AccountIntelligenceCredentials | None:
    source = os.environ if env is None else env
    api_key = str(source.get(API_KEY_ENV) or "").strip()
    secret_key = str(source.get(SECRET_KEY_ENV) or "").strip()
    auth_scheme = str(
        source.get(AUTH_SCHEME_ENV) or SUPPORTED_AUTH_SCHEME
    ).strip().upper()

    if not api_key and not secret_key:
        return None
    if not api_key or not secret_key:
        raise CredentialConfigurationError("PARTIAL_CREDENTIAL_CONFIGURATION")
    if auth_scheme != SUPPORTED_AUTH_SCHEME:
        raise CredentialConfigurationError(
            f"UNSUPPORTED_AUTH_SCHEME:{auth_scheme}"
        )
    if any(ch in api_key for ch in "\r\n") or any(
        ch in secret_key for ch in "\r\n"
    ):
        raise CredentialConfigurationError("CREDENTIAL_NEWLINE_FORBIDDEN")
    return AccountIntelligenceCredentials(
        api_key=api_key,
        secret_key=secret_key,
        auth_scheme=auth_scheme,
    )


def credential_status(
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    source = os.environ if env is None else env
    api_key = str(source.get(API_KEY_ENV) or "").strip()
    secret_key = str(source.get(SECRET_KEY_ENV) or "").strip()
    auth_scheme = str(
        source.get(AUTH_SCHEME_ENV) or SUPPORTED_AUTH_SCHEME
    ).strip().upper()
    result = {
        "api_key_configured": bool(api_key),
        "secret_key_configured": bool(secret_key),
        "auth_scheme": auth_scheme,
        "credential_pair_complete": bool(api_key and secret_key),
        "api_key_fingerprint_sha256_12": (
            hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]
            if api_key
            else None
        ),
        "secret_value_exposed": False,
    }
    if bool(api_key) != bool(secret_key):
        result["configuration_state"] = "PARTIAL_CREDENTIAL_CONFIGURATION"
    elif not api_key:
        result["configuration_state"] = "NOT_CONFIGURED"
    elif auth_scheme != SUPPORTED_AUTH_SCHEME:
        result["configuration_state"] = "UNSUPPORTED_AUTH_SCHEME"
    else:
        result["configuration_state"] = "CONFIGURED_UNVERIFIED"
    return result


def evaluate_permission_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    failures: list[str] = []
    warnings: list[str] = []

    missing = sorted(
        field for field in REQUIRED_PERMISSION_FIELDS if field not in payload
    )
    failures.extend(f"MISSING_PERMISSION_FIELD:{field}" for field in missing)

    for field in sorted(REQUIRED_TRUE_FIELDS):
        if payload.get(field) is not True:
            failures.append(f"REQUIRED_TRUE_PERMISSION_NOT_TRUE:{field}")

    for field in sorted(FORBIDDEN_TRUE_FIELDS):
        if payload.get(field) is True:
            failures.append(f"FORBIDDEN_PERMISSION_ENABLED:{field}")

    known = (
        REQUIRED_TRUE_FIELDS
        | ALLOWED_TRUE_PERMISSION_FIELDS
        | FORBIDDEN_TRUE_FIELDS
        | {"ipRestrict"}
    )
    for field, value in payload.items():
        normalized = str(field)
        lower = normalized.lower()
        permission_like = (
            lower.startswith("enable")
            or lower.startswith("permit")
            or "withdraw" in lower
            or "transfer" in lower
            or "trading" in lower
        )
        if (
            permission_like
            and normalized not in known
            and isinstance(value, bool)
            and value is True
        ):
            failures.append(f"UNKNOWN_TRUE_PERMISSION:{normalized}")

    if payload.get("ipRestrict") is not True:
        warnings.append("IP_RESTRICTION_NOT_ENABLED")

    safe_permissions = {
        field: payload.get(field)
        for field in sorted(REQUIRED_PERMISSION_FIELDS)
        if field in payload
    }
    return {
        "status": (
            "PASS_STRICT_READ_ONLY_PERMISSION_CONTRACT"
            if not failures
            else "FAIL_PERMISSION_CONTRACT"
        ),
        "accepted": not failures,
        "failures": sorted(set(failures)),
        "warnings": sorted(set(warnings)),
        "observed_permission_flags": safe_permissions,
        "unknown_true_permission_fail_closed": True,
        "ip_restriction_required_for_permission_pass": False,
        "ip_restriction_recommended": True,
        **SAFETY,
    }


class BinanceReadOnlyPermissionClient:
    """Narrow signed GET client for API restriction verification only."""

    def __init__(
        self,
        credentials: AccountIntelligenceCredentials,
        *,
        base_url: str = BASE_URL,
        session: requests.Session | None = None,
        recv_window_ms: int = DEFAULT_RECV_WINDOW_MS,
    ) -> None:
        if credentials.auth_scheme != SUPPORTED_AUTH_SCHEME:
            raise CredentialConfigurationError(
                f"UNSUPPORTED_AUTH_SCHEME:{credentials.auth_scheme}"
            )
        if recv_window_ms <= 0 or recv_window_ms > 60_000:
            raise ValueError("recv_window_ms must be 1..60000")
        self.credentials = credentials
        self.base_url = base_url.rstrip("/")
        self.recv_window_ms = int(recv_window_ms)
        self.session = session or self._build_session()

    @staticmethod
    def _build_session() -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=2,
            connect=2,
            read=2,
            status=2,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            respect_retry_after_header=True,
            raise_on_status=False,
        )
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.headers.update({
            "User-Agent": "bottrade-spot-account-intelligence-security/1.0",
        })
        return session

    def _safe_response_json(
        self,
        response: requests.Response,
        *,
        operation: str,
    ) -> Mapping[str, Any]:
        if response.status_code != 200:
            code = None
            try:
                body = response.json()
                if isinstance(body, Mapping):
                    code = body.get("code")
            except Exception:
                code = None
            suffix = f":CODE={code}" if code is not None else ""
            raise PermissionContractError(
                f"{operation}_HTTP_{response.status_code}{suffix}"
            )
        try:
            body = response.json()
        except Exception as exc:
            raise PermissionContractError(
                f"{operation}_INVALID_JSON"
            ) from exc
        if not isinstance(body, Mapping):
            raise PermissionContractError(f"{operation}_NON_OBJECT_RESPONSE")
        return body

    def get_server_time_ms(self) -> int:
        try:
            response = self.session.get(
                f"{self.base_url}{SERVER_TIME_PATH}",
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise PermissionContractError(
                "SERVER_TIME_REQUEST_FAILED"
            ) from exc
        body = self._safe_response_json(response, operation="SERVER_TIME")
        value = body.get("serverTime")
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise PermissionContractError(
                "SERVER_TIME_VALUE_INVALID"
            ) from exc

    def get_api_restrictions(self) -> Mapping[str, Any]:
        timestamp_ms = self.get_server_time_ms()
        params = [
            ("recvWindow", str(self.recv_window_ms)),
            ("timestamp", str(timestamp_ms)),
        ]
        payload = urlencode(params)
        signature = hmac.new(
            self.credentials.secret_key.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params = params + [("signature", signature)]
        try:
            response = self.session.get(
                f"{self.base_url}{PERMISSION_PATH}",
                params=signed_params,
                headers={"X-MBX-APIKEY": self.credentials.api_key},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise PermissionContractError(
                "API_RESTRICTIONS_REQUEST_FAILED"
            ) from exc
        return self._safe_response_json(
            response,
            operation="API_RESTRICTIONS",
        )


def verify_live_permission_contract(
    credentials: AccountIntelligenceCredentials,
    *,
    client: BinanceReadOnlyPermissionClient | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    active_client = client or BinanceReadOnlyPermissionClient(credentials)
    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": utc_iso(evaluated_at),
        "credential_contract": {
            "configuration_state": "CONFIGURED",
            "auth_scheme": credentials.auth_scheme,
            "api_key_fingerprint_sha256_12": credentials.fingerprint,
            "secret_value_exposed": False,
        },
        **SAFETY,
    }
    try:
        payload = active_client.get_api_restrictions()
        permission = evaluate_permission_payload(payload)
        result["permission_contract"] = permission
        result["status"] = (
            "PASS_A1_READ_ONLY_CONNECTION"
            if permission["accepted"]
            else "FAIL_A1_PERMISSION_CONTRACT"
        )
    except (PermissionContractError, requests.RequestException) as exc:
        result["permission_contract"] = {
            "status": "UNVERIFIED",
            "accepted": False,
            "failures": [str(exc)],
            "warnings": [],
        }
        result["status"] = "FAIL_A1_CONNECTION_VERIFICATION"
    return result


def build_config_only_snapshot(
    env: Mapping[str, str] | None = None,
    *,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    status = credential_status(env)
    if status["configuration_state"] == "NOT_CONFIGURED":
        overall = "A1_NOT_CONFIGURED"
    elif status["configuration_state"] == "CONFIGURED_UNVERIFIED":
        overall = "A1_CONFIGURED_UNVERIFIED"
    else:
        overall = "A1_CONFIGURATION_INVALID"
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": utc_iso(evaluated_at),
        "status": overall,
        "credential_contract": status,
        "permission_contract": {
            "status": "NOT_RUN",
            "accepted": False,
        },
        **SAFETY,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "AccountIntelligenceCredentials",
    "BinanceReadOnlyPermissionClient",
    "CredentialConfigurationError",
    "PermissionContractError",
    "load_credentials_from_env",
    "credential_status",
    "evaluate_permission_payload",
    "verify_live_permission_contract",
    "build_config_only_snapshot",
]
