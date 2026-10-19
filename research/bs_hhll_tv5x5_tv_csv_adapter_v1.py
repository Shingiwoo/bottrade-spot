from __future__ import annotations

"""Parse independently exported TradingView Pine plot columns into P0 HHLL labels.

This is transport only: column names/operator metadata never cryptographically
establish that TradingView executed the original Pine. No READY/SL authority.
"""
import csv
import io
from hashlib import sha256
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from research.bs_hhll_tv5x5_external_parity_v1 import _time

MODEL = "BS_P0_HHLL_TV5X5_CSV_CAPTURE_ADAPTER_V1"
LABEL_PLOTS = {
    "BS_P0_EXPORT_HH": ("HH", "HIGH"),
    "BS_P0_EXPORT_HL": ("HL", "LOW"),
    "BS_P0_EXPORT_LH": ("LH", "HIGH"),
    "BS_P0_EXPORT_LL": ("LL", "LOW"),
}
PIVOT_COL = "BS_P0_EXPORT_PIVOT_MS"
AVAILABLE_COL = "BS_P0_EXPORT_AVAILABLE_MS"
EMPTY = {"", "na", "nan", "null"}
TF_MINUTES = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240}


def _column(headers: list[str], suffix: str) -> str:
    exact = [h for h in headers if h.strip() == suffix]
    end = [h for h in headers if h.strip().endswith(": " + suffix)]
    hits = exact + end
    if len(hits) != 1:
        raise ValueError("MISSING_OR_AMBIGUOUS_TV_CSV_PLOT_COLUMN:" + suffix)
    return hits[0]


def _decimal(source: str, name: str) -> Decimal:
    try:
        v = Decimal(source.strip())
    except (InvalidOperation, AttributeError, TypeError) as exc:
        raise ValueError("INVALID_TV_CSV_NUMBER:" + name) from exc
    if not v.is_finite():
        raise ValueError("NONFINITE_TV_CSV_VALUE:" + name)
    return v


def _ms(value: str, name: str) -> datetime:
    d = _decimal(value, name)
    if d != d.to_integral_value() or d < Decimal("100000000000"):
        raise ValueError("INVALID_UNIX_MILLISECOND_PLOT:" + name)
    try:
        return datetime.fromtimestamp(int(d) / 1000, tz=timezone.utc)
    except (ValueError, OSError, OverflowError) as exc:
        raise ValueError("INVALID_PLOTTED_TIME:" + name) from exc


def _is_blank(raw: Any) -> bool:
    return raw is None or str(raw).strip().lower() in EMPTY


