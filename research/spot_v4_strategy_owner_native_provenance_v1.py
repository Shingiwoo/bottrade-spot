#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only native provenance producer for promotable Strategy Matrix owners.

The producer registers only P2 owners first observed after an explicit activation
watermark. Market history is used only as bounded pivot context. A structural
event is admissible only when its own closed-bar event timestamp is strictly
after the registration timestamp. Pre-registration CHoCH/BOS is never promoted
into native provenance and no historical backfill is performed.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Callable, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33 import smc
from screener_v33.config import is_excluded_spot_symbol
from screener_v33.spot_v4.structure_provenance_observability_v1 import build_structure_provenance

MODEL = "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1"
SCHEMA_VERSION = "1.0.0"
ARBITRATOR_MODEL = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1"
BINANCE = "https://api.binance.com"
EXECUTION_EFFECT = "NONE"

DEFAULT_ARBITRATOR = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/latest.json")
DEFAULT_OUTPUT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_owner_native_provenance_v1")
DEFAULT_LEGACY_SIGNAL_DIR = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1/signals")
DEFAULT_UNION_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_native_signal_union_v1")

SAFETY = {
    "execution_effect": "NONE",
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
    "historical_backfill": False,
    "historical_structure_reconstruction": False,
    "canonical_ready_eligible": False,
    "ready_allowed": False,
}


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: Mapping[str, Any], *, immutable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    if immutable and path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise RuntimeError(f"IMMUTABLE_COLLISION:{path.name}")
        return
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _http_json(path: str, params: Mapping[str, Any], timeout: float = 10.0) -> Any:
    url = BINANCE + path + "?" + urlencode(dict(params))
    req = Request(url, headers={"User-Agent": MODEL})
    with urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_closed_klines(symbol: str, interval: str, observed_at: datetime, limit: int = 300) -> list[list[Any]]:
    end_ms = int(observed_at.timestamp() * 1000)
    rows = _http_json("/api/v3/klines", {"symbol": symbol, "interval": interval, "endTime": end_ms, "limit": limit})
    if not isinstance(rows, list):
        raise RuntimeError(f"BAD_KLINES:{symbol}:{interval}")
    return [row for row in rows if isinstance(row, list) and len(row) > 6 and int(row[6]) <= end_ms]


def frame_from_klines(rows: list[list[Any]]) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for row in rows:
        if len(row) < 7:
            continue
        records.append({
            "open_time": datetime.fromtimestamp(int(row[0]) / 1000.0, UTC),
            "close_time": datetime.fromtimestamp(int(row[6]) / 1000.0, UTC),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
        })
    return pd.DataFrame.from_records(records)


def _event_at(event: Mapping[str, Any] | None) -> datetime | None:
    return _ts(event.get("event_at")) if isinstance(event, Mapping) else None


def forward_15m_sequence(events: list[Mapping[str, Any]], registered_at: Any) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    cutoff = _ts(registered_at)
    if cutoff is None:
        raise ValueError("REGISTRATION_TIMESTAMP_INVALID")
    choch: dict[str, Any] | None = None
    bos: dict[str, Any] | None = None
    ordered = sorted((dict(row) for row in events if isinstance(row, Mapping)), key=lambda row: _event_at(row) or datetime.max.replace(tzinfo=UTC))
    for event in ordered:
        at = _event_at(event)
        if at is None or at <= cutoff:
            continue
        direction = str(event.get("direction") or "").upper()
        kind = str(event.get("kind") or "").upper()
        if direction == "BEARISH":
            choch = None
            bos = None
            continue
        if direction == "BULLISH" and kind == "CHOCH":
            choch = event
            bos = None
            continue
        if direction == "BULLISH" and kind == "BOS" and choch is not None:
            choch_at = _event_at(choch)
            if choch_at is not None and at > choch_at:
                bos = event
    return choch, bos


def first_5m_refinement(events: list[Mapping[str, Any]], *, registered_at: Any, bos_at: Any) -> dict[str, Any] | None:
    registered = _ts(registered_at)
    bos = _ts(bos_at)
    if registered is None or bos is None:
        return None
    floor = max(registered, bos)
    candidates: list[dict[str, Any]] = []
    for raw in events:
        if not isinstance(raw, Mapping):
            continue
        event = dict(raw)
        at = _event_at(event)
        if at is None or at < floor:
            continue
        if str(event.get("direction") or "").upper() != "BULLISH":
            continue
        if str(event.get("kind") or "").upper() not in {"CHOCH", "BOS"}:
            continue
        candidates.append(event)
    return min(candidates, key=lambda row: _event_at(row) or datetime.max.replace(tzinfo=UTC)) if candidates else None


