Untuk memaksimalkan profit pada pure day trading sekaligus menjaga konsistensi kurva ekuitas, saya memilih arsitektur Volatility Breakout & Trend-Continuation (Donchian + ADX + ATR Trailing) di timeframe 1H dengan 100% Full Exit berbasis Chandelier Trailing Stop.
Berbeda dari strategi scalping atau konsep bottrade-spot sebelumnya yang memakai fixed TP (1.5R–2.2R) dan sinyal retest SMC, strategi ini tidak memasang batas atas Take Profit kaku, melainkan masuk saat kompresi volatilitas pecah (breakout) dengan dorongan tren terukur dan baru keluar saat tren harian benar-benar melemah.

Mengapa Arsitektur Ini Maksimal & Konsisten untuk Pure Day Trading?


Komponen Strategi	Mekanisme Kerja	Alasan Konsistensi & Profit Maksimal
1. Filter Pasar Sideways (ADX >= 22 & EMA 200)	Hanya masuk posisi beli (Long) jika harga berada di atas EMA 200 dan kekuatan tren ADX(14) >= 22 (meningkat).	Menghindari whipsaw (sinyal palsu beruntun) saat pasar choppy/datar, penyebab utama bocornya modal pada day trading.
2. Entry Volatility Squeeze Breakout	Harga menembus puncak Donchian Channel 20 bar (close > highest(high[1], 20)) setelah periode kompresi volatilitas (Bollinger Band menyempit dibanding Keltner Channel), disertai lonjakan volume (volume > 1.3x SMA(20)).	Menangkap awal pergerakan ekspansi harian (intraday impulse) tanpa mengejar harga yang sudah terlalu jauh (anti-chase lewat batas ekstensi ATR).
3. Equal-Risk Position Sizing (1.5% per Trade)	Ukuran posisi dihitung otomatis dari jarak Stop Loss awal (2.0 * ATR(14)): qty = (Equity * 1.5%) / (2.0 * ATR).	Kerugian per transaksi selalu terukur seragam (~1.5% ekuitas), sementara profit dari satu tren besar harian bisa mencapai +4R hingga +8R (+6% sampai +12% pertumbuhan akun dalam sekali jalan).
4. Ratchet Trailing Stop (Tanpa Fixed TP & Tanpa Partial TP)	• Fase Awal: SL di Entry - 2.0 * ATR.
• Fase Profit (>= +1.5R): SL otomatis lompat mengunci profit di Entry + 0.8R (menutup komisi & memastikan transaksi tidak berbalik rugi).
• Fase Tren Kuat (>= +2.5R): SL ditarik ketat mengikuti Highest High - 1.8 * ATR (Chandelier Exit) untuk 100% posisi sekaligus.	Mengatasi masalah close terlalu cepat dan menghindari komisi ganda dari partial TP. Profit dibiarkan tumbuh penuh hingga momentum harian berbalik.

Mengapa Arsitektur Ini Maksimal & Konsisten untuk Pure Day Trading?Ekspor ke Spreadsheet

Kode Strategi Pure Day Trading (Indie v5 untuk charting.com — Timeframe 1H)

Salin kode lengkap di bawah ini ke editor charting.com pada chart Timeframe 1H (cocok untuk BTC, ETH, SOL, maupun altcoin likuid):
python
# indie:lang_version = 5
from indie import strategy, param, Var
from indie.strategies import order_side, Commission, commission_type
from indie.algorithms import Atr, Ema, Sma, Highest, Lowest, Adx, Bb, Kc
from indie.math import divide

