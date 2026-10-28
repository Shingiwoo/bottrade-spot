from __future__ import annotations

"""Weekly Macro M9E event dispatcher / automatic M2.

M9E is source-aware and fail-closed:
- event jobs are derived only from the active frozen M1 baseline;
- T0 official polling uses explicit official-source adapters;
- missing/unpublished actuals publish/retain WAIT_OFFICIAL and retry;
- verified actuals reuse the existing M2 builder/publisher;
- unsupported or malformed sources never become inferred actuals;
- all authority remains NONE.
"""

from datetime import UTC, datetime, timedelta
from html import unescape
import json
from pathlib import Path
import re
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .macro_automation_v1 import (
    build_due_job,
    list_due_jobs,
    mark_job_pass,
    persist_due_job,
    schedule_retry,
)
from .macro_baseline_v1 import validate_baseline
from .macro_calendar_overlay_v1 import load_active_overlay, validate_overlay
from .macro_revision_v1 import _active_revision, validate_revision
from .macro_event_state_v1 import build_event_state, publish_event_state

MODEL = "SPOT_V4_MACRO_M9E_EVENT_DISPATCH_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"

JOB_TYPE = "M2_OFFICIAL_ACTUAL"
DEFAULT_EVENT_EXPIRY_HOURS = 6
DEFAULT_EVENT_MAX_ATTEMPTS = 8
MAX_JOBS_PER_TICK = 2
HTTP_TIMEOUT_SECONDS = 8.0
USER_AGENT = "bottrade-spot-weekly-macro-m9e/1.0"


class MacroEventDispatcherError(RuntimeError):
    pass


