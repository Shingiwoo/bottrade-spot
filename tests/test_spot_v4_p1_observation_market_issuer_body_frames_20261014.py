"""Real HTTP-body carrier shape tests; does not assert issuer OS identity."""
import base64
from datetime import datetime as RealDateTime, timezone
import hashlib
import json

import pytest

from test_spot_v4_stage_v2_g211_closed_binance_kline_integrity_20261014 import (
    raw_pages, ASOF,
)
from test_spot_v4_stage_v2_g211_canonical_plus_two_response_20261014 import (
    exchange_responses,
)
from test_spot_v4_stage_v2_g211_market_http_body_observer_20261014 import (
    _Session,
)

import scripts.ops.spot_v4_p1_observation_market_issuer_body_frames_v1_20261014 as issuer

CHALLENGE = "c" * 64


class _Clock(RealDateTime):
    @classmethod
    def now(cls, tz=None):
        return RealDateTime(2026, 10, 14, 12, 5, 40, tzinfo=timezone.utc)


@pytest.fixture
def capture(raw_pages, monkeypatch):
    monkeypatch.setattr(issuer, "datetime", _Clock)
    session = _Session(exchange_responses(raw_pages))
    frames = issuer.fetch_issuer_body_frames_nonroot(
        symbol="TESTUSDT", market_data_as_of=ASOF,
        challenge_sha256=CHALLENGE, credentialless_session=session,
    )
    return frames, session


def result(frames, challenge=CHALLENGE):
    return issuer.decode_issuer_body_frames_untrusted(
        frames=frames, challenge_sha256=challenge,
        symbol="TESTUSDT", market_data_as_of=ASOF,
    )


def test_real_original_response_bytes_carried_not_only_hash(capture):
    frames, session = capture
    assert set(frames) == {"1h", "4h", "1d"}
    assert result(frames)["original_response_frame_count"] == 3
    for i, tf in enumerate(("1h", "4h", "1d")):
        frame = frames[tf]
        body = base64.b64decode(frame["decoded_http_body_b64"], validate=True)
        assert body == session.responses[i].body
        assert frame["decoded_http_body_sha256"] == hashlib.sha256(body).hexdigest()
        assert frame["decoded_http_body_bytes"] == len(body)
        assert session.requests[i][1]["verify"] is True
        assert session.requests[i][1]["allow_redirects"] is False
        assert session.requests[i][1]["stream"] is True
        assert session.responses[i].closed is True
        assert frame["request"]["params"]["interval"] == tf
        assert frame["request"]["params"]["symbol"] == "TESTUSDT"
        assert frame["http_status"] == 200
    attested = result(frames)
    assert attested["issuer_process_authenticated"] is False
    assert attested["root_native_commit_signed"] is False
    assert attested["root_stage_fact_authenticated"] is False
    assert attested["runtime_acceptance_authorized"] is False
    assert attested["decision_authority"] == "NONE"


@pytest.mark.parametrize("tf", ["1h", "4h", "1d"])
def test_modified_original_decoded_body_rejected(capture, tf):
    frames, _ = capture
    frames[tf]["decoded_http_body_b64"] = base64.b64encode(
        b"[]").decode()
    with pytest.raises(issuer.IssuerBodyRejected, match="BODY_DIGEST_DRIFT"):
        result(frames)


@pytest.mark.parametrize("tf", ["1h", "4h", "1d"])
def test_modified_body_and_matching_digest_still_invalid_closed_page(capture, tf):
    frames, _ = capture
    body = b"[]"
    frames[tf]["decoded_http_body_b64"] = base64.b64encode(body).decode()
    frames[tf]["decoded_http_body_sha256"] = hashlib.sha256(body).hexdigest()
    frames[tf]["decoded_http_body_bytes"] = len(body)
    with pytest.raises(issuer.IssuerBodyRejected, match="PAGE_LENGTH_DRIFT"):
        result(frames)


@pytest.mark.parametrize("field", [
    "http_status", "response_content_type", "market_data_as_of",
    "run_challenge_sha256", "symbol",
])
def test_replay_or_status_or_scope_drift_rejected(capture, field):
    frames, _ = capture
    frames["1h"][field] = "REPLAY"
    with pytest.raises(issuer.IssuerBodyRejected, match="BOUNDARY_MISMATCH"):
        result(frames)


def test_challenge_mismatch_rejected(capture):
    frames, _ = capture
    with pytest.raises(issuer.IssuerBodyRejected, match="BOUNDARY_MISMATCH"):
        result(frames, "d" * 64)


@pytest.mark.parametrize("bad", [
    "BADUSDT;POST", "../BTCUSDT", "https://evil.test", "",
])
def test_symbols_are_fixed_market_data_only(monkeypatch, bad):
    monkeypatch.setattr(issuer, "datetime", _Clock)
    with pytest.raises(issuer.IssuerBodyRejected, match="REQUEST_SCHEMA_INVALID"):
        issuer.fetch_issuer_body_frames_nonroot(
            symbol=bad, market_data_as_of=ASOF,
            challenge_sha256=CHALLENGE, credentialless_session=None,
        )


def test_no_root_issued_data_frames(monkeypatch):
    monkeypatch.setattr(issuer.os, "geteuid", lambda: 0)
    with pytest.raises(issuer.IssuerBodyRejected, match="ISSUER_REFUSES_ROOT"):
        issuer.fetch_issuer_body_frames_nonroot(
            symbol="TESTUSDT", market_data_as_of=ASOF,
            challenge_sha256=CHALLENGE, credentialless_session=None,
        )


