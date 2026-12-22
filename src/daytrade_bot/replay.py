from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from statistics import fmean, stdev
from typing import Sequence

from .agents import ExecutionAgent, Friction, Guardrails, RiskAgent, SignalAgent, StrategySpec
from .domain import Candle, Fill, OrderIntent, Side
from .market_data import Session


@dataclass(frozen=True, slots=True)
class Metrics:
    trades: int
    net_pnl: float
    net_return_pct: float
    max_drawdown_pct: float
    profit_factor: float | None
    win_rate_pct: float
    payoff_ratio: float | None
    exposure_pct: float
    commissions: float


@dataclass(frozen=True, slots=True)
class RoundTrip:
    entry: Fill
    exit: Fill
    exit_reason: str
    net_pnl: float


@dataclass(frozen=True, slots=True)
class SessionAudit:
    day: date
    net_pnl: float
    end_equity: float
    halted: bool


class AuditAgent:
    def __init__(self, initial_cash: float) -> None:
        self.trades: list[RoundTrip] = []
        self.sessions: list[SessionAudit] = []
        self.rejections: dict[str, int] = {}
        self.bars = 0
        self.exposed_bars = 0
        self.peak = initial_cash
        self.drawdown = 0.0
        self.initial_cash = initial_cash

    def mark(self, equity: float) -> None:
        self.peak = max(self.peak, equity)
        self.drawdown = max(self.drawdown, 1 - equity / self.peak)

    def reject(self, reason: str) -> None:
        self.rejections[reason] = self.rejections.get(reason, 0) + 1

    def metrics(self) -> Metrics:
        net_pnl = sum(day.net_pnl for day in self.sessions)
        wins = [trade.net_pnl for trade in self.trades if trade.net_pnl > 0]
        losses = [-trade.net_pnl for trade in self.trades if trade.net_pnl < 0]
        return Metrics(
            trades=len(self.trades),
            net_pnl=net_pnl,
            net_return_pct=100 * net_pnl / self.initial_cash,
            max_drawdown_pct=100 * self.drawdown,
            profit_factor=sum(wins) / sum(losses) if losses else None,
            win_rate_pct=100 * len(wins) / max(1, len(self.trades)),
            payoff_ratio=fmean(wins) / fmean(losses) if wins and losses else None,
            exposure_pct=100 * self.exposed_bars / max(1, self.bars),
            commissions=sum(trade.entry.fee + trade.exit.fee for trade in self.trades),
        )

    def performance(self) -> dict:
        """Métricas descritivas do lote, com taxa de referência diária zero."""
        longest = streak = 0
        for trade in self.trades:
            streak = streak + 1 if trade.net_pnl < 0 else 0
            longest = max(longest, streak)

        returns: list[float] = []
        previous = self.initial_cash
        for day in self.sessions:
            if previous <= 0:
                returns.clear()
                break
            returns.append(day.net_pnl / previous)
            previous = day.end_equity

        sharpe = sortino = calmar = None
        sessions_per_year = 252
        if len(returns) >= 2:
            mean = fmean(returns)
            volatility = stdev(returns)
            downside = math.sqrt(fmean(min(r, 0) ** 2 for r in returns))
            annual_scale = math.sqrt(sessions_per_year)
            sharpe = mean * annual_scale / volatility if volatility else None
            sortino = mean * annual_scale / downside if downside else None
            if len(returns) >= 60 and previous > 0 and self.drawdown > 0:
                annual_return = math.expm1(math.log(previous / self.initial_cash) * sessions_per_year / len(returns))
                calmar = annual_return / self.drawdown
        return {
            "expectancy_per_trade": fmean(trade.net_pnl for trade in self.trades) if self.trades else None,
            "max_consecutive_losses": longest,
            "sharpe_annualized": sharpe,
            "sortino_annualized": sortino,
            "calmar_annualized": calmar,
            "return_sessions": len(returns),
            "sessions_per_year": sessions_per_year,
        }


@dataclass(frozen=True, slots=True)
class PendingSignal:
    side: Side
    due: int
    reference: float


@dataclass(frozen=True, slots=True)
class OpenTrade:
    entry: Fill
    stop: float