def _authority() -> dict[str, str]:
    return {
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


def _parse_ts(value: Any) -> datetime:
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise MacroEventDispatcherError(f"INVALID_TIMESTAMP:{value}") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise MacroEventDispatcherError(f"TIMEZONE_REQUIRED:{value}")
    return stamp.astimezone(UTC)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as exc:
        raise MacroEventDispatcherError(f"STATE_JSON_INVALID:{path}") from exc
    if not isinstance(value, Mapping):
        raise MacroEventDispatcherError(f"STATE_JSON_NOT_OBJECT:{path}")
    return dict(value)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{__import__('os').getpid()}.tmp")
    tmp.write_text(
        json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    __import__("os").replace(tmp, path)


def _mark_job_fail_closed(
    state_root: Path | str,
    *,
    job: Mapping[str, Any],
    now: datetime,
    reason: str,
) -> dict[str, Any]:
    path = Path(state_root) / "automation" / "job_states" / f"{job['job_id']}.json"
    state = _read_json(path) or {}
    attempt = int(state.get("attempt") or 0) + 1
    history = list(state.get("attempt_history") or [])
    history.append({
        "attempt": attempt,
        "attempted_at": now.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "status": "FAIL_CLOSED",
        "retry_reason": reason,
        "error_class": "InvalidOfficialSourcePayload",
        "error_summary": reason,
    })
    row = {
        **state,
        "schema": state.get("schema", "SPOT_V4_MACRO_JOB_STATE_V1"),
        "schema_version": state.get("schema_version", "1.0.0"),
        "job_id": job["job_id"],
        "status": "FAIL_CLOSED",
        "attempt": attempt,
        "last_attempted_at": now.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "retry_reason": reason,
        "error_class": "InvalidOfficialSourcePayload",
        "error_summary": reason,
        "attempt_history": history,
        **_authority(),
    }
    _atomic_json(path, row)
    return row


def load_active_baseline(state_root: Path | str) -> dict[str, Any] | None:
    root = Path(state_root)
    pointer = _read_json(root / "macro_baseline_active.json")
    if not pointer:
        return None
    path = Path(str(pointer.get("baseline_path") or ""))
    if not path.is_absolute():
        path = root / path
    baseline = _read_json(path)
    if baseline is None:
        raise MacroEventDispatcherError("ACTIVE_BASELINE_FILE_MISSING")
    validated = validate_baseline(baseline, require_content_hash=True)
    if str(pointer.get("baseline_id")) != str(validated.get("baseline_id")):
        raise MacroEventDispatcherError("ACTIVE_BASELINE_ID_MISMATCH")
    if str(pointer.get("content_hash")) != str(validated.get("content_hash")):
        raise MacroEventDispatcherError("ACTIVE_BASELINE_HASH_MISMATCH")
    return validated


def m9d_canary_verified(state_root: Path | str) -> bool:
    marker = _read_json(Path(state_root) / "automation" / "m9d_canary_verified.json")
    return bool(marker and marker.get("broad_auto_publish_unlocked") is True)


def _approved_m2_adapter(event: Mapping[str, Any]) -> bool:
    event_id = str(event.get("event_id") or "")
    source = str(event.get("source_schedule") or "")
    host = (urlparse(source).hostname or "").lower()
    if event_id in {
        "US-CPI-2026-10-14", "US-PPI-2026-10-15",
    }:
        return host in {"bls.gov", "www.bls.gov"}
    if event_id == "US-RETAIL-SALES-2026-10-15":
        return host in {"census.gov", "www.census.gov"}
    if event_id == "CENSUS-DURABLE-2026-10-27":
        return (source == "https://www.newyorkfed.org/research/calendars/i-oct26.html"
                and event.get("event_name") == "US Durable Goods Orders September"
                and event.get("scheduled_at_utc") == "2026-10-27T12:30:00Z")
    if event_id == "CENSUS-NEW-HOME-2026-10-27":
        # Approved existing Census source family; frozen W44 NY Fed schedule
        # is calendar evidence only, NEVER a publisher of actuals.
        return (source == "https://www.newyorkfed.org/research/calendars/i-oct26.html"
                and event.get("event_name") == "New Residential Sales September"
                and event.get("scheduled_at_utc") == "2026-10-27T14:00:00Z")
    if event_id == "CENSUS-HOUSING-2026-10-20":
        return host in {"census.gov", "www.census.gov"} and str(event.get("event_name") or "").startswith("New Residential Construction")
    if event_id == "NAHB-HMI-2026-10-19":
        return host in {"nahb.org", "www.nahb.org"} and "Housing Market Index" in str(event.get("event_name") or "")
    if event_id == "DOL-CLAIMS-2026-10-29":
        # W44 M1 freezes a NY Fed public calendar reference. This approves
        # the calendar identity only; actual MUST come from dated DOL HTML.
        return (source == "https://www.newyorkfed.org/research/calendars/i-oct26.html"
                and event.get("event_name") == "US Initial Jobless Claims"
                and event.get("scheduled_at_utc") == "2026-10-29T12:30:00Z")
    if event_id in {"DOL-INITIAL-CLAIMS-2026-10-08", "DOL-INITIAL-CLAIMS-2026-10-22"}:
        return host in {"dol.gov", "www.dol.gov", "oui.doleta.gov"}
    if event_id in {"UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09", "UMICH-FINAL-2026-10-23"}:
        return host in {"sca.isr.umich.edu", "www.sca.isr.umich.edu"}
    if event_id == "BEA-GDP-Q3-2026-10-29":
        # BEA is an existing M9E official-source owner. Only the frozen W44
        # release identity is approved; scheduled release is not GDP actual.
        return (source == "https://www.bea.gov/news/schedule/"
                and event.get("event_name") == "US GDP Advance Estimate 2026 Q3"
                and event.get("scheduled_at_utc") == "2026-10-29T12:30:00Z")
    if event_id.startswith("BEA-TRADE-") and str(event.get("event_name") or "").startswith("U.S. International Trade in Goods and Services"):
        return host == "bea.gov" or host.endswith(".bea.gov")
    if event_id == "FED-FOMC-2026-10-28":
        return (source == "https://www.federalreserve.gov/newsevents/2026-october.htm"
                and event.get("event_name") == "Federal Reserve FOMC Policy Decision"
                and event.get("scheduled_at_utc") == "2026-10-28T18:00:00Z")
    if event_id.startswith("FED-FOMC-MINUTES-"):
        return (host == "www.federalreserve.gov" or host.endswith(".federalreserve.gov")) and _fed_minutes_url(str(event.get("event_name") or "")) is not None
    return False


def schedule_m2_event_jobs(
    *,
    state_root: Path | str,
    baseline: Mapping[str, Any],
    max_attempts: int = DEFAULT_EVENT_MAX_ATTEMPTS,
    expiry_hours: int = DEFAULT_EVENT_EXPIRY_HOURS,
    calendar_overlay: Mapping[str, Any] | None = None,
    active_revision: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    data = validate_baseline(baseline, require_content_hash=True)
    approved = None
    if calendar_overlay is not None:
        if active_revision is None:
            raise MacroEventDispatcherError("ACTIVE_REVISION_REQUIRED_FOR_OVERLAY")
        approved = validate_overlay(calendar_overlay, baseline=data, revision=active_revision)
    created = 0
    job_ids: list[str] = []
    skipped_unsupported: list[str] = []
    for event in _event_map(data, approved).values():
        # Calendar coverage is distinct from M2 source-adapter readiness.
        # Never schedule unsupported CPI/PPI/retail events into dead-letter loops.
        if not _approved_m2_adapter(event):
            skipped_unsupported.append(str(event.get("event_id") or "UNKNOWN"))
            continue
        due_at = _parse_ts(event["scheduled_at_utc"])
        job = build_due_job(
            job_type=JOB_TYPE,
            week_id=str(data["week_id"]),
            due_at=due_at,
            not_before=due_at,
            # Bounded recovery of W44 NRS actual published before this
            # existing adapter was repaired. Keep the 6h default elsewhere.
            # Observation/publish timestamps are NEVER backdated to T0.
            expires_at=due_at + timedelta(hours=(
                24 if str(event["event_id"]) in {
                    "CENSUS-NEW-HOME-2026-10-27", "CENSUS-DURABLE-2026-10-27"
                }
                else max(1, int(expiry_hours)))),
            event_id=str(event["event_id"]),
            checkpoint="T0",
            max_attempts=max(2, int(max_attempts)),
            source_requirements=("OFFICIAL_ACTUAL",),
        )
        was_created, _ = persist_due_job(state_root, job)
        created += int(was_created)
        job_ids.append(str(job["job_id"]))
    return {
        "status": "EVENT_JOBS_SCHEDULED",
        "baseline_id": data["baseline_id"],
        "week_id": data["week_id"],
        "jobs_created": created,
        "job_ids": job_ids,
        "unsupported_event_ids": skipped_unsupported,
        "source_adapter_coverage": (
            "PARTIAL_UNSUPPORTED_EVENTS" if skipped_unsupported else "SUPPORTED"
        ),
        **_authority(),
    }


def _extract_dol_pdf_text(raw: bytes) -> str:
    """Read a genuine bounded DOL PDF; no content when parser unavailable."""
    if not isinstance(raw, bytes) or not raw.startswith(b"%PDF-") or len(raw) > 1_500_000:
        raise ValueError("INVALID_DOL_PDF")
    from io import BytesIO
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("DOL_PDF_READER_UNAVAILABLE") from exc
    reader = PdfReader(BytesIO(raw), strict=True)
    if not 1 <= len(reader.pages) <= 30:
        raise ValueError("DOL_PDF_PAGE_COUNT")
    return " ".join(page.extract_text() or "" for page in reader.pages[:2])


def _poll_dol_claims_pdf(event: Mapping[str, Any], *, now: datetime,
                         http_get: Callable[[str, float], Mapping[str, Any]],
                         timeout_seconds: float) -> dict[str, Any]:
    """Pinned 22 Oct official press PDF, not rolling /ui/data.pdf."""
    import base64
    from hashlib import sha256
    url = "https://oui.doleta.gov/press/2026/102226.pdf"
    response = dict(http_get(url, timeout_seconds))
    calls = 2
    if response.get("status_code") != 200:
        return {"status":"WAIT_OFFICIAL","reason":"DOL_PDF_SOURCE_UNAVAILABLE",
                "reference":url,"network_call_count":calls}
    parsed = urlparse(str(response.get("final_url") or ""))
    if parsed.scheme != "https" or parsed.hostname != "oui.doleta.gov" or parsed.path != "/press/2026/102226.pdf":
        return {"status":"INVALID_SOURCE_PAYLOAD","reason":"DOL_PDF_UNTRUSTED_REDIRECT","network_call_count":calls}
    try:
        raw = base64.b64decode(response.get("body_base64") or "",validate=True)
        txt = re.sub(r"\s+"," ",_extract_dol_pdf_text(raw))
    except (ValueError, TypeError, OSError):
        return {"status":"WAIT_OFFICIAL","reason":"DOL_PDF_UNREADABLE","network_call_count":calls}
    if not (re.search(r"Thursday,?\s+October\s+22,?\s+2026",txt,re.I)
            and re.search(r"UNEMPLOYMENT\s+INSURANCE\s+WEEKLY\s+CLAIMS",txt,re.I)
            and re.search(r"in the week ending\s+October\s+17",txt,re.I)):
        return {"status":"WAIT_OFFICIAL","reason":"DOL_PDF_WRONG_RELEASE","network_call_count":calls}
    actual = re.search(r"in the week ending\s+October\s+17,?\s+the advance figure for seasonally adjusted\s+initial\s+claims was\s+([0-9]{1,3}(?:,[0-9]{3})+)",txt,re.I)
    previous = re.search(r"previous week's level was revised\s+(?:up|down)\s+by\s+[0-9]{1,3}(?:,[0-9]{3})+\s+from\s+[0-9]{1,3}(?:,[0-9]{3})+\s+to\s+([0-9]{1,3}(?:,[0-9]{3})+)",txt,re.I)
    if not actual or not previous:
        return {"status":"WAIT_OFFICIAL","reason":"DOL_PDF_VALUE_NOT_PARSEABLE","network_call_count":calls}
    a=int(actual.group(1).replace(",",""))
    prev=int(previous.group(1).replace(",",""))
    if not (50_000 <= a <= 1_000_000 and 50_000 <= prev <= 1_000_000):
        return {"status":"INVALID_SOURCE_PAYLOAD","reason":"DOL_PDF_VALUE_OUT_OF_RANGE","network_call_count":calls}
    return {"status":"OFFICIAL_ACTUAL","network_call_count":calls,"official_actual":{
        "source_id":"DOL:DOL-INITIAL-CLAIMS-2026-10-22:PDF",
        "source_type":"DEPARTMENT_OF_LABOR","publisher":"U.S. Department of Labor",
        "reference":url,"document_sha256":sha256(raw).hexdigest(),
        "retrieved_at":now.astimezone(UTC).isoformat(),"actual_verified":True,
        "actual":a,"previous_revised":prev,"actual_unit":"CLAIMS_PERSONS",
        "measurement_week_ending":"2026-10-17","release_date":"2026-10-22",
        "source_access_mode":"OFFICIAL_PDF_DIRECT"}}


def _http_get(url: str, timeout_seconds: float = HTTP_TIMEOUT_SECONDS) -> dict[str, Any]:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        },
    )
    try:
        with urlopen(request, timeout=float(timeout_seconds)) as response:
            raw = response.read(1_500_001 if url.endswith(".pdf") else 2_000_000)
            final_url = response.geturl()
            status = int(getattr(response, "status", 200))
            if url.endswith(".pdf"):
                import base64
                return {"status_code":status, "final_url":final_url,
                        "body_base64":base64.b64encode(raw).decode("ascii")}
            return {"status_code":status,"final_url":final_url,
                    "body":raw.decode("utf-8",errors="replace")}
    except HTTPError as exc:
        return {
            "status_code": int(exc.code),
            "body": "",
            "final_url": url,
            "error": f"HTTP_{exc.code}",
        }
    except (URLError, TimeoutError, OSError) as exc:
        return {
            "status_code": None,
            "body": "",
            "final_url": url,
            "error": f"{type(exc).__name__}:{str(exc)[:240]}",
        }


def _plain_text(html: str) -> str:
    text = re.sub(r"(?is)<script\b.*?</script>|<style\b.*?</style>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", unescape(text)).strip()


def _slug_bea_trade(event_name: str) -> str:
    value = event_name.lower().replace("u.s.", "us")
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    value = value.replace("us-international-trade-in-goods-and-services-", "us-international-trade-goods-and-services-")
    return value


def _poll_bea_trade(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    name = str(event.get("event_name") or "")
    if not name.startswith("U.S. International Trade in Goods and Services"):
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    year = _parse_ts(event["scheduled_at_utc"]).year
    release_url = f"https://www.bea.gov/news/{year}/{_slug_bea_trade(name)}"
    response = dict(http_get(release_url, timeout_seconds))
    calls = 1
    if response.get("status_code") != 200:
        return {
            "status": "WAIT_OFFICIAL",
            "reason": response.get("error") or f"HTTP_{response.get('status_code')}",
            "reference": release_url,
            "network_call_count": calls,
        }
    final_host = (urlparse(str(response.get("final_url") or release_url)).hostname or "").lower()
    if not (final_host == "bea.gov" or final_host.endswith(".bea.gov")):
        return {
            "status": "INVALID_SOURCE_PAYLOAD",
            "reason": "BEA_REDIRECT_OUTSIDE_OFFICIAL_DOMAIN",
            "network_call_count": calls,
        }
    text = _plain_text(str(response.get("body") or ""))
    if "U.S. International Trade in Goods and Services" not in text:
        return {
            "status": "WAIT_OFFICIAL",
            "reason": "BEA_RELEASE_TITLE_NOT_PRESENT",
            "reference": release_url,
            "network_call_count": calls,
        }
    match = re.search(
        r"goods and services trade deficit\s+(?:increased|decreased)[^.]{0,240}?to\s+\$([0-9]+(?:\.[0-9]+)?)\s+billion",
        text,
        re.IGNORECASE,
    )
    if not match:
        return {
            "status": "WAIT_OFFICIAL",
            "reason": "BEA_TRADE_ACTUAL_NOT_YET_PARSEABLE",
            "reference": release_url,
            "network_call_count": calls,
        }
    deficit = -float(match.group(1))
    return {
        "status": "OFFICIAL_ACTUAL",
        "network_call_count": calls,
        "official_actual": {
            "source_id": f"BEA:{event['event_id']}",
            "source_type": "OFFICIAL_PUBLISHER",
            "publisher": "U.S. Bureau of Economic Analysis",
            "reference": release_url,
            "retrieved_at": now.astimezone(UTC).isoformat(),
            "actual_verified": True,
            "actual": deficit,
            "actual_unit": "USD_BILLION_BALANCE",
        },
    }


_MONTHS = {
    name: index
    for index, name in enumerate(
        (
            "",
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        )
    )
    if name
}


def _fed_minutes_url(event_name: str) -> str | None:
    match = re.search(
        r"Meeting of\s+([A-Za-z]+)\s+(\d{1,2})(?:-(\d{1,2}))?,\s*(\d{4})",
        event_name,
        re.IGNORECASE,
    )
    if not match:
        return None
    month_name = match.group(1).title()
    month = _MONTHS.get(month_name)
    if month is None:
        return None
    end_day = int(match.group(3) or match.group(2))
    year = int(match.group(4))
    return f"https://www.federalreserve.gov/monetarypolicy/fomcminutes{year:04d}{month:02d}{end_day:02d}.htm"


def _poll_bea_gdp_advance_q3_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """Existing BEA M9E official release: advance real GDP Q3-2026 SAAR.

    Rate comes ONLY from the headline real-GDP annual-rate sentence, not
    nominal GDP, GDP prices, prior quarter, third estimate or consensus.
    """
    if (event.get("event_id") != "BEA-GDP-Q3-2026-10-29"
            or not _approved_m2_adapter(event)):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "BEA_GDP_W44_IDENTITY_INVALID", "network_call_count": 0}
    due = _parse_ts(event["scheduled_at_utc"])
    if now.astimezone(UTC) < due:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    url = "https://www.bea.gov/news/2026/gdp-advance-estimate-3rd-quarter-2026"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL",
                "reason": response.get("error") or "BEA_GDP_Q3_NOT_RELEASED",
                "reference": url, "network_call_count": 1}
    final = urlparse(str(response.get("final_url") or ""))
    if (final.scheme != "https" or final.hostname != "www.bea.gov"
            or final.path != "/news/2026/gdp-advance-estimate-3rd-quarter-2026"
            or final.query or final.fragment):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "BEA_GDP_UNTRUSTED_REDIRECT", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    if not (re.search(r"\bGDP\s*\(Advance Estimate\),\s*3rd Quarter 2026\b", text, re.I)
            and re.search(r"\bOctober\s+29,\s+2026\b", text, re.I)
            and re.search(r"\bU\.S\. Bureau of Economic Analysis\b", text, re.I)):
        return {"status": "WAIT_OFFICIAL",
                "reason": "BEA_GDP_Q3_RELEASE_NOT_ATTESTED", "network_call_count": 1}
    match = re.search(
        r"\bReal gross domestic product\s*\(GDP\)\s*"
        r"(increased|decreased)\s+at\s+an\s+annual\s+rate\s+of\s+"
        r"([0-9]{1,2}(?:\.[0-9]{1,2})?)\s+percent\s+"
        r"in\s+the\s+third\s+quarter\s+of\s+2026\b", text, re.I)
    if not match:
        return {"status": "WAIT_OFFICIAL",
                "reason": "BEA_REAL_GDP_Q3_HEADLINE_NOT_PARSEABLE", "network_call_count": 1}
    actual = float(match.group(2)) * (1 if match.group(1).lower() == "increased" else -1)
    if not -30.0 <= actual <= 30.0:
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "BEA_GDP_Q3_SAAR_OUT_OF_RANGE", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": "BEA:GDP:ADVANCE:2026-Q3",
        "source_type": "BEA",
        "publisher": "U.S. Bureau of Economic Analysis",
        "reference": url,
        "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True,
        "actual": actual,
        "actual_unit": "PCT_REAL_GDP_SAAR",
        "reference_quarter": "2026-Q3",
        "estimate_phase": "ADVANCE",
        "release_date": "2026-10-29",
    }}


