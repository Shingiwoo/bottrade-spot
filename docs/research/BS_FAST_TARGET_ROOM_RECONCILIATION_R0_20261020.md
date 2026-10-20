# BS FAST Target/Room R0 — 20 Oktober 2026

Status RESEARCH_ONLY, branch terpisah. Owner tetap Target/Exit dan Qualification BS yang sudah ada. Tidak ada perubahan canonical READY/TP/SL/PAPER/Telegram/BE, live trading, timer, atau deploy.

## Masalah dan keputusan

Audit asli GTC 16 Oktober membuktikan formula canonical TP1 MAX_4PCT_OR_2R_THEN_TICK_CEIL masih dipakai. Ini adalah floor untuk membangun TARGET, bukan berarti 4% jarak resistance menjadi blocker READY. Room evidence berstatus RESEARCH_ANNOTATION dan used_for_decision=false. Source Phase7 main masih menyetel causal_evidence=None dan evidence_used=False; jadwal target diturunkan dari entry+SL, bukan peta resistance.

Pengguna menghendaki TP1/TP2 berbasis lane/struktur riil, termasuk TP1 di bawah +4% apabila sesuai struktur; hal tersebut belum dibuktikan telah dipromosikan. Perubahan canonical memerlukan kontrak versi baru dan holdout. Tidak boleh diam-diam menghapus floor atau mengubah immutable plan lama.

## Original four-coin exact READY T0

Data berasal dari SentinelX VPS original canonical ready_feed.json, bukan hasil candle masa depan. Fixture menyertakan exact signal_id, opportunity_id, generation_id, plan_hash, quote observed_at dan resistance available_at. Outcome tidak masuk input evaluator.

| Coin | Entry reference | Ask at READY | SL | Original TP1 | Nearest active resistance |
| --- | ---: | ---: | ---: | ---: | --- |
| GMX | 8.22 | 8.28 | 8.15004 | 8.55 | 15M 8.32103-8.34542 |
| GTC | 0.19712 | 0.20192 | 0.19483469 | 0.20501 | 5M 0.2019094-0.2033992 |
| AMP | 0.000673 | 0.000675 | 0.000655 | 0.000709 | 5M 0.000676034-0.000677276 |
| EDU | 0.0754 | 0.0754 | 0.0743 | 0.0785 | absent; UNKNOWN, not CLEAR |

GTC: latest 15M high LH vs 5M HH/HL, quote sudah menyentuh batas bawah resistance; entry reference 0.19712 sekitar 2.44% lebih rendah daripada ask 0.20192 saat READY. TP1 0.20501 berada melewati zona resistance. Usulan 0.20354 berada sedikit di atas zona upper 0.2033992, sehingga bukan TP yang bisa disahkan tanpa pembuktian price path. GMX TP1-first walau ada resistance dekat; hard-block setiap barrier pasti berisiko membuang positive control. Tidak boleh memakai tiga kegagalan untuk mem-fit filter hasil.

## Patch R0 yang dibuat

Read-only comparator di research/bs_fast_target_room_reconciliation_r0.py membandingkan original target, entry reference, quote dan zona as-of. Ada validasi timestamp dan exact identity; hilangnya zona adalah UNKNOWN, bukan PASS. R0 tidak menghasilkan BUY/WAIT, level TP baru, SL baru, atau READY dan tidak memakai hasil TP1/SL sebagai input.

Perhatikan bahwa room_to_lower berdasarkan ask dan room_to_upper adalah dua angka berbeda; nearest_resistance_room_pct kanonis tidak diasumsikan sama dengan lower-bound room.

## Belum boleh dilakukan

- Mengganti formula pada core Phase7, TP1 default, min 2R, expiry, executor, atau canonically aktif.
- Memaksa hard 4% room blocker atau selalu WAIT bila TP melampaui nearest resistance.
- Menyatakan GTC/AMP/EDU telah diselamatkan tanpa replay hit ordering.

## Sesi lanjutan yang diperlukan

1. Baca semua source/authenticated resistance aktif dan event 1H/15M/5M pada setiap exact READY, tidak nearest saja; sertakan scenario breakout acceptance vs rejection.
2. Rekonstruksi eksekusi 1M dari READY (entry reference vs real fill/ask, fees/slippage) untuk original dan alternatif; TP1-first vs SL-first tanpa lookahead.
3. Uji candidate target dinamis per lane dengan minimum viable net RR/room yang diputuskan dan dibakukan dahulu, bukan memaksa 4%; scoring positive+negative+non-READY, holdout unseen.
4. Bila terbukti, ajukan promotion Target/Exit + qualification dengan atomic version, docs dan rollback. Dokumentasi canonical lama tetap baseline historis sampai cutover.

Binance official Spot REST Market and Filters: use closed klines, quote timestamp and PRICE_FILTER.tickSize for executable plans; no manual tick-size assumptions.

CHANGE_ID BS_FAST_TARGET_ROOM_RECONCILIATION_R0_20261020
CANONICAL_BEHAVIOR_CHANGE NO
READY_MUTATION NO
TARGET_MUTATION NO
SL_MUTATION NO
PAPER_MUTATION NO
BE_MUTATION NO
LIVE_ORDER_CHANGE NO
DEPLOY NO
TIMER_CHANGE NO

## QA receipt (VPS SentinelX, source persis dari GitHub)

- Sebelum commit: ephemeral four-coin source smoke **PASS 4/4**.
- Setelah commit: fetch ulang 3 blob Git pada code SHA 48844a642e3b1a22f6018f43054c5e9df2a6d20d; run isolated Python stdlib unittest on SentinelX VPS **10 PASS / 0 FAIL**.
- Tests: original TP1 source/provenance, GTC ask in resistance and 15M LH/5M HH-HL, AMP near zone, GMX positive control unchanged, EDU missing zone unknown, future quote/zone, identity, invalid stop, inverted zone.
- Tidak ada comprehensive multi-owner regression, replay Binance 1M / filled trade / holdout, atau production promotion. Tidak ada klaim statistik perbaikan SL-first.
- Subsequent documentation-only commit tidak mengubah test code atau frozen JSON fixture.