def _channel_from_event(event: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(event, Mapping):
        return {"fresh_bullish_choch_then_bos": False, "bullish_choch": None, "bullish_bos_after_choch": None, "last_opposite_event": None}
    event_copy = dict(event)
    kind = str(event_copy.get("kind") or "").upper()
    return {
        "fresh_bullish_choch_then_bos": False,
        "bullish_choch": event_copy if kind == "CHOCH" else None,
        "bullish_bos_after_choch": event_copy if kind == "BOS" else None,
        "last_opposite_event": None,
    }


def build_signal_from_events(
    route: Mapping[str, Any],
    registration: Mapping[str, Any],
    *,
    structure_5m: Mapping[str, Any],
    structure_15m: Mapping[str, Any],
    observed_at: Any,
) -> tuple[str, dict[str, Any] | None]:
    observed = _ts(observed_at)
    registered = _ts(registration.get("registered_at"))
    if observed is None or registered is None or observed < registered:
        raise ValueError("OBSERVATION_REGISTRATION_ORDER_INVALID")
    choch, bos = forward_15m_sequence(list(structure_15m.get("events") or []), registered)
    if choch is None:
        return "WAIT_15M_CHOCH", None
    if bos is None:
        return "WAIT_15M_BOS", None
    refinement = first_5m_refinement(list(structure_5m.get("events") or []), registered_at=registered, bos_at=bos.get("event_at"))
    if refinement is None:
        return "WAIT_5M_REFINEMENT", None

    detection_id = str(route.get("detection_id") or "")
    symbol = str(route.get("symbol") or "").upper()
    lane = str(route.get("primary_lane") or "").upper()
    cell = str(route.get("primary_cell") or "")
    strategy = str(route.get("primary_strategy") or "")
    if not all((detection_id, symbol, lane, cell, strategy)):
        raise ValueError("P2_OWNER_IDENTITY_INCOMPLETE")

    setup = {
        "fresh_bullish_choch_then_bos": True,
        "bullish_choch": choch,
        "bullish_bos_after_choch": bos,
        "last_opposite_event": None,
    }
    trigger_at = refinement.get("event_at")
    trigger_price = refinement.get("close")
    smc_confluence = {"internal_execution": _channel_from_event(refinement), "setup_structure": setup}
    identity = {
        "detection_id": detection_id,
        "symbol": symbol,
        "lane": lane,
        "matrix_cell": cell,
        "strategy_id": strategy,
        "producer": MODEL,
    }
    provenance = build_structure_provenance(
        smc_confluence=smc_confluence,
        decision_at=observed,
        execution_tf="5m",
        setup_tf="15m",
        entry_trigger_tf="5m",
        entry_trigger_type=f"NATIVE_5M_SMC_{str(refinement.get('kind') or '').upper()}_AFTER_15M_BOS",
        entry_trigger_at=trigger_at,
        secondary_configured_tf="1h",
        secondary_confirmation_confirmed=False,
        waited_for_secondary_confirmation=False,
        identity=identity,
        first_event_tie_preferred_channel="setup_structure",
    )
    if provenance.get("structure_provenance_complete") is not True:
        return "PROVENANCE_INCOMPLETE", None

    signal_id = "MSP-SO-" + hashlib.sha256(f"{detection_id}|{cell}|{provenance['provenance_sha256']}".encode("utf-8")).hexdigest()[:24]
    signal = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "signal_id": signal_id,
        "detection_id": detection_id,
        "symbol": symbol,
        "side": "LONG",
        "lane": lane,
        "mode": lane,
        "strategy_id": strategy,
        "strategy_version": "STRATEGY_MATRIX_OWNER_V1",
        "matrix_cell": cell,
        "decision_at": _iso(observed),
        "entry_reference": trigger_price,
        "entry_trigger_at": _iso(trigger_at),
        "signal_plane": "RESEARCH",
        "signal_eligibility": "RESEARCH",
        "execution_mode_eligibility": ["SIMULATE"],
        "canonical_execution_eligible": False,
        "source_p2_observed_at": registration.get("source_p2_observed_at"),
        "source_p2_route_sha256": registration.get("source_p2_route_sha256"),
        "registered_at": registration.get("registered_at"),
        "market_fetch": True,
        "market_fetch_scope": "CLOSED_5M_15M_CONTEXT_WITH_POST_REGISTRATION_EVENT_ADMISSION_ONLY",
        **SAFETY,
        "structure_provenance": provenance,
    }
    signal["signal_sha256"] = _sha(signal)
    return "NATIVE_PROVENANCE_FROZEN", signal