def _poll_fed_fomc_statement_october_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """Existing Fed official source: 28-Oct statement and target range ONLY.

    The official Fed calendar is a T0 reference, not an actual. Previous
    September press releases and unrelated implementation notes fail closed.
    """
    if (event.get("event_id") != "FED-FOMC-2026-10-28"
            or not _approved_m2_adapter(event)):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "FED_FOMC_W44_IDENTITY_INVALID", "network_call_count": 0}
    due = _parse_ts(event["scheduled_at_utc"])
    if now.astimezone(UTC) < due:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    url = "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL",
                "reason": response.get("error") or "FED_FOMC_STATEMENT_UNAVAILABLE",
                "reference": url, "network_call_count": 1}
    final = urlparse(str(response.get("final_url") or ""))
    if (final.scheme != "https" or final.hostname != "www.federalreserve.gov"
            or final.path != "/newsevents/pressreleases/monetary20261028a.htm"
            or final.query or final.fragment):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "FED_FOMC_STATEMENT_UNTRUSTED_REDIRECT", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    if not (re.search(r"\bOctober\s+28,\s+2026\b", text, re.I)
            and re.search(r"Federal Reserve issues FOMC statement", text, re.I)
            and re.search(r"For release at 2:00 p\.m\.\s+EDT\b", text, re.I)
            and re.search(r"The Federal Open Market Committee approved the following statement", text, re.I)):
        return {"status": "WAIT_OFFICIAL",
                "reason": "FED_FOMC_OCT28_RELEASE_NOT_ATTESTED", "network_call_count": 1}
    # Extract the *decision sentence*, not a historical or speculative range
    # elsewhere on the page. Rates are percentages, not percentage points.
    decision = re.search(
        r"\bThe Committee decided to\s+(maintain|raise|increase|reduce|lower|keep|leave|hold)"
        r"\s+the target range for the federal funds rate\b([^.]*)\.",
        text, re.I,
    )
    if not decision:
        return {"status": "WAIT_OFFICIAL",
                "reason": "FED_FOMC_DECISION_NOT_PARSEABLE", "network_call_count": 1}
    rate = re.search(
        r"\b(?:to|at)\s+(\d{1,2}(?:-\d{1,2}/\d{1,2}|\.\d{1,3})?)"
        r"\s+to\s+(\d{1,2}(?:-\d{1,2}/\d{1,2}|\.\d{1,3})?)"
        r"\s+percent\b", decision.group(2), re.I,
    )
    if not rate:
        return {"status": "WAIT_OFFICIAL",
                "reason": "FED_FOMC_TARGET_RANGE_NOT_PARSEABLE", "network_call_count": 1}

    def pct(raw: str) -> float:
        if "-" in raw and "/" in raw:
            whole, fraction = raw.split("-", 1)
            numerator, denominator = fraction.split("/", 1)
            if int(denominator) not in {2, 4, 8}:
                raise ValueError("UNSUPPORTED_FED_RATE_FRACTION")
            return int(whole) + int(numerator) / int(denominator)
        return float(raw)

    try:
        lower, upper = pct(rate.group(1)), pct(rate.group(2))
    except (ValueError, ZeroDivisionError):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "FED_FOMC_RATE_FRACTION_INVALID", "network_call_count": 1}
    if not (0.0 <= lower < upper <= 20.0 and round(upper - lower, 4) in {0.25, 0.5}):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "FED_FOMC_TARGET_RANGE_INVALID", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": "FED:FOMC:POLICY_DECISION:2026-10-28",
        "source_type": "OFFICIAL_PUBLISHER",
        "publisher": "Board of Governors of the Federal Reserve System",
        "reference": url, "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True,
        "actual": upper,
        "actual_unit": "PCT_TARGET_UPPER_BOUND",
        "target_lower_pct": lower,
        "target_upper_pct": upper,
        "policy_action": decision.group(1).upper(),
        "release_date": "2026-10-28",
    }}


