"""Famílias simples e auditáveis para o torneio do WIN."""

from functools import partial
from statistics import fmean, pstdev

from ..domain import Candle
from .masuda import TICK, Features, Signal, StrategyAgent, candle_stop, candle_trigger, ema_cross, strength
from .win_tutorials import LAST_OPEN_SIGNAL_MINUTE, OPEN_RANGE_MINUTES, opening_breakout


def triggered(bar: Candle, side: int) -> Signal:
    return Signal(side, candle_stop(bar, side), trigger=candle_trigger(bar, side))


def trend(f: Features, i: int, *, fast: int, slow: int) -> Signal | None:
    side = ema_cross(f, i, fast, slow)
    return triggered(f.bars[i], side) if side else None


def mean_reversion(f: Features, i: int) -> Signal | None:
    prior = [b.close for b in f.bars[i - 20:i]]
    center = fmean(prior)
    width = 2 * pstdev(prior)
    previous, bar = f.bars[i - 1:i + 1]
    if width > 0 and previous.close < center - width < bar.close < center:
        return triggered(bar, 1)
    if width > 0 and previous.close > center + width > bar.close > center:
        return triggered(bar, -1)
    return None


def vwap_pullback(f: Features, i: int) -> Signal | None:
    previous, bar = f.bars[i - 1:i + 1]
    level = f.vwap[i - 1]
    if level <= 0 or not bar.low <= level <= bar.high:
        return None
    for side in (1, -1):
        if (side * (f.ema[9][i - 1] - f.ema[21][i - 1]) > 0
                and min(side * (previous.close - level), side * (bar.close - level)) > 0
                and strength(bar, side)):
            return triggered(bar, side)
    return None


def opening_reversal(f: Features, i: int) -> Signal | None:
    if (i + 1) * 5 > LAST_OPEN_SIGNAL_MINUTE:
        return None
    opening = f.bars[:OPEN_RANGE_MINUTES // 5]
    low, high = min(b.low for b in opening), max(b.high for b in opening)
    bar = f.bars[i]
    if not low < bar.close < high:
        return None
    failed_up, failed_down = bar.high >= high + TICK, bar.low <= low - TICK
    if failed_up != failed_down:
        return triggered(bar, -1 if failed_up else 1)
    return None


def momentum(f: Features, i: int) -> Signal | None:
    previous, bar = f.bars[i - 1:i + 1]
    reference = f.bars[i - 6].close
    for side in (1, -1):
        level = reference + side * f.atr[i - 1] * 2
        if side * (previous.close - level) <= 0 < side * (bar.close - level) and strength(bar, side):
            return triggered(bar, side)
    return None


def volatility(f: Features, i: int, *, multiple: float) -> Signal | None:
    prior, bar = f.bars[i - 1:i + 1]
    if f.atr[i - 1] <= 0 or bar.high - bar.low < multiple * f.atr[i - 1]:
        return None
    if bar.close > prior.high and strength(bar, 1):
        return triggered(bar, 1)
    if bar.close < prior.low and strength(bar, -1):
        return triggered(bar, -1)
    return None


BASELINE_AGENTS = (
    StrategyAgent("tendencia_9_21", 5, 22, partial(trend, fast=9, slow=21)),
    StrategyAgent("tendencia_12_26", 5, 27, partial(trend, fast=12, slow=26)),
    StrategyAgent("reversao_bandas", 5, 21, mean_reversion),
    StrategyAgent("rompimento_abertura", 2, OPEN_RANGE_MINUTES // 2 + 1, partial(opening_breakout, minutes=2)),
    StrategyAgent("pullback_vwap", 5, 22, vwap_pullback),
    StrategyAgent("reversao_abertura", 5, OPEN_RANGE_MINUTES // 5 + 1, opening_reversal),
    StrategyAgent("momentum_atr", 5, 22, momentum),
    StrategyAgent("expansao_atr_15", 5, 22, partial(volatility, multiple=1.5)),
    StrategyAgent("expansao_atr_20", 5, 22, partial(volatility, multiple=2.0)),
)

BASELINE_LABELS = {
    "tendencia_9_21": "Cruzamento MME 9/21",
    "tendencia_12_26": "Cruzamento MME 12/26",
    "reversao_bandas": "Retorno à banda de 20 candles",
    "rompimento_abertura": "Rompimento da faixa inicial",
    "pullback_vwap": "Reteste da VWAP com tendência",
    "reversao_abertura": "Falha no rompimento da faixa inicial",
    "momentum_atr": "Aceleração de seis candles",
    "expansao_atr_15": "Expansão de amplitude 1,5 ATR",
    "expansao_atr_20": "Expansão de amplitude 2,0 ATR",
    "caixa": "Caixa",
}

SENSITIVITY_PAIRS = (("tendencia_9_21", "tendencia_12_26"), ("expansao_atr_15", "expansao_atr_20"))
