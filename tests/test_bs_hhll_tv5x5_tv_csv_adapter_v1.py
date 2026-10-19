from __future__ import annotations

from datetime import datetime, timezone, timedelta
import copy
import unittest
from research.bs_hhll_tv5x5_tv_csv_adapter_v1 import adapt_tradingview_chart_csv
from research.bs_hhll_tv5x5_external_parity_v1 import audit_external_pine_labels

START = datetime(2026,10,15,9,0,tzinfo=timezone.utc)
STAMP = lambda dt: str(int(dt.timestamp()*1000))
M={
    "symbol":"GMXUSDT","generation_id":"generation-X","timeframe":"15m",
    "decision_cutoff":"2026-10-15T12:42:59Z",
    "price_tick":"0.01","source_ohlcv_sha256":"a"*64,
    "tv_script_sha256":"b"*64,
}
HEAD=["Time","BS_P0_EXPORT_HH","BS_P0_EXPORT_HL","BS_P0_EXPORT_LH",
      "BS_P0_EXPORT_LL","BS_P0_EXPORT_PIVOT_MS","BS_P0_EXPORT_AVAILABLE_MS"]
BASEROW=[
    "2026-10-15T10:29:59Z","", "8.22", "", "",
    STAMP(START),
    STAMP(START + timedelta(minutes=90)),
]
NEXTROW=[
    "2026-10-15T11:14:59Z", "8.88", "", "", "",
    STAMP(START+timedelta(minutes=45)),
    STAMP(START+timedelta(minutes=135)),
]

def csv_text(rows=None, header=HEAD):
    import csv,io
    out=io.StringIO()
    w=csv.writer(out)
    w.writerow(header)
    w.writerows(rows if rows is not None else [BASEROW,NEXTROW])
    return out.getvalue()

def convert(text=None, manifest=None, confirmed=True):
    return adapt_tradingview_chart_csv(
        csv_text=text if text is not None else csv_text(),
        manifest=manifest or M,operator_confirms_full_history=confirmed,
    )

