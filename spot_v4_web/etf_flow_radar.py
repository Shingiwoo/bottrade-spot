"""Research-only US BTC spot ETF fund-flow source: Farside Investors.

Not an official economic actual, trade, READY or M7 author. Uses only the
Farside public all-data table and never infers BTC purchased from USD flows.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
from typing import Any, Callable, Mapping
from urllib.parse import urlparse
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_BTC_ETF_INSTITUTIONAL_FLOW_V1"
SOURCE_URL = "https://farside.co.uk/bitcoin-etf-flow-all-data/"
FUND_IDS = ("IBIT", "FBTC", "BITB", "ARKB", "BTCO", "EZBC",
            "BRRR", "HODL", "BTCW", "MSBT", "GBTC", "BTC")
NONE = {"decision_authority": "NONE", "ready_effect": "NONE",
        "execution_effect": "NONE", "presentation_only": True}
MAX_HTML_BYTES = 1_700_000
MAX_STATE_BYTES = 75_000
UTC = timezone.utc


class SourceUnavailable(ValueError):
    pass


class TableReader(HTMLParser):
    """Accumulate cells only inside tables; ignore scripts and chart data."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self.current_table: list[list[str]] | None = None
        self.row: list[str] | None = None
        self.cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "table" and self.current_table is None:
            self.current_table = []
        elif tag == "tr" and self.current_table is not None:
            self.row = []
        elif tag in ("th", "td") and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None and self.current_table is not None:
            self.current_table.append(self.row)
            self.row = None
        elif tag == "table" and self.current_table is not None:
            self.tables.append(self.current_table)
            self.current_table = None


def _number(raw: str) -> float | None:
    raw = raw.strip().replace(",", "").replace("$", "")
    if raw in ("", "-", "—", "N/A"):
        return None
    if re.fullmatch(r"\(\d+(?:\.\d+)?\)", raw):
        val = -float(raw[1:-1])
    elif re.fullmatch(r"[-+]?\d+(?:\.\d+)?", raw):
        val = float(raw)
    else:
        raise SourceUnavailable("INVALID_NUMERIC_TOKEN")
    if not math.isfinite(val) or abs(val) > 1_000_000:
        raise SourceUnavailable("NUMERIC_OUT_OF_RANGE")
    return val


def _hash(obj: Mapping[str, Any]) -> str:
    value = dict(obj)
    value.pop("content_hash", None)
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), default=str).encode()).hexdigest()


def parse_table(html: str, *, now: datetime) -> list[dict[str, Any]]:
    if now.utcoffset() is None:
        raise SourceUnavailable("TIMEZONE_REQUIRED")
    if "Farside" not in html and "farside" not in html:
        raise SourceUnavailable("SOURCE_IDENTITY_MISSING")
    parser = TableReader()
    parser.feed(html)
    tables = []
    expected = ["Date", *FUND_IDS, "Total"]
    for table in parser.tables:
        if any([cell.strip() for cell in row] == expected for row in table[:5]):
            tables.append(table)
    if len(tables) != 1:
        raise SourceUnavailable("EXPECTED_SINGLE_FARSIDE_TABLE")
    seen: set[str] = set()
    rows = []
    for cells in tables[0]:
        if len(cells) != len(expected):
            continue
        try:
            trading_day = datetime.strptime(cells[0], "%d %b %Y").date()
        except ValueError:
            continue
        if trading_day > now.astimezone(UTC).date():
            raise SourceUnavailable("FUTURE_DATED_DATA")
        key = trading_day.isoformat()
        if key in seen:
            raise SourceUnavailable("DUPLICATE_TRADE_DATE")
        seen.add(key)
        values = {fund: _number(cell) for fund, cell in zip(FUND_IDS, cells[1:-1])}
        total = _number(cells[-1])
        if total is None:
            continue
        # Farside labels all-empty market holidays as 0.0: not a trading day.
        if all(val is None for val in values.values()) and total == 0:
            continue
        if any(val is None for val in values.values()):
            # '-' is missing data, never silently treat it as zero.
            rows.append({"date": key, "funds": values, "total_usdm": total,
                         "complete": False})
            continue
        actual_sum = sum(values.values())
        if abs(actual_sum - total) > 0.75:
            raise SourceUnavailable("SOURCE_TOTAL_MISMATCH")
        rows.append({"date": key, "funds": values, "total_usdm": total,
                     "complete": True})
    rows.sort(key=lambda d: d["date"])
    if not rows or len(rows) < 15:
        raise SourceUnavailable("INSUFFICIENT_HISTORY")
    return rows


