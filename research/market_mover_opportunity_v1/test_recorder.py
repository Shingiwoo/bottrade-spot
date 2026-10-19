"""Isolated causal/anti-hindsight contract tests. No live orders or network."""
import json
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from research.market_mover_opportunity_v1 import recorder as j

T0 = int(datetime(2026,10,19,5,40,tzinfo=j.WIB).timestamp()*1000)


def market(t, symbols=("ALTUSDT","OSMOUSDT")):
    rows=[]
    for i,s in enumerate(symbols,1):
        rows.append({"symbol":s,"price":0.01+i*.001,"event_time_ms":t-500,
                     "change_1h_pct":2+i,"change_4h_pct":3+i,
                     "change_24h_pct":5+i,"quote_volume_24h":250000,
                     "quote_volume_4h":45000})
    return {"market_movers":{"model":"SPOT_V4_WEB_MARKET_MOVER_STREAM_V1",
        "source":"BINANCE_SPOT_ALL_MARKET_ROLLING_WS",
        "freshness":{"ready":True,"stale":False,"max_event_age_ms":500},
        "windows":{w:{"stale":False,"gainers":rows,"losers":rows} for w in j.WINDOWS}}}


def regime(t):
    return {"model":"SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW",
            "as_of_ms":t-100,
            "ui":{"can_buy":False},
            "market_regime":{"state":"BTC_LED_RECOVERY","confidence":"PARTIAL",
                "btc":{"price_usdt":82000,"as_of_ms":t-100000},
                "btc_15m_change_pct":0.2,"btc_1h_change_pct":0.4,
                "btc_shock":False}}


