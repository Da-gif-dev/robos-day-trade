"""Hipóteses de estrutura para candles fechados do WIN, reiniciadas por pregão."""

from dataclasses import dataclass
from functools import partial
from typing import Sequence

from ..domain import Candle
from .masuda import TICK, Signal, StrategyAgent, candle_stop, candle_trigger, strength
from .win_tutorials import TutorialFeatures, above_prior_volume, aligned_with_closed_m5

PIVOT_RADIUS = 2
BOS_RETEST_BARS = 5
SWEEP_CONFIRM_BARS = 6
FVG_RETEST_BARS = 8
SIDES = (1, -1)


@dataclass(frozen=True, slots=True)
class Level:
    side: int
    price: float
    index: int


def edge(bar: Candle, side: int) -> float:
    return bar.high if side > 0 else bar.low


def stop_entry(bar: Candle, side: int, *, stop: float | None = None) -> Signal:
    return Signal(side, candle_stop(bar, side) if stop is None else stop, trigger=candle_trigger(bar, side))


def structure_signals(bars: Sequence[Candle]) -> dict[str, dict[int, Signal]]:
    bos_retests, sweeps, changes = {}, {}, {}
    pivots: dict[int, float] = {}
    swept: set[int] = set()
    trend = 0
    retest: Level | None = None
    reversal: Level | None = None
    for i, bar in enumerate(bars):
        broken = [side for side, level in pivots.items() if side * (bar.close - level) >= TICK]
        if retest is not None:
            side = retest.side
            if (i - retest.index > BOS_RETEST_BARS or -side in broken
                    or side * (bar.close - retest.price) <= 0):
                retest = None
            elif side * (edge(bar, -side) - retest.price) <= 0:
                bos_retests[i] = stop_entry(bar, side)
                retest = None
        if reversal is not None and (i - reversal.index > SWEEP_CONFIRM_BARS
                                     or reversal.side * (edge(bar, -reversal.side) - reversal.price) <= 0):
            reversal = None

        if len(broken) == 1:
            (side,) = broken
            if trend == side:
                retest = Level(side, pivots[side], i)
            elif trend == -side and reversal is not None and reversal.side == side:
                changes[i] = stop_entry(bar, side, stop=reversal.price - side * TICK)
            trend = side
            reversal = None
        for side in broken:
            pivots.pop(side)

        if not broken:
            rejected = [side for side, level in pivots.items()
                        if side not in swept and side * (edge(bar, side) - level) >= TICK
                        and side * (bar.close - level) < 0]
            swept.update(rejected)
            if len(rejected) == 1:
                (side,) = rejected
                sweeps[i] = stop_entry(bar, -side)
                reversal = Level(-side, edge(bar, side), i)

        # A última barra vizinha acaba de fechar. O pivô só vale no próximo candle.
        if i >= 2 * PIVOT_RADIUS:
            neighbors = bars[i - 2 * PIVOT_RADIUS:i + 1]
            for side in SIDES:
                extremes = [side * edge(neighbor, side) for neighbor in neighbors]
                pivot = extremes.pop(PIVOT_RADIUS)
                if pivot > max(extremes):
                    pivots[side] = side * pivot
                    swept.discard(side)
    return {"bos_reteste": bos_retests, "varredura_pivo": sweeps, "choch_varredura": changes}


@dataclass(frozen=True, slots=True)
class Gap:
    near: float
    far: float
    index: int


def gap_signals(bars: Sequence[Candle]) -> dict[int, Signal]:
    active: dict[int, Gap] = {}
    signals = {}
    for i in range(2, len(bars)):
        first, middle, bar = bars[i - 2:i + 1]
        touched = []
        for side in SIDES:
            near, far = edge(bar, -side), edge(first, side)
            previous = active.get(side)
            if previous is not None:
                if i - previous.index > FVG_RETEST_BARS:
                    active.pop(side)
                elif side * (near - previous.near) <= 0:
                    active.pop(side)
                    if side * (near - previous.far) > 0 and side * (bar.close - previous.near) > 0:
                        touched.append(stop_entry(bar, side, stop=previous.far - side * TICK))
            if side * (near - far) >= TICK and strength(middle, side):
                active[side] = Gap(near, far, i)
        if len(touched) == 1:
            signals[i] = touched[0]
    return signals


class StructureFeatures(TutorialFeatures):
    def __init__(self, bars: Sequence[Candle], minutes: int, *, context_m5: Sequence[Candle] = (),
                 keltner: bool = False) -> None:
        super().__init__(bars, minutes, context_m5=context_m5, keltner=keltner)
        self.structure = {**structure_signals(bars), "fvg_reteste": gap_signals(bars)}


def structure_rule(features: StructureFeatures, i: int, *, rule: str) -> Signal | None:
    return features.structure[rule].get(i)


def choch_with_m5(f: StructureFeatures, i: int) -> Signal | None:
    signal = structure_rule(f, i, rule="choch_varredura")
    if signal and aligned_with_closed_m5(f, i, signal.direction):
        return signal
    return None


def choch_with_volume(f: StructureFeatures, i: int) -> Signal | None:
    signal = structure_rule(f, i, rule="choch_varredura")
    if signal and above_prior_volume(f, i):
        return signal
    return None


STRUCTURE_AGENTS = tuple(
    StrategyAgent(f"{rule}_m{minutes}", minutes, 3, partial(structure_rule, rule=rule))
    for minutes in (2, 5)
    for rule in ("bos_reteste", "varredura_pivo", "choch_varredura", "fvg_reteste")
)

FILTERED_CHOCH_AGENTS = (
    StrategyAgent("choch_varredura_m2_contexto_m5", 2, 3, choch_with_m5),
    StrategyAgent("choch_varredura_m2_volume", 2, 3, choch_with_volume),
)
