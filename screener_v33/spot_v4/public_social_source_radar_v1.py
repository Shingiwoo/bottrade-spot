"""Cost-free, research-only X discovery radar. No trading or macro authority.

Google News is an INDEX, not the source X post. Its pubDate is never treated
as verified X publication time. This distinction is intentional and tested.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
import json
import re
from typing import Any, Callable
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

MODEL = "SPOT_V4_PUBLIC_SOCIAL_SOURCE_RADAR_SHADOW_V1"
VERSION = "1.0.0"
SOURCES = (
    ("@hoteliercrypto", "EXTERNAL_ANALYST"),
    ("@DeItaone", "BREAKING_MACRO_SQUAWK"),
    ("@FirstSquawk", "GLOBAL_SQUAWK"),
    ("@gurgavin", "MACRO_ESTIMATE_COMPILER"),
    ("@kodokzxs", "ETF_FLOW_RESEARCH"),
    ("@Rajatsoni", "MONETARY_STRUCTURAL"),
)
SOURCE_LOOKUP = {a.casefold(): category for a, category in SOURCES}
# Discovery themes are broad on purpose: inflation is only one possible story.
TOPICS = {
    "INFLATION_RATES": ("inflation", "cpi", "ppi", "fed", "fomc", "rate cut",
                        "suku bunga", "inflasi", "yield", "treasury", "powell", "dxy"),
    "GEOPOLITICS_ENERGY": ("oil", "brent", "crude", "iran", "israel", "russia",
                           "china", "japan", "hormuz", "tanker", "perang", "minyak",
                           "ukraine", "putin", "zelenskyy", "middle east", "ceasefire", "supertanker",
                           "tariff", "tarif", "embargo", "opec"),
    "INSTITUTIONAL_FLOW": ("etf", "blackrock", "ibit", "grayscale", "farside",
                           "inflow", "outflow", "saylor", "strategy", "akumulasi",
                           "institution", "fund flow"),
    "CREDIT_LIQUIDITY": ("liquidity", "liquiditas", "likuiditas", "debt", "utang",
                         "m2", "tga", "rrp", "credit", "kredit", "balance sheet",
                         "money supply", "stimulus", "fiscal", "fiskal", "stablecoin",
                         "stable coin", "cash", "bond", "bonds", "bunga"),
    "EQUITY_AI": ("nvidia", "nasdaq", "s&p", "stock market", "saham", "ai bubble",
                   "artificial intelligence", "data center", "earnings", "tech",
                   "ai", "anthropic"),
    "REAL_ECONOMY": ("housing", "home sale", "retail sales", "jobs", "payroll",
                     "employment", "unemployment", "consumer", "properti", "kpr",
                     "daya beli", "industrial production", "manufactur"),
    "CRYPTO_STRUCTURE": ("bitcoin", "btc", "altcoin", "crypto", "support",
                          "resistance", "breakout", "retest", "dominance",
                          "liquidation", "funding", "short squeeze"),
}
MATERIAL_TOPICS = set(TOPICS) - {"CRYPTO_STRUCTURE"}
NOISE_WORDS = frozenset(("the", "and", "for", "from", "with", "that", "this",
                          "says", "saying", "sudah", "akan", "atau", "yang",
                          "dari", "untuk", "tetapi", "about", "today", "after",
                          "in", "on", "to", "of", "at", "is", "a", "an", "by",
                          "usd", "btc", "bitcoin", "crypto", "us", "u", "s"))
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; BOTTRADE-ResearchShadow/1.0)"}
MAX_RESPONSE_BYTES = 340_000
MAX_SOURCE_ITEMS = 15
MAX_LOOKBACK_HOURS = 168
MAX_REMEMBERED_IDS = 3000
MAX_STORIES = 80
MAX_CLAIMS_SNAPSHOT = 160


def utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        if isinstance(value, datetime):
            dt = value
        elif "," in str(value):
            dt = parsedate_to_datetime(str(value))
        else:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError, OverflowError, IndexError):
        return None


def normalize(value: str) -> str:
    return " ".join(re.findall(r"[\w]+", unescape(value).casefold(), re.UNICODE))


def token_set(text: str) -> set[str]:
    return {x for x in normalize(text).split() if len(x) > 2 and x not in NOISE_WORDS}


def topics_of(text: str) -> list[str]:
    low = str(text).casefold()
    return [topic for topic, words in TOPICS.items()
            if any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low)
                   for w in words)] or ["OTHER"]


def index_url(handle: str) -> str:
    q = f"site:x.com/{handle.lstrip('@')}/status/ when:7d"
    return "https://news.google.com/rss/search?q=" + quote(q) + "&hl=en-US&gl=US&ceid=US:en"


def fetch_rss(handle: str, *, now: datetime,
              opener: Callable[..., Any] = urlopen,
              lookback_hours: int = 96) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Index discovery only. Never returns verified publication time."""
    url = index_url(handle)
    health = {"account": handle, "status": "UNAVAILABLE", "mode": "PUBLIC_NEWS_INDEX",
              "query_url": url, "items": 0}
    try:
        req = Request(url, headers=HEADERS)
        with opener(req, timeout=7) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
        if len(data) > MAX_RESPONSE_BYTES:
            raise ValueError("FEED_TOO_LARGE")
        root = ET.fromstring(data)
        items = []
        for item in root.findall(".//item")[:MAX_SOURCE_ITEMS * 3]:
            # PubDate is a Google News index observation, not X original timestamp.
            indexed = parse_time(item.findtext("pubDate"))
            if indexed is None or indexed > now + timedelta(minutes=2):
                continue
            if indexed < now - timedelta(hours=lookback_hours):
                continue
            title = unescape((item.findtext("title") or "").strip())
            title = re.sub(r"\s+-\s+X$", "", title).strip()
            url_item = (item.findtext("link") or "").strip()
            if not title or not url_item.startswith("https://news.google.com/rss/articles/"):
                continue
            # Search index does not guarantee the returned item was written by queried account.
            items.append({
                "source_account": handle,
                "source_role": SOURCE_LOOKUP[handle.casefold()],
                "source_identity": "SEARCH_QUERY_MATCH_UNVERIFIED",
                "source_access_mode": "SEARCH_INDEX",
                "discovery_url": url_item,
                "original_post_url": None,
                "original_post_id": None,
                "original_published_at_utc": None,
                "indexed_at_utc": utc_iso(indexed),
                "text_excerpt": title[:500],
                "is_truncated": "…" in title or title.endswith("..."),
                "verification_status": "TIMESTAMP_UNVERIFIED",
                "relationship_to_hotelier": "UNVERIFIED",
                "linked_primary_source": None,
                "claim_type": "UNVERIFIED_PUBLIC_CLAIM",
                "eligible_for_forecast_audit": False,
                "decision_authority": "NONE",
                "ready_effect": "NONE",
                "execution_effect": "NONE",
            })
            if len(items) >= MAX_SOURCE_ITEMS:
                break
        health["items"] = len(items)
        health["status"] = "INDEX_DISCOVERY_ONLY" if items else "INDEX_EMPTY"
        return items, health
    except Exception as exc:
        health["error"] = type(exc).__name__
        return [], health