class ReplayEngine:
    def __init__(
        self, symbol: str, spec: StrategySpec, rules: Guardrails,
        costs: Friction, step_minutes: int,
    ) -> None:
        self.symbol = symbol
        self.risk = RiskAgent(symbol, rules, costs)
        self.signal = SignalAgent(spec)
        self.execution = ExecutionAgent(symbol, rules, costs)
        self.audit = AuditAgent(rules.initial_cash)
        self.rules = rules
        self.costs = costs
        self.step = timedelta(minutes=step_minutes)

    def run(self, sessions: Sequence[Session]) -> AuditAgent:
        for session in sessions:
            if self.audit.sessions and session.day <= self.audit.sessions[-1].day:
                raise ValueError("sessão repetida ou fora de ordem no replay")
            self._run_session(session)
        return self.audit

    def _run_session(self, session: Session) -> None:
        broker = self.execution.broker
        starting_cash = broker.cash
        starting_fills = len(broker.fills)
        starting_trades = len(self.audit.trades)
        open_trade: OpenTrade | None = None
        pending: PendingSignal | None = None
        halted = False
        history: list[Candle] = []
        last_index = len(session.candles) - 1

        for index, bar in enumerate(session.candles):
            broker.update_price(self.symbol, bar.open)
            opening_equity = broker.equity()
            self.audit.mark(opening_equity)
            halted |= opening_equity - starting_cash <= -self.rules.max_daily_loss
            due = pending if pending and pending.due == index else None
            if due is not None:
                pending = None

            if open_trade is not None:
                reason = None
                if bar.open <= open_trade.stop:
                    reason = "stop_gap"
                elif halted:
                    reason = "daily_loss"
                elif due and due.side is Side.SELL:
                    reason = "exit_signal"
                if reason is not None:
                    self._close(session, index, open_trade, bar.open, bar.timestamp, reason)
                    open_trade = None
                    pending = None
            elif due and due.side is Side.BUY:
                if halted:
                    self.audit.reject("daily_loss")
                else:
                    order, reason = self.risk.entry(
                        bar.open, due.reference, self.signal.spec.stop_pct, broker.cash,
                        broker.cash - starting_cash, len(broker.fills) - starting_fills,
                    )
                    if order is None:
                        self.audit.reject(reason)
                    else:
                        fill = self.execution.submit(f"{session.day}:{index}:buy", order, bar.open, bar.timestamp)
                        if order.stop_loss is None:
                            raise RuntimeError("entrada sem stop")
                        open_trade = OpenTrade(fill, order.stop_loss)

            exposed = open_trade is not None
            if open_trade is not None and bar.low <= open_trade.stop:
                self._close(session, index, open_trade, open_trade.stop, bar.timestamp, "stop_intrabar")
                open_trade = None
                pending = None
            if open_trade is not None and index == last_index:
                self._close(session, index, open_trade, bar.close, bar.timestamp + self.step, "session_close")
                open_trade = None
                pending = None

            broker.update_price(self.symbol, bar.close)
            closing_equity = broker.equity()
            self.audit.mark(closing_equity)
            halted |= closing_equity - starting_cash <= -self.rules.max_daily_loss
            self.audit.bars += 1
            self.audit.exposed_bars += int(exposed)
            history.append(bar)
            fill_index = index + 1 + self.costs.extra_delay_bars
            if not halted and pending is None and fill_index <= last_index:
                side = self.signal.decide(history, open_trade is not None)
                if side is Side.SELL or (side is Side.BUY and fill_index < last_index):
                    pending = PendingSignal(side, fill_index, bar.close)

        if broker.position_quantity(self.symbol) != 0:
            raise RuntimeError("posição aberta após o encerramento")
        net_pnl = math.fsum(trade.net_pnl for trade in self.audit.trades[starting_trades:])
        if not math.isclose(broker.cash, starting_cash + net_pnl, rel_tol=0, abs_tol=1e-3):
            raise RuntimeError("fluxo de caixa e operações divergiram no replay")
        self.audit.sessions.append(SessionAudit(session.day, net_pnl, broker.cash, halted))

    def _close(
        self, session: Session, index: int, trade: OpenTrade,
        price: float, timestamp: datetime, reason: str,
    ) -> None:
        order = OrderIntent(self.symbol, Side.SELL, trade.entry.quantity, None, reason=reason)
        fill = self.execution.submit(f"{session.day}:{index}:sell", order, price, timestamp)
        self.audit.trades.append(RoundTrip(
            trade.entry, fill, reason, trade.entry.realized_pnl + fill.realized_pnl,
        ))