def _poll_fed_minutes(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    release_url = _fed_minutes_url(str(event.get("event_name") or ""))
    if not release_url:
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    response = dict(http_get(release_url, timeout_seconds))
    calls = 1
    if response.get("status_code") != 200:
        return {
            "status": "WAIT_OFFICIAL",
            "reason": response.get("error") or f"HTTP_{response.get('status_code')}",
            "reference": release_url,
            "network_call_count": calls,
        }
    final_host = (urlparse(str(response.get("final_url") or release_url)).hostname or "").lower()
    if final_host != "www.federalreserve.gov":
        return {
            "status": "INVALID_SOURCE_PAYLOAD",
            "reason": "FED_REDIRECT_OUTSIDE_OFFICIAL_DOMAIN",
            "network_call_count": calls,
        }
    text = _plain_text(str(response.get("body") or ""))
    markers = (
        "Minutes of the Federal Open Market Committee",
        "Federal Open Market Committee",
    )
    if not all(marker.lower() in text.lower() for marker in markers):
        return {
            "status": "WAIT_OFFICIAL",
            "reason": "FOMC_MINUTES_RELEASE_NOT_PRESENT",
            "reference": release_url,
            "network_call_count": calls,
        }
    return {
        "status": "OFFICIAL_ACTUAL",
        "network_call_count": calls,
        "official_actual": {
            "source_id": f"FED:{event['event_id']}",
            "source_type": "OFFICIAL_PUBLISHER",
            "publisher": "Board of Governors of the Federal Reserve System",
            "reference": release_url,
            "retrieved_at": now.astimezone(UTC).isoformat(),
            "actual_verified": True,
            "actual": "FOMC_MINUTES_RELEASED",
        },
    }



def _poll_nahb_hmi_october_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """Verified October NAHB press release only; never reuse September HMI.

    Strict event/release identity, NAHB-owned URL and published date, and
    explicit October HMI number are required. Failure remains WAIT_OFFICIAL.
    """
    if event.get("event_id") != "NAHB-HMI-2026-10-19":
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    released = _parse_ts(event["scheduled_at_utc"])
    if released.date().isoformat() != "2026-10-19" or released.hour != 14:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "NAHB_SCHEDULE_MISMATCH", "network_call_count": 0}
    if now.astimezone(UTC) < released:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    reference = ("https://www.nahb.org/news-and-economics/press-releases/"
                 "2026/10/builder-sentiment-falls-on-rising-rates")
    response = dict(http_get(reference, timeout_seconds))
    if response.get("status_code") != 200:
        return {"status": "WAIT_OFFICIAL", "reason": response.get("error") or f"HTTP_{response.get('status_code')}",
                "network_call_count": 1}
    parsed = urlparse(str(response.get("final_url") or ""))
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != "www.nahb.org" or parsed.path != urlparse(reference).path:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "NAHB_UNTRUSTED_REDIRECT", "network_call_count": 1}
    body = str(response.get("body") or "")
    if not re.search(r'datetime=["\x27]2026-10-19["\x27]', body, re.I) or not re.search(r'datePublished["\x27]?\s*:\s*["\x27]2026-10-19', body, re.I):
        return {"status": "WAIT_OFFICIAL", "reason": "NAHB_OCT19_RELEASE_NOT_ATTESTED", "network_call_count": 1}
    text = _plain_text(body)
    hit = re.search(
        r"Builder confidence in the market for newly built single-family homes"
        r"\s+fell\s+(?:three|3)\s+points\s+to\s+([0-9]{1,2})\s+in\s+October",
        text, re.I,
    )
    if not hit:
        return {"status": "WAIT_OFFICIAL", "reason": "NAHB_OCTOBER_ACTUAL_NOT_PARSEABLE", "network_call_count": 1}
    actual = int(hit.group(1))
    if not 0 <= actual <= 100 or actual + 3 > 100:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "NAHB_HMI_OUT_OF_RANGE", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": "NAHB:HMI:2026-10",
        "source_type": "OFFICIAL_PUBLISHER",
        "publisher": "National Association of Home Builders",
        "reference": reference, "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True, "actual": actual, "actual_unit": "INDEX",
        "previous_original": actual + 3, "reference_month": "2026-10",
    }}


def _poll_census_housing_starts_september_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """One dated official NRC release. Only headline *Housing Starts* in Sep.

    The W43 frozen forecast unit is THOUSAND_SAAR; the Census narrative
    reports actual units/year. No August reuse, pre-release fetch, PDF
    decoding, building-permit substitution, or assumed missing actual.
    """
    if str(event.get("event_id") or "") != "CENSUS-HOUSING-2026-10-20":
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    released = _parse_ts(event["scheduled_at_utc"])
    if released.isoformat() != "2026-10-20T12:30:00+00:00":
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_NRC_SCHEDULE_MISMATCH", "network_call_count": 0}
    if now.astimezone(UTC) < released:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}

    url = "https://www.census.gov/construction/nrc/current/index.html"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL", "reason": response.get("error") or "CENSUS_NRC_HTTP_ERROR",
                "reference": url, "network_call_count": 1}
    final = urlparse(str(response.get("final_url") or ""))
    if final.scheme != "https" or final.hostname != "www.census.gov" or final.path != "/construction/nrc/current/index.html":
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_NRC_REDIRECT_UNTRUSTED", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    if not re.search(r"FOR IMMEDIATE RELEASE\s*:\s*Tuesday,\s+October\s+20,\s+2026\b", text, re.I):
        return {"status": "WAIT_OFFICIAL", "reason": "CENSUS_NRC_OCT20_RELEASE_NOT_ATTESTED", "network_call_count": 1}
    if not re.search(r"MONTHLY NEW RESIDENTIAL CONSTRUCTION\s*,?\s*SEPTEMBER\s+2026\b", text, re.I):
        return {"status": "WAIT_OFFICIAL", "reason": "CENSUS_NRC_SEPTEMBER_RELEASE_MISSING", "network_call_count": 1}

    match = re.search(
        r"\bHousing Starts\s+Privately[- ]owned housing starts in September"
        r"\s+were\s+at\s+a\s+seasonally\s+adjusted\s+annual\s+rate\s+of\s+"
        r"([0-9]{1,3}(?:,[0-9]{3}){2})\b",
        text, re.I,
    )
    if not match:
        return {"status": "WAIT_OFFICIAL", "reason": "CENSUS_NRC_HOUSING_STARTS_NOT_PARSEABLE", "network_call_count": 1}
    annual_units = int(match.group(1).replace(",", ""))
    if not 250_000 <= annual_units <= 3_500_000:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_NRC_STARTS_OUT_OF_RANGE", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": "CENSUS:NRC:HOUSING_STARTS:2026-09",
        "source_type": "CENSUS",
        "publisher": "U.S. Census Bureau",
        "reference": url,
        "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True,
        "actual": annual_units / 1000,
        "actual_unit": "THOUSAND_SAAR",
        "measurement_month": "2026-09",
        "release_date": "2026-10-20",
        "raw_housing_starts_saar": annual_units,
    }}