def classify_stance(item: dict[str, Any]) -> str:
    # Cannot infer a first-hand directional forecast from index snippets.
    if (item.get("verification_status") != "VERIFIED_PRIMARY"
            or not item.get("original_published_at_utc")
            or item.get("is_truncated")
            or item.get("source_access_mode") != "PRIMARY_X"):
        return "UNCLASSIFIED"
    t = normalize(item.get("text_excerpt") or "")
    if not any(x in t for x in ("bitcoin", "btc")):
        return "UNCLASSIFIED"
    bull = bool(re.search(r"\b(bullish|naik|rebound|long)\b", t))
    bear = bool(re.search(r"\b(bearish|turun|dump|short)\b", t))
    return "BULLISH" if bull and not bear else "BEARISH" if bear and not bull else "UNCLASSIFIED"


def normalized_claim(item: dict[str, Any]) -> dict[str, Any]:
    x = dict(item)
    title = x.get("text_excerpt") or ""
    x["topics"] = topics_of(title)
    x["stance"] = classify_stance(x)
    x["claim_id"] = sha256((str(x["source_account"]).casefold() + "|"
                            + normalize(title)).encode()).hexdigest()[:20]
    x["material_candidate"] = bool(set(x["topics"]) & MATERIAL_TOPICS)
    x["assessment"] = ("VERIFY_FIRST" if x["material_candidate"]
                       else "CONTEXT_ONLY")
    x["decision_authority"] = "NONE"
    x["ready_effect"] = "NONE"
    x["execution_effect"] = "NONE"
    return x


