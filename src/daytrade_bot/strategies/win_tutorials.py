"""Formalizações de aulas para WIN em M2 e M5."""

from __future__ import annotations

from functools import partial
from statistics import fmean
from typing import Sequence

from ..domain import Candle
from .masuda import TICK, Features, Signal, StrategyAgent, candle_stop, candle_trigger, cross, ema, strength

KELTNER_SLOW = 60
KELTNER_WIDTH = 2.0
M5_MIN_CLOSED = 22
VOLUME_LOOKBACK = 21


def weighted_average(values: Sequence[float]) -> float:
    return sum(i * value for i, value in enumerate(values, 1)) / (len(values) * (len(values) + 1) / 2)


class TutorialFeatures(Features):
    def __init__(self, bars: Sequence[Candle], minutes: int, *, context_m5: Sequence[Candle] = (),
                 keltner: bool = False) -> None:
        super().__init__(bars)
        if keltner:
            self.ema[KELTNER_SLOW] = ema([bar.close for bar in bars], KELTNER_SLOW)
        self.trend_m5 = []
        if context_m5:
            closes_m5 = [bar.close for bar in context_m5]
            fast_m5, slow_m5 = ema(closes_m5, 9), ema(closes_m5, 21)
            self.trend_m5 = [(fast > slow and fast > prev) - (fast < slow and fast < prev)
                             for fast, slow, prev in zip(fast_m5, slow_m5, (fast_m5[0], *fast_m5[:-1]))]
        if minutes == 2:
            closes = [bar.close for bar in bars]
            self.sma9 = [fmean(closes[max(0, i - 8):i + 1]) for i in range(len(closes))]
            hull_raw = [2 * weighted_average(closes[max(0, i - 24):i + 1])
                        - weighted_average(closes[max(0, i - 49):i + 1]) for i in range(len(closes))]
            self.hma50 = [weighted_average(hull_raw[max(0, i - 6):i + 1]) for i in range(len(closes))]


def aligned_pullback(f: TutorialFeatures, i: int) -> Signal | None:
    pullback, trigger = f.bars[i - 1:i + 1]
    fast, slow = f.sma9, f.hma50
    for side in (1, -1):
        if min(side * (fast[i] - slow[i]), side * (fast[i] - fast[i - 1]),
               side * (slow[i] - slow[i - 1]), side * (fast[i - 1] - slow[i - 1])) <= 0:
            continue
        if (pullback.low <= fast[i - 2] <= pullback.high and strength(trigger, side)
                and side * (trigger.close - fast[i]) > 0):
            return Signal(side, candle_stop(trigger, side), trigger=candle_trigger(trigger, side), reward_risk=1.0)
    return None


def pivot_breakout(f: TutorialFeatures, i: int) -> Signal | None:
    bars, fast, slow = f.bars, f.ema[9], f.ema[21]
    for side in (1, -1):
        extreme = [side * (bar.high if side > 0 else bar.low) for bar in bars[i - 2:i + 1]]
        if not extreme[1] > max(extreme[0], extreme[2]):
            continue
        pullback = bars[i].low if side > 0 else bars[i].high
        if min(side * (pullback - fast[i]), side * (bars[i].close - slow[i]),
               side * f.crossover_histogram[i]) <= 0:
            continue
        start = next((j for j in range(i - 2, i - 9, -1)
                      if cross(bars[j - 1].close - fast[j - 1], bars[j].close - fast[j]) == side), None)
        if start is None or any(side * (bars[j].close - fast[j]) <= 0 for j in range(start, i + 1)):
            continue
        return Signal(side, candle_stop(bars[i], side), trigger=side * (extreme[1] + TICK))
    return None


TUTORIAL_AGENTS = (
    StrategyAgent("atom_pullback_m2", 2, 57, aligned_pullback),
    StrategyAgent("masuda_pivo_m5", 5, 65, pivot_breakout),
)


def aligned_with_closed_m5(f: TutorialFeatures, i: int, direction: int) -> bool:
    closed_m5 = (i + 1) * 2 // 5
    return M5_MIN_CLOSED <= closed_m5 <= len(f.trend_m5) and f.trend_m5[closed_m5 - 1] == direction


def pullback_with_m5(f: TutorialFeatures, i: int) -> Signal | None:
    signal = aligned_pullback(f, i)
    if signal and aligned_with_closed_m5(f, i, signal.direction):
        return signal
    return None


def above_prior_volume(f: Features, i: int) -> bool:
    return (i >= VOLUME_LOOKBACK
            and f.bars[i].volume > fmean(bar.volume for bar in f.bars[i - VOLUME_LOOKBACK:i]))


def pivot_with_volume(f: TutorialFeatures, i: int) -> Signal | None:
    signal = pivot_breakout(f, i)
    if signal and above_prior_volume(f, i):
        return signal
    return None


