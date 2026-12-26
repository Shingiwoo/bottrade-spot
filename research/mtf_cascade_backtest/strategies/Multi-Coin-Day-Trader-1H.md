Untuk mengubah strategi SMC Multi-Coin Scalper ini menjadi Day Trading (selaras dengan kalibrasi Lane Capture Objectives FAST/MEDIUM di bottrade-spot, yakni target pergerakan +4% hingga +15%+ dengan durasi tahan posisi 2 jam hingga 36 jam), perubahannya tidak cukup hanya dengan mengganti timeframe chart dari 15m ke 1H.
Pada Day Trading, frekuensi transaksi lebih sedikit namun rasio keuntungan per transaksi (Avg Win) jauh lebih besar, sehingga dampak biaya komisi 0.2% round-trip turun drastis dari ~45% profit menjadi di bawah 10–15%.

Perbedaan Utama: Scalping (15m) vs Day Trading (1H / 4H)


Parameter / Komponen	Versi Scalping (15m)	Versi Day Trading (1H / 4H)	Alasan Perubahan untuk Day Trading
Timeframe Utama	15m	1H (atau 30m – 4H)	Menyaring noise dan false breakout harian koin-koin hasil Sonar.
Filter Tren Makro	EMA 9 & EMA 21 saja	EMA 21 > EMA 55 + Harga > EMA 200	Day trading wajib mengikuti tren harian (intraday trend) agar tidak melawan arus besar BTC/altcoin.
Batas Stop Loss (min – max)	0.6% – 2.5% (1.5 * ATR)	1.2% – 4.0% (2.0 * ATR)	Ayunan harga (swing) di timeframe 1H membutuhkan ruang napas lebih lebar agar SL tidak tersapu koreksi wajar.
Target Profit (rr)	1.6R (~+1.5% s.d. +3.5%)	2.2R – 2.5R (~+4% s.d. +10%+)	Menangkap satu gelombang tren harian secara penuh (full swing) dengan tetap menjaga Equal-Risk 1%.
Kunci Profit Runner	Kunci di +1.2R saat TP tersentuh	Kunci di +1.5R, exit jika close < EMA 21 (bukan EMA 9)	Memberi ruang bagi tren harian untuk melanjutkan kenaikan multi-leg tanpa keluar terlalu dini.
Batas Waktu (max_hold)	48 bar (12 jam di 15m)	36 – 48 bar (36–48 jam di 1H)	Memberi waktu cukup bagi koin untuk menyelesaikan siklus kenaikan 1–2 hari (intraday-to-swing).

Perbedaan Utama: Scalping (15m) vs Day Trading (1H / 4H)Ekspor ke Spreadsheet

Kode Strategi Day Trading Siap Uji (Indie v5 untuk charting.com)

Gunakan kode di bawah ini pada chart Timeframe 1H di charting.com. Strategi ini sudah dilengkapi filter tren makro EMA 200, ATR 2.0x Stop Loss, Equal-Risk Sizing 1%, serta Full Exit 2.2R + Profit Lock +1.5R:
python
# indie:lang_version = 5
from indie import strategy, param, Var
from indie.strategies import order_side, Commission, commission_type
from indie.algorithms import Atr, Ema, Sma, Highest, Lowest, Rsi, Stoch, Bb, Supertrend
from indie.math import divide