def _poll_census_durable_september_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """M9E existing Census official source family, dated Sep 2026 M3 advance.

    Reject a newer rolling current report, August, full M3 report and
    transportation-only orders. Actual is headline durable orders MoM percent.
    """
    if (event.get("event_id") != "CENSUS-DURABLE-2026-10-27"
            or not _approved_m2_adapter(event)):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "CENSUS_DURABLE_W44_IDENTITY_INVALID", "network_call_count": 0}
    due = _parse_ts(event["scheduled_at_utc"])
    if now.astimezone(UTC) < due:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    url = "https://www.census.gov/manufacturing/m3/adv/current/index.html"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL", "reason": "CENSUS_M3_ADV_HTTP_ERROR",
                "network_call_count": 1, "reference": url}
    final = urlparse(str(response.get("final_url") or ""))
    if (final.scheme != "https" or final.hostname != "www.census.gov"
            or final.path != "/manufacturing/m3/adv/current/index.html"
            or final.query or final.fragment):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "CENSUS_M3_ADV_REDIRECT_UNTRUSTED", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    if not (re.search(r"FOR IMMEDIATE RELEASE\s*:\s*Tuesday,\s+October\s+27,\s+2026\b", text, re.I)
            and re.search(r"Monthly Advance Report on Durable Goods Manufacturers", text, re.I)
            and re.search(r"\bCB\s*26-169\b", text, re.I)):
        return {"status": "WAIT_OFFICIAL",
                "reason": "CENSUS_M3_ADV_SEPT2026_RELEASE_NOT_ATTESTED", "network_call_count": 1}
    m = re.search(
        r"New orders for manufactured durable goods in September,?[^.]{0,220}?"
        r"\b(increased|decreased)\s+\$([0-9]+(?:\.[0-9]+)?)\s+billion"
        r"\s+or\s+([0-9]+(?:\.[0-9]+)?)\s+percent"
        r"\s+to\s+\$([0-9]+(?:\.[0-9]+)?)\s+billion\b", text, re.I)
    if not m:
        return {"status": "WAIT_OFFICIAL",
                "reason": "CENSUS_M3_ADV_HEADLINE_UNPARSEABLE", "network_call_count": 1}
    change = float(m.group(3)) * (1 if m.group(1).lower() == "increased" else -1)
    amount = float(m.group(4))
    if not (-20 <= change <= 20 and 100 <= amount <= 1000):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "CENSUS_M3_ADV_VALUE_OUT_OF_RANGE", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": "CENSUS:M3:DURABLE_ORDERS:2026-09",
        "source_type": "CENSUS",
        "publisher": "U.S. Census Bureau",
        "reference": url,
        "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True,
        "actual": change,
        "actual_unit": "PCT_MOM",
        "headline_new_orders_usd_billion": amount,
        "measurement_month": "2026-09",
        "release_date": "2026-10-27",
    }}


def _poll_census_new_sales_september_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """Existing Census NRS feed: verify Sep 2026 national sales, not inventory.

    Rolling /current/ must fail closed when Census advances to October.
    Never use the NY Fed calendar, stale August release, inventory or price.
    """
    if not _approved_m2_adapter(event) or event.get("event_id") != "CENSUS-NEW-HOME-2026-10-27":
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "CENSUS_NRS_W44_IDENTITY_INVALID", "network_call_count": 0}
    due = _parse_ts(event["scheduled_at_utc"])
    if now.astimezone(UTC) < due:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    url = "https://www.census.gov/construction/nrs/current/index.html"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL",
                "reason": response.get("error") or "CENSUS_NRS_HTTP_ERROR",
                "reference": url, "network_call_count": 1}
    final = urlparse(str(response.get("final_url") or ""))
    if (final.scheme != "https" or final.hostname != "www.census.gov"
            or final.path != "/construction/nrs/current/index.html"
            or final.query or final.fragment):
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "CENSUS_NRS_UNTRUSTED_REDIRECT", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    if not (re.search(r"FOR IMMEDIATE RELEASE\s*:\s*Tuesday,\s+October\s+27,\s+2026\b", text, re.I)
            and re.search(r"MONTHLY NEW RESIDENTIAL SALES\s*,?\s*SEPTEMBER\s+2026\b", text, re.I)
            and re.search(r"\bCB26-174\b", text, re.I)):
        return {"status": "WAIT_OFFICIAL",
                "reason": "CENSUS_NRS_SEPT2026_RELEASE_NOT_ATTESTED", "network_call_count": 1}
    match = re.search(
        r"\bNew Home Sales\s+Sales of new single-family houses in September 2026"
        r"\s+were\s+at\s+a\s+seasonally[- ]adjusted annual rate of"
        r"\s+([0-9]{1,3}(?:,[0-9]{3}){1,2})\b", text, re.I)
    if not match:
        return {"status": "WAIT_OFFICIAL",
                "reason": "CENSUS_NRS_HEADLINE_SALES_UNPARSEABLE", "network_call_count": 1}
    annual_houses = int(match.group(1).replace(",", ""))
    if not 200_000 <= annual_houses <= 2_000_000:
        return {"status": "INVALID_SOURCE_PAYLOAD",
                "reason": "CENSUS_NRS_SALES_OUT_OF_RANGE", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": "CENSUS:NRS:NEW_HOME_SALES:2026-09",
        "source_type": "CENSUS",
        "publisher": "U.S. Census Bureau",
        "reference": url,
        "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True,
        "actual": annual_houses,
        "actual_unit": "HOUSES_SAAR",
        "measurement_month": "2026-09",
        "release_date": "2026-10-27",
    }}