def validate_arbitrator(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != ARBITRATOR_MODEL:
        errors.append("ARBITRATOR_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("ARBITRATOR_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE" or payload.get("ready_allowed") is not False:
        errors.append("ARBITRATOR_SAFETY_CONTRACT_INVALID")
    if payload.get("outcome_used_for_arbitration") is not False:
        errors.append("ARBITRATOR_OUTCOME_USAGE_UNSAFE")
    return errors


def _route_map(arbitrator: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for raw in arbitrator.get("routes") or []:
        if not isinstance(raw, Mapping):
            continue
        det = str(raw.get("detection_id") or "")
        if det:
            result[det] = dict(raw)
    return result


def register_current_routes(arbitrator: Mapping[str, Any], *, root: Path, observed_at: datetime, forward_not_before: datetime) -> Counter[str]:
    stats: Counter[str] = Counter()
    for route in _route_map(arbitrator).values():
        if route.get("promotable") is not True or route.get("ready_allowed") is not False or route.get("execution_effect") != "NONE":
            continue
        symbol = str(route.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            stats["excluded_asset_skipped"] += 1
            continue
        detected = _ts(route.get("detection_at"))
        if detected is None or detected < forward_not_before:
            stats["skipped_pre_forward"] += 1
            continue
        det = str(route.get("detection_id") or "")
        path = root / "registrations" / f"{det}.json"
        if path.exists():
            stats["registration_reused"] += 1
            continue
        registration = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "detection_id": det,
            "symbol": str(route.get("symbol") or "").upper(),
            "primary_cell": route.get("primary_cell"),
            "primary_lane": route.get("primary_lane"),
            "primary_strategy": route.get("primary_strategy"),
            "detection_at": _iso(detected),
            "registered_at": _iso(observed_at),
            "forward_not_before": _iso(forward_not_before),
            "source_p2_observed_at": arbitrator.get("observed_at"),
            "source_p2_route_sha256": _sha(route),
            **SAFETY,
        }
        _atomic_json(path, registration, immutable=True)
        stats["registered"] += 1
    return stats


def _signal_for_detection(signals_dir: Path, detection_id: str) -> Path | None:
    for path in sorted(signals_dir.glob("MSP-SO-*.json")):
        try:
            row = _read_json(path)
        except Exception:
            continue
        if str(row.get("detection_id") or "") == detection_id:
            return path
    return None


def refresh_union(*, union_root: Path, source_dirs: list[Path]) -> dict[str, Any]:
    signals_dir = union_root / "signals"
    signals_dir.mkdir(parents=True, exist_ok=True)
    desired: dict[str, Path] = {}
    collisions: list[str] = []
    excluded_signal_files_skipped = 0
    excluded_symbols: set[str] = set()
    for source in source_dirs:
        if not source.is_dir():
            continue
        for path in sorted(source.glob("*.json")):
            name = path.name
            try:
                source_row = _read_json(path)
            except Exception:
                source_row = {}
            source_symbol = str(source_row.get("symbol") or "").upper()
            if source_symbol and is_excluded_spot_symbol(source_symbol):
                excluded_signal_files_skipped += 1
                excluded_symbols.add(source_symbol)
                continue
            target = path.resolve()
            prior = desired.get(name)
            if prior is not None and prior != target:
                collisions.append(name)
                continue
            desired[name] = target
    if collisions:
        raise RuntimeError("UNION_FILENAME_COLLISION:" + ",".join(sorted(set(collisions))))
    removed = 0
    for path in list(signals_dir.iterdir()):
        if path.name == "latest.json":
            continue
        if not path.is_symlink() or path.name not in desired:
            path.unlink()
            removed += 1
    created = reused = 0
    for name, target in desired.items():
        link = signals_dir / name
        if link.is_symlink() and link.resolve() == target:
            reused += 1
            continue
        if link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(target)
        created += 1
    payload = {
        "model": "SPOT_V4_NATIVE_SIGNAL_UNION_V1",
        "observed_at": _iso(datetime.now(UTC)),
        "source_dirs": [str(path) for path in source_dirs],
        "signal_count": len(desired),
        "created_links": created,
        "reused_links": reused,
        "removed_links": removed,
        "excluded_signal_files_skipped": excluded_signal_files_skipped,
        "excluded_symbols": sorted(excluded_symbols),
        "crypto_only_policy": "CANONICAL_IS_EXCLUDED_SPOT_SYMBOL",
        "source_files_mutated": False,
        **SAFETY,
    }
    _atomic_json(union_root / "latest.json", payload)
    return payload


def run_cycle(
    *,
    arbitrator_path: Path,
    output_root: Path,
    union_root: Path,
    legacy_signal_dir: Path,
    forward_not_before: datetime,
    observed_at: datetime | None = None,
    fetcher: Callable[[str, str, datetime, int], list[list[Any]]] = fetch_closed_klines,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    arbitrator = _read_json(arbitrator_path)
    errors = validate_arbitrator(arbitrator)
    if errors:
        raise RuntimeError("UNSAFE_ARBITRATOR:" + ",".join(errors))
    registration_stats = register_current_routes(arbitrator, root=output_root, observed_at=now, forward_not_before=forward_not_before)
    current = _route_map(arbitrator)
    states: Counter[str] = Counter()
    samples: list[dict[str, Any]] = []
    signals_dir = output_root / "signals"
    signals_dir.mkdir(parents=True, exist_ok=True)
    fetch_errors: list[dict[str, str]] = []

    for path in sorted((output_root / "registrations").glob("*.json")) if (output_root / "registrations").is_dir() else []:
        registration = _read_json(path)
        det = str(registration.get("detection_id") or "")
        existing = _signal_for_detection(signals_dir, det)
        if existing is not None:
            states["NATIVE_PROVENANCE_FROZEN"] += 1
            continue
        route = current.get(det)
        if route is None or route.get("promotable") is not True or route.get("primary_cell") != registration.get("primary_cell"):
            states["WAIT_P2_OWNER_RECONFIRMATION"] += 1
            continue
        symbol = str(route.get("symbol") or "").upper()
        try:
            k5 = fetcher(symbol, "5m", now, 300)
            k15 = fetcher(symbol, "15m", now, 300)
            s5 = smc.structure_events(frame_from_klines(k5), left=2, right=2)
            s15 = smc.structure_events(frame_from_klines(k15), left=3, right=2)
            state, signal = build_signal_from_events(route, registration, structure_5m=s5, structure_15m=s15, observed_at=now)
            states[state] += 1
            if signal is not None:
                _atomic_json(signals_dir / f"{signal['signal_id']}.json", signal, immutable=True)
            if len(samples) < 12:
                samples.append({"detection_id": det, "symbol": symbol, "primary_cell": route.get("primary_cell"), "state": state, "signal_id": signal.get("signal_id") if signal else None})
        except Exception as exc:
            states["OBSERVATION_ERROR"] += 1
            fetch_errors.append({"detection_id": det, "symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    union = refresh_union(union_root=union_root, source_dirs=[legacy_signal_dir, signals_dir])
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "forward_not_before": _iso(forward_not_before),
        "source_arbitrator_observed_at": arbitrator.get("observed_at"),
        "registration_counts": dict(registration_stats),
        "state_counts": dict(sorted(states.items())),
        "signal_count": len(list(signals_dir.glob("MSP-SO-*.json"))),
        "fetch_error_count": len(fetch_errors),
        "errors": fetch_errors[:20],
        "samples": samples,
        "union_signal_count": union.get("signal_count"),
        "market_fetch": True,
        "market_fetch_scope": "CLOSED_5M_15M_CONTEXT_WITH_POST_REGISTRATION_EVENT_ADMISSION_ONLY",
        "native_event_admission": "EVENT_AT_STRICTLY_AFTER_REGISTRATION",
        **SAFETY,
    }
    _atomic_json(output_root / "latest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arbitrator", type=Path, default=DEFAULT_ARBITRATOR)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--union-root", type=Path, default=DEFAULT_UNION_ROOT)
    parser.add_argument("--legacy-signal-dir", type=Path, default=DEFAULT_LEGACY_SIGNAL_DIR)
    parser.add_argument("--forward-not-before", required=True)
    args = parser.parse_args()
    cutoff = _ts(args.forward_not_before)
    if cutoff is None:
        raise SystemExit("FORWARD_NOT_BEFORE_INVALID")
    summary = run_cycle(
        arbitrator_path=args.arbitrator,
        output_root=args.output_root,
        union_root=args.union_root,
        legacy_signal_dir=args.legacy_signal_dir,
        forward_not_before=cutoff,
    )
    print(json.dumps(summary, sort_keys=True))
    return 0 if summary.get("fetch_error_count") == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