FILTERED_TUTORIAL_AGENTS = (
    StrategyAgent("atom_pullback_m2_contexto_m5", 2, 57, pullback_with_m5),
    StrategyAgent("masuda_pivo_m5_volume", 5, 65, pivot_with_volume),
)


def inside_breakout(f: Features, i: int) -> Signal | None:
    mother, inside = f.bars[i - 1:i + 1]
    if not (mother.low < inside.low and inside.high < mother.high):
        return None
    line = f.ema[21]
    for side in (1, -1):
        if min(side * (line[i] - line[i - 3]), side * (inside.close - line[i])) > 0:
            return Signal(side, candle_stop(mother, side), trigger=candle_trigger(inside, side))
    return None


def three_candle_reversal(f: Features, i: int) -> Signal | None:
    first, pivot, third = f.bars[i - 2:i + 1]
    prior = f.bars[i - 5].close - first.close
    if pivot.low < min(first.low, third.low) and prior > 0:
        return Signal(1, candle_stop(pivot, 1), trigger=candle_trigger(third, 1))
    if pivot.high > max(first.high, third.high) and prior < 0:
        return Signal(-1, candle_stop(pivot, -1), trigger=candle_trigger(third, -1))
    return None


PATTERN_TUTORIAL_AGENTS = (
    StrategyAgent("inside_bar_m2", 2, 24, inside_breakout),
    StrategyAgent("reversao_123_m5", 5, 6, three_candle_reversal),
)


def three_bar_reversal(f: Features, i: int, *, harami: bool) -> Signal | None:
    first, pause, confirmation = f.bars[i - 2:i + 1]
    first_low, first_high = sorted((first.open, first.close))
    first_body = first_high - first_low
    pause_low, pause_high = sorted((pause.open, pause.close))
    if 2 * (pause_high - pause_low) > first_body:
        return None
    if harami and not (first_low < pause_low <= pause_high < first_high):
        return None
    midpoint = (first_low + first_high) / 2
    pause_midpoint = (pause_low + pause_high) / 2
    for side in (1, -1):
        if (side * (f.bars[i - 5].close - first.close) > 0 and strength(first, -side)
                and (harami or side * (pause_midpoint - midpoint) < 0)
                and strength(confirmation, side) and side * (confirmation.close - midpoint) > 0):
            return Signal(side, candle_stop(confirmation, side), trigger=candle_trigger(confirmation, side))
    return None


def confirmed_harami(f: Features, i: int) -> Signal | None:
    return three_bar_reversal(f, i, harami=True)


def confirmed_star(f: Features, i: int) -> Signal | None:
    return three_bar_reversal(f, i, harami=False)


REVERSAL_TUTORIAL_AGENTS = (
    StrategyAgent("harami_confirmado_m2", 2, 6, confirmed_harami),
    StrategyAgent("estrela_confirmada_m5", 5, 6, confirmed_star),
)


OPEN_RANGE_MINUTES = 30
LAST_OPEN_SIGNAL_MINUTE = 120


def opening_breakout(f: Features, i: int, *, minutes: int) -> Signal | None:
    opening_bars = OPEN_RANGE_MINUTES // minutes
    if i < opening_bars or (i + 1) * minutes > LAST_OPEN_SIGNAL_MINUTE:
        return None
    opening = f.bars[:opening_bars]
    low, high = min(bar.low for bar in opening), max(bar.high for bar in opening)
    if low == high or any(not low <= bar.close <= high for bar in f.bars[opening_bars:i]):
        return None
    confirmation = f.bars[i]
    if confirmation.close > high:
        return Signal(1, stop=high - TICK, trigger=candle_trigger(confirmation, 1))
    if confirmation.close < low:
        return Signal(-1, stop=low + TICK, trigger=candle_trigger(confirmation, -1))
    return None


OPENING_TUTORIAL_AGENTS = tuple(
    StrategyAgent(f"rompimento_abertura_m{minutes}", minutes, OPEN_RANGE_MINUTES // minutes + 1,
                  partial(opening_breakout, minutes=minutes))
    for minutes in (2, 5)
)


def keltner_pullback(f: Features, i: int) -> Signal | None:
    center, slow = f.ema[20][i], f.ema[KELTNER_SLOW][i]
    width = KELTNER_WIDTH * f.atr[i]
    bar = f.bars[i]
    if width <= 0:
        return None
    for side in (1, -1):
        if side * (center - slow) > 0 and side * (center - bar.close) > width:
            return Signal(side, candle_stop(bar, side), target=center)
    return None


KELTNER_TUTORIAL_AGENTS = tuple(
    StrategyAgent(f"keltner_retorno_m{minutes}", minutes, KELTNER_SLOW, keltner_pullback)
    for minutes in (2, 5)
)