def macro_fixture(folder, generated_ms, activated_ms, *, valid_start=None):
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"baselines").mkdir(exist_ok=True)
    f=folder/"baselines/v1.json"
    doc={"baseline_id":"MAC-v1","generated_at":j.iso(generated_ms),
        "valid_from":j.iso(valid_start or T0-3600000),
        "valid_until":j.iso(T0+604800000),"macro_confidence":"LOW",
        "weekly_regime":["RECOVERY_UNCONFIRMED","MACRO_SOURCES_PARTIAL"],
        "btc_path":{"bull_switch":82940,"bear_switch":80684},
        "major_support":[80684],"major_resistance":[82940]}
    f.write_text(json.dumps(doc))
    (folder/"macro_baseline_active.json").write_text(json.dumps({
       "schema":"SPOT_V4_MACRO_BASELINE_ACTIVE_POINTER_V1",
       "activated_at":j.iso(activated_ms),"baseline_id":"MAC-v1",
       "baseline_path":str(f)}))
    return f


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dbase=Path(self.tmp.name)/"samples.sqlite"
        self.db=j.db_open(self.dbase)

    def tearDown(self):
        self.db.close()

    def test_stale_market_fails_closed(self):
        m=market(T0)
        m["market_movers"]["freshness"]["stale"]=True
        with self.assertRaisesRegex(ValueError,"STALE"):
            j.validated_market(m,T0)

    def test_invalid_price_or_old_tick_not_ranked(self):
        m=market(T0)
        rows=m["market_movers"]["windows"]["1h"]["gainers"]
        rows[0]["event_time_ms"]=T0-50000
        rows[1]["price"]=-1
        with self.assertRaisesRegex(ValueError,"NO_VALID_MARKET_MOVER_ROWS"):
            j.validated_market(m,T0)

    def test_macro_valid_from_does_not_backdate_publication(self):
        m=Path(self.tmp.name)/"macro"
        macro_fixture(m,T0+3600000,T0+3660000)
        self.assertEqual(j.macro_packet(m,T0)["status"],"UNAVAILABLE")
        self.assertEqual(j.macro_packet(m,T0+3700000)["status"],"AS_OF_AVAILABLE")

    def test_weekly_generated_before_but_activated_later_is_unavailable(self):
        m=Path(self.tmp.name)/"macro"
        macro_fixture(m,T0-3600000,T0+1500000)
        self.assertEqual(j.macro_packet(m,T0)["status"],"UNAVAILABLE")
        self.assertEqual(j.macro_packet(m,T0+3600000)["status"],"AS_OF_AVAILABLE")

    def test_user_thesis_cannot_be_registered_retroactively(self):
        p=Path(self.tmp.name)/"user_macro.json"
        p.write_text(json.dumps({"schema":"USER_BTC_MACRO_THESIS_R1",
            "registered_at":j.iso(T0+100000),"analysis_reported_at":j.iso(T0-900000),
            "bias":"MIXED_DEFENSIVE"}))
        self.assertEqual(j.user_thesis_packet(p,T0)["status"],"UNAVAILABLE")
        self.assertEqual(j.user_thesis_packet(p,T0+110000)["status"],"AS_OF_AVAILABLE")

    def test_regime_reads_only_shadow_and_recent_context(self):
        self.assertEqual(j.btc_context(regime(T0),T0)["status"],"FRESH")
        old=regime(T0)
        old["as_of_ms"]=T0-500000
        self.assertEqual(j.btc_context(old,T0)["status"],"UNAVAILABLE")

    def test_capture_immutable_dedup_and_rank_history(self):
        observed=j.observe(self.db,market=market(T0),
             regime=j.btc_context(regime(T0),T0),
             weekly={"status":"UNAVAILABLE"},
             thesis={"status":"UNAVAILABLE"},
             quote_prices={"ALTUSDT":.011,"OSMOUSDT":.012,"BTCUSDT":82000},
             captured_ms=T0)
        self.assertEqual(observed["ranking_rows"],12)
        self.assertEqual(observed["status"],"CAPTURED")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM discoveries").fetchone()[0],12)
        self.assertEqual(j.observe(self.db,market=market(T0),
             regime=j.btc_context(regime(T0),T0),weekly={},thesis={},
             quote_prices={"BTCUSDT":82000},captured_ms=T0)["status"],"DUPLICATE_MINUTE")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM captures").fetchone()[0],1)

    def test_forward_label_not_created_early(self):
        self.db.execute("""INSERT INTO captures(bucket_ms,captured_ms,captured_utc,local_hour,
               local_day,source,btc_json,macro_json,user_thesis_json,recorded_at_ms)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",(T0,T0,j.iso(T0),5,"2026-10-19","FIX",json.dumps({"regime":"MIXED_RANGE"}),
                                                json.dumps({"status":"UNAVAILABLE"}),json.dumps({"status":"UNAVAILABLE"}),T0))
        self.db.execute("""INSERT INTO discoveries(first_capture_id,symbol,window,side,local_day,
                 first_at_ms,first_price,first_rank,bootstrap_censored)
                 VALUES(?,?,?,?,?,?,?,?,?)""",(1,"ALTUSDT","4h","gainers","2026-10-19",T0,.01,1,0))
        self.db.commit()
        self.assertEqual(j.mature(self.db,T0+10*60000),(0,0))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM outcomes").fetchone()[0],0)

    def test_incomplete_tick_coverage_censored_not_success(self):
        self.db.execute("""INSERT INTO captures(bucket_ms,captured_ms,captured_utc,local_hour,
               local_day,source,btc_json,macro_json,user_thesis_json,recorded_at_ms)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",(T0,T0,j.iso(T0),5,"2026-10-19","FIX",json.dumps({"regime":"BTC_LED_RECOVERY"}),
                                                json.dumps({"status":"UNAVAILABLE"}),json.dumps({"status":"UNAVAILABLE"}),T0))
        self.db.execute("""INSERT INTO discoveries(first_capture_id,symbol,window,side,local_day,
                first_at_ms,first_price,first_rank,bootstrap_censored)
                VALUES(?,?,?,?,?,?,?,?,?)""",(1,"ALTUSDT","4h","gainers","2026-10-19",T0,.01,1,0))
        self.db.execute("""INSERT INTO ticks(capture_id,symbol,observed_ms,price,source)
               VALUES(?,?,?,?,?)""",(1,"ALTUSDT",T0+60*60000,.012,"TEST"))
        self.db.commit()
        good,bad=j.mature(self.db,T0+61*60000)
        self.assertEqual(good,0)
        self.assertEqual(bad,3) # 15/30 missing at horizon, 60 only one tick
        self.assertEqual(self.db.execute("SELECT outcome_status FROM outcomes WHERE horizon_min=60").fetchone()[0],"CENSORED_INCOMPLETE")
        self.assertIsNone(j.hourly_report(self.db)["recommended_hour"])

    def test_hour_confidence_requires_multiday_sample(self):
        report=j.hourly_report(self.db)
        self.assertEqual(report["sample_requirement"]["min_distinct_days"],5)
        self.assertIsNone(report["recommended_hour"])
        self.assertFalse(report["can_buy"])


    def test_pre_gainer_and_post_expansion_have_distinct_stages(self):
        btc={"status":"FRESH","regime":"MIXED_RANGE",
             "btc_1h_pct":.25,"btc_shock":False}
        base={"symbol":"OSMOUSDT","side":"gainers","window":"4h",
              "change_1h_pct":2.0,"change_4h_pct":3.2,"change_24h_pct":4.5,
              "quote_volume_24h":2_000_000,"quote_volume_4h":330_000}
        early=j.classify_candidate(base,btc)
        self.assertEqual(early["stage"],"PRE_GAINER_OR_EARLY_ROTATION_WATCH")
        self.assertFalse(early["can_buy"])
        late=j.classify_candidate({**base,"change_4h_pct":31.0},btc)
        self.assertEqual(late["stage"],"POST_EXPANSION_ANTI_CHASE")
        self.assertLess(late["discovery_score"],early["discovery_score"])

    def test_btc_shock_reduces_ranking_but_never_emits_buy(self):
        row={"symbol":"SENTUSDT","side":"gainers","window":"24h",
              "change_1h_pct":2.0,"change_4h_pct":4.0,"change_24h_pct":5.0,
              "quote_volume_24h":2_000_000,"quote_volume_4h":330_000}
        regular=j.classify_candidate(row,{"status":"FRESH","btc_1h_pct":.2})
        shock=j.classify_candidate(row,{"status":"FRESH","btc_1h_pct":-.8,"btc_shock":True})
        self.assertIn("BTC_SHOCK_WAIT",shock["flags"])
        self.assertFalse(shock["can_buy"])
        self.assertLess(shock["discovery_score"],regular["discovery_score"])

    def test_current_candidate_report_readonly_and_no_default_buys(self):
        j.observe(self.db,market=market(T0),regime=j.btc_context(regime(T0),T0),
                  weekly={"status":"UNAVAILABLE"},thesis={"status":"UNAVAILABLE"},
                  quote_prices={"ALTUSDT":.011,"OSMOUSDT":.012,"BTCUSDT":82000},
                  captured_ms=T0)
        report=j.current_candidates(self.db,window="4h")
        self.assertEqual(report["status"],"RESEARCH_SHADOW")
        self.assertEqual(len(report["candidates"]),2)
        self.assertTrue(all(x["can_buy"] is False for x in report["candidates"]))
        self.assertIsNone(report["weekly_macro_id"])
        self.assertEqual(report["btc_regime"],"BTC_LED_RECOVERY")

    def test_no_trading_authority_in_module(self):
        path=Path(j.__file__)
        source=path.read_text()
        for banned in ("create_order(","cancel_order(","set_leverage(","submit_order(","/api/v3/order",
                       "paper_mutation = True","ready_mutation = True"):
            self.assertNotIn(banned,source)


if __name__ == "__main__":
    unittest.main()
