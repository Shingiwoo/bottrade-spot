import io
from datetime import datetime,timezone,timedelta
import unittest

from screener_v33.spot_v4.public_social_source_radar_v1 import (
    SOURCES,build_snapshot,classify_stance,fetch_rss,group_stories,normalized_claim,topics_of,
)
NOW=datetime(2026,10,13,4,30,tzinfo=timezone.utc)
TS="2026-10-13T03:00:00Z"

def entry(title="Oil prices rise as tanker struck in Hormuz",
          handle="@FirstSquawk",when=TS):
    return dict(source_account=handle,source_role="GLOBAL_SQUAWK",
                source_identity="SEARCH_QUERY_MATCH_UNVERIFIED",source_access_mode="SEARCH_INDEX",
                discovery_url="https://news.google.com/rss/articles/FIXTURE",
                original_post_url=None,original_published_at_utc=None,
                indexed_at_utc=when,text_excerpt=title,
                verification_status="TIMESTAMP_UNVERIFIED",relationship_to_hotelier="UNVERIFIED",
                is_truncated=False)

def verified(title,published):
    x=entry(title,handle="@hoteliercrypto")
    x.update(source_access_mode="PRIMARY_X",original_published_at_utc=published,
             original_post_url="https://x.com/hoteliercrypto/status/1234567",
             verifier_reference="operator:independent-primary-check",
             verification_status="VERIFIED_PRIMARY")
    return x

class RadarTests(unittest.TestCase):
    def test_watchlist(self):
        self.assertEqual(len(SOURCES),6)
        self.assertEqual(SOURCES[0][0],"@hoteliercrypto")
    def test_rss_pubdate_never_primary(self):
        response=b"""<rss><channel><item><title>Bitcoin CPI naik Core CPI naik - X</title>
        <link>https://news.google.com/rss/articles/CARD</link>
        <pubDate>Mon, 12 Oct 2026 12:11:42 GMT</pubDate>
        </item></channel></rss>"""
        class FakeResponse:
            def __enter__(self):return io.BytesIO(response)
            def __exit__(self,*a):pass
        rows,h=fetch_rss("@hoteliercrypto",now=NOW,opener=lambda *a,**k:FakeResponse())
        self.assertEqual(h["status"],"INDEX_DISCOVERY_ONLY")
        self.assertEqual(len(rows),1)
        self.assertIsNone(rows[0]["original_published_at_utc"])
        self.assertIsNone(rows[0]["original_post_url"])
        self.assertEqual(rows[0]["verification_status"],"TIMESTAMP_UNVERIFIED")
    def test_future_index_excluded(self):
        d=build_snapshot([entry(when="2026-10-15T00:00:00Z")],[],now=NOW)
        self.assertEqual(d["claim_count"],0)
    def test_future_original_excluded(self):
        d=build_snapshot([verified("BTC bullish","2026-10-14T00:00:00Z")],[],now=NOW)
        self.assertEqual(d["claim_count"],0)
    def test_snippet_direction_not_inferred(self):
        self.assertEqual(classify_stance(entry("BTC bearish")),"UNCLASSIFIED")
    def test_primary_claim_without_operator_reference_downgraded(self):
        x=verified("BTC bullish","2026-10-12T01:00:00Z")
        x.pop("verifier_reference")
        d=build_snapshot([x],[],now=NOW)
        self.assertEqual(d["verified_primary_count"],0)
        self.assertEqual(d["claims"][0]["verification_status"],"UNVERIFIED_PUBLIC_CLAIM")
    def test_verified_view_change(self):
        d=build_snapshot([verified("BTC bullish toward resistance","2026-10-12T01:00:00Z"),
                          verified("BTC bearish below support","2026-10-13T02:00:00Z")],[],now=NOW)
        self.assertEqual(len(d["verified_view_changes"]),1)
        self.assertEqual(d["verified_view_changes"][0]["new_stance"],"BEARISH")
    def test_duplicate_headlines_not_independent_official_confirmation(self):
        a=normalized_claim(entry("Iran oil tanker struck in Strait of Hormuz"))
        b=normalized_claim(entry("Iran oil tanker struck in Strait of Hormuz",handle="@DeItaone"))
        stories=group_stories([a,b])
        self.assertEqual(len(stories),1)
        self.assertEqual(stories[0]["distinct_account_count"],2)
        self.assertFalse(stories[0]["corroborated_officially"])
    def test_second_run_new_angle_not_verified_view(self):
        old=build_snapshot([entry("Iran oil tanker struck in Hormuz")],[],now=NOW)
        newer=entry("Treasury Fed rate decision could reshape outlook")
        new=build_snapshot([entry("Iran oil tanker struck in Hormuz"),newer],[],previous=old,now=NOW+timedelta(hours=1))
        self.assertEqual(new["new_claim_count"],1)
        self.assertTrue(new["angle_changes_unverified"])
        self.assertFalse(new["verified_view_changes"])
    def test_feed_failure_is_unavailable(self):
        def bad(*a,**k):raise OSError("blocked")
        rows,h=fetch_rss("@Rajatsoni",now=NOW,opener=bad)
        self.assertEqual(rows,[])
        self.assertEqual(h["status"],"UNAVAILABLE")
        self.assertEqual(h["error"],"OSError")
    def test_broad_topics(self):
        self.assertIn("REAL_ECONOMY",topics_of("housing consumer retail sales"))
        self.assertIn("EQUITY_AI",topics_of("Nvidia data center stock market"))
        self.assertIn("CREDIT_LIQUIDITY",topics_of("government debt and M2 liquidity"))
    def test_no_trading_authority(self):
        d=build_snapshot([entry()],[],now=NOW)
        self.assertEqual(d["decision_authority"],"NONE")
        self.assertEqual(d["execution_effect"],"NONE")
        self.assertEqual(d["ready_effect"],"NONE")
    def test_empty_source_health(self):
        h=[{"account":"@Rajatsoni","status":"UNAVAILABLE"}]
        self.assertEqual(build_snapshot([],h,now=NOW)["source_health"],h)

if __name__=="__main__":unittest.main()