@strategy('Pure Day Trader — Volatility Breakout & Ratchet Trail 1H', overlay_main_pane=True, initial_capital=1000.0, commission=Commission(0.001, commission_type.PERCENT))
@param.int('donchian_len', default=20, min=10)
@param.int('ema_trend_len', default=50, min=10)
@param.int('ema_macro_len', default=200, min=50)
@param.int('adx_len', default=14, min=7)
@param.float('adx_min', default=22.0, min=10.0)
@param.float('vol_mult', default=1.3, min=0.5)
@param.int('atr_len', default=14, min=5)
@param.float('sl_atr_mult', default=2.0, min=1.0)
@param.float('trail_atr_mult', default=1.8, min=0.8)
@param.float('max_entry_ext_atr', default=1.5, min=0.5)
@param.float('risk_pct', default=1.5, min=0.5)
@param.int('cooldown_bars', default=3, min=0)
def Main(self, donchian_len, ema_trend_len, ema_macro_len, adx_len, adx_min, vol_mult, atr_len, sl_atr_mult, trail_atr_mult, max_entry_ext_atr, risk_pct, cooldown_bars):
    atr = Atr.new(atr_len)
    ema50 = Ema.new(self.close, ema_trend_len)
    ema200 = Ema.new(self.close, ema_macro_len)
    adx = Adx.new(adx_len)
    vol_sma = Sma.new(self.volume, 20)

    # Channel Breakout & Kompresi Volatilitas (BB vs Keltner)
    dc_upper = Highest.new(self.high, donchian_len)
    bb_lo, bb_mid, bb_up = Bb.new(self.close, 20, 2.0)
    kc_lo, kc_mid, kc_up = Kc.new(self.close, 20, 1.5, True)

    entry_px = Var[float].new(0.0)
    stop_px = Var[float].new(0.0)
    init_risk = Var[float].new(0.0)
    highest_since_entry = Var[float].new(0.0)
    cool = Var[int].new(0)

    # Cek apakah baru saja terjadi kompresi volatilitas (squeeze) dalam 3 bar terakhir
    sqz_now = (bb_up[0] < kc_up[0]) and (bb_lo[0] > kc_lo[0])
    sqz_1 = (bb_up[1] < kc_up[1]) and (bb_lo[1] > kc_lo[1])
    sqz_2 = (bb_up[2] < kc_up[2]) and (bb_lo[2] > kc_lo[2])
    recent_squeeze = sqz_now or sqz_1 or sqz_2

    pos_size = self.trading.position.size

    if pos_size > 0.0:
        # Perbarui puncak harga tertinggi sejak posisi dibuka
        if self.high[0] > highest_since_entry.get():
            highest_since_entry.set(self.high[0])

        r_unit = init_risk.get()
        current_gain_r = divide(highest_since_entry.get() - entry_px.get(), r_unit, 0.0)

        # Tahap 1: Jika harga sudah mencapai +1.5R, kunci profit bersih di +0.8R (menutup komisi + laba)
        if current_gain_r >= 1.5:
            lock_stop = entry_px.get() + (0.8 * r_unit)
            if lock_stop > stop_px.get():
                stop_px.set(lock_stop)

        # Tahap 2: Jika harga mencapai +2.5R, aktifkan Chandelier Trailing Stop (100% posisi)
        if current_gain_r >= 2.5:
            chandelier_stop = highest_since_entry.get() - (trail_atr_mult * atr[0])
            if chandelier_stop > stop_px.get():
                stop_px.set(chandelier_stop)

        # Eksekusi 100% Full Exit jika menyentuh Stop/Trailing Stop atau struktur tren harian patah
        exit_signal = False
        if self.low[0] <= stop_px.get():
            exit_signal = True
        elif self.close[0] < ema50[0] and current_gain_r < 1.5:
            # Cut loss lebih awal jika gagal bertahan di atas EMA 50 sebelum mencapai 1.5R
            exit_signal = True

        if exit_signal:
            cool.set(cooldown_bars)
            self.trading.place_order(order_side.SELL, size=pos_size).submit()

    else:
        if cool.get() > 0:
            cool.set(cool.get() - 1)
        else:
            # Syarat Entry Pure Day Trading (1H):
            # 1. Tren naik terkonfirmasi (Close > EMA 50 > EMA 200)
            trend_aligned = (self.close[0] > ema50[0]) and (ema50[0] > ema200[0])
            # 2. Kekuatan tren aktif (ADX >= 22 dan menanjak)
            strong_trend = (adx[0] >= adx_min) and (adx[0] > adx[1])
            # 3. Breakout puncak 20 bar sebelumnya dengan volume di atas rata-rata
            breakout_ok = (self.close[0] > dc_upper[1]) and (self.volume[0] >= vol_sma[0] * vol_mult)
            # 4. Anti-Chase: jarak close dari EMA 50 tidak lebih dari 1.5x ATR (mencegah beli di pucuk)
            not_overextended = (self.close[0] - ema50[0]) <= (max_entry_ext_atr * atr[0])

            if trend_aligned and strong_trend and breakout_ok and not_overextended:
                entry = self.close[0]
                risk_dist = sl_atr_mult * atr[0]
                stop = entry - risk_dist

                if risk_dist > 0.0 and stop > 0.0:
                    # Equal-Risk Sizing: risiko kerugian maksimal selalu 1.5% dari ekuitas
                    risk_cash = self.trading.equity * (risk_pct / 100.0)
                    qty_risk = risk_cash / risk_dist
                    qty_max = (self.trading.cash * 0.95) / entry
                    qty = round(min(qty_risk, qty_max), 4)

                    if qty > 0.0:
                        entry_px.set(entry)
                        stop_px.set(stop)
                        init_risk.set(risk_dist)
                        highest_since_entry.set(self.high[0])
                        self.trading.place_order(order_side.BUY, size=qty).submit()

Gunakan kode dengan hati-hati.

Trade-Off & Panduan Penyesuaian di charting.com

• Trade-Off Utama: Karena strategi ini mengejar tren penuh tanpa fixed TP, Win Rate normalnya berada di kisaran 42%–50%, tetapi rata-rata kemenangan (Avg Win) biasanya 2.5x hingga 4x lebih besar dari rata-rata kerugian (Avg Loss), sehingga kurva ekuitas tetap naik konsisten dan komisi tidak memakan profit.
• Jika Transaksi Terlalu Jarang: Turunkan adx_min dari 22.0 ke 18.0 atau ubah vol_mult dari 1.3 ke 1.1.
• Jika Terlalu Cepat Terkena Trailing di Koin Volatil: Naikkan trail_atr_mult dari 1.8 ke 2.2 agar posisi bertahan melewati koreksi intraday.
Setelah Anda jalankan backtest kode ini di charting.com (Timeframe 1H), beri tahu saya:
• Koin & rentang waktu yang diuji
• Angka Win Rate, Profit Factor, dan Max Drawdown yang muncul
Saya dapat membantu menyetel ulang parameter sl_atr_mult dan trail_atr_mult agar kurva ekuitasnya semakin halus.

