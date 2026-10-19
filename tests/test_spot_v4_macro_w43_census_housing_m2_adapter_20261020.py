"""W43 NRC official-only source guard regression; synthetic HTML is not an actual."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from screener_v33.spot_v4.macro_event_dispatcher_v1 import (
    _approved_m2_adapter,
    poll_official_actual,
)

EVENT = {
    "event_id": "CENSUS-HOUSING-2026-10-20",
    "event_name": "New Residential Construction (Building Permits, Housing Starts, and Housing Completions)",
    "source_schedule": "https://www.census.gov/economic-indicators/calendar-listview-2026.html",
    "scheduled_at_utc": "2026-10-20T12:30:00Z",
}
NOW = datetime(2026, 10, 20, 12, 35, tzinfo=UTC)
OFFICIAL_URL = "https://www.census.gov/construction/nrc/current/index.html"
# Deliberately different permit and starts numbers to expose wrong-index admission.
SYNTHETIC_RELEASE = """<html>
<h1>FOR IMMEDIATE RELEASE: Tuesday, October 20, 2026</h1>
<h2>MONTHLY NEW RESIDENTIAL CONSTRUCTION, SEPTEMBER 2026</h2>
<h3>Building Permits</h3>
Privately-owned housing units authorized by building permits in September
were at a seasonally adjusted annual rate of 1,501,000.
<h3>Housing Starts</h3>
Privately-owned housing starts in September were at a seasonally
adjusted annual rate of 1,314,000.
This is above the revised August estimate of 1,275,000.
<h3>Housing Completions</h3>
Privately-owned housing completions in September were at a
seasonally adjusted annual rate of 1,402,000.
</html>"""


def _get(body=SYNTHETIC_RELEASE, *, url=OFFICIAL_URL, status=200):
    def handler(target, timeout):
        assert target == OFFICIAL_URL
        return {"status_code": status, "final_url": url, "body": body}
    return handler


def test_census_w43_source_approved_and_housing_starts_only():
    assert _approved_m2_adapter(EVENT)
    result = poll_official_actual(EVENT, now=NOW, http_get=_get())
    assert result["status"] == "OFFICIAL_ACTUAL"
    actual = result["official_actual"]
    assert result["network_call_count"] == 1
    assert actual["actual_verified"] is True
    assert actual["actual"] == 1314.0  # in THOUSAND_SAAR, not full units or permits
    assert actual["raw_housing_starts_saar"] == 1_314_000
    assert actual["actual_unit"] == "THOUSAND_SAAR"
    assert actual["measurement_month"] == "2026-09"
    assert actual["reference"] == OFFICIAL_URL
    assert actual["source_type"] == "CENSUS"


def test_census_pre_release_zero_network_and_no_actual():
    def forbidden(*_args):
        raise AssertionError("No HTTP before release")
    result = poll_official_actual(
        EVENT, now=datetime(2026, 10, 20, 12, 29, tzinfo=UTC),
        http_get=forbidden,
    )
    assert result["status"] == "WAIT_OFFICIAL"
    assert result["network_call_count"] == 0
    assert "official_actual" not in result


@pytest.mark.parametrize("event, reason", [
    ({**EVENT, "source_schedule": "https://other.example/"},
     "CENSUS_NRC_SOURCE_HOST_MISMATCH"),
    ({**EVENT, "scheduled_at_utc": "2026-10-19T12:30:00Z"},
     "CENSUS_NRC_SCHEDULE_MISMATCH"),
])
def test_census_bad_identity_or_schedule_fails_without_fetch(event, reason):
    def forbidden(*_args):
        raise AssertionError("Should be blocked before fetching")
    result = poll_official_actual(event, now=NOW, http_get=forbidden)
    assert result["status"] == "INVALID_SOURCE_PAYLOAD"
    assert result["reason"] == reason
    assert result["network_call_count"] == 0


def test_census_unlisted_event_cannot_fetch():
    event = {**EVENT, "event_id": "CENSUS-HOUSING-OTHER"}
    assert not _approved_m2_adapter(event)
    result = poll_official_actual(event, now=NOW, http_get=lambda *_: None)
    assert result["status"] == "UNSUPPORTED_OFFICIAL_SOURCE"
    assert result["network_call_count"] == 0


@pytest.mark.parametrize("url", [
    "https://other.example/construction/nrc/current/index.html",
    "http://www.census.gov/construction/nrc/current/index.html",
    "https://www.census.gov/construction/nrc/index.html",
])
def test_census_untrusted_redirect_is_rejected(url):
    result = poll_official_actual(EVENT, now=NOW, http_get=_get(url=url))
    assert result["status"] == "INVALID_SOURCE_PAYLOAD"
    assert "official_actual" not in result


@pytest.mark.parametrize("body", [
    SYNTHETIC_RELEASE.replace("October 20, 2026", "September 17, 2026"),
    SYNTHETIC_RELEASE.replace("SEPTEMBER 2026", "AUGUST 2026"),
    SYNTHETIC_RELEASE.replace("housing starts in September", "housing starts in August"),
    SYNTHETIC_RELEASE.replace("1,314,000", "not yet published"),
])
def test_census_stale_month_or_non_numeric_headline_waits(body):
    result = poll_official_actual(EVENT, now=NOW, http_get=_get(body))
    assert result["status"] == "WAIT_OFFICIAL"
    assert "official_actual" not in result


def test_census_outlier_fails_closed():
    body = SYNTHETIC_RELEASE.replace("1,314,000", "9,314,000")
    result = poll_official_actual(EVENT, now=NOW, http_get=_get(body))
    assert result["status"] == "INVALID_SOURCE_PAYLOAD"
    assert result["reason"] == "CENSUS_NRC_STARTS_OUT_OF_RANGE"


def test_census_unpublished_http_waits():
    result = poll_official_actual(EVENT, now=NOW, http_get=_get("", status=404))
    assert result["status"] == "WAIT_OFFICIAL"
    assert "official_actual" not in result