@strategy('SMC Multi-Coin Day Trader 1H', overlay_main_pane=True, initial_capital=100.0, commission=Commission(0.001, commission_type.PERCENT))
@param.float('st_factor', default=3.0, min=0.5)
@param.int('st_len', default=10, min=2)
@param.int('ema_f', default=21, min=5)
@param.int('ema_s', default=55, min=10)
@param.int('ema_macro', default=200, min=50)
@param.int('bb_len', default=20, min=5)
@param.float('bb_mult', default=2.0, min=0.5)
@param.float('min_bw_pct', default=1.5, min=0.0)
@param.int('rsi_len', default=14, min=2)
@param.int('stoch_len', default=14, min=2)
@param.int('k_smooth', default=3, min=1)
@param.int('d_smooth', default=3, min=1)
@param.float('stoch_lvl', default=45.0, min=1.0)
@param.float('fvg_min_pct', default=0.25, min=0.0)
@param.int('fvg_max_age', default=20, min=2)
@param.int('bos_max_age', default=8, min=1)
@param.int('min_score', default=2, min=1)
@param.float('atr_sl_mult', default=2.0, min=0.5)
@param.float('max_sl_pct', default=4.0, min=1.0)
@param.float('min_sl_pct', default=1.2, min=0.3)
@param.float('risk_per_trade_pct', default=1.0, min=0.2)
@param.float('rr', default=2.2, min=1.0)
@param.float('rsi_hold_min', default=68.0, min=50.0)
@param.int('max_hold', default=48, min=6)
@param.int('cooldown', default=3, min=0)
def Main(self, st_factor, st_len, ema_f, ema_s, ema_macro, bb_len, bb_mult, min_bw_pct, rsi_len, stoch_len, k_smooth, d_smooth, stoch_lvl, fvg_min_pct, fvg_max_age, bos_max_age, min_score, atr_sl_mult, max_sl_pct, min_sl_pct, risk_per_trade_pct, rr, rsi_hold_min, max_hold, cooldown):
    atr = Atr.new(14)
    st, st_dir = Supertrend.new(st_factor, st_len, 'RMA')
    ef = Ema.new(self.close, ema_f)
    es = Ema.new(self.close, ema_s)
    em = Ema.new(self.close, ema_macro)
    bb_lo, bb_mid, bb_up = Bb.new(self.close, bb_len, bb_mult)
    rsi = Rsi.new(self.close, rsi_len)
    k = Sma.new(Stoch.new(rsi, rsi, rsi, stoch_len), k_smooth)
    d = Sma.new(k, d_smooth)

    # Swing window lebih lebar (11 bar = 5 kiri, 1 puncak, 5 kanan di 1H)
    ph_win = Highest.new(self.high, 11)
    pl_win = Lowest.new(self.low, 11)

    sh1 = Var[float].new(0.0)
    sh2 = Var[float].new(0.0)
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

    if ph_win[0] == self.high[5]:
        sh2.set(sh1.get())
        sh1.set(self.high[5])
    if pl_win[0] == self.low[5]:
        sl2.set(sl1.get())
        sl1.set(self.low[5])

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
    bw = divide(bb_up[0] - bb_lo[0], bb_mid[0], 0.0) * 100.0
    pctb = divide(self.close[0] - bb_lo[0], bb_up[0] - bb_lo[0], 0.5)

    # Filter tren Day Trading: Bullish Supertrend + EMA 21 > EMA 55 + Harga di atas EMA 200
    trend_ok = st_dir[0] < 0.0 and ef[0] > es[0] and self.close[0] > em[0]
    struct_ok = sh2.get() > 0.0 and sl2.get() > 0.0 and sh1.get() > sh2.get() and sl1.get() > sl2.get()
    bos_recent = bos_age.get() <= bos_max_age

    score = 0
    if fvg_retest:
        score = score + 1
    if stoch_cross:
        score = score + 1
    if bb_reclaim:
        score = score + 1
    if bos_recent:
        score = score + 1

    pos_size = self.trading.position.size
    if pos_size > 0.0:
        held.set(held.get() + 1)
        exit_all = False

        # 1. Stop Loss / Locked Profit Stop
        if self.low[0] <= stop_px.get():
            exit_all = True

        # 2. Mode Runner Day Trading: kawal dengan EMA 21 (ef)
        elif runner_mode.get():
            if self.close[0] < ef[0] or st_dir[0] > 0.0:
                exit_all = True

        # 3. Target Profit Day Trading (2.2R) -> Full Exit 100% atau Kunci +1.5R & Hold
        elif self.high[0] >= tp_px.get():
            strong_mom = (rsi[0] >= rsi_hold_min) and (self.close[0] > ef[0]) and (self.close[0] > self.open[0])
            if strong_mom:
                runner_mode.set(True)
                locked_profit_sl = entry_px.get() + (1.5 * init_risk.get())
                if locked_profit_sl > stop_px.get():
                    stop_px.set(locked_profit_sl)
            else:
                exit_all = True

        # 4. Exit wajib jika Supertrend berbalik atau melewati max_hold (48 jam)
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
            if trend_ok and struct_ok and bw >= min_bw_pct and pctb < 0.85 and score >= min_score:
                atr_stop = entry - (atr_sl_mult * atr[0])
                struct_stop = sl1.get() - (0.3 * atr[0])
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

Cara Memadukan Keduanya di Ekosistem bottrade-spot

Jika Anda ingin menjalankan Scalping (15m) dan Day Trading (1H) secara berdampingan untuk koin-koin hasil screening Sonar:
• Gunakan Versi 15m (rr = 1.6, max_sl = 2.5%) untuk Lane FAST (~2–12 jam, target +4% s.d. +10%) saat koin menunjukkan lonjakan volume mendadak.
• Gunakan Versi 1H (rr = 2.2, max_sl = 4.0%, EMA 200) untuk Lane MEDIUM (~1–2 hari, target +10% s.d. +25%+) saat koin berada dalam tren naik terstruktur di atas EMA 200.