class TradingViewCsvCaptureTests(unittest.TestCase):
    def test_expected_two_plot_events_and_clock(self):
        out=convert()
        self.assertEqual(out["csv_rows_read"],2)
        self.assertEqual([(x["label"],x["kind"],x["price"]) for x in out["labeled_events"]],
                         [("HL","LOW","8.22"),("HH","HIGH","8.88")])
        self.assertEqual(out["labeled_events"][0]["pivot_time"],START.isoformat())
        self.assertFalse(out["capture_verified_by_code"])
        self.assertEqual(out["labeled_events"][0]["available_at"],
                         (START+timedelta(minutes=90,milliseconds=-1)).isoformat())
        self.assertEqual(out["labeled_events"][0]["tv_raw_time_close"],
                         (START+timedelta(minutes=90)).isoformat())
    def test_operator_must_declare_complete_history(self):
        with self.assertRaisesRegex(ValueError,"COMPLETE_OPERATOR"):convert(confirmed=False)
    def test_integrates_external_parity_without_false_tv_certification(self):
        out=convert(text=csv_text([BASEROW]))
        bs={
            "model":"TV_HHLL_V6_5X5_CAUSAL_STATE_COMPARATOR",
            "decision_authority":"NONE","left":5,"right":5,"max_lookback":300,
            "decision_cutoff":M["decision_cutoff"],
            "points":[dict(out["labeled_events"][0],pivot_index=20,confirmed_index=25)],
        }
        check=audit_external_pine_labels(manifest=M,bs_comparator=bs,tv_export=out)
        self.assertEqual(check["status"],"PROVISIONAL_MATCH_ORIGIN_NOT_INDEPENDENTLY_VERIFIED")
        self.assertFalse(check["pass_claim_allowed"])
    def test_allows_indicator_prefixed_header(self):
        header=["Time"]+["HH & LL Scalper: "+x for x in HEAD[1:]]
        self.assertEqual(len(convert(csv_text(header=header))["labeled_events"]),2)
    def test_missing_column_fails(self):
        with self.assertRaisesRegex(ValueError,"MISSING_OR_AMBIGUOUS"):
            convert(csv_text(header=HEAD[:-1]))
    def test_duplicate_columns_rejected(self):
        with self.assertRaisesRegex(ValueError,"MISSING_OR_AMBIGUOUS"):
            convert(csv_text(header=HEAD+["HH & LL Scalper: "+HEAD[1]]))
    def test_missing_pivot_timestamp_fails(self):
        row=BASEROW[:];row[5]=""
        with self.assertRaisesRegex(ValueError,"MISSING_INDEPENDENT"):
            convert(csv_text([row]))
    def test_future_close_cannot_be_backfilled(self):
        row=BASEROW[:];row[6]=STAMP(START+timedelta(days=1))
        with self.assertRaisesRegex(ValueError,"CLOSE_BOUNDARY_MISMATCH"):
            convert(csv_text([row]))
    def test_equal_pivot_cannot_be_double_counted(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_TV_PIVOT"):
            convert(csv_text([BASEROW,BASEROW]))
    def test_millisecond_value_must_be_exact(self):
        row=BASEROW[:];row[5]=row[5]+".25"
        with self.assertRaisesRegex(ValueError,"INVALID_UNIX_MILLISECOND"):
            convert(csv_text([row]))
    def test_two_high_labels_same_bar_rejected(self):
        row=BASEROW[:];row[1]="8.55";row[3]="8.40"
        with self.assertRaisesRegex(ValueError,"CONFLICTING_TV_LABELS"):
            convert(csv_text([row]))
    def test_negative_price_rejected(self):
        row=BASEROW[:];row[2]="-8.22"
        with self.assertRaisesRegex(ValueError,"INVALID_PLOTTED_PIVOT_PRICE"):
            convert(csv_text([row]))
    def test_right_confirmation_too_early_rejected(self):
        row=BASEROW[:];row[6]=STAMP(START+timedelta(minutes=60))
        with self.assertRaisesRegex(ValueError,"CLOSE_BOUNDARY_MISMATCH"):
            convert(csv_text([row]))
    def test_out_of_order_event_times_rejected(self):
        with self.assertRaisesRegex(ValueError,"UNSORTED_TV_EVENT_EXPORT"):
            convert(csv_text([NEXTROW,BASEROW]))
    def test_empty_rows_fails(self):
        with self.assertRaisesRegex(ValueError,"EMPTY_TV_EXPORT"):
            convert(csv_text([]))
    def test_extra_unmapped_csv_row_rejected(self):
        text=csv_text([BASEROW+[",junk"]])
        with self.assertRaisesRegex(ValueError,"EXTRA_UNMAPPED"):
            convert(text)

    def test_current_chart_export_future_events_are_excluded_not_mixed(self):
        future = NEXTROW[:]
        when = START + timedelta(hours=8)
        future[0] = (when + timedelta(minutes=90)).isoformat()
        future[5] = STAMP(when)
        future[6] = STAMP(when + timedelta(minutes=90))
        out = convert(csv_text([BASEROW, NEXTROW, future]))
        self.assertEqual(out["csv_rows_read"], 3)
        self.assertEqual(len(out["labeled_events"]), 2)
        self.assertEqual(out["excluded_post_cutoff_event_count"], 1)
        self.assertEqual(out["pre_cutoff_event_count"], 2)
        self.assertTrue(out["historical_cutoff_filter_applied"])
        self.assertEqual(len(out["raw_tv_csv_sha256"]), 64)
    def test_only_future_events_does_not_establish_independent_parity(self):
        future = BASEROW[:]
        when = START + timedelta(days=1)
        future[5] = STAMP(when)
        future[6] = STAMP(when + timedelta(minutes=90))
        out = convert(csv_text([future]))
        self.assertEqual(out["excluded_post_cutoff_event_count"], 1)
        self.assertEqual(out["labeled_events"], [])
        bs = {
            "model":"TV_HHLL_V6_5X5_CAUSAL_STATE_COMPARATOR",
            "decision_authority":"NONE","left":5,"right":5,"max_lookback":300,
            "decision_cutoff":M["decision_cutoff"],"points":[],
        }
        verdict = audit_external_pine_labels(manifest=M,bs_comparator=bs,tv_export=out)
        self.assertEqual(verdict["status"],"INSUFFICIENT_COMPARABLE_EVENTS_FOR_PARITY")
        self.assertFalse(verdict["pass_claim_allowed"])
    def test_future_pivot_before_cutoff_but_confirmation_after_is_excluded(self):
        row = NEXTROW[:]
        when = START + timedelta(minutes=180)
        row[5] = STAMP(when)
        row[6] = STAMP(when + timedelta(minutes=90))
        out = convert(csv_text([BASEROW,row]))
        self.assertEqual(len(out["labeled_events"]),1)
        self.assertEqual(out["excluded_post_cutoff_event_count"],1)
    def test_bad_future_confirmation_is_not_silently_accepted(self):
        row = NEXTROW[:]
        row[5] = STAMP(START + timedelta(days=1))
        row[6] = STAMP(START + timedelta(days=1,minutes=20))
        with self.assertRaisesRegex(ValueError,"CLOSE_BOUNDARY_MISMATCH"):
            convert(csv_text([BASEROW,row]))
    def test_future_source_values_can_never_relabel_past_pivot(self):
        later = BASEROW[:]
        future = START + timedelta(days=1)
        later[5] = STAMP(future)
        later[6] = STAMP(future + timedelta(minutes=90))
        later[2] = "9999"
        out = convert(csv_text([BASEROW,later]))
        self.assertEqual(out["labeled_events"][0]["price"],"8.22")
        self.assertEqual(len(out["labeled_events"]),1)
    def test_malformed_future_price_fails_even_when_cutoff_excludes_event(self):
        future = NEXTROW[:]
        when = START + timedelta(days=1)
        future[5] = STAMP(when)
        future[6] = STAMP(when + timedelta(minutes=90))
        future[1] = "Infinity"
        with self.assertRaisesRegex(ValueError,"NONFINITE_TV_CSV_VALUE"):
            convert(csv_text([BASEROW,future]))
    def test_raw_csv_digest_tracks_entire_evidence_source(self):
        first=convert(csv_text([BASEROW]))
        second=convert(csv_text([BASEROW,NEXTROW]))
        self.assertNotEqual(first["raw_tv_csv_sha256"],second["raw_tv_csv_sha256"])

if __name__=="__main__":
    unittest.main()
