# W43 NAHB M9E → M2 official actual source repair (20 October 2026)

## Actual state

On Tuesday 20 Oct 04:59 WIB, original `bottrade-spot` M1 W43 already had a frozen NAHB forecast 30–33, but there was no M2 NAHB actual because `macro_event_dispatcher_v1._approved_m2_adapter` omitted the scheduled NAHB event. Source official at [NAHB](https://www.nahb.org/news-and-economics/press-releases/2026/10/builder-sentiment-falls-on-rising-rates), publication 2026-10-19, NAHB HMI 29 (previous 32). Operator verified NAHB HTTPS response 200 on the original BS VPS and published one immutable M2 official event state through original `build_event_state + publish_event_state`. A SHA256 field was added by the operator wrapper to match the stricter read-only Web presentation. API `/api/v3/macro-roadmap` returned **1/6 verified official actual** and unchanged M1 W43.

Original baseline consensus field was `null`, although its frozen *presentation forecast* kept dated consensus reference 31. Original M2 `surprise_class=UNAVAILABLE` remains correct because no exact verified consensus-as-of was in the baseline. Forecast range is **missed** since 29 is below 30, but **M7 reforecast must not be invented** without M3 reaction evidence.

## Code repair

R0 M9E source-only adds event-id/NAHB-domain allowlist entry and bounded exact-date NAHB October 2026 official-page adapter. Strict URL/host, 2026-10-19 published date, month/NAHB HMI phrasing, release-time check, no pre-release network. M2 builder/publisher and other adapters stay unchanged; no change to trade or M1.

### Remaining work

Original six-hour M2 job expiry may already have passed for Monday NAHB by the time this fix is merged and deployed. This code fix **does not imply running a missed historical job**. A separately approved controlled source deployment is needed to replace currently deployed M9E module and exercise natural automation. Existing W43 NAHB M2 actual is already present through a verified, audited operator action. Future monthly NAHB dates need separately researched official release identity rather than guessing release URL/time from this one-off W43 adapter.
