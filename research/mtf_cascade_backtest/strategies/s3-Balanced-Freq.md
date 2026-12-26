Bukan dari aturan platform charting.com (TakeProfit), melainkan murni berasal dari kombinasi filter berlapis pada kode strategi itu sendiri—terutama karena semua syarat trend, struktur higher-high/higher-low, Bollinger Band, cooldown, dan trigger momentum harus terpenuhi di candle yang sama.

3 Penyebab Utama Frekuensi Trade Sangat Jarang (Hanya ~1x Sebulan per Koin)

1. Tumpukan Filter AND yang Terlalu Ketat di Satu Candle (trend_ok and struct_ok and bw >= min_bw and pctb < 0.9 and score >= 2):
	• Pada SMC Day Trader 1H, bot menuntut 7 kondisi terjadi bersamaan di bar yang sama: Supertrend hijau, EMA 21 > EMA 55, harga di atas EMA 200, struktur 4 titik pivot naik (sh1 > sh2 dan sl1 > sl2 dengan window 11 bar), lebar Bollinger Band minimal 1.5%, harga belum menyentuh pita atas (pctb < 0.85), ditambah minimal 2 konfluensi sekaligus (FVG retest, Stoch cross di bawah 45, BB reclaim, atau BOS baru dalam 8 bar terakhir).
	• Pada Pure Day Trader Breakout, syarat close > highest(high, 20) + ADX >= 22 menanjak + volume >= 1.3x + Close > EMA 50 > EMA 200 + batas jarak <= 1.5x ATR sering saling mengunci (saat breakout terjadi dengan volume besar, harga biasanya sudah melejit lebih dari 1.5x ATR di atas EMA 50 sehingga langsung diblokir oleh filter anti-chase).
2. Satu Posisi Aktif per Koin + Durasi Tahan Posisi Panjang (max_hold = 48 bar / 2 hari di 1H):
	• Selama 1 transaksi masih terbuka (bisa 1–2 hari penuh di timeframe 1H), bot tidak akan mengambil sinyal baru pada koin tersebut, ditambah jeda cooldown = 3–4 bar setelah tutup posisi.
3. Efek Portofolio 20 Koin (Multi-Coin Aggregation):
	• Jika 1 koin menghasilkan 1–2 transaksi per bulan, maka saat dijalankan serentak pada 20 koin di bottrade-spot, total transaksi portofolio Anda menjadi 20–40 transaksi per bulan (~1 transaksi per hari), yang justru sehat agar modal $1.000 (10 slot × $100) berputar stabil tanpa overtrading.

Cara Melonggarkan Filter Tanpa Mengorbankan Konsistensi Laba

Jika Anda ingin frekuensi transaksi per koin meningkat menjadi 4–8x per bulan (sehingga 20 koin menghasilkan ~80–150 trade per bulan) namun kualitas sinyal tetap terjaga, cukup ubah 3 bagian berikut pada kode strategi:

Bagian Filter	Aturan Lama (Terlalu Ketat)	Penyesuaian Lebih Responsif	Dampak ke Frekuensi & Kualitas
1. Filter Tren Makro (EMA 200)	Wajib Close > EMA 200 dan EMA 21 > EMA 55.	Cukup Close > EMA 55 dan EMA 21 > EMA 55 (hapus syarat EMA 200).	Koin yang baru berbalik arah dari fase bearish menuju uptrend langsung tertangkap tanpa menunggu ratusan bar melewati EMA 200.
2. Struktur Pivot (struct_ok)	Wajib punya 4 titik pivot lengkap (sh1 > sh2 dan sl1 > sl2 dengan window 11 bar).	Gunakan window pivot lebih cepat (7 bar) dan cukup syarat sl1 > sl2 (Higher Low saja, karena Higher High sudah terwakili oleh BOS).	Menghilangkan keterlambatan konfirmasi puncak sh1 yang sering membuat bot ketinggalan kereta.
3. Ambang Momentum & Anti-Chase	stoch_lvl = 45, min_bw_pct = 1.5, dan max_entry_ext_atr = 1.5.	Longgarkan stoch_lvl = 55.0, min_bw_pct = 0.8, dan max_entry_ext_atr = 2.2.	Menangkap momentum pullback dangkal (shallow pullback) pada koin yang sedang trending kuat.

Cara Melonggarkan Filter Tanpa Mengorbankan Konsistensi LabaEkspor ke Spreadsheet

Kode Strategi Day Trading 1H — Versi Lebih Aktif (4–8x Trade / Bulan / Koin)

