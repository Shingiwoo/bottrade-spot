# indie:lang_version = 5
from math import nan, isnan, pow
from indie import strategy, param, param_ref, Var, sec_context, Algorithm, Context, TimeFrame
from indie.strategies import order_side, Commission, commission_type
from indie.algorithms import Atr, Ema, Sma, Rsi, Highest, PivotHighLow
from indie.math import divide


def truncate(value: float, factor: float) -> float:
    if isnan(value):
        return nan
    return float(int(value * factor)) / factor


@sec_context
def Htf1H(self):
    ema21 = Ema.new(self.close, 21)
    ema50 = Ema.new(self.close, 50)
    # 1.0 = full bull (> EMA21 & EMA50), 0.5 = early breakout (> EMA21 saja)
    status = 0.0
    if self.close[0] > ema21[0] and self.close[0] > ema50[0]:
        status = 1.0
    elif self.close[0] > ema21[0]:
        status = 0.5
    return status


@sec_context
@param_ref('snr_period')
def Mtf15M(self, snr_period):
    price_factor = pow(10.0, float(self.info.price_precision))
    ema21 = Ema.new(self.close, 21)
    ema50 = Ema.new(self.close, 50)

    _, pl_main = PivotHighLow.new(self.low, snr_period, snr_period)
    s1 = Var[float].new(nan)

    if self.is_closed_bar and not isnan(pl_main[0]):
        s1.set(truncate(pl_main[0], price_factor))

    bull_15m = 1.0 if (self.close[0] > ema21[0] and ema21[0] > ema50[0]) else 0.0
    early_15m = 1.0 if (self.close[0] > ema21[0]) else 0.0
    broken_ema50 = 1.0 if (self.close[0] < ema50[0]) else 0.0
    return bull_15m, early_15m, broken_ema50, s1.get(), ema21[0], ema50[0]


class MtfTrendAlgo(Algorithm):
    def __init__(self, ctx: Context):
        super().__init__(ctx)
        self._bull_1h = self.ctx.calc_on(Htf1H, time_frame=TimeFrame.from_str('1h'))
        (
            self._bull_15m,
            self._early_15m,
            self._broken_ema50,
            self._s1_15m,
            self._ema21_15m,
            self._ema50_15m,
        ) = self.ctx.calc_on(Mtf15M, time_frame=TimeFrame.from_str('15m'))

    def calc(self) -> tuple[float, float, float, float, float, float, float]:
        # [1] = candle 1H dan 15m yang sudah CLOSED (0% look-ahead bias)
        return (
            self._bull_1h[1],
            self._bull_15m[1],
            self._early_15m[1],
            self._broken_ema50[1],
            self._s1_15m[1],
            self._ema21_15m[1],
            self._ema50_15m[1],
        )