def _poll_dol_initial_claims(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """Read a date-specific ETA release, never the rolling DOL index.

    On Oct 8 the report covers the *week ending Oct 3*. This date anchor
    prevents publishing last week's number merely because it is still shown
    on an official landing page.
    """
    expected_days = {
        "DOL-INITIAL-CLAIMS-2026-10-08": "2026-10-08",
        "DOL-INITIAL-CLAIMS-2026-10-22": "2026-10-22",
        "DOL-CLAIMS-2026-10-29": "2026-10-29",
    }
    expected = expected_days.get(str(event.get("event_id") or ""))
    if expected is None:
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    release = _parse_ts(event["scheduled_at_utc"])
    if release.date().isoformat() != expected:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "DOL_RELEASE_DATE_MISMATCH", "network_call_count": 0}
    if now.astimezone(UTC) < release:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    release_url = f"https://www.dol.gov/newsroom/releases/eta/eta{release:%Y%m%d}"
    response = dict(http_get(release_url, timeout_seconds))
    if response.get("status_code") != 200:
        if event.get("event_id") == "DOL-INITIAL-CLAIMS-2026-10-22":
            return _poll_dol_claims_pdf(event, now=now, http_get=http_get,
                                        timeout_seconds=timeout_seconds)
        return {"status":"WAIT_OFFICIAL","reason":"DOL_HTML_UNAVAILABLE",
                "reference":release_url,"network_call_count":1}
    final_url = str(response.get("final_url") or "")
    parsed = urlparse(final_url)
    if (parsed.hostname or "").lower() != "www.dol.gov" or not parsed.path.lower().endswith(f"/eta/eta{release:%Y%m%d}"):
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "DOL_RELEASE_REDIRECT_INVALID", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    week_ending = release - timedelta(days=5)
    marker = f"week ending {week_ending:%B} {week_ending.day}"
    if "Unemployment Insurance Weekly Claims Report" not in text or marker.lower() not in text.lower():
        return {"status": "WAIT_OFFICIAL", "reason": "DOL_CURRENT_WEEK_RELEASE_NOT_PRESENT", "network_call_count": 1}
    match = re.search(
        r"in the week ending\s+" + re.escape(f"{week_ending:%B} {week_ending.day}")
        + r",?\s+(?:the\s+)?advance figure for seasonally adjusted initial claims was\s+([0-9]{1,3}(?:,[0-9]{3})+)",
        text, re.IGNORECASE,
    )
    if not match:
        return {"status": "WAIT_OFFICIAL", "reason": "DOL_INITIAL_CLAIMS_NOT_PARSEABLE", "network_call_count": 1}
    actual = int(match.group(1).replace(",", ""))
    if not 50000 <= actual <= 1000000:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "DOL_INITIAL_CLAIMS_RANGE_INVALID", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": f"DOL:{event['event_id']}", "source_type": "DEPARTMENT_OF_LABOR",
        "publisher": "U.S. Department of Labor, Employment and Training Administration",
        "reference": release_url, "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True, "actual": actual, "actual_unit": "CLAIMS_PERSONS",
        "measurement_week_ending": week_ending.date().isoformat(),
    }}


def _poll_umich_sentiment(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """Match the exact October release PHASE as well as event date.

    Preliminary 9 Oct cannot be recycled as Final 23 Oct.
    """
    expected = {
        "UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09": ("2026-10-09", "Preliminary", "PRELIMINARY"),
        "UMICH-FINAL-2026-10-23": ("2026-10-23", "Final", "FINAL"),
    }.get(str(event.get("event_id") or ""))
    if expected is None:
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    release = _parse_ts(event["scheduled_at_utc"])
    if release.date().isoformat() != expected[0]:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "UMICH_RELEASE_DATE_MISMATCH", "network_call_count": 0}
    if now.astimezone(UTC) < release:
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    release_url = "https://www.sca.isr.umich.edu/"
    response = dict(http_get(release_url, timeout_seconds))
    if response.get("status_code") != 200:
        return {"status": "WAIT_OFFICIAL", "reason": response.get("error") or f"HTTP_{response.get('status_code')}",
                "reference": release_url, "network_call_count": 1}
    parsed = urlparse(str(response.get("final_url") or ""))
    if (parsed.hostname or "").lower() not in {"www.sca.isr.umich.edu", "sca.isr.umich.edu"}:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "UMICH_REDIRECT_OUTSIDE_OFFICIAL_DOMAIN", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    heading = re.search(rf"{expected[1]} Results for October 2026", text, re.IGNORECASE)
    if not heading:
        return {"status": "WAIT_OFFICIAL", "reason": f"UMICH_OCT_{expected[2]}_NOT_RELEASED", "network_call_count": 1}
    excerpt = text[heading.end():heading.end()+1400]
    if not re.search(r"\bOct\s+Sep\s+Oct\s+M-M\s+Y-Y\s+2026\s+2026\s+2025\b", excerpt, re.I):
        return {"status": "WAIT_OFFICIAL", "reason": "UMICH_OCT_TABLE_HEADER_NOT_MATCHED", "network_call_count": 1}
    match = re.search(r"Index of Consumer Sentiment\s+([0-9]{1,3}(?:\.[0-9]+)?)\b", excerpt, re.I)
    if not match:
        return {"status": "WAIT_OFFICIAL", "reason": "UMICH_SENTIMENT_INDEX_NOT_PARSEABLE", "network_call_count": 1}
    actual = float(match.group(1))
    if not 0 < actual <= 120:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "UMICH_INDEX_OUT_OF_RANGE", "network_call_count": 1}
    return {"status": "OFFICIAL_ACTUAL", "network_call_count": 1, "official_actual": {
        "source_id": f"UMICH:{event['event_id']}", "source_type": "OFFICIAL_PUBLISHER",
        "publisher": "University of Michigan Surveys of Consumers",
        "reference": release_url, "retrieved_at": now.astimezone(UTC).isoformat(),
        "actual_verified": True, "actual": actual, "actual_unit": "CONSUMER_SENTIMENT_INDEX",
        "release_phase": expected[2], "reference_month": "2026-10",
    }}


def _poll_bls_september_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    """BLS public no-key series API; strict release/month/series checks.

    CPI headline YoY uses CUUR0000SA0 (unadjusted September vs last Sep).
    PPI final-demand MoM uses WPSFD4 (seasonally adjusted Sep vs Aug).
    These are explicitly *derived from official indexes* rather than scraped
    percentages; publication is frozen to observation time and index vintage.
    """
    eid = str(event.get("event_id") or "")
    params = {
        "US-CPI-2026-10-14": ("CUUR0000SA0", "2026-10-14", "2025", "M09", "PCT_YOY"),
        "US-PPI-2026-10-15": ("WPSFD4", "2026-10-15", "2026", "M08", "PCT_MOM"),
    }
    if eid not in params:
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    series_id, day, prior_year, prior_month, unit = params[eid]
    stamp = _parse_ts(event["scheduled_at_utc"])
    if stamp.date().isoformat() != day:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_RELEASE_DAY_MISMATCH", "network_call_count": 0}
    if now.astimezone(UTC) < stamp.astimezone(UTC):
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    url = f"https://api.bls.gov/publicAPI/v2/timeseries/data/{series_id}"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL", "reason": response.get("error") or f"BLS_HTTP_{response.get('status_code')}",
                "reference": url, "network_call_count": 1}
    final_url = str(response.get("final_url") or url)
    parsed = urlparse(final_url)
    if parsed.scheme != "https" or parsed.hostname != "api.bls.gov" or parsed.path != f"/publicAPI/v2/timeseries/data/{series_id}":
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_API_REDIRECT_UNTRUSTED", "network_call_count": 1}
    try:
        body = json.loads(str(response.get("body") or ""))
    except (json.JSONDecodeError, TypeError):
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_API_NON_JSON", "network_call_count": 1}
    if body.get("status") != "REQUEST_SUCCEEDED":
        return {"status": "WAIT_OFFICIAL", "reason": "BLS_API_NOT_READY", "network_call_count": 1}
    series = (body.get("Results") or {}).get("series")
    if not isinstance(series, list) or len(series) != 1 or series[0].get("seriesID") != series_id:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_SERIES_ID_MISMATCH", "network_call_count": 1}
    raw = series[0].get("data") or []
    if not isinstance(raw, list) or not raw:
        return {"status": "WAIT_OFFICIAL", "reason": "BLS_DATA_EMPTY", "network_call_count": 1}
    rows = {(str(x.get("year")), str(x.get("period"))): x for x in raw if isinstance(x, Mapping)}
    # Sept must be the current series tip, not a revised historical point.
    current = rows.get(("2026", "M09"))
    if current is None or str(raw[0].get("year")) != "2026" or str(raw[0].get("period")) != "M09":
        return {"status": "WAIT_OFFICIAL", "reason": "BLS_SEPTEMBER_NOT_LATEST", "network_call_count": 1}
    prev = rows.get((prior_year, prior_month))
    if prev is None:
        return {"status": "WAIT_OFFICIAL", "reason": "BLS_COMPARISON_INDEX_MISSING", "network_call_count": 1}
    try:
        value = float(current["value"])
        prior = float(prev["value"])
    except (TypeError, ValueError, KeyError):
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_NUMERIC_INVALID", "network_call_count": 1}
    if not 50.0 <= prior <= 700.0 or not 50.0 <= value <= 700.0:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_INDEX_OUT_OF_RANGE", "network_call_count": 1}
    pct = round((value / prior - 1.0) * 100.0, 1)
    if not -15.0 <= pct <= 25.0:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_CHANGE_OUT_OF_RANGE", "network_call_count": 1}
    return {
        "status": "OFFICIAL_ACTUAL", "network_call_count": 1,
        "official_actual": {
            "source_id": f"BLS:API:{series_id}:2026-09",
            "source_type": "BLS",
            "publisher": "U.S. Bureau of Labor Statistics",
            "reference": url,
            "retrieved_at": now.astimezone(UTC).isoformat(),
            "actual_verified": True,
            "actual": pct,
            "actual_unit": unit,
            "measurement_month": "2026-09",
            "derivation": "OFFICIAL_INDEX_DERIVED",
            "series_id": series_id,
            "index_current": value,
            "index_comparison": prior,
            "comparator_period": f"{prior_year}-{prior_month}",
            "index_footnotes": current.get("footnotes") or [],
        },
    }