def adapt_tradingview_chart_csv(
    *, csv_text: str, manifest: Mapping[str, Any], operator_confirms_full_history: bool,
) -> dict[str, Any]:
    """Never infer completeness from CSV length, chart symbol, or constructed labels."""
    if not isinstance(csv_text, str) or not csv_text.strip():
        raise ValueError("TRADINGVIEW_CHART_CSV_REQUIRED")
    if not isinstance(manifest, Mapping) or not operator_confirms_full_history:
        raise ValueError("EXPLICIT_COMPLETE_OPERATOR_CAPTURE_REQUIRED")
    fields = ("symbol", "generation_id", "timeframe", "decision_cutoff",
              "source_ohlcv_sha256", "tv_script_sha256")
    if any(not manifest.get(k) for k in fields) or manifest["timeframe"] not in TF_MINUTES:
        raise ValueError("EXACT_ORIGINAL_MANIFEST_REQUIRED")
    cutoff = _time(manifest["decision_cutoff"])
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("TV_CSV_HEADER_REQUIRED")
    headers = list(reader.fieldnames)
    labels = {tag: _column(headers, tag) for tag in LABEL_PLOTS}
    pivot_col = _column(headers, PIVOT_COL)
    available_col = _column(headers, AVAILABLE_COL)
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    last_available: datetime | None = None
    processed = 0
    after_cutoff = 0
    for row in reader:
        processed += 1
        if None in row:
            raise ValueError("EXTRA_UNMAPPED_TV_CSV_FIELDS")
        used = [(tag, LABEL_PLOTS[tag], row.get(column))
                for tag, column in labels.items() if not _is_blank(row.get(column))]
        if not used:
            continue
        if len({kind for _, (_, kind), _ in used}) != len(used):
            raise ValueError("CONFLICTING_TV_LABELS_SAME_KIND_SAME_CANDLE")
        pivot_raw, avail_raw = row.get(pivot_col), row.get(available_col)
        if _is_blank(pivot_raw) or _is_blank(avail_raw):
            raise ValueError("MISSING_INDEPENDENT_TV_PIVOT_OR_CLOSE_TIME")
        pivot, available = _ms(str(pivot_raw), PIVOT_COL), _ms(str(avail_raw), AVAILABLE_COL)
        if not pivot < available:
            raise ValueError("NONCAUSAL_PINE_EVENT_IN_CSV")
        # Right-bars 5 implies at least five full interval transitions.
        # Not exact: UTC daily/weekly, split sessions, and source differences
        # are intentionally excluded from this first FAST importer.
        # Crypto Spot 24/7 regular-interval capture only: Pine time_close is
        # the next interval boundary; Binance Spot kline close_time is the
        # inclusive last millisecond. Require exact 5 closed right bars.
        expected_pine_boundary = pivot + timedelta(
            minutes=TF_MINUTES[manifest["timeframe"]] * 6
        )
        if available != expected_pine_boundary:
            raise ValueError("TV_5_RIGHT_CANDLE_CLOSE_BOUNDARY_MISMATCH")
        binance_available = available - timedelta(milliseconds=1)
        if last_available is not None and available < last_available:
            raise ValueError("UNSORTED_TV_EVENT_EXPORT")
        last_available = available
        validated = [(tag, label, kind, _decimal(str(value), tag))
                     for tag, (label, kind), value in used]
        if any(price <= 0 for _, _, _, price in validated):
            raise ValueError("INVALID_PLOTTED_PIVOT_PRICE")
        # A current TradingView chart export naturally includes bars AFTER a
        # historical READY T0. Exclude their *events*, not the whole CSV.
        # Their values and time still must be well-formed; none may become
        # as-of evidence at the earlier decision cutoff.
        if available > cutoff:
            after_cutoff += len(used)
            continue
        for tag, label, kind, price in validated:
            key = pivot.isoformat(), kind
            if key in seen:
                raise ValueError("DUPLICATE_TV_PIVOT")
            seen.add(key)
            out.append({
                "kind": kind, "label": label, "price": str(price),
                "pivot_time": pivot.isoformat(),
                "available_at": binance_available.isoformat(),
                "tv_raw_time_close": available.isoformat(),
            })
    if not processed:
        raise ValueError("EMPTY_TV_EXPORT")
    return {
        "model": MODEL,
        "origin": "OPERATOR_CAPTURED_TRADINGVIEW_PINE",
        "symbol": manifest["symbol"],
        "generation_id": manifest["generation_id"],
        "timeframe": manifest["timeframe"],
        "decision_cutoff": cutoff.isoformat(),
        "source_ohlcv_sha256": manifest["source_ohlcv_sha256"],
        "tv_script_sha256": manifest["tv_script_sha256"],
        "complete_labeled_events": True,  # operator-declared, not independently certified
        "capture_verified_by_code": False,
        "time_alignment": "TV_TIME_CLOSE_EXCLUSIVE_TO_BINANCE_INCLUSIVE_LAST_MS",
        "csv_rows_read": processed,
        "raw_tv_csv_sha256": sha256(csv_text.encode("utf-8")).hexdigest(),
        "excluded_post_cutoff_event_count": after_cutoff,
        "pre_cutoff_event_count": len(out),
        "historical_cutoff_filter_applied": True,
        "labeled_events": out,
    }