@strategy('MTF 3-Tier Trend-Rider v2 (Wide Trail + Impulse)', overlay_main_pane=True, initial_capital=100, commission=Commission(0.0015, commission_type.PERCENT))
@param.int('snr_period', default=10, min=4)
@param.float('vol_pump_mult', default=2.0, min=1.2)
@param.float('atr_sl_mult', default=1.6, min=0.8)
@param.float('trail_atr_mult', default=2.4, min=1.0)
@param.float('max_sl_pct', default=1.8, min=0.4)
@param.float('min_sl_pct', default=0.4, min=0.15)
@param.int('cooldown', default=2, min=0)
def Main(self, snr_period, vol_pump_mult, atr_sl_mult, trail_atr_mult, max_sl_pct, min_sl_pct, cooldown):
    (
        bull_1h_val,
        bull_15m_val,
        early_15m_val,
        broken_ema50_15m,
        s1_15,
        ema21_15,
        ema50_15,
    ) = MtfTrendAlgo.new()

    atr = Atr.new(14)
    ema9 = Ema.new(self.close, 9)
    ema21 = Ema.new(self.close, 21)
    ema50 = Ema.new(self.close, 50)
    rsi = Rsi.new(self.close, 14)
    vol_sma = Sma.new(self.volume, 20)
    dc_high20 = Highest.new(self.high, 20)

    entry_px = Var[float].new(0.0)
    stop_px = Var[float].new(0.0)
    init_risk = Var[float].new(0.0)
    highest_px = Var[float].new(0.0)
    cool = Var[int].new(0)

    # JALUR A: Trend Pullback (saat tren 1H & 15m sudah mapan)
    htf_aligned = (bull_1h_val == 1.0) and (bull_15m_val == 1.0)
    touched_ema = (self.low[0] <= ema21[0]) or (self.low[1] <= ema21[1])
    bull_reclaim = (self.close[0] > ema9[0]) and (self.close[0] > ema21[0]) and (self.close[0] > self.open[0])
    ltf_trend = (ema21[0] > ema50[0]) and (rsi[0] >= 45.0) and (rsi[0] <= 66.0)
    pullback_entry = htf_aligned and ltf_trend and touched_ema and bull_reclaim

    # JALUR B: Impulse Volume Breakout (menangkap awal pump besar tanpa telat menunggu EMA 50)
    c_range = self.high[0] - self.low[0]
    c_body = self.close[0] - self.open[0]
    strong_candle = (c_range > 0.0) and (c_body > 0.0) and (divide(c_body, c_range, 0.0) >= 0.55)
    vol_spike = self.volume[0] >= (vol_sma[0] * vol_pump_mult)
    breakout_20 = (self.close[0] > dc_high20[1]) and (self.close[1] <= dc_high20[2])
    impulse_entry = (bull_1h_val >= 0.5) and (early_15m_val == 1.0) and breakout_20 and vol_spike and strong_candle

    entry_signal = pullback_entry or impulse_entry

    pos_size = self.trading.position.size

    if pos_size > 0.0:
        if self.high[0] > highest_px.get():
            highest_px.set(self.high[0])

        r_unit = init_risk.get()
        gain_r = divide(highest_px.get() - entry_px.get(), r_unit, 0.0)

        # Tahap 1 (+1.5R): Kunci laba bersih di +0.8R (menutup komisi + profit pasti)
        if gain_r >= 1.5:
            lock_sl = entry_px.get() + (0.8 * r_unit)
            if lock_sl > stop_px.get():
                stop_px.set(lock_sl)

        # Tahap 2 (+2.5R ke atas): Kawal tren besar memakai garis lebih aman antara EMA 50 (15m) & Chandelier ATR lebar
        if gain_r >= 2.5:
            chandelier_sl = highest_px.get() - (trail_atr_mult * atr[0])
            struct_trail = chandelier_sl
            if not isnan(ema50_15):
                # Gunakan batas yang memberi ruang napas di bawah struktur tren menengah 15m
                struct_trail = min(chandelier_sl, ema50_15) if chandelier_sl > ema50_15 else chandelier_sl
            if struct_trail > stop_px.get():
                stop_px.set(struct_trail)

        # Tahap 3 (+4.5R ke atas — tren sangat panjang): Perketat trailing ke EMA 21 (15m) agar puncak laba terkunci
        if gain_r >= 4.5 and (not isnan(ema21_15)):
            tight_trail = ema21_15 - (0.3 * atr[0])
            if tight_trail > stop_px.get():
                stop_px.set(tight_trail)

        # Exit 100% hanya jika menyentuh Stop/Trailing Stop ATAU tren menengah 15m benar-benar patah di bawah EMA 50
        if self.low[0] <= stop_px.get() or broken_ema50_15m == 1.0:
            cool.set(cooldown)
            self.trading.place_order(order_side.SELL, size=pos_size).submit()

    else:
        if cool.get() > 0:
            cool.set(cool.get() - 1)
        else:
            if entry_signal:
                entry = self.close[0]
                atr_stop = entry - (atr_sl_mult * atr[0])

                raw_sl = atr_stop
                if (not isnan(s1_15)) and (s1_15 < entry) and (not impulse_entry):
                    raw_sl = max(atr_stop, s1_15 - (0.2 * atr[0]))

                stop = max(raw_sl, entry * (1.0 - max_sl_pct / 100.0))
                risk_dist = entry - stop
                sl_pct = divide(risk_dist, entry, 0.0) * 100.0

                if sl_pct >= min_sl_pct and risk_dist > 0.0:
                    qty = round((self.trading.cash * 0.98) / entry, 4)
                    if qty > 0.0:
                        entry_px.set(entry)
                        stop_px.set(stop)
                        init_risk.set(risk_dist)
                        highest_px.set(self.high[0])
                        self.trading.place_order(order_side.BUY, size=qty).submit()
