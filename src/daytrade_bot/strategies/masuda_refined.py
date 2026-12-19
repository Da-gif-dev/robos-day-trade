"""Uma variante causal por agente, a partir do estudo da playlist."""

from __future__ import annotations

import math
from dataclasses import replace
from statistics import fmean
from typing import Sequence

from ..domain import Candle
from .masuda import (
    AGENTS, TICK, Features, Signal, candle_breakout, candle_stop, candle_trigger, dma_pullback,
    ema, engulfing, hammer_fib, hilo_vwap, keltner_cross, macd_cross, mean_return,
    rsi_breakout, strength, williams,
)

ENGULF_ZONE_TICKS = 10
VWAP_RETEST_BARS = 3


class RefinedFeatures(Features):
    def __init__(self, bars: Sequence[Candle]) -> None:
        super().__init__(bars)
        up, down, ranges = [0.0], [0.0], [bars[0].high - bars[0].low]
        for last, bar in zip(bars, bars[1:]):
            higher, lower = bar.high - last.high, last.low - bar.low
            up.append(higher if higher > max(0.0, lower) else 0.0)
            down.append(lower if lower > max(0.0, higher) else 0.0)
            ranges.append(max(last.close, bar.high) - min(last.close, bar.low))
        avg_up, avg_down = ema(up, 14, wilder=True), ema(down, 14, wilder=True)
        smooth_tr = ema(ranges, 14, wilder=True)
        self.di_gap = [100 * (gain - loss) / tr if tr else 0.0
                       for gain, loss, tr in zip(avg_up, avg_down, smooth_tr)]
        dx = [100 * abs(gain - loss) / (gain + loss) if gain + loss else 0.0
              for gain, loss in zip(avg_up, avg_down)]
        self.adx = ema(dx, 14, wilder=True)
        delta = [0.0, *(bar.close - last.close for last, bar in zip(bars, bars[1:]))]
        gains = ema([max(change, 0) for change in delta], 9, wilder=True)
        losses = ema([max(-change, 0) for change in delta], 9, wilder=True)
        self.rsi9 = [100 * up / (up + down) if up + down else 50.0 for up, down in zip(gains, losses)]
        typical = [(bar.high + bar.low + bar.close) / 3 for bar in bars]
        self.cci = [0.0] * min(13, len(typical))
        for i in range(13, len(typical)):
            window = typical[i - 13:i + 1]
            center = fmean(window)
            deviation = fmean(abs(price - center) for price in window)
            self.cci.append((typical[i] - center) / (0.015 * deviation) if deviation else 0.0)


def adx_keltner(f: RefinedFeatures, i: int) -> Signal | None:
    signal = keltner_cross(f, i)
    return signal if signal and f.adx[i] >= 25 and signal.direction * f.di_gap[i] > 0 else None


def volume_macd(f: Features, i: int) -> Signal | None:
    signal = macd_cross(f, i, minimum_histogram=0)
    if signal and f.bars[i].volume > fmean(bar.volume for bar in f.bars[i - 21:i]):
        return signal
    return None


def retest_vwap(f: Features, i: int) -> Signal | None:
    now = f.bars[i]
    for alert in range(i - VWAP_RETEST_BARS, i):
        signal = hilo_vwap(f, alert)
        if signal is None:
            continue
        side = signal.direction
        center, width = f.vwap[alert - 1], f.vwap_sd[alert - 1]
        if width <= 0 or any(direction != side for direction in f.hilo[9][alert:i + 1]):
            continue
        levels = (center + side * n * width for n in (-1, 0, 1, 2))
        level = next((value for value in levels
                      if side * (f.bars[alert - 1].close - value) < 0
                      and side * (f.bars[alert].close - value) >= 0), None)
        if level is None:
            continue
        prior_retest = any(bar.low <= level <= bar.high and side * (bar.close - level) > 0
                           for bar in f.bars[alert + 1:i])
        if not prior_retest and now.low <= level <= now.high and side * (now.close - level) > 0:
            return replace(signal, stop=candle_stop(now, side))
    return None


def limited_dma(f: Features, i: int) -> Signal | None:
    signal = dma_pullback(f, i)
    if signal is None:
        return None
    average = f.ema[9][i] / TICK
    price = math.floor(average) if signal.direction > 0 else math.ceil(average)
    return replace(signal, limit=price * TICK)


def atr_breakout(f: Features, i: int) -> Signal | None:
    bar = f.bars[i]
    return candle_breakout(f, i) if bar.high - bar.low >= f.atr[i - 1] else None


def confirmed_hammer(f: Features, i: int) -> Signal | None:
    alert = hammer_fib(f, i - 1)
    bar = f.bars[i]
    if alert is None or not strength(bar, alert.direction):
        return None
    side = alert.direction
    trigger = candle_trigger(bar, side)
    return Signal(side, candle_stop(bar, side), trigger=trigger,
                  target=trigger + side * 1.618 * (bar.high - bar.low))


def engulf_previous_extreme(f: Features, i: int) -> Signal | None:
    signal = engulfing(f, i)
    if signal is None:
        return None
    # O extremo já existia antes das duas velas do engolfo.
    reference = (min(bar.low for bar in f.bars[:i - 1]) if signal.direction > 0
                 else max(bar.high for bar in f.bars[:i - 1]))
    tested = signal.stop + signal.direction * TICK
    return signal if abs(tested - reference) <= ENGULF_ZONE_TICKS * TICK else None


def cci_reversion(f: RefinedFeatures, i: int) -> Signal | None:
    return mean_return(f, i, cci=f.cci)


def recovered_williams(f: Features, i: int) -> Signal | None:
    return williams(f, i, recovery=True)


def rsi9_breakout(f: RefinedFeatures, i: int) -> Signal | None:
    return rsi_breakout(f, i, rsi=f.rsi9)


RULES = {
    "mme_keltner": adx_keltner, "mme_macd_hilo_vwap": volume_macd, "hilo_vwap_bandas": retest_vwap,
    "mme_deslocada": limited_dma, "rompimento_candle": atr_breakout, "martelo_fibonacci": confirmed_hammer,
    "engolfo": engulf_previous_extreme, "retorno_media": cci_reversion, "williams_91": recovered_williams,
    "ifr_rompimento": rsi9_breakout,
}
REFINED_AGENTS = tuple(replace(agent, rule=RULES[agent.key]) for agent in AGENTS)
