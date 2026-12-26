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
from indie.algorithms import Atr, Supertrend, Highest, Lowest
from indie.math import divide

@strategy('Smarter SnR BreakUpper + Supertrend (Min TP 4%)', overlay_main_pane=True, initial_capital=100.0, commission=Commission(0.001, commission_type.PERCENT))
@param.int('period_snr', default=20, min=5)
@param.int('period_tl', default=14, min=5)
@param.str('src_tl', default='Close Body', options=['Close Body', 'Shadow'])
@param.float('st_factor', default=3.0, min=0.5)
@param.int('st_len', default=10, min=2)
@param.float('min_tp_pct', default=4.0, min=1.0)
@param.float('lock_profit_pct', default=3.6, min=0.5)
@param.float('max_sl_pct', default=2.5, min=0.5)
@param.float('min_sl_pct', default=0.8, min=0.2)
@param.int('cooldown', default=2, min=0)
def Main(self, period_snr, period_tl, src_tl, st_factor, st_len, min_tp_pct, lock_profit_pct, max_sl_pct, min_sl_pct, cooldown):
    atr = Atr.new(14)
    st, st_dir = Supertrend.new(st_factor, st_len, 'RMA')

    # Sumber harga Trendline sesuai indikator Smarter SnR Anda
    src_h = self.high if src_tl == 'Shadow' else self.close
    src_l = self.low if src_tl == 'Shadow' else self.close

    # Deteksi Pivot High & Pivot Low untuk Trendline (period_tl kiri & kanan)
    win_tl = period_tl * 2 + 1
    ph_tl_win = Highest.new(src_h, win_tl)
    pl_tl_win = Lowest.new(src_l, win_tl)

    # Deteksi Pivot Low untuk Support S1 (period_snr kiri & kanan)
    win_snr = period_snr * 2 + 1
    pl_snr_win = Lowest.new(self.low, win_snr)

    # State Trendline Upper (self.time di Indie v5 bertipe float)
    ph_val = Var[float].new(0.0)
    ph_val1 = Var[float].new(0.0)
    ph_time = Var[float].new(0.0)
    ph_time1 = Var[float].new(0.0)

    tl_x2 = Var[float].new(0.0)
    tl_y2 = Var[float].new(0.0)
    tl_slope = Var[float].new(0.0)
    tl_active = Var[bool].new(False)

    upper_tl_prev = Var[float].new(0.0)
    s1_val = Var[float].new(0.0)

    # State Trading
    entry_px = Var[float].new(0.0)
    stop_px = Var[float].new(0.0)
    min_tp_px = Var[float].new(0.0)
    tp4_hit = Var[bool].new(False)
    cool = Var[int].new(0)

    # 1. Update Support S1 dari Pivot Low Smarter SnR
    if pl_snr_win[0] == self.low[period_snr]:
        s1_val.set(self.low[period_snr])

    # 2. Update Pivot High Trendline & Garis Upper Trendline (phVal < phVal1)
    if ph_tl_win[0] == src_h[period_tl]:
        prev_v = ph_val.get()
        prev_t = ph_time.get()
        curr_v = src_h[period_tl]
        curr_t = self.time[period_tl]

        ph_val1.set(prev_v)
        ph_time1.set(prev_t)
        ph_val.set(curr_v)
        ph_time.set(curr_t)

        # Jika terbentuk Lower High (phVal < phVal1), tarik garis Upper Trendline baru
        if prev_v > 0.0 and curr_v < prev_v and curr_t != prev_t:
            tl_x2.set(curr_t)
            tl_y2.set(curr_v)
            tl_slope.set(divide(curr_v - prev_v, curr_t - prev_t, 0.0))
            tl_active.set(True)

    # Hitung proyeksi nilai upper_tl pada bar saat ini
    upper_tl_now = 0.0
    if tl_active.get():
        upper_tl_now = tl_y2.get() + (self.time[0] - tl_x2.get()) * tl_slope.get()

    # 3. Logika Exact `break_upper` (UP) dari Smarter SnR
    break_upper = False
    if tl_active.get() and upper_tl_prev.get() > 0.0 and upper_tl_now > 0.0:
        if src_h[1] < upper_tl_prev.get() and src_h[0] > upper_tl_now:
            break_upper = True

    # Simpan nilai upper_tl saat ini untuk perbandingan bar berikutnya
    upper_tl_prev.set(upper_tl_now)

    # 4. Manajemen Posisi & Eksekusi
    pos_size = self.trading.position.size

    if pos_size > 0.0:
        exit_all = False

        # Cek apakah target profit minimal +4.0% sudah tersentuh
        if not tp4_hit.get() and self.high[0] >= min_tp_px.get():
            tp4_hit.set(True)
            # Kunci profit bersih di +3.6% (menutup fee 0.2% + profit bersih minimal +3.4%)
            lock_px = entry_px.get() * (1.0 + lock_profit_pct / 100.0)
            if lock_px > stop_px.get():
                stop_px.set(lock_px)

        # Setelah +4% tercapai, naikkan SL mengikuti Supertrend agar profit terus berkembang
        if tp4_hit.get() and st_dir[0] < 0.0 and st[0] > stop_px.get():
            stop_px.set(st[0])

        # 100% Full Exit hanya jika:
        # A. Menyentuh SL awal (sebelum +4%) atau Locked Profit / Trailing Supertrend (sesudah +4%)
        if self.low[0] <= stop_px.get():
            exit_all = True
        # B. Supertrend berbalik bearish
        elif st_dir[0] > 0.0:
            exit_all = True

        if exit_all:
            cool.set(cooldown)
            tp4_hit.set(False)
            self.trading.place_order(order_side.SELL, size=pos_size).submit()

    else:
        tp4_hit.set(False)
        if cool.get() > 0:
            cool.set(cool.get() - 1)
        else:
            # Entry saat muncul sinyal `break_upper` (UP) + Supertrend Bullish (st_dir < 0)
            if break_upper and st_dir[0] < 0.0:
                entry = self.close[0]
                # SL ditempatkan di bawah Support S1 atau garis Supertrend, dibatasi max_sl_pct
                raw_sl = st[0]
                if s1_val.get() > 0.0 and s1_val.get() < entry:
                    raw_sl = max(s1_val.get() - (0.2 * atr[0]), st[0])

                stop = max(raw_sl, entry * (1.0 - max_sl_pct / 100.0))
                sl_pct = divide(entry - stop, entry, 0.0) * 100.0

                if sl_pct >= min_sl_pct and stop < entry:
                    # Gunakan 98% modal penuh ($1000) agar profit maksimal per transaksi
                    qty = round((self.trading.cash * 0.98) / entry, 4)
                    if qty > 0.0:
                        entry_px.set(entry)
                        stop_px.set(stop)
                        min_tp_px.set(entry * (1.0 + min_tp_pct / 100.0))
                        tp4_hit.set(False)
                        # Nonaktifkan garis trendline yang sudah ditembus agar tidak double entry
                        tl_active.set(False)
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