def _poll_census_retail_september_2026(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]],
    timeout_seconds: float,
) -> dict[str, Any]:
    if str(event.get("event_id") or "") != "US-RETAIL-SALES-2026-10-15":
        return {"status": "UNSUPPORTED_OFFICIAL_SOURCE", "network_call_count": 0}
    stamp = _parse_ts(event["scheduled_at_utc"])
    if stamp.date().isoformat() != "2026-10-15":
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_RELEASE_DAY_MISMATCH", "network_call_count": 0}
    if now.astimezone(UTC) < stamp.astimezone(UTC):
        return {"status": "WAIT_OFFICIAL", "reason": "PRE_RELEASE", "network_call_count": 0}
    url = "https://www.census.gov/retail/sales.html"
    response = dict(http_get(url, timeout_seconds))
    if int(response.get("status_code") or 0) != 200:
        return {"status": "WAIT_OFFICIAL", "reason": response.get("error") or "CENSUS_HTTP_ERROR",
                "reference": url, "network_call_count": 1}
    parsed = urlparse(str(response.get("final_url") or url))
    if parsed.scheme != "https" or parsed.hostname != "www.census.gov" or parsed.path != "/retail/sales.html":
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_REDIRECT_UNTRUSTED", "network_call_count": 1}
    text = _plain_text(str(response.get("body") or ""))
    # Require exact release date and named reference month (no stale August).
    if not re.search(r"(?:Thursday,\s+)?October\s+15,\s+2026", text, re.I):
        return {"status": "WAIT_OFFICIAL", "reason": "CENSUS_OCT15_RELEASE_MISSING", "network_call_count": 1}
    match = re.search(
        r"Advance estimates of U\.S\. retail and food services sales for September 2026\b.{0,350}?\b(up|down)\s+([0-9]+(?:\.[0-9]+)?)\s+percent\s+\([^)]*\)\s+from the previous month",
        text, re.I | re.S,
    )
    if match is None:
        return {"status": "WAIT_OFFICIAL", "reason": "CENSUS_SEPTEMBER_HEADLINE_UNPARSEABLE", "network_call_count": 1}
    actual = float(match.group(2)) * (-1.0 if match.group(1).lower() == "down" else 1.0)
    if not -25 <= actual <= 25:
        return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_RETAIL_CHANGE_OUT_OF_RANGE", "network_call_count": 1}
    return {
        "status": "OFFICIAL_ACTUAL", "network_call_count": 1,
        "official_actual": {
            "source_id": "CENSUS:MARTS:2026-09",
            "source_type": "CENSUS",
            "publisher": "U.S. Census Bureau",
            "reference": url,
            "retrieved_at": now.astimezone(UTC).isoformat(),
            "actual_verified": True,
            "actual": round(actual, 1),
            "actual_unit": "PCT_MOM",
            "measurement_month": "2026-09",
            "release_date": "2026-10-15",
        },
    }


