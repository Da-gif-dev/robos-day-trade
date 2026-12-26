"""Replay local intradiário de um contrato WIN, comprado ou vendido."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Sequence

from .domain import Fill, Side
from .instruments import WIN, Costs
from .market_data import Session
from .replay import AuditAgent, RoundTrip, SessionAudit
from .strategies.masuda import AGENTS, TICK, Features, Signal, aggregate
from .strategies.masuda_refined import REFINED_AGENTS, RefinedFeatures
from .strategies.win_baselines import BASELINE_AGENTS
from .strategies.win_structure import FILTERED_CHOCH_AGENTS, STRUCTURE_AGENTS, StructureFeatures
from .strategies.win_tutorials import (
    AFTERNOON_TUTORIAL_AGENTS, FILTERED_TUTORIAL_AGENTS, KELTNER_TUTORIAL_AGENTS, OPENING_TUTORIAL_AGENTS,
    PATTERN_TUTORIAL_AGENTS, REVERSAL_TUTORIAL_AGENTS, TUTORIAL_AGENTS, TutorialFeatures,
)
from .win_risk import LEGACY_WIN_RISK, WinRiskPolicy

WINDOW = WIN.research_session
REAL_PER_TICK = WIN.tick_value
INITIAL_CASH = LEGACY_WIN_RISK.initial_cash
EQUITY_FLOOR = LEGACY_WIN_RISK.equity_floor
MAX_NOTIONAL = LEGACY_WIN_RISK.max_notional
TRADE_RISK = LEGACY_WIN_RISK.trade_loss
DAILY_LOSS = LEGACY_WIN_RISK.daily_loss
MAX_TRADES = LEGACY_WIN_RISK.max_trades
MAX_CHASE_TICKS = LEGACY_WIN_RISK.max_chase_ticks
CONTEXT_MINUTES = 30
TREND_EFFICIENCY = 0.25
RANGE_EFFICIENCY = 0.30
CONTEXT = {
    "mme_keltner": "seguir", "mme_macd_hilo_vwap": "seguir", "mme_deslocada": "seguir",
    "rompimento_candle": "seguir", "ifr_rompimento": "seguir",
    "hilo_vwap_bandas": "reverter", "martelo_fibonacci": "reverter", "engolfo": "reverter",
    "williams_91": "reverter", "retorno_media": "lateral",
}


BASE = Costs(1, 0.50, 0)
STRESS = Costs(2, 1.0, 1)


@dataclass(frozen=True, slots=True)
class Prices:
    opening: int
    high: int
    low: int
    close: int


@dataclass(frozen=True, slots=True)
class PreparedDay:
    session: Session
    prices: tuple[Prices, ...]
    signals: dict[str, dict[int, Signal]]
    dma_slope: dict[int, float] | None = None


@dataclass(frozen=True, slots=True)
class Pending:
    signal: Signal
    first: int
    last: int
    reference: int


@dataclass(frozen=True, slots=True)
class Position:
    fill: Fill
    direction: int
    entry: int
    stop: int
    target: int


def ticks(price: float) -> int:
    result = round(price / TICK)
    if result <= 0 or not math.isclose(price, result * TICK, rel_tol=0, abs_tol=1e-6):
        raise ValueError("candle WIN com preço fora da grade de 5 pontos")
    return result


def regime_at(prices: Sequence[Prices], at: int) -> tuple[int, float]:
    history = prices[at - CONTEXT_MINUTES:at]
    movement = history[-1].close - history[0].opening
    distance = abs(history[0].close - history[0].opening)
    distance += sum(abs(bar.close - previous.close) for previous, bar in zip(history, history[1:]))
    direction = (movement > 0) - (movement < 0)
    return direction, abs(movement) / distance if distance else 0.0


def context_allows(key: str, signal: Signal, regime: tuple[int, float]) -> bool:
    direction, efficiency = regime
    rule = CONTEXT[key]
    if rule == "lateral":
        return efficiency <= RANGE_EFFICIENCY
    expected = signal.direction if rule == "seguir" else -signal.direction
    return expected == direction and efficiency >= TREND_EFFICIENCY


def prepare(
    sessions: Sequence[Session], *, contextual: bool = False, refined: bool = False,
    signal_minutes: int | None = None, tutorials: bool = False, filtered_tutorials: bool = False,
    pattern_tutorials: bool = False, reversal_tutorials: bool = False, opening_tutorials: bool = False,
    keltner_tutorials: bool = False, structure_tutorials: bool = False, choch_tutorials: bool = False,
    baselines: bool = False, afternoon_tutorials: bool = False,
) -> tuple[PreparedDay, ...]:
    structure_tutorials = structure_tutorials or choch_tutorials
    tutorials = (tutorials or filtered_tutorials or pattern_tutorials or reversal_tutorials
                 or opening_tutorials or keltner_tutorials or structure_tutorials or afternoon_tutorials)
    agents = TUTORIAL_AGENTS if tutorials else REFINED_AGENTS if refined else AGENTS
    if baselines:
        if tutorials or refined or contextual or signal_minutes is not None:
            raise ValueError("os baselines têm periodicidades e regras próprias")
        agents = BASELINE_AGENTS
    if filtered_tutorials:
        agents = (*agents, *FILTERED_TUTORIAL_AGENTS)
    if pattern_tutorials:
        agents = (*agents, *PATTERN_TUTORIAL_AGENTS)
    if reversal_tutorials:
        agents = (*agents, *REVERSAL_TUTORIAL_AGENTS)
    if opening_tutorials:
        if signal_minutes is not None:
            raise ValueError("o rompimento da abertura usa as periodicidades próprias M2 e M5")
        agents = (*agents, *OPENING_TUTORIAL_AGENTS)
    if keltner_tutorials:
        if signal_minutes is not None:
            raise ValueError("o retorno ao Keltner usa as periodicidades próprias M2 e M5")
        agents = (*agents, *KELTNER_TUTORIAL_AGENTS)
    if structure_tutorials:
        if contextual or refined or signal_minutes is not None:
            raise ValueError("a estrutura usa periodicidades e regras próprias em M2 e M5")
        agents = (*agents, *STRUCTURE_AGENTS)
    if choch_tutorials:
        agents = (*agents, *FILTERED_CHOCH_AGENTS)
    if afternoon_tutorials:
        if contextual or refined or signal_minutes is not None:
            raise ValueError("o rompimento da congestão da tarde usa periodicidades e regras próprias em M2 e M5")
        agents = (*agents, *AFTERNOON_TUTORIAL_AGENTS)
    if signal_minutes not in (None, 1, 2, 5):
        raise ValueError("compare sinais dos agentes em 1, 2 ou 5 minutos")
    if signal_minutes is not None:
        agents = tuple(replace(agent, minutes=signal_minutes) for agent in agents)
    prepared = []
    for session in sessions:
        if len(session.candles) != WINDOW.bars or (prepared and session.day <= prepared[-1].session.day):
            raise ValueError("replay WIN requer sessões completas, únicas e em ordem")
        candles = session.candles
        prices = tuple(Prices(ticks(bar.open), ticks(bar.high), ticks(bar.low), ticks(bar.close)) for bar in candles)
        signals = {}
        dma_slope = None
        for minutes in {agent.minutes for agent in agents}:
            bars = aggregate(candles, minutes)
            if tutorials:
                context_m5 = aggregate(candles, 5) if (filtered_tutorials or choch_tutorials) and minutes == 2 else ()
                feature_type = StructureFeatures if structure_tutorials else TutorialFeatures
                features = feature_type(bars, minutes, context_m5=context_m5, keltner=keltner_tutorials)
            else:
                features = (RefinedFeatures if refined else Features)(bars)
            if refined and any(agent.key == "mme_deslocada" and agent.minutes == minutes for agent in agents):
                line = features.ema[9]
                dma_slope = {(i + 1) * minutes: line[i] - line[i - 1] for i in range(1, len(line))}
            for agent in agents:
                if agent.minutes == minutes:
                    found = agent.signals(features)
                    if (contextual or refined) and not (refined and agent.key == "mme_keltner"):
                        found = {at: signal for at, signal in found.items() if at >= CONTEXT_MINUTES
                                 and context_allows(agent.key, signal, regime_at(prices, at))}
                    signals[agent.key] = found
        prepared.append(PreparedDay(session, prices, signals, dma_slope))
    return tuple(prepared)


def entry_reference(order: Pending, price: Prices, costs: Costs) -> tuple[int, bool] | None:
    signal = order.signal
    if signal.limit is not None:
        level = ticks(signal.limit)
        side = signal.direction
        extreme = price.low if side > 0 else price.high
        if side * (level - extreme) >= costs.price_ticks:
            return level, side * (level - price.opening) < costs.price_ticks
        return None
    if signal.trigger is None:
        return price.opening, False
    level = ticks(signal.trigger)
    if signal.direction == 1:
        if price.high >= level:
            return max(price.opening, level), price.opening < level
    elif price.low <= level:
        return min(price.opening, level), price.opening > level
    return None


def open_position(
    order: Pending, raw: int, stamp: datetime, starting_cash: float, cash: float, costs: Costs,
    *, risk: WinRiskPolicy = LEGACY_WIN_RISK, week_open: float | None = None,
) -> tuple[Position | None, str]:
    signal = order.signal
    direction = signal.direction
    entry = raw if signal.limit is not None else raw + direction * costs.price_ticks
    stop = math.floor(signal.stop / TICK) if direction > 0 else math.ceil(signal.stop / TICK)
    if signal.target is None:
        target = entry + direction * math.ceil(direction * (entry - stop) * signal.reward_risk)
    else:
        target = math.floor(signal.target / TICK) if direction > 0 else math.ceil(signal.target / TICK)
    loss = (direction * (entry - stop) + costs.price_ticks) * REAL_PER_TICK + 2 * costs.fee
    gain = (direction * (target - entry) - costs.price_ticks) * REAL_PER_TICK - 2 * costs.fee
    if abs(raw - order.reference) > risk.max_chase_ticks:
        return None, "gap_ou_preco_distante"
    if min(stop, target, entry) <= 0 or direction * (raw - stop) <= 0 or gain <= 0:
        return None, "stop_ou_alvo_invalido_apos_execucao"
    veto = risk.veto(loss=loss, gain=gain, cash=cash, day_open=starting_cash,
                     week_open=starting_cash if week_open is None else week_open, notional=entry * REAL_PER_TICK)
    if veto:
        return None, veto
    fill = Fill(stamp, WIN.symbol, Side.BUY if direction > 0 else Side.SELL,
                1, entry * TICK, costs.fee, -costs.fee)
    return Position(fill, direction, entry, stop, target), "accepted"


def exit_reference(position: Position, price: Prices, intrabar_entry: bool) -> tuple[int, str] | None:
    side = position.direction
    adverse = price.low if side > 0 else price.high
    favorable = price.high if side > 0 else price.low
    if not intrabar_entry and side * (price.opening - position.stop) <= 0:
        return price.opening, "stop_gap"
    if not intrabar_entry and side * (price.opening - position.target) >= 0:
        return position.target, "alvo_na_abertura"
    if side * (adverse - position.stop) <= 0:
        return position.stop, "stop_intrabar"
    # Se a entrada ocorreu dentro do minuto, o extremo favorável pode ter vindo antes dela.
    possible = price.close if intrabar_entry else favorable
    if side * (possible - position.target) >= 0:
        return position.target, "alvo_intrabar"
    return None


def close_position(position: Position, raw: int, stamp: datetime, reason: str, costs: Costs) -> RoundTrip:
    side = position.direction
    exit_tick = raw - side * costs.price_ticks
    pnl = side * (exit_tick - position.entry) * REAL_PER_TICK
    fill = Fill(stamp, position.fill.symbol, Side.SELL if side > 0 else Side.BUY, 1,
                exit_tick * TICK, costs.fee, pnl - costs.fee)
    return RoundTrip(position.fill, fill, reason, pnl - 2 * costs.fee)


def run(
    days: Sequence[PreparedDay], key: str, costs: Costs, *, contextual: bool = False,
    risk: WinRiskPolicy = LEGACY_WIN_RISK,
) -> AuditAgent:
    return run_schedule(days, (key,) * len(days), costs, contextual=contextual, risk=risk)


def run_schedule(
    days: Sequence[PreparedDay], choices: Sequence[str | None], costs: Costs, *,
    contextual: bool = False, earliest_signal: int = 0, risk: WinRiskPolicy = LEGACY_WIN_RISK,
) -> AuditAgent:
    minutes_by_key = {agent.key: agent.minutes for agent in (
        *AGENTS, *TUTORIAL_AGENTS, *FILTERED_TUTORIAL_AGENTS, *PATTERN_TUTORIAL_AGENTS,
        *REVERSAL_TUTORIAL_AGENTS, *OPENING_TUTORIAL_AGENTS, *KELTNER_TUTORIAL_AGENTS, *STRUCTURE_AGENTS,
        *FILTERED_CHOCH_AGENTS, *BASELINE_AGENTS, *AFTERNOON_TUTORIAL_AGENTS,
    )}
    audit = AuditAgent(risk.initial_cash)
    cash = week_open = risk.initial_cash
    week = None
    for day, key in zip(days, choices, strict=True):
        if audit.sessions and day.session.day <= audit.sessions[-1].day:
            raise ValueError("sessão repetida ou fora de ordem no replay WIN")
        starting_cash = cash
        iso_year, iso_week, _ = day.session.day.isocalendar()
        if week != (iso_year, iso_week):
            week, week_open = (iso_year, iso_week), cash
        prior_trades = len(audit.trades)
        position: Position | None = None
        pending: Pending | None = None
        signals = day.signals[key] if key is not None else {}
        if earliest_signal:
            signals = {minute: signal for minute, signal in signals.items() if minute >= earliest_signal}
        last_index = len(day.prices) - 1
        audit.bars += len(day.prices)
        for i, price in enumerate(day.prices):
            stopped = risk.halt(cash=cash, day_open=starting_cash, week_open=week_open,
                                trades=len(audit.trades) - prior_trades)
            if position is None and stopped:
                if risk != LEGACY_WIN_RISK and any(minute >= i for minute in signals):
                    audit.reject(stopped)
                break
            if not signals and position is None:
                break
            intrabar_entry = False
            timestamp = day.session.candles[i].timestamp
            if position is None and i < last_index:
                # Um novo sinal só substitui um gatilho vencido. Nunca inverte posição aberta.
                if (pending is not None and pending.signal.limit is not None and day.dma_slope is not None
                        and i <= pending.last and i in day.dma_slope
                        and pending.signal.direction * day.dma_slope[i] <= 0):
                    audit.reject("limite_cancelado_por_inclinacao")
                    pending = None
                if i in signals and (pending is None or i > pending.last):
                    signal = signals[i]
                    first = i + costs.delay
                    level = signal.trigger if signal.limit is None else signal.limit
                    last = first if level is None else first + 2 * minutes_by_key[key] - 1
                    reference = ticks(level) if level is not None else day.prices[i - 1].close
                    pending = Pending(signal, first, last, reference)
                if pending is not None and i <= pending.last:
                    entry = entry_reference(pending, price, costs) if i >= pending.first else None
                    if (entry is None and ((contextual and pending.signal.trigger is not None)
                                          or pending.signal.limit is not None)):
                        side = pending.signal.direction
                        adverse = price.low if side > 0 else price.high
                        if side * (adverse * TICK - pending.signal.stop) <= 0:
                            audit.reject("gatilho_invalidado_antes_da_entrada")
                            pending = None
                    if entry is not None:
                        raw, intrabar_entry = entry
                        position, reason = open_position(pending, raw, timestamp, starting_cash, cash, costs,
                                                         risk=risk, week_open=week_open)
                        if position is None:
                            audit.reject(reason)
                        pending = None

            if position is None:
                continue
            audit.exposed_bars += 1
            direction = position.direction
            if not intrabar_entry:
                audit.mark(cash + direction * (price.opening - position.entry) * REAL_PER_TICK - costs.fee)
            decision = exit_reference(position, price, intrabar_entry)
            if decision is None and i == last_index:
                decision = price.close, "fim_da_janela"
                timestamp += timedelta(minutes=1)
            if decision is not None:
                raw_exit, reason = decision
                trade = close_position(position, raw_exit, timestamp, reason, costs)
                cash += trade.net_pnl
                audit.trades.append(trade)
                audit.mark(cash)
                position = None
            else:
                adverse = price.low if direction > 0 else price.high
                audit.mark(cash + direction * (adverse - position.entry) * REAL_PER_TICK - costs.fee)
        if position is not None:
            raise RuntimeError("posição WIN aberta após a janela simulada")
        net = math.fsum(trade.net_pnl for trade in audit.trades[prior_trades:])
        if not math.isclose(cash, starting_cash + net, abs_tol=1e-6, rel_tol=0):
            raise RuntimeError("caixa WIN divergiu dos negócios simulados")
        audit.sessions.append(SessionAudit(day.session.day, net, cash, net <= -risk.daily_loss))
    return audit