@pytest.mark.parametrize("mutation", [
    lambda v: v.pop("1d"),
    lambda v: v.update({"5m": v["1h"]}),
])
def test_partial_or_extra_timeframe_never_passes(capture, mutation):
    frames, _ = capture
    mutation(frames)
    with pytest.raises(issuer.IssuerBodyRejected, match="BUNDLE_SCOPE_INVALID"):
        result(frames)


def test_arbitrary_get_url_and_options_are_never_client_controlled(capture):
    _, session = capture
    assert len(session.requests) == 3
    assert all(path == "https://data-api.binance.vision/api/v3/klines"
               for path, _ in session.requests)
    assert all("auth" not in opts and "headers" in opts
               and set(opts["headers"]) == {"Accept"}
               for _, opts in session.requests)


def test_bad_base64_is_rejected_before_json_parse(capture):
    frames, _ = capture
    frames["4h"]["decoded_http_body_b64"] = "###"
    with pytest.raises(issuer.IssuerBodyRejected, match="BODY_BASE64_INVALID"):
        result(frames)


def test_caller_supplied_auth_claim_rejected(capture):
    frames, _ = capture
    frames["1h"]["issuer_process_authenticated"] = True
    with pytest.raises(issuer.IssuerBodyRejected, match="FRAME_SCHEMA_DRIFT"):
        result(frames)


def test_fixed_response_parameters_cannot_be_replaced(capture):
    frames, _ = capture
    frames["4h"]["request"]["params"]["symbol"] = "BTCUSDT"
    with pytest.raises(issuer.IssuerBodyRejected, match="FIXED_BINANCE_REQUEST_DRIFT"):
        result(frames)


def test_original_body_duplicate_key_rejected(capture):
    frames, _ = capture
    # The raw bytes must remain exact: no replay via whitespace-normalized
    # parse, even if an attacker adjusts the content hash.
    body = b'{"a":1,"a":2}'
    frames["1h"]["decoded_http_body_b64"] = base64.b64encode(body).decode()
    frames["1h"]["decoded_http_body_sha256"] = hashlib.sha256(body).hexdigest()
    frames["1h"]["decoded_http_body_bytes"] = len(body)
    with pytest.raises(issuer.IssuerBodyRejected, match="DUPLICATE_JSON_KEY"):
        result(frames)


def test_original_body_to_native_htf_rebuild_uses_no_sender_native_hash(capture):
    frames, session = capture
    # Client supplies ONLY its actual 12-field Binance HTTP bodies.
    assert all("native_htf_sha256" not in frame for frame in frames.values())
    got = issuer.rebuild_native_from_original_body_content_only(
        frames=frames, challenge_sha256=CHALLENGE,
        symbol="TESTUSDT", market_data_as_of=ASOF,
    )
    assert got["status"] == "ORIGINAL_BODY_G211_G28_RECOMPUTED_CONTENT_ONLY"
    assert got["native_htf"]["status"] == "PASS"
    assert got["native_htf"]["complete"] is True
    assert got["native_htf"]["causal_boundary_verified"] is True
    assert set(got["native_htf"]["timeframes"]) == {"1h", "4h", "1d"}
    assert len(got["native_htf_sha256"]) == 64
    assert got["original_body_frames_checked"] == 3
    assert got["stage_exclusive_1h_closed_at"]
    for key in (
        "issuer_os_identity_authenticated", "immutable_release_authenticated",
        "g27b_owner_authenticated", "root_native_prior_authenticated",
        "stage_fact_authenticated", "root_receipt_committed",
        "runtime_acceptance_authorized",
    ):
        assert got[key] is False
    assert got["decision_authority"] == "NONE"
    assert got["execution_effect"] == "NONE"


@pytest.mark.parametrize("tf", ["1h", "4h", "1d"])
def test_rebuilt_native_rejects_corrupt_original_body(capture, tf):
    frames, _ = capture
    frames[tf]["decoded_http_body_b64"] = base64.b64encode(b"[]").decode("ascii")
    with pytest.raises(issuer.IssuerBodyRejected, match="ORIGINAL_BODY_DIGEST_DRIFT"):
        issuer.rebuild_native_from_original_body_content_only(
            frames=frames, challenge_sha256=CHALLENGE,
            symbol="TESTUSDT", market_data_as_of=ASOF,
        )


def test_rebuilt_native_rejects_replay_challenge(capture):
    frames, _ = capture
    with pytest.raises(issuer.IssuerBodyRejected, match="BOUNDARY_MISMATCH"):
        issuer.rebuild_native_from_original_body_content_only(
            frames=frames, challenge_sha256="e" * 64,
            symbol="TESTUSDT", market_data_as_of=ASOF,
        )


def test_rebuild_cannot_accept_claimed_htf_override(capture):
    frames, _ = capture
    frames["1h"]["native_htf"] = {"status": "PASS", "root_verified": True}
    with pytest.raises(issuer.IssuerBodyRejected, match="FRAME_SCHEMA_DRIFT"):
        issuer.rebuild_native_from_original_body_content_only(
            frames=frames, challenge_sha256=CHALLENGE,
            symbol="TESTUSDT", market_data_as_of=ASOF,
        )
