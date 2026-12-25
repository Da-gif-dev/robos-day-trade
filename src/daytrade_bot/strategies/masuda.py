"""Hipóteses mecânicas para WIN documentadas em docs/WALL_STREET_INVEST.md."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import fmean, pstdev
from typing import Callable, Sequence

from ..domain import Candle
from ..instruments import WIN

TICK = WIN.tick_size


@dataclass(frozen=True, slots=True)
class Signal:
    direction: int
    stop: float
    trigger: float | None = None
    target: float | None = None
    reward_risk: float = 1.5
    limit: float | None = None


def ema(values: Sequence[float], length: int, *, wilder: bool = False) -> list[float]:
    alpha = 1 / length if wilder else 2 / (length + 1)
    result = [values[0]]
    for price in values[1:]:
        result.append(result[-1] + alpha * (price - result[-1]))
    return result


def aggregate(bars: Sequence[Candle], minutes: int) -> tuple[Candle, ...]:
    if minutes == 1:
        return tuple(bars)
    result = []
    for index in range(0, len(bars) - minutes + 1, minutes):
        group = bars[index:index + minutes]
        result.append(Candle(group[0].timestamp, group[0].open, max(b.high for b in group),
                             min(b.low for b in group), group[-1].close, sum(b.volume for b in group)))
    return tuple(result)


class Features:
    def __init__(self, bars: Sequence[Candle]) -> None:
        self.bars = bars
        closes = [bar.close for bar in bars]
        self.ema = {n: ema(closes, n) for n in (5, 7, 9, 12, 20, 21, 26, 55, 72)}
        macd = [fast - slow for fast, slow in zip(self.ema[12], self.ema[26])]
        self.macd = [value - smooth for value, smooth in zip(macd, ema(macd, 9))]
        crossover_macd = [fast - slow for fast, slow in zip(self.ema[26], self.ema[55])]
        self.crossover_histogram = [value - smooth for value, smooth in zip(crossover_macd, ema(crossover_macd, 9))]
        self.crossover_histogram_ema = ema(self.crossover_histogram, 9)
        previous = [closes[0], *closes[:-1]]
        delta = [close - prior for close, prior in zip(closes, previous)]
        self.atr = ema([max(bar.high, prior) - min(bar.low, prior)
                        for bar, prior in zip(bars, previous)], 20, wilder=True)
        gains = ema([max(change, 0) for change in delta], 14, wilder=True)
        losses = ema([max(-change, 0) for change in delta], 14, wilder=True)
        self.rsi = [100 * up / (up + down) if up + down else 50.0 for up, down in zip(gains, losses)]
        self.hilo = {n: hilo_direction(bars, n) for n in (5, 9)}
        self.vwap: list[float] = []
        self.vwap_sd: list[float] = []
        raw_k = []
        weight = center = moment = 0.0
        for i, bar in enumerate(bars):
            if bar.volume:
                price = (bar.high + bar.low + bar.close) / 3
                gap = price - center
                weight += bar.volume
                center += gap * (bar.volume / weight)
                moment += bar.volume * gap * (price - center)
            self.vwap.append(center)
            self.vwap_sd.append((max(0.0, moment) / weight) ** 0.5 if weight else 0.0)
            recent = bars[max(0, i - 13):i + 1]
            low = min(item.low for item in recent)
            high = max(item.high for item in recent)
            raw_k.append(100 * (bar.close - low) / (high - low) if high != low else 50.0)
        self.k = [fmean(raw_k[max(0, i - 2):i + 1]) for i in range(len(bars))]
        self.d = [fmean(self.k[max(0, i - 2):i + 1]) for i in range(len(bars))]


def hilo_direction(bars: Sequence[Candle], length: int) -> list[int]:
    state = [0] * length
    trend = 0
    for i in range(length, len(bars)):
        prior = bars[i - length:i]
        if bars[i].close > fmean(bar.high for bar in prior):
            trend = 1
        elif bars[i].close < fmean(bar.low for bar in prior):
            trend = -1
        state.append(trend)
    return state[:len(bars)]


def cross(previous: float, current: float) -> int:
    if previous <= 0 < current:
        return 1
    if previous >= 0 > current:
        return -1
    return 0


def ema_cross(f: Features, i: int, fast: int, slow: int) -> int:
    return cross(f.ema[fast][i - 1] - f.ema[slow][i - 1], f.ema[fast][i] - f.ema[slow][i])


def candle_stop(bar: Candle, direction: int) -> float:
    return bar.low - TICK if direction == 1 else bar.high + TICK


def candle_trigger(bar: Candle, direction: int) -> float:
    return bar.high + TICK if direction == 1 else bar.low - TICK


def strength(bar: Candle, direction: int) -> bool:
    return direction * (bar.close - bar.open) > 0 and abs(bar.close - bar.open) >= 0.6 * (bar.high - bar.low)


def keltner_cross(f: Features, i: int) -> Signal | None:
    side = ema_cross(f, i, 5, 21)
    trend = f.ema[72]
    if not side or min(side * (f.ema[21][i] - trend[i]), side * (trend[i] - trend[i - 5])) <= 0:
        return None
    center = f.ema[20][i]
    width = 2.5 * f.atr[i]
    return Signal(side, center - side * (width + TICK), target=center + side * width)


def next_vwap_level(f: Features, i: int, side: int) -> float | None:
    center, width = f.vwap[i], f.vwap_sd[i]
    if width <= 0:
        return None
    offset = side * (f.bars[i].close - center)
    for multiple in (-1, 0, 1, 2):
        if multiple * width > offset:
            return center + side * multiple * width
    return None


def macd_cross(f: Features, i: int, *, minimum_histogram: float = 10) -> Signal | None:
    side = ema_cross(f, i, 5, 21)
    bar = f.bars[i]
    hist = f.crossover_histogram[i]
    if (not side or f.hilo[5][i] != side or not strength(bar, side)
            or side * hist <= 0 or side * hist < minimum_histogram
            or side * (hist - f.crossover_histogram_ema[i]) <= 0):
        return None
    target = next_vwap_level(f, i, side)
    return Signal(side, candle_stop(bar, side), candle_trigger(bar, side), target) if target else None


def hilo_vwap(f: Features, i: int) -> Signal | None:
    trend = f.hilo[9]
    side = trend[i]
    bar = f.bars[i]
    if not side or side != trend[i - 1] or side == trend[i - 2] or side * (bar.close - bar.open) <= 0:
        return None
    target = next_vwap_level(f, i, side)
    return Signal(side, candle_stop(bar, side), target=target) if target else None


def dma_pullback(f: Features, i: int) -> Signal | None:
    line, bars = f.ema[9], f.bars
    # MME9 deslocada para a frente vale MME9[i-1] no candle i.
    for start in range(i - 2, i - 7, -1):
        side = cross(line[start - 1] - line[start - 2], line[start] - line[start - 1])
        if not side or any(side * (bars[j].close - bars[j].open) <= 0 for j in (start, start + 1)):
            continue
        if any(side * (line[j] - line[j - 1]) <= 0 for j in range(start, i + 1)):
            continue
        touched = (bars[i].low <= line[i - 1] <= bars[i].high)
        if touched and side * f.macd[i] > 0 and side * (bars[i].close - line[i]) > 0:
            return Signal(side, candle_stop(bars[i], side), reward_risk=1.0)
    return None


def candle_breakout(f: Features, i: int) -> Signal | None:
    bar = f.bars[i]
    for side in (1, -1):
        if strength(bar, side) and side * (bar.close - f.ema[21][i]) > 0:
            trigger = candle_trigger(bar, side)
            return Signal(side, candle_stop(bar, side), trigger=trigger,
                          target=trigger + side * (bar.high - bar.low))
    return None


def hammer_fib(f: Features, i: int) -> Signal | None:
    bar = f.bars[i]
    body = max(abs(bar.close - bar.open), TICK)
    lower, upper = min(bar.open, bar.close) - bar.low, bar.high - max(bar.open, bar.close)
    for side, wick, other in ((1, lower, upper), (-1, upper, lower)):
        if wick < 2 * body or other > body or side * (f.ema[9][i - 1] - f.ema[9][i - 4]) >= 0:
            continue
        trigger = candle_trigger(bar, side)
        target = trigger + side * 1.618 * (bar.high - bar.low)
        return Signal(side, candle_stop(bar, side), trigger=trigger, target=target)
    return None


def engulfing(f: Features, i: int) -> Signal | None:
    before, bar = f.bars[i - 1:i + 1]
    if min(bar.open, bar.close) > min(before.open, before.close) or max(bar.open, bar.close) < max(before.open, before.close):
        return None
    for side in (1, -1):
        if (side * (bar.close - bar.open) > 0 > side * (before.close - before.open)
                and side * (f.ema[9][i - 1] - f.ema[9][i - 4]) < 0):
            stop = min(before.low, bar.low) - TICK if side == 1 else max(before.high, bar.high) + TICK
            return Signal(side, stop, trigger=candle_trigger(bar, side))
    return None


def mean_return(f: Features, i: int, *, cci: Sequence[float] | None = None) -> Signal | None:
    bar, prior = f.bars[i], f.bars[i - 1]
    last20 = [item.close for item in f.bars[i - 20:i]]
    mid, bb = fmean(last20), 2 * pstdev(last20)
    kel = 2.5 * f.atr[i - 1]
    for side in (1, -1):
        edge = min(mid - bb, f.ema[20][i - 1] - kel) if side == 1 else max(mid + bb, f.ema[20][i - 1] + kel)
        confirmed = (side * (f.rsi[i - 1] - 50) <= -20 if cci is None
                     else side * cci[i - 1] <= -100 < side * cci[i])
        if (side * (prior.close - edge) <= 0 < side * (bar.close - edge)
                and confirmed):
            stop = min(prior.low, bar.low) - TICK if side == 1 else max(prior.high, bar.high) + TICK
            return Signal(side, stop, target=f.ema[7][i])
    return None


def williams(f: Features, i: int, *, recovery: bool = False) -> Signal | None:
    line = f.ema[9]
    side = cross(line[i - 1] - line[i - 2], line[i] - line[i - 1])
    bar = f.bars[i]
    confirmed = (side * (f.k[i - 1] - 50) < -30 <= side * (f.k[i] - 50) if recovery
                 else side * (f.k[i] - f.d[i]) > 0)
    if side and strength(bar, side) and confirmed:
        trigger = candle_trigger(bar, side)
        return Signal(side, candle_stop(bar, side), trigger=trigger,
                      target=trigger + side * 1.618 * (bar.high - bar.low))
    return None


def rsi_breakout(f: Features, i: int, *, rsi: Sequence[float] | None = None) -> Signal | None:
    bar, prior = f.bars[i], f.bars[i - 1]
    line = f.ema[21]
    side = cross(prior.close - line[i - 1], bar.close - line[i])
    rsi = f.rsi if rsi is None else rsi
    if side and side * (rsi[i] - 50) >= 5 and side * (rsi[i] - rsi[i - 1]) > 0:
        return Signal(side, candle_stop(bar, side), trigger=candle_trigger(bar, side))
    return None


@dataclass(frozen=True, slots=True)
class StrategyAgent:
    key: str
    minutes: int
    warmup: int
    rule: Callable[[Features, int], Signal | None]

    def signals(self, features: Features) -> dict[int, Signal]:
        return {(i + 1) * self.minutes: signal for i in range(self.warmup - 1, len(features.bars))
                if (signal := self.rule(features, i)) is not None}


AGENTS = (
    StrategyAgent("mme_keltner", 1, 73, keltner_cross),
    StrategyAgent("mme_macd_hilo_vwap", 1, 65, macd_cross),
    StrategyAgent("hilo_vwap_bandas", 1, 20, hilo_vwap),
    StrategyAgent("mme_deslocada", 5, 35, dma_pullback),
    StrategyAgent("rompimento_candle", 15, 22, candle_breakout),
    StrategyAgent("martelo_fibonacci", 5, 15, hammer_fib),
    StrategyAgent("engolfo", 5, 15, engulfing),
    StrategyAgent("retorno_media", 1, 25, mean_return),
    StrategyAgent("williams_91", 5, 20, williams),
    StrategyAgent("ifr_rompimento", 5, 22, rsi_breakout),
)
