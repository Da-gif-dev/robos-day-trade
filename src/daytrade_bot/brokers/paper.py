from __future__ import annotations

import math
from datetime import datetime, timezone

from ..domain import Fill, OrderIntent, Position, Side


class PaperBroker:
    """Simulador determinístico de preenchimento imediato; não acessa rede."""

    def __init__(self, initial_cash: float = 100_000.0, slippage_bps: float = 2.0, fee_bps: float = 1.0) -> None:
        if not math.isfinite(initial_cash) or initial_cash <= 0:
            raise ValueError("saldo inicial deve ser positivo e finito")
        if not 0 <= slippage_bps < 10_000 or not 0 <= fee_bps < 10_000:
            raise ValueError("custos da corretora fora do intervalo aceito")
        self.cash = initial_cash
        self.slippage_bps = slippage_bps
        self.fee_bps = fee_bps
        self.positions: dict[str, Position] = {}
        self.prices: dict[str, float] = {}
        self.fills: list[Fill] = []
        self.realized_pnl = 0.0

    def update_price(self, symbol: str, price: float) -> None:
        if not math.isfinite(price) or price <= 0:
            raise ValueError("preço deve ser positivo e finito")
        self.prices[symbol] = price

    def position_quantity(self, symbol: str) -> float:
        return self.positions.get(symbol, Position(symbol)).quantity

    def submit(self, order: OrderIntent, timestamp: datetime | None = None) -> Fill:
        valid_side = order.side is Side.BUY or order.side is Side.SELL
        if not valid_side or not math.isfinite(order.quantity) or order.quantity <= 0:
            raise ValueError("ordem simulada inválida")
        market = self.prices.get(order.symbol)
        if market is None:
            raise ValueError(f"sem preço para {order.symbol}")
        direction = 1.0 if order.side is Side.BUY else -1.0
        price = market * (1.0 + direction * self.slippage_bps / 10_000.0)
        notional = price * order.quantity
        fee = notional * self.fee_bps / 10_000.0
        if not math.isfinite(notional + fee):
            raise ValueError("valor financeiro fora do intervalo aceito")
        position = self.positions.setdefault(order.symbol, Position(order.symbol))
        previous_qty = position.quantity
        signed_qty = direction * order.quantity
        realized = 0.0

        if previous_qty == 0 or previous_qty * signed_qty > 0:
            total_qty = abs(previous_qty) + order.quantity
            position.average_price = (
                abs(previous_qty) * position.average_price + order.quantity * price
            ) / total_qty
        else:
            closed_qty = min(abs(previous_qty), order.quantity)
            realized = closed_qty * (price - position.average_price) * (1.0 if previous_qty > 0 else -1.0)
            if order.quantity > abs(previous_qty):
                position.average_price = price

        position.quantity = previous_qty + signed_qty
        if abs(position.quantity) < 1e-12:
            position.quantity = 0.0
            position.average_price = 0.0

        self.cash += -notional - fee if order.side is Side.BUY else notional - fee
        self.realized_pnl += realized - fee
        fill = Fill(
            timestamp=timestamp or datetime.now(timezone.utc),
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=price,
            fee=fee,
            realized_pnl=realized - fee,
        )
        self.fills.append(fill)
        return fill

    def equity(self) -> float:
        marked = sum(p.quantity * self.prices.get(symbol, p.average_price) for symbol, p in self.positions.items())
        return self.cash + marked
