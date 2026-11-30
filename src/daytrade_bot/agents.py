from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from statistics import fmean, pstdev
from typing import Literal, Sequence

from .brokers.paper import PaperBroker
from .domain import Candle, Fill, OrderIntent, Side
from .risk import RiskManager, RiskPolicy, RiskState

Family = Literal["trend", "breakout", "reversion"]


@dataclass(frozen=True, slots=True)
class StrategySpec:
    family: Family
    window: int
    stop_pct: float

    def __post_init__(self) -> None:
        if self.family not in ("trend", "breakout", "reversion"):
            raise ValueError("família de estratégia desconhecida")
        if self.window < 3 or not 0 < self.stop_pct < 1:
            raise ValueError("janela inválida ou stop fora do intervalo (0, 1)")

    @property
    def key(self) -> str:
        return f"{self.family}-{self.window}-{self.stop_pct:.4f}"


class SignalAgent:
    """Lê exclusivamente candles encerrados e decide entrada ou saída."""

    def __init__(self, spec: StrategySpec) -> None:
        self.spec = spec

    def decide(self, history: Sequence[Candle], holding: bool) -> Side | None:
        window = self.spec.window
        if len(history) <= window:
            return None
        price = history[-1].close
        previous = history[-window - 1 : -1]
        if self.spec.family == "trend":
            recent = [bar.close for bar in history[-window:]]
            center = fmean(recent)
            enter = price > center and fmean(recent[-max(2, window // 3):]) > center
            exit_ = price < center
        elif self.spec.family == "breakout":
            enter = price > max(bar.high for bar in previous)
            exit_ = price < min(bar.low for bar in previous[-max(2, window // 2):])
        else:
            closes = [bar.close for bar in previous]
            center = fmean(closes)
            enter = price < center - 1.5 * pstdev(closes)
            exit_ = price >= center
        if holding:
            return Side.SELL if exit_ else None
        return Side.BUY if enter else None


@dataclass(frozen=True, slots=True)
class Guardrails:
    initial_cash: float = 25_000.0
    risk_per_trade: float = 40.0
    max_daily_loss: float = 125.0
    max_notional: float = 5_000.0
    max_qty: int = 100
    max_orders: int = 12
    max_entry_gap_bps: float = 200.0

    def __post_init__(self) -> None:
        limits = (self.initial_cash, self.risk_per_trade, self.max_daily_loss,
                  self.max_notional, self.max_entry_gap_bps)
        if not all(0 < value <= 1e12 for value in limits):
            raise ValueError("limites de risco devem ser positivos e de até 1 trilhão de unidades")
        if self.max_qty < 1 or self.max_orders < 2:
            raise ValueError("quantidade mínima 1 e orçamento mínimo de 2 ordens")


@dataclass(frozen=True, slots=True)
class Friction:
    fee_bps: float = 2.0
    spread_bps: float = 4.0
    slippage_bps: float = 3.0
    extra_delay_bars: int = 0

    def __post_init__(self) -> None:
        costs = (self.fee_bps, self.spread_bps, self.slippage_bps)
        if not all(math.isfinite(cost) and 0 <= cost < 1_000 for cost in costs):
            raise ValueError("custos devem ficar entre 0 e 1.000 pontos-base")
        if self.extra_delay_bars < 0:
            raise ValueError("latência adicional não pode ser negativa")

    @property
    def impact(self) -> float:
        return (self.spread_bps / 2 + self.slippage_bps) / 10_000

    def adjusted_price(self, price: float, side: Side) -> float:
        return price * (1 + self.impact if side is Side.BUY else 1 - self.impact)

    def stressed(self) -> Friction:
        return Friction(self.fee_bps * 2, self.spread_bps * 2, self.slippage_bps * 2,
                        self.extra_delay_bars + 1)


class RiskAgent:
    """Dimensiona entradas por perda estimada e reserva uma ordem para a saída."""

    def __init__(self, symbol: str, rules: Guardrails, costs: Friction) -> None:
        self.symbol = symbol
        self.rules = rules
        self.costs = costs
        self.manager = RiskManager(RiskPolicy(
            frozenset({symbol}), rules.max_qty, rules.max_notional,
            rules.max_daily_loss, 1, rules.max_orders,
        ))

    def entry(
        self, price: float, reference: float, stop_pct: float, cash: float,
        daily_pnl: float, orders: int,
    ) -> tuple[OrderIntent | None, str]:
        if not all(0 < value <= 1e9 for value in (price, reference)) or not 0 < stop_pct < 1:
            return None, "invalid_entry_price_or_stop"
        if not math.isfinite(daily_pnl) or not math.isfinite(cash) or cash <= 0 or orders < 0:
            return None, "invalid_account_state"
        if daily_pnl <= -self.rules.max_daily_loss:
            return None, "daily_loss_limit_reached"
        if orders + 2 > self.rules.max_orders:
            return None, "exit_order_reserved"
        if abs(price / reference - 1) * 10_000 > self.rules.max_entry_gap_bps:
            return None, "opening_price_gap"
        stop = price * (1 - stop_pct)
        buy = self.costs.adjusted_price(price, Side.BUY)
        sell = self.costs.adjusted_price(stop, Side.SELL)
        fee_rate = self.costs.fee_bps / 10_000
        unit_risk = buy - sell + (buy + sell) * fee_rate
        budget = min(self.rules.risk_per_trade, self.rules.max_daily_loss + daily_pnl)
        quantity = math.floor(min(
            budget / unit_risk, cash / (buy * (1 + fee_rate)),
            self.rules.max_notional / buy, self.rules.max_qty,
        ))
        if quantity < 1:
            return None, "position_size_zero"
        order = OrderIntent(self.symbol, Side.BUY, quantity, stop, reason="entry_signal")
        reasons = self.manager.validate(order, buy, RiskState(daily_pnl, {}, orders))
        return (None, reasons[0]) if reasons else (order, "accepted")


class ExecutionAgent:
    """Usa uma corretora em memória e trata cada ordem como um evento único."""

    def __init__(self, symbol: str, rules: Guardrails, costs: Friction) -> None:
        self.symbol = symbol
        self.costs = costs
        self.broker = PaperBroker(rules.initial_cash, costs.impact * 10_000, costs.fee_bps)
        self._fills: dict[str, tuple[OrderIntent, float, datetime, Fill]] = {}

    def submit(self, event_id: str, order: OrderIntent, price: float, timestamp: datetime) -> Fill:
        if order.symbol != self.symbol:
            raise ValueError("ativo incompatível com a sessão")
        previous = self._fills.get(event_id)
        if previous is not None:
            if previous[:3] != (order, price, timestamp):
                raise ValueError("ordem divergente com a mesma chave")
            return previous[3]
        if not math.isfinite(price) or price <= 0 or timestamp.utcoffset() is None:
            raise ValueError("cotação ou horário de execução inválido")
        if not math.isfinite(order.quantity) or order.quantity <= 0:
            raise ValueError("quantidade inválida para execução simulada")
        position = self.broker.position_quantity(order.symbol)
        if order.side is Side.BUY:
            stop = order.stop_loss
            if position != 0 or stop is None or not 0 < stop < price:
                raise ValueError("entrada exige posição zerada e stop válido")
            adjusted = self.costs.adjusted_price(price, Side.BUY)
            debit = adjusted * order.quantity * (1 + self.costs.fee_bps / 10_000)
            if debit > self.broker.cash and not math.isclose(debit, self.broker.cash, rel_tol=0, abs_tol=1e-9):
                raise ValueError("saldo insuficiente em execução simulada")
        elif order.side is not Side.SELL or order.quantity > position:
            raise ValueError("saída excede posição simulada")
        self.broker.update_price(self.symbol, price)
        fill = self.broker.submit(order, timestamp)
        self._fills[event_id] = (order, price, timestamp, fill)
        return fill