def poll_official_actual(
    event: Mapping[str, Any],
    *,
    now: datetime,
    http_get: Callable[[str, float], Mapping[str, Any]] = _http_get,
    timeout_seconds: float = HTTP_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    source = str(event.get("source_schedule") or "")
    host = (urlparse(source).hostname or "").lower()
    eid = str(event.get("event_id") or "")
    if eid in {"US-CPI-2026-10-14", "US-PPI-2026-10-15"}:
        if host not in {"bls.gov", "www.bls.gov"}:
            return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "BLS_SOURCE_HOST_MISMATCH", "network_call_count": 0}
        return _poll_bls_september_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds,
        )
    if eid == "NAHB-HMI-2026-10-19":
        if host not in {"nahb.org", "www.nahb.org"}:
            return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "NAHB_SOURCE_HOST_MISMATCH", "network_call_count": 0}
        return _poll_nahb_hmi_october_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds
        )
    if eid == "CENSUS-DURABLE-2026-10-27":
        if not _approved_m2_adapter(event):
            return {"status": "INVALID_SOURCE_PAYLOAD",
                    "reason": "CENSUS_M3_ADV_CALENDAR_IDENTITY_INVALID", "network_call_count": 0}
        return _poll_census_durable_september_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if eid == "CENSUS-NEW-HOME-2026-10-27":
        if not _approved_m2_adapter(event):
            return {"status": "INVALID_SOURCE_PAYLOAD",
                    "reason": "CENSUS_NRS_CALENDAR_IDENTITY_INVALID", "network_call_count": 0}
        return _poll_census_new_sales_september_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if eid == "CENSUS-HOUSING-2026-10-20":
        if host not in {"census.gov", "www.census.gov"}:
            return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_NRC_SOURCE_HOST_MISMATCH", "network_call_count": 0}
        return _poll_census_housing_starts_september_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds,
        )
    if eid == "US-RETAIL-SALES-2026-10-15":
        if host not in {"census.gov", "www.census.gov"}:
            return {"status": "INVALID_SOURCE_PAYLOAD", "reason": "CENSUS_SOURCE_HOST_MISMATCH", "network_call_count": 0}
        return _poll_census_retail_september_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds,
        )
    if eid == "DOL-CLAIMS-2026-10-29":
        if not _approved_m2_adapter(event):
            return {"status": "INVALID_SOURCE_PAYLOAD",
                    "reason": "W44_DOL_CALENDAR_IDENTITY_INVALID", "network_call_count": 0}
        return _poll_dol_initial_claims(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if host in {"dol.gov", "www.dol.gov", "oui.doleta.gov"}:
        return _poll_dol_initial_claims(event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if host in {"www.sca.isr.umich.edu", "sca.isr.umich.edu"}:
        return _poll_umich_sentiment(event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if eid == "BEA-GDP-Q3-2026-10-29":
        return _poll_bea_gdp_advance_q3_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if host == "bea.gov" or host.endswith(".bea.gov"):
        return _poll_bea_trade(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds
        )
    if eid == "FED-FOMC-2026-10-28":
        return _poll_fed_fomc_statement_october_2026(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds)
    if host == "www.federalreserve.gov" or host.endswith(".federalreserve.gov"):
        return _poll_fed_minutes(
            event, now=now, http_get=http_get, timeout_seconds=timeout_seconds
        )
    return {
        "status": "UNSUPPORTED_OFFICIAL_SOURCE",
        "reason": f"NO_APPROVED_M9E_ADAPTER:{host or 'UNKNOWN'}",
        "network_call_count": 0,
    }


def _event_map(
    baseline: Mapping[str, Any],
    calendar_overlay: Mapping[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    merged = {
        str(row["event_id"]): dict(row)
        for row in baseline.get("scheduled_events") or []
        if isinstance(row, Mapping) and row.get("event_id")
    }
    for row in (calendar_overlay or {}).get("scheduled_events") or []:
        merged[str(row["event_id"])] = dict(row)
    return merged


def _latest_event_state(state_root: Path | str, event_id: str) -> dict[str, Any] | None:
    return _read_json(Path(state_root) / "events" / event_id / "latest.json")


def _publish_wait_official_once(
    *,
    state_root: Path | str,
    baseline: Mapping[str, Any],
    event_id: str,
    now: datetime,
    calendar_overlay: Mapping[str, Any] | None = None,
    active_revision: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    latest = _latest_event_state(state_root, event_id)
    if (
        latest
        and latest.get("baseline_id") == baseline.get("baseline_id")
        and latest.get("lifecycle") == "WAIT_OFFICIAL"
    ):
        return {
            "status": "WAIT_OFFICIAL_ALREADY_PUBLISHED",
            "event_state_id": latest.get("event_state_id"),
            "pointer_mutation": False,
        }
    state = build_event_state(
        baseline,
        event_id=event_id,
        observed_at=now,
        official_actual=None,
        calendar_overlay=calendar_overlay,
        active_revision=active_revision,
    )
    published = publish_event_state(state, state_root=state_root)
    return {
        "status": "WAIT_OFFICIAL_PUBLISHED",
        "event_state_id": state["event_state_id"],
        "publish_result": published,
        "pointer_mutation": True,
    }


def automation_event_tick(
    *,
    state_root: Path | str,
    now: datetime,
    event_auto_enabled: bool,
    retry_base_seconds: int = 60,
    default_max_attempts: int = DEFAULT_EVENT_MAX_ATTEMPTS,
    http_get: Callable[[str, float], Mapping[str, Any]] = _http_get,
    max_jobs_per_tick: int = MAX_JOBS_PER_TICK,
) -> dict[str, Any]:
    if not event_auto_enabled:
        return {
            "schema": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "EVENT_AUTO_DISABLED",
            "jobs_created": 0,
            "jobs_processed": 0,
            "network_call_count": 0,
            "external_work_executed": False,
            "pointer_mutation": False,
            **_authority(),
        }
    if now.tzinfo is None or now.utcoffset() is None:
        raise MacroEventDispatcherError("NOW_TIMEZONE_REQUIRED")
    if not m9d_canary_verified(state_root):
        return {
            "schema": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "WAIT_M9D_CANARY_VERIFIED",
            "jobs_created": 0,
            "jobs_processed": 0,
            "network_call_count": 0,
            "external_work_executed": False,
            "pointer_mutation": False,
            **_authority(),
        }

    baseline = load_active_baseline(state_root)
    if baseline is None:
        return {
            "schema": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "WAIT_ACTIVE_BASELINE",
            "jobs_created": 0,
            "jobs_processed": 0,
            "network_call_count": 0,
            "external_work_executed": False,
            "pointer_mutation": False,
            **_authority(),
        }

    revision = _active_revision(Path(state_root))
    # W41 revision and overlay are historical when W42 activates.
    if revision is not None and (
        revision.get("baseline_id") != baseline.get("baseline_id")
        or revision.get("week_id") != baseline.get("week_id")
    ):
        revision = None
    if revision is not None:
        validate_revision(revision, baseline=baseline, require_content_hash=True)
    overlay_pointer = _read_json(Path(state_root) / "macro_calendar_overlay_active.json")
    overlay = None
    if (
        overlay_pointer is not None
        and revision is not None
        and overlay_pointer.get("baseline_id") == baseline.get("baseline_id")
        and overlay_pointer.get("revision_id") == revision.get("revision_id")
    ):
        overlay = load_active_overlay(
            state_root, baseline=baseline, revision=revision, as_of=now,
        )

    scheduled = schedule_m2_event_jobs(
        state_root=state_root,
        baseline=baseline,
        max_attempts=default_max_attempts,
        calendar_overlay=overlay,
        active_revision=revision,
    )
    events = _event_map(baseline, overlay)
    due = [
        job
        for job in list_due_jobs(state_root, now=now)
        if job.get("job_type") == JOB_TYPE
        and job.get("event_id") in events
        and job.get("week_id") == baseline.get("week_id")
    ][: max(1, int(max_jobs_per_tick))]

    processed: list[dict[str, Any]] = []
    network_calls = 0
    pointer_mutation = False
    overall_status = "EVENT_JOBS_SCHEDULED" if scheduled["jobs_created"] else "NOOP_NOT_DUE"

    for job in due:
        event_id = str(job["event_id"])
        event = events[event_id]
        poll = poll_official_actual(event, now=now, http_get=http_get)
        network_calls += int(poll.get("network_call_count") or 0)

        if poll.get("status") == "OFFICIAL_ACTUAL":
            state = build_event_state(
                baseline,
                event_id=event_id,
                observed_at=now,
                official_actual=poll["official_actual"],
                calendar_overlay=overlay,
                active_revision=revision,
            )
            published = publish_event_state(state, state_root=state_root)
            mark_job_pass(state_root, job_id=str(job["job_id"]), now=now)
            pointer_mutation = True
            row = {
                "job_id": job["job_id"],
                "event_id": event_id,
                "status": "OFFICIAL_ACTUAL_PUBLISHED",
                "event_state_id": state["event_state_id"],
                "actual_status": state["actual_status"],
                "publish_result": published,
            }
            overall_status = "PASS"
        else:
            wait = _publish_wait_official_once(
                state_root=state_root,
                baseline=baseline,
                event_id=event_id,
                now=now,
                calendar_overlay=overlay,
                active_revision=revision,
            )
            pointer_mutation = pointer_mutation or bool(wait["pointer_mutation"])
            if poll.get("status") == "INVALID_SOURCE_PAYLOAD":
                job_state = _mark_job_fail_closed(
                    state_root,
                    job=job,
                    now=now,
                    reason=str(poll.get("reason") or "INVALID_SOURCE_PAYLOAD"),
                )
                row = {
                    "job_id": job["job_id"],
                    "event_id": event_id,
                    "status": "FAIL_CLOSED_INVALID_SOURCE_PAYLOAD",
                    "event_state_id": wait.get("event_state_id"),
                    "poll_status": poll.get("status"),
                    "retry_status": job_state.get("status"),
                    "retry_not_before": None,
                    "reason": poll.get("reason"),
                }
            else:
                retry = schedule_retry(
                    state_root,
                    job_id=str(job["job_id"]),
                    now=now,
                    reason=str(poll.get("status") or "WAIT_OFFICIAL"),
                    error_class=(
                        "OfficialSourceAdapterUnavailable"
                        if poll.get("status") == "UNSUPPORTED_OFFICIAL_SOURCE"
                        else None
                    ),
                    error_summary=str(poll.get("reason") or "")[:500] or None,
                    base_delay_seconds=max(1, int(retry_base_seconds)),
                )
                row = {
                    "job_id": job["job_id"],
                    "event_id": event_id,
                    "status": "WAIT_OFFICIAL",
                    "event_state_id": wait.get("event_state_id"),
                    "poll_status": poll.get("status"),
                    "retry_status": retry.get("status"),
                    "retry_not_before": retry.get("not_before"),
                    "reason": poll.get("reason"),
                }
        processed.append(row)

    if any(str(row.get("status") or "").startswith("FAIL_CLOSED") for row in processed):
        overall_status = "FAIL_CLOSED"
    elif any(row.get("status") == "WAIT_OFFICIAL" for row in processed):
        overall_status = "WAIT_OFFICIAL"
    elif processed and all(row.get("status") == "OFFICIAL_ACTUAL_PUBLISHED" for row in processed):
        overall_status = "PASS"

    return {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": overall_status,
        "baseline_id": baseline.get("baseline_id"),
        "week_id": baseline.get("week_id"),
        "jobs_created": scheduled["jobs_created"],
        "unsupported_event_ids": scheduled.get("unsupported_event_ids", []),
        "source_adapter_coverage": scheduled.get("source_adapter_coverage"),
        "jobs_processed": len(processed),
        "processed": processed,
        "next_event_id": (
            str(min(
                (e for e in events.values() if _parse_ts(e["scheduled_at_utc"]) >= now.astimezone(UTC)),
                key=lambda e: _parse_ts(e["scheduled_at_utc"]),
                default={},
            ).get("event_id") or "") or None
        ),
        "network_call_count": network_calls,
        "external_work_executed": bool(due),
        "pointer_mutation": pointer_mutation,
        **_authority(),
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "JOB_TYPE",
    "MacroEventDispatcherError",
    "load_active_baseline",
    "m9d_canary_verified",
    "schedule_m2_event_jobs",
    "poll_official_actual",
    "automation_event_tick",
]