def group_stories(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Merge near-duplicate wording but never count mirrors as independent confirmation.
    groups: list[dict[str, Any]] = []
    for claim in claims:
        toks = token_set(claim.get("text_excerpt") or "")
        target = None
        for story in groups:
            shared = toks & story["_tokens"]
            union = toks | story["_tokens"]
            if len(shared) >= 4 and union and len(shared) / len(union) >= 0.64:
                target = story
                break
        if target is None:
            target = {
                "story_id": "SI-" + claim["claim_id"],
                "headline": claim["text_excerpt"],
                "topics": sorted(claim["topics"]),
                "claim_ids": [],
                "source_accounts": [],
                "primary_verified": False,
                "verification_status": "TIMESTAMP_UNVERIFIED",
                "assessment": claim["assessment"],
                "_tokens": toks,
            }
            groups.append(target)
        target["claim_ids"].append(claim["claim_id"])
        if claim["source_account"] not in target["source_accounts"]:
            target["source_accounts"].append(claim["source_account"])
        target["topics"] = sorted(set(target["topics"]) | set(claim["topics"]))
        if claim.get("verification_status") == "VERIFIED_PRIMARY":
            target["primary_verified"] = True
        if claim["material_candidate"]:
            target["assessment"] = "VERIFY_FIRST"
    for story in groups:
        story.pop("_tokens", None)
        story["distinct_account_count"] = len(story["source_accounts"])
        story["corroborated_officially"] = False  # Index multiplicity != official confirmation
    return groups[:MAX_STORIES]


def verified_changes(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flag only sourced, dated first-hand opposing theses; not index snippets."""
    by_key: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for x in claims:
        if (x.get("stance") == "UNCLASSIFIED"
                or x.get("verification_status") != "VERIFIED_PRIMARY"
                or x.get("source_access_mode") != "PRIMARY_X"
                or parse_time(x.get("original_published_at_utc")) is None):
            continue
        for topic in x["topics"]:
            by_key.setdefault((x["source_account"], topic), []).append(x)
    found = []
    for (account, topic), rows in by_key.items():
        rows.sort(key=lambda z: z["original_published_at_utc"])
        for a, b in zip(rows, rows[1:]):
            if a["stance"] != b["stance"]:
                found.append({
                    "account": account, "topic": topic,
                    "prior_claim_id": a["claim_id"], "new_claim_id": b["claim_id"],
                    "prior_stance": a["stance"], "new_stance": b["stance"],
                    "status": "REVIEW_VIEW_CHANGE_EVIDENCE",
                    "execution_effect": "NONE",
                })
    return found


def build_snapshot(rows: list[dict[str, Any]], health: list[dict[str, Any]],
                   *, previous: dict[str, Any] | None = None,
                   now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    previous = previous or {}
    # No source can introduce future indexed/observed items (no-future-leak).
    valid = []
    for row in rows:
        indexed = parse_time(row.get("indexed_at_utc"))
        if indexed is None or indexed > now + timedelta(minutes=2):
            continue
        original = parse_time(row.get("original_published_at_utc"))
        if original is not None and original > now:
            continue
        if row.get("source_account", "").casefold() not in SOURCE_LOOKUP:
            continue
        # Even a manual PRIMARY_X row must be marked primary only if date+URL+operator evidence exist.
        x = dict(row)
        if x.get("verification_status") == "VERIFIED_PRIMARY":
            proof = (x.get("source_access_mode") == "PRIMARY_X"
                     and x.get("original_post_url", "").startswith("https://x.com/")
                     and original is not None and x.get("verifier_reference"))
            if not proof:
                x["verification_status"] = "UNVERIFIED_PUBLIC_CLAIM"
        valid.append(normalized_claim(x))
    by_id = {}
    for x in valid:
        by_id.setdefault(x["claim_id"], x)
    claims = sorted(by_id.values(), key=lambda v: v["indexed_at_utc"], reverse=True)[:MAX_CLAIMS_SNAPSHOT]
    remembered = dict(previous.get("seen_claim_ids") or {})
    new = [x for x in claims if x["claim_id"] not in remembered]
    for x in claims:
        remembered.setdefault(x["claim_id"], utc_iso(now))
    remembered = dict(sorted(remembered.items(), key=lambda kv: kv[1], reverse=True)[:MAX_REMEMBERED_IDS])
    stories = group_stories(claims)
    # Topic changes are discovery signals, not verified changes of market opinion.
    old_topics = {k: set(v) for k, v in (previous.get("account_topics") or {}).items()}
    current_topics: dict[str, set[str]] = {}
    for c in claims:
        current_topics.setdefault(c["source_account"], set()).update(c["topics"])
    shifted = []
    for handle, topics in current_topics.items():
        if handle in old_topics:
            new_topics = sorted(topics - old_topics[handle] - {"OTHER"})
            if new_topics:
                shifted.append({"account": handle, "new_discovery_topics": new_topics,
                                "status": "ARGUMENT_ANGLE_CHANGED_UNVERIFIED",
                                "decision_authority": "NONE"})
    warnings = ["GOOGLE_RSS_PUBDATE_IS_INDEX_DATE_NOT_X_POST_DATE",
                "SOURCE_RELATIONSHIP_TO_HOTELIER_UNVERIFIED",
                "NO_OFFICIAL_ACTUAL_OR_PRICE_ACTION_AUTHORITY"]
    return {
        "model": MODEL, "schema_version": VERSION, "mode": "RESEARCH_SHADOW",
        "as_of_utc": utc_iso(now), "baseline_authority": "NONE",
        "decision_authority": "NONE", "ready_effect": "NONE",
        "execution_effect": "NONE", "network_provider": "GOOGLE_NEWS_PUBLIC_RSS_INDEX",
        "source_health": health, "sources_configured": len(SOURCES),
        "sources_index_available": sum(h["status"] == "INDEX_DISCOVERY_ONLY" for h in health),
        "claim_count": len(claims), "new_claim_count": len(new),
        "story_count": len(stories),
        "material_new_claim_count": sum(bool(x["material_candidate"]) for x in new),
        "verified_primary_count": sum(x["verification_status"] == "VERIFIED_PRIMARY" for x in claims),
        "verified_view_changes": verified_changes(claims),
        "angle_changes_unverified": shifted,
        "new_claims": new[:50], "stories": stories, "claims": claims,
        "account_topics": {k: sorted(v) for k, v in current_topics.items()},
        "seen_claim_ids": remembered, "warnings": warnings,
    }


def collect_snapshot(*, previous: dict[str, Any] | None = None,
                     now: datetime | None = None,
                     max_workers: int = 3) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    results: dict[str, tuple[list[dict[str, Any]], dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(3, max_workers))) as pool:
        futures = {pool.submit(fetch_rss, handle, now=now): handle for handle, _ in SOURCES}
        for f in as_completed(futures):
            handle = futures[f]
            try:
                results[handle] = f.result()
            except Exception:
                results[handle] = ([], {"account": handle, "status": "UNAVAILABLE",
                                        "error": "FETCH_WORKER_EXCEPTION"})
    items = []
    health = []
    for handle, _ in SOURCES:
        found, status = results[handle]
        items.extend(found)
        health.append(status)
    return build_snapshot(items, health, previous=previous, now=now)


def render_operator_brief(snapshot: dict[str, Any]) -> str:
    """Non-authoritative, source-index lead list for operator triage."""
    rows = []
    rows.append("# Public Social Source Radar — Shadow briefing")
    rows.append("")
    rows.append("Data cutoff (UTC): " + snapshot["as_of_utc"])
    rows.append("")
    rows.append("STATUS: INDEX_DISCOVERY_ONLY; publication time of original X posts UNVERIFIED.")
    rows.append("NO TRADING AUTHORITY. NO MACRO REBASE. ALL LEADS REQUIRE PRIMARY VERIFICATION.")
    rows.append("")
    rows.append("## Source availability")
    rows.append("")
    for h in snapshot["source_health"]:
        rows.append("- " + str(h["account"]) + ": " + str(h["status"])
                    + " (index items " + str(h.get("items", 0)) + ")")
    rows.append("")
    rows.append("## Newly discovered review candidates (not verified)")
    rows.append("")
    candidates = [x for x in snapshot["new_claims"] if x["material_candidate"]][:20]
    if not candidates:
        rows.append("No new material candidates in this run.")
    for x in candidates:
        title = " ".join(str(x["text_excerpt"]).replace("\\n", " ").split())
        title = title.replace("[", "(").replace("]", ")")
        rows.append("- " + str(x["source_account"]) + " | " + ", ".join(x["topics"])
                    + " | INDEX " + str(x["indexed_at_utc"]) + " | " + title[:220])
        rows.append("  - Index card: " + str(x["discovery_url"]))
        rows.append("  - Original X post published_at: UNVERIFIED; action: VERIFY_FIRST")
    rows.append("")
    rows.append("## New angles / original verified view shifts")
    rows.append("")
    rows.append("Unverified source-angle changes: " + str(len(snapshot["angle_changes_unverified"])))
    for x in snapshot["angle_changes_unverified"][:15]:
        rows.append("- " + x["account"] + " discovered: " + ", ".join(x["new_discovery_topics"])
                    + " (NOT a proven author viewpoint change)")
    rows.append("Verified author opinion reversals: " + str(len(snapshot["verified_view_changes"])))
    rows.append("")
    rows.append("Rules: RSS date != original publication time; repost != independent confirmation.")
    rows.append("Compare source official facts + original post timestamps + price/flow before any forecast review.")
    rows.append("")
    return "\n".join(rows)
