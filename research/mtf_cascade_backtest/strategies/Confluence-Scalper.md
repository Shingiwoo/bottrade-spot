# indie:lang_version = 5
from indie import strategy, param, Var
from indie.strategies import order_side, Commission, commission_type
from indie.algorithms import Atr, Ema, Sma, Highest, Lowest, Rsi, Stoch, Bb, Supertrend
from indie.math import divide


@strategy('SMC Confluence Scalper 15m (Full Exit Momentum)', overlay_main_pane=True, initial_capital=1000.0, commission=Commission(0.001, commission_type.PERCENT))
@param.float('st_factor', default=3.0, min=0.5)
@param.int('st_len', default=10, min=2)
@param.int('ema_f', default=9, min=2)
@param.int('ema_s', default=21, min=3)
@param.int('bb_len', default=20, min=5)
@param.float('bb_mult', default=2.0, min=0.5)
@param.float('min_bw_pct', default=1.0, min=0.0)
@param.int('rsi_len', default=14, min=2)
@param.int('stoch_len', default=14, min=2)
@param.int('k_smooth', default=3, min=1)
@param.int('d_smooth', default=3, min=1)
@param.float('stoch_lvl', default=40.0, min=1.0)
@param.float('fvg_min_pct', default=0.15, min=0.0)
@param.int('fvg_max_age', default=16, min=2)
@param.int('bos_max_age', default=6, min=1)
@param.int('min_score', default=2, min=1)
@param.float('rr', default=2.0, min=0.5)
@param.bool('hold_strong_trend', default=True)
@param.float('rsi_hold_min', default=62.0, min=40.0)
@param.float('max_sl_pct', default=1.2, min=0.3)
@param.float('min_sl_pct', default=0.5, min=0.1)
@param.int('max_hold', default=64, min=2)
@param.int('cooldown', default=4, min=0)
@param.int('ctrl_mode', default=0, min=0)
@param.int('ctrl_every', default=24, min=2)
def Main(self, st_factor, st_len, ema_f, ema_s, bb_len, bb_mult, min_bw_pct, rsi_len, stoch_len, k_smooth, d_smooth, stoch_lvl, fvg_min_pct, fvg_max_age, bos_max_age, min_score, rr, hold_strong_trend, rsi_hold_min, max_sl_pct, min_sl_pct, max_hold, cooldown, ctrl_mode, ctrl_every):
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
    runner_mode = Var[bool].new(False)
    held = Var[int].new(0)
    cool = Var[int].new(0)
    flat_bars = Var[int].new(0)

    if ph_win[0] == self.high[3]:
        sh2.set(sh1.get())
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
    bw = divide(bb_up[0] - bb_lo[0], bb_mid[0], 0.0) * 100.0
    pctb = divide(self.close[0] - bb_lo[0], bb_up[0] - bb_lo[0], 0.5)

    trend_ok = st_dir[0] < 0.0 and ef[0] > es[0] and self.close[0] > es[0]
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

        # 1. Cek Stop Loss utama
        if self.low[0] <= stop_px.get():
            exit_all = True

        # 2. Jika sudah masuk mode runner (setelah melewati TP tanpa close)
        elif runner_mode.get():
            # Keluar 100% jika candle close di bawah EMA Slow (EMA 21) atau Supertrend berbalik
            if self.close[0] < es[0] or st_dir[0] > 0.0:
                exit_all = True

        # 3. Saat harga menyentuh TP untuk pertama kali
        elif self.high[0] >= tp_px.get():
            # Cek apakah momentum sedang sangat kuat (RSI tinggi & close di atas EMA Fast)
            strong_momentum = hold_strong_trend and (rsi[0] >= rsi_hold_min) and (self.close[0] > ef[0]) and (self.close[0] > self.open[0])
            if strong_momentum:
                # Jangan close! Aktifkan mode runner dan kunci profit minimal di area TP atau BE+
                runner_mode.set(True)
                lock_px = max(entry_px.get() * 1.003, es[0])
                if lock_px > stop_px.get():
                    stop_px.set(lock_px)
            else:
                # Momentum biasa -> langsung TP 100% sekaligus
                exit_all = True

        # 4. Exit wajib jika tren berbalik atau batas waktu tercapai
        if not exit_all:
            if (ctrl_mode == 0 and st_dir[0] > 0.0) or held.get() >= max_hold:
                exit_all = True

        if exit_all:
            cool.set(cooldown)
            runner_mode.set(False)
            self.trading.place_order(order_side.SELL, size=pos_size).submit()

    else:
        held.set(0)
        runner_mode.set(False)
        flat_bars.set(flat_bars.get() + 1)
        if cool.get() > 0:
            cool.set(cool.get() - 1)
        else:
            entry = self.close[0]
            take = False
            stop = entry * (1.0 - max_sl_pct / 100.0)
            if ctrl_mode == 1:
                if flat_bars.get() >= ctrl_every:
                    take = True
            else:
                if trend_ok and struct_ok and bw >= min_bw_pct and pctb < 0.9 and score >= min_score:
                    take = True
                    stop = max(sl1.get(), entry * (1.0 - max_sl_pct / 100.0))
            dist = (entry - stop) / entry * 100.0
            if take and dist >= min_sl_pct and dist > 0.0:
                qty = round(self.trading.cash * 0.98 / entry, 4)
                if qty > 0.0:
                    entry_px.set(entry)
                    stop_px.set(stop)
                    tp_px.set(entry + rr * (entry - stop))
                    runner_mode.set(False)
                    fvg_top.set(0.0)
                    fvg_bot.set(0.0)
                    flat_bars.set(0)
                    self.trading.place_order(order_side.BUY, size=qty).submit()
