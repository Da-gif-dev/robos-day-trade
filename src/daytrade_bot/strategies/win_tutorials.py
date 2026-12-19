"""Duas formalizações de aulas para WIN em M2 e M5."""

from __future__ import annotations

from statistics import fmean
from typing import Sequence

from ..domain import Candle
from .masuda import TICK, Features, Signal, StrategyAgent, candle_stop, candle_trigger, cross, strength


def weighted_average(values: Sequence[float]) -> float:
    return sum(i * value for i, value in enumerate(values, 1)) / (len(values) * (len(values) + 1) / 2)


class TutorialFeatures(Features):
    def __init__(self, bars: Sequence[Candle], minutes: int) -> None:
        super().__init__(bars)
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
