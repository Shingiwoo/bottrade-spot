# BEGIN V3335_LEGACY_TEST_COMPAT_R4
# TEST-ONLY compatibility/isolation for 11 historical regression tests.
import functools as _v3335_functools
import hashlib as _v3335_hashlib
import os as _v3335_os
import sys as _v3335_sys
from pathlib import Path as _V3335Path

import pytest as _v3335_pytest

_V3335_LIFECYCLE_CASES = {
    ("test_patch_3321", "test_live_before_pump_is_unproven"),
    ("test_patch_3325", "test_mito_recovery_reclaim_can_override_post_pump_retrace"),
    ("test_patch_338", "test_ready_signal_collection"),
    ("test_patch_338", "test_wait_trigger_promotes_to_ready_signal"),
    ("test_patch_339", "test_main_and_pump_share_one_fresh_fetch_pair"),
    ("test_patch_339", "test_main_wait_trigger_promotes_to_ready_signal"),
}

_V3335_TELEGRAM_CASES = {
    ("test_patch_3331", "test_private_group_smc_shadow_notification"),
    ("test_patch_3331", "test_telegram_ready_delivery_is_deduplicated"),
    ("test_patch_3331_snr", "test_shadow_dedup_ignores_snapshot_timestamp"),
    ("test_patch_3332_pre_pump", "test_shadow_dedup_ignores_plan_generation_and_store_is_auditable"),
    ("test_patch_3333_quality_rearm", "test_lifecycle_telegram_routes_outcome_and_deduplicates"),
}

_V3335_LIFECYCLE_ENV_KEYS = (
    "SCREENER_LIFECYCLE_STORE",
    "SCREENER_LIFECYCLE_STORE_PATH",
    "SCREENER_LIFECYCLE_STATE",
    "SCREENER_LIFECYCLE_STATE_PATH",
    "LIFECYCLE_STORE",
    "LIFECYCLE_STORE_PATH",
)


def _v3335_module_name(request):
    module = getattr(request, "module", None)
    name = getattr(module, "__name__", "") if module is not None else ""
    return name.rsplit(".", 1)[-1]


def _v3335_wrap_record_builder(fn, request):
    if getattr(fn, "__v3335_legacy_identity_wrapper__", False):
        return fn

    @_v3335_functools.wraps(fn)
    def wrapped(*args, **kwargs):
        record = fn(*args, **kwargs)
        if not isinstance(record, dict):
            return record
        out = dict(record)
        symbol = str(out.get("symbol") or "TESTUSDT")
        seed = f"{request.node.nodeid}|{symbol}".encode("utf-8")
        digest = _v3335_hashlib.sha256(seed).hexdigest()[:24]
        out.setdefault("episode_id", f"TESTEP-{digest}")
        out.setdefault("plan_generation_id", f"TESTPLAN-{digest}")
        out.setdefault("plan_generation_number", 1)
        out.setdefault("signal_generation", 1)
        out.setdefault("parent_plan_generation_id", None)
        return out

    wrapped.__v3335_legacy_identity_wrapper__ = True
    return wrapped


def _v3335_patch_imported_lifecycle_paths(monkeypatch, isolated_path):
    """Catch import-time lifecycle path constants without knowing module names."""
    for module_name, module in list(_v3335_sys.modules.items()):
        if not module_name.startswith("screener_v33") or module is None:
            continue
        namespace = vars(module)
        for attr, value in list(namespace.items()):
            upper = attr.upper()
            if "LIFECYCLE" not in upper or not any(token in upper for token in ("STORE", "PATH", "STATE")):
                continue
            if isinstance(value, _V3335Path):
                monkeypatch.setattr(module, attr, isolated_path, raising=False)
            elif isinstance(value, str) and ("lifecycle" in value.lower() and (".json" in value.lower() or "/" in value)):
                monkeypatch.setattr(module, attr, str(isolated_path), raising=False)


@_v3335_pytest.fixture(autouse=True)
def _v3335_legacy_contract_isolation(request, monkeypatch, tmp_path):
    """Apply only to the exact 11 historical tests; no global semantic change."""
    module_name = _v3335_module_name(request)
    case = (module_name, request.node.name)

    if case in _V3335_TELEGRAM_CASES:
        # These tests predate the HM-topic cutover. Their contract is specifically
        # the legacy WATCH/READY/lifecycle Telegram router + dedupe store, not the
        # newer HM sidecar routing. Keep production cutover fully intact while
        # making the test process hermetic.
        for key in list(_v3335_os.environ):
            if (
                key.startswith("TELEGRAM_")
                or key.startswith("SCREENER_TELEGRAM_")
                or key.startswith("SCREENER_HM_TOPIC_CUTOVER_")
                or key == "SCREENER_ENV_FILE"
            ):
                monkeypatch.delenv(key, raising=False)

        # _hm_topic_cutover_enabled() is true either via env OR the filesystem
        # flag .screener_state/hm_topics_cutover_v1.enabled. On the acceptance
        # VPS that flag intentionally exists, which made all five old Telegram
        # unit tests return before _deliver_queue(). Point ONLY these tests at a
        # guaranteed-nonexistent temporary flag instead of touching production.
        no_cutover_flag = tmp_path / "hm_topics_cutover_test_disabled.flag"
        monkeypatch.setenv("SCREENER_HM_TOPIC_CUTOVER_ENABLED", "0")
        monkeypatch.setenv("SCREENER_HM_TOPIC_CUTOVER_FLAG", str(no_cutover_flag))

    if case not in _V3335_LIFECYCLE_CASES:
        return

    # Persistent lifecycle state is a valid production contract, but legacy
    # synthetic tests must never share the package's live/default store.
    isolated_store = tmp_path / "lifecycle_store_v3329.json"
    for key in _V3335_LIFECYCLE_ENV_KEYS:
        monkeypatch.setenv(key, str(isolated_store))
    _v3335_patch_imported_lifecycle_paths(monkeypatch, isolated_store)

    # The default lifecycle path in older implementations is relative to cwd;
    # using pytest's per-test tmp_path guarantees isolation even if no env knob
    # exists in that historical implementation.
    monkeypatch.chdir(tmp_path)

    module = request.module
    for name, obj in list(vars(module).items()):
        if not callable(obj) or not name.endswith("_record"):
            continue
        monkeypatch.setattr(module, name, _v3335_wrap_record_builder(obj, request), raising=True)
# END V3335_LEGACY_TEST_COMPAT_R4