def fetch_farside(*, timeout: float = 12) -> str:
    req = Request(SOURCE_URL, headers={"User-Agent": "BOTTRADE-MacroETF-ReadOnly/1.0"})
    with urlopen(req, timeout=timeout) as response:
        final = urlparse(response.geturl())
        if (response.status != 200 or final.scheme != "https"
                or final.netloc != "farside.co.uk"
                or final.path.rstrip("/") != "/bitcoin-etf-flow-all-data"):
            raise SourceUnavailable("UNTRUSTED_FARSIDE_RESPONSE")
        raw = response.read(MAX_HTML_BYTES + 1)
    if len(raw) > MAX_HTML_BYTES:
        raise SourceUnavailable("FARSIDE_RESPONSE_TOO_LARGE")
    return raw.decode("utf-8", "strict")


def build_snapshot(html: str, *, now: datetime) -> dict[str, Any]:
    history = parse_table(html, now=now)
    # Require exactly the most recent 15 rows to have complete issuer breakdown.
    recent = history[-15:]
    if not all(day["complete"] for day in recent):
        raise SourceUnavailable("LATEST_FIFTEEN_INCOMPLETE")
    latest = recent[-1]
    ibit = latest["funds"]["IBIT"]
    total = latest["total_usdm"]
    others = round(total - ibit, 1)
    if total > 0 and ibit > 0 and others >= 0:
        trend = "BROAD_INFLOW"
    elif total > 0 and ibit > 0 and others < 0:
        trend = "SELECTIVE_INFLOW"
    elif total < 0 and ibit <= 0:
        trend = "BROAD_OUTFLOW"
    else:
        trend = "MIXED_FLOW"
    last_15 = [{ "date": row["date"], "net_usdm": row["total_usdm"],
                 "ibit_usdm": row["funds"]["IBIT"] } for row in recent]
    source_signature = sha256(json.dumps(recent, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    record = {
        "schema": MODEL, "schema_version": "1.0.0",
        "market": "US_SPOT_BTC_ETF", "unit": "USD_MILLIONS",
        "source_url": SOURCE_URL, "source_publisher": "Farside Investors",
        "source_class": "PUBLIC_ETF_FLOW_COMPILATION",
        "source_signature": source_signature,
        "as_of_trade_date": latest["date"],
        "total_net_usdm": total, "ibit_net_usdm": ibit,
        "non_ibit_net_usdm": others, "issuer_net_usdm": latest["funds"],
        "net_5d_usdm": round(sum(x["total_usdm"] for x in recent[-5:]), 1),
        "net_15d_usdm": round(sum(x["total_usdm"] for x in recent), 1),
        "history_15d": last_15,
        "flow_class": trend,
        "btc_price_reaction": "NOT_VERIFIED",
        "btc_spot_purchase_btc": None,
        "external_site_crosscheck": "NOT_VERIFIED",
        "supplemental_url": "https://www.btcfundflows.com/",
        "limitations": [
            "Farside = secondary ETF flow compilation, not direct custodian BTC settlement",
            "USD flows are not confirmed direct BTC coin purchases",
            "BTC candle reaction, OI, spot taker and DXY/yield not verified here",
            "BTCFundFlows live values not matched by date/unit"
        ],
        "claim": ("Arus dana ETF positif belum otomatis membuktikan BTC breakout."
                  if total > 0 else "Arus ETF negatif belum otomatis membuktikan BTC breakdown."),
        **NONE,
    }
    record["content_hash"] = _hash(record)
    return record


def _root(research_root: Path | str) -> Path:
    return Path(research_root) / "spot_v4_institutional_flow_radar_v1"


def _safe_read(path: Path, root: Path) -> dict[str, Any] | None:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_STATE_BYTES:
        return None
    if not path.resolve().is_relative_to(root.resolve()):
        return None
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return item if isinstance(item, dict) else None


def publish(research_root: Path | str, *, now: datetime | None = None,
            fetch: Callable[[], str] = fetch_farside) -> dict[str, Any]:
    moment = now or datetime.now(UTC)
    if moment.utcoffset() is None:
        raise SourceUnavailable("TIMEZONE_REQUIRED")
    record = build_snapshot(fetch(), now=moment)
    root = _root(research_root)
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    # One immutable original per distinct 15-day table state.
    artifact = evidence / (record["content_hash"] + ".json")
    if artifact.exists():
        old = _safe_read(artifact, root)
        if old != record:
            raise SourceUnavailable("EVIDENCE_HASH_COLLISION_OR_CORRUPTION")
        result = "ALREADY_PUBLISHED"
    else:
        temp = artifact.with_name("." + artifact.name + "." + str(os.getpid()) + ".tmp")
        try:
            with temp.open("x", encoding="utf-8") as handle:
                json.dump(record, handle, ensure_ascii=False, sort_keys=True, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.link(temp, artifact)
            result = "PUBLISHED_IMMUTABLE"
        except FileExistsError:
            old = _safe_read(artifact, root)
            if old != record:
                raise SourceUnavailable("CONCURRENT_INVALID_EVIDENCE")
            result = "ALREADY_PUBLISHED"
        finally:
            temp.unlink(missing_ok=True)
    latest = root / "latest.json"
    pointer = {"schema": "SPOT_V4_ETF_FLOW_ACTIVE_V1",
               "evidence_hash": record["content_hash"],
               "as_of_trade_date": record["as_of_trade_date"],
               "read_at_utc": moment.astimezone(UTC).isoformat(),
               **NONE}
    old_pointer = _safe_read(latest, root)
    if old_pointer and old_pointer.get("as_of_trade_date", "") > pointer["as_of_trade_date"]:
        raise SourceUnavailable("REFUSE_OLDER_TRADE_DATE_POINTER")
    if old_pointer and old_pointer.get("evidence_hash") == pointer["evidence_hash"]:
        return {"status": result, "as_of_trade_date": record["as_of_trade_date"],
                "source_hash": record["content_hash"]}
    tmp = root / ("." + str(os.getpid()) + ".pointer.tmp")
    try:
        tmp.write_text(json.dumps(pointer, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, latest)
    finally:
        tmp.unlink(missing_ok=True)
    return {"status": result, "as_of_trade_date": record["as_of_trade_date"],
            "source_hash": record["content_hash"]}


def read_source_check(research_root: Path | str, *, now: datetime | None = None) -> dict[str, Any]:
    """Non-authoritative last ingest result; source failure never changes evidence."""
    moment = now or datetime.now(UTC)
    unknown = {"status": "UNKNOWN", "checked_at_utc": None, "error_code": None, **NONE}
    root = _root(research_root)
    if root.is_symlink() or not root.is_dir():
        return unknown
    obj = _safe_read(root / "last_poll.json", root)
    if not obj or obj.get("schema") != "SPOT_V4_ETF_INGEST_HEALTH_V1":
        return unknown
    if any(obj.get(k) != v for k, v in NONE.items()):
        return unknown
    ts = obj.get("checked_at_utc")
    try:
        checked = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if checked.utcoffset() is None:
            return unknown
        delta = (moment.astimezone(UTC) - checked.astimezone(UTC)).total_seconds()
    except (ValueError, TypeError, AttributeError):
        return unknown
    if delta < -300 or delta > 172800:
        return unknown
    outcome = obj.get("status")
    error = obj.get("error_code")
    if outcome not in {"SUCCESS", "SOURCE_UNAVAILABLE"}:
        return unknown
    if error is not None and (not isinstance(error, str) or re.fullmatch(r"[A-Z][A-Z0-9_]{2,79}", error) is None):
        return unknown
    return {"status": "HEALTHY" if outcome == "SUCCESS" else "DEGRADED",
            "checked_at_utc": checked.astimezone(UTC).isoformat(),
            "error_code": error if outcome != "SUCCESS" else None,
            **NONE}


def _period_comparison(evidence: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Derive IBIT vs all-ETF 1D/5D/15D from verified immutable 15-day rows.

    Never alter evidence or hash. Reject inconsistent snapshots rather than
    showing different date windows or silently filling missing fund values.
    """
    rows = evidence.get("history_15d")
    if not isinstance(rows, list) or len(rows) != 15:
        raise SourceUnavailable("ETF_COMPARISON_REQUIRES_15_TRADING_DAYS")
    days = [row.get("date") for row in rows if isinstance(row, dict)]
    if len(days) != 15 or days != sorted(set(days)) or days[-1] != evidence.get("as_of_trade_date"):
        raise SourceUnavailable("ETF_COMPARISON_INVALID_TRADE_DATES")
    for row in rows:
        if not all(type(row.get(key)) in (int, float) and math.isfinite(row[key])
                   for key in ("net_usdm", "ibit_usdm")):
            raise SourceUnavailable("ETF_COMPARISON_MISSING_NUMBER")
    if (abs(rows[-1]["net_usdm"] - evidence.get("total_net_usdm", float("inf"))) > 0.11 or
            abs(rows[-1]["ibit_usdm"] - evidence.get("ibit_net_usdm", float("inf"))) > 0.11):
        raise SourceUnavailable("ETF_COMPARISON_LATEST_MISMATCH")
    out: dict[str, dict[str, Any]] = {}
    for days_count in (1, 5, 15):
        selected = rows[-days_count:]
        total = round(sum(x["net_usdm"] for x in selected), 1)
        ibit = round(sum(x["ibit_usdm"] for x in selected), 1)
        if days_count in (5, 15):
            saved_total = evidence.get(f"net_{days_count}d_usdm")
            if type(saved_total) not in (int, float) or abs(total-saved_total) > 0.11:
                raise SourceUnavailable("ETF_COMPARISON_PERIOD_TOTAL_MISMATCH")
        out[f"{days_count}d"] = {
            "trading_days": days_count,
            "start_trade_date": selected[0]["date"],
            "end_trade_date": selected[-1]["date"],
            "ibit_net_usdm": ibit,
            "all_etf_net_usdm": total,
            "non_ibit_net_usdm": round(total - ibit, 1),
        }
    return out


def read_flow(research_root: Path | str, *, now: datetime | None = None) -> dict[str, Any]:
    moment = now or datetime.now(UTC)
    source_check = read_source_check(research_root, now=moment)
    default = {"status": "UNAVAILABLE", "reason": "NO_VERIFIED_ETF_EVIDENCE",
               "source": SOURCE_URL, "snapshot": None, "source_check": source_check, **NONE}
    if moment.utcoffset() is None:
        return default
    root = _root(research_root)
    if root.is_symlink() or not root.is_dir():
        return default
    pointer = _safe_read(root / "latest.json", root)
    if not pointer or pointer.get("schema") != "SPOT_V4_ETF_FLOW_ACTIVE_V1":
        return default
    digest = pointer.get("evidence_hash")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        return default
    evidence = _safe_read(root / "evidence" / (digest + ".json"), root)
    if (not evidence or evidence.get("schema") != MODEL or
            evidence.get("content_hash") != digest or _hash(evidence) != digest or
            evidence.get("as_of_trade_date") != pointer.get("as_of_trade_date") or
            any(evidence.get(k) != val for k,val in NONE.items())):
        return default
    if date.fromisoformat(evidence["as_of_trade_date"]) > moment.astimezone(UTC).date():
        return default
    age = (moment.astimezone(UTC).date() - date.fromisoformat(evidence["as_of_trade_date"])).days
    # Read-model only: add comparison to already hash-verified historical
    # evidence. Existing immutable records and active pointer stay unchanged.
    try:
        comparison = _period_comparison(evidence)
    except (SourceUnavailable, TypeError, ValueError):
        return {**default, "reason": "ETF_COMPARISON_EVIDENCE_INCONSISTENT"}
    view = dict(evidence)
    view["period_comparison"] = comparison
    view["data_age_calendar_days"] = age
    view["freshness"] = "RECENT" if age <= 3 else "STALE"
    view["source_status"] = "SOURCE_VALIDATED" if age <= 3 else "STALE_SOURCE"
    return {"status": "AVAILABLE" if age <= 3 else "STALE",
            "reason": None if age <= 3 else "SOURCE_DATE_TOO_OLD",
            "source": SOURCE_URL, "snapshot": view,
            "source_check": source_check, **NONE}