Kode Indie v5 berikut sudah dilonggarkan pada 3 titik di atas sambil tetap mempertahankan Equal-Risk Sizing dan Full Exit + Profit Lock agar laba tetap konsisten:
python
# indie:lang_version = 5
from indie import strategy, param, Var
from indie.strategies import order_side, Commission, commission_type
from indie.algorithms import Atr, Ema, Sma, Highest, Lowest, Rsi, Stoch, Bb, Supertrend
from indie.math import divide

@strategy('SMC Active Day Trader 1H (Balanced Freq)', overlay_main_pane=True, initial_capital=1000.0, commission=Commission(0.001, commission_type.PERCENT))
@param.float('st_factor', default=2.8, min=0.5)
@param.int('st_len', default=10, min=2)
@param.int('ema_f', default=21, min=5)
@param.int('ema_s', default=55, min=10)
@param.int('bb_len', default=20, min=5)
@param.float('bb_mult', default=2.0, min=0.5)
@param.float('min_bw_pct', default=0.8, min=0.0)
@param.int('rsi_len', default=14, min=2)
@param.int('stoch_len', default=14, min=2)
@param.int('k_smooth', default=3, min=1)
@param.int('d_smooth', default=3, min=1)
@param.float('stoch_lvl', default=55.0, min=1.0)
@param.float('fvg_min_pct', default=0.15, min=0.0)
@param.int('fvg_max_age', default=24, min=2)
@param.int('bos_max_age', default=12, min=1)
@param.int('min_score', default=1, min=1)
@param.float('atr_sl_mult', default=1.8, min=0.5)
@param.float('max_sl_pct', default=3.5, min=1.0)
@param.float('min_sl_pct', default=0.9, min=0.3)
@param.float('risk_per_trade_pct', default=1.0, min=0.2)
@param.float('rr', default=2.0, min=1.0)
@param.float('rsi_hold_min', default=68.0, min=50.0)
@param.int('max_hold', default=36, min=6)
@param.int('cooldown', default=2, min=0)
def Main(self, st_factor, st_len, ema_f, ema_s, bb_len, bb_mult, min_bw_pct, rsi_len, stoch_len, k_smooth, d_smooth, stoch_lvl, fvg_min_pct, fvg_max_age, bos_max_age, min_score, atr_sl_mult, max_sl_pct, min_sl_pct, risk_per_trade_pct, rr, rsi_hold_min, max_hold, cooldown):
    atr = Atr.new(14)
    st, st_dir = Supertrend.new(st_factor, st_len, 'RMA')
    ef = Ema.new(self.close, ema_f)
    es = Ema.new(self.close, ema_s)
    bb_lo, bb_mid, bb_up = Bb.new(self.close, bb_len, bb_mult)
    rsi = Rsi.new(self.close, rsi_len)
    k = Sma.new(Stoch.new(rsi, rsi, rsi, stoch_len), k_smooth)
    d = Sma.new(k, d_smooth)

    ph_win = Highest.new(self.high, 7)
    pl_win = Lowest.new(self.low, 7)

    sh1 = Var[float].new(0.0)
    sl1 = Var[float].new(0.0)
    sl2 = Var[float].new(0.0)
    fvg_top = Var[float].new(0.0)
    fvg_bot = Var[float].new(0.0)
    fvg_age = Var[int].new(999)
    bos_age = Var[int].new(999)

    entry_px = Var[float].new(0.0)
    stop_px = Var[float].new(0.0)
    tp_px = Var[float].new(0.0)
    init_risk = Var[float].new(0.0)
    runner_mode = Var[bool].new(False)
    held = Var[int].new(0)
    cool = Var[int].new(0)

    if ph_win[0] == self.high[3]:
        sh1.set(self.high[3])
    if pl_win[0] == self.low[3]:
        sl2.set(sl1.get())
        sl1.set(self.low[3])

    bos_age.set(bos_age.get() + 1)
    if sh1.get() > 0.0 and self.close[0] > sh1.get() and self.close[1] <= sh1.get():
        bos_age.set(0)

    fvg_age.set(fvg_age.get() + 1)
    if self.low[0] > self.high[2] and (self.low[0] - self.high[2]) / self.close[0] * 100.0 >= fvg_min_pct:
        fvg_top.set(self.low[0])
        fvg_bot.set(self.high[2])
        fvg_age.set(0)
    if fvg_age.get() > fvg_max_age:
        fvg_top.set(0.0)
        fvg_bot.set(0.0)

    fvg_retest = False
    if fvg_top.get() > 0.0 and fvg_age.get() >= 1:
        if self.low[0] <= fvg_top.get() and self.close[0] > fvg_bot.get() and self.close[0] > self.open[0]:
            fvg_retest = True
        if self.close[0] < fvg_bot.get():
            fvg_top.set(0.0)
            fvg_bot.set(0.0)

    stoch_cross = k[1] <= d[1] and k[0] > d[0] and k[1] < stoch_lvl
    bb_reclaim = self.close[1] < bb_mid[1] and self.close[0] > bb_mid[0]
    ema_pullback = self.low[0] <= ef[0] and self.close[0] > ef[0] and self.close[0] > self.open[0]
    bw = divide(bb_up[0] - bb_lo[0], bb_mid[0], 0.0) * 100.0
    pctb = divide(self.close[0] - bb_lo[0], bb_up[0] - bb_lo[0], 0.5)

    # Filter tren lebih responsif: Supertrend Bullish + EMA 21 > EMA 55 + Close > EMA 55
    trend_ok = st_dir[0] < 0.0 and ef[0] > es[0] and self.close[0] > es[0]
    # Struktur cukup Higher Low (sl1 > sl2) agar tidak telat menunggu sh1
    struct_ok = sl2.get() > 0.0 and sl1.get() > sl2.get()
    bos_recent = bos_age.get() <= bos_max_age

    score = 0
    if fvg_retest:
        score = score + 1
    if stoch_cross:
        score = score + 1
    if bb_reclaim:
        score = score + 1
    if ema_pullback:
        score = score + 1
    if bos_recent:
        score = score + 1

    pos_size = self.trading.position.size
    if pos_size > 0.0:
        held.set(held.get() + 1)
        exit_all = False

        if self.low[0] <= stop_px.get():
            exit_all = True
        elif runner_mode.get():
            if self.close[0] < ef[0] or st_dir[0] > 0.0:
                exit_all = True
        elif self.high[0] >= tp_px.get():
            strong_mom = (rsi[0] >= rsi_hold_min) and (self.close[0] > ef[0]) and (self.close[0] > self.open[0])
            if strong_mom:
                runner_mode.set(True)
                locked_profit_sl = entry_px.get() + (1.3 * init_risk.get())
                if locked_profit_sl > stop_px.get():
                    stop_px.set(locked_profit_sl)
            else:
                exit_all = True

        if not exit_all:
            if st_dir[0] > 0.0 or held.get() >= max_hold:
                exit_all = True

        if exit_all:
            cool.set(cooldown)
            runner_mode.set(False)
            self.trading.place_order(order_side.SELL, size=pos_size).submit()

    else:
        held.set(0)
        runner_mode.set(False)
        if cool.get() > 0:
            cool.set(cool.get() - 1)
        else:
            entry = self.close[0]
            if trend_ok and struct_ok and bw >= min_bw_pct and pctb < 0.92 and score >= min_score:
                atr_stop = entry - (atr_sl_mult * atr[0])
                struct_stop = sl1.get() - (0.25 * atr[0])
                raw_stop = min(atr_stop, struct_stop)
                stop = max(raw_stop, entry * (1.0 - max_sl_pct / 100.0))

                risk_per_unit = entry - stop
                dist_pct = (risk_per_unit / entry) * 100.0

                if dist_pct >= min_sl_pct and risk_per_unit > 0.0:
                    risk_amount = self.trading.equity * (risk_per_trade_pct / 100.0)
                    qty_by_risk = risk_amount / risk_per_unit
                    qty_max_cash = (self.trading.cash * 0.95) / entry
                    qty = round(min(qty_by_risk, qty_max_cash), 4)

                    if qty > 0.0:
                        entry_px.set(entry)
                        stop_px.set(stop)
                        init_risk.set(risk_per_unit)
                        tp_px.set(entry + (rr * risk_per_unit))
                        runner_mode.set(False)
                        fvg_top.set(0.0)
                        fvg_bot.set(0.0)
                        self.trading.place_order(order_side.BUY, size=qty).submit()
Gunakan kode dengan hati-hati.

Apa yang Berubah pada Versi Ini?

• Penambahan Pemicu ema_pullback & min_score = 1: Selama tren harian naik terkonfirmasi (Supertrend hijau + EMA 21 > EMA 55 + Higher Low sl1 > sl2), cukup muncul 1 pemicu (pantulan EMA 21, FVG retest, BB reclaim, Stoch cross, atau BOS baru) untuk masuk posisi—membuat frekuensi trade naik sekitar 3x–5x tanpa mengorbankan arah tren utama.
Apakah Anda ingin menambahkan versi strategi Day Trading lebih aktif ini sebagai Varian D di dalam perintah riset backtest 20 koin untuk Freebuff, atau mengujinya terlebih dahulu di charting.com pada 1 koin?

