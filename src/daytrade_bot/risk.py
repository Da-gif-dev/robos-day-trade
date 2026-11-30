from __future__ import annotations

import math
from dataclasses import dataclass, field

from .domain import OrderIntent, Side


@dataclass(frozen=True, slots=True)
class RiskPolicy:
    allowed_symbols: frozenset[str]
    max_position_qty: float
    max_notional_per_order: float
    max_daily_loss: float
    max_open_positions: int
    max_orders_per_day: int
    require_stop_loss: bool = True
    allow_short: bool = False


@dataclass(frozen=True, slots=True)
class RiskState:
    daily_realized_pnl: float = 0.0
    positions: dict[str, float] = field(default_factory=dict)
    orders_today: int = 0


class RiskManager:
    def __init__(self, policy: RiskPolicy) -> None:
        self.policy = policy

    def validate(self, order: OrderIntent, market_price: float, state: RiskState) -> list[str]:
        reasons: list[str] = []
        if order.symbol not in self.policy.allowed_symbols:
            reasons.append("symbol_not_allowed")
        if not math.isfinite(market_price) or market_price <= 0:
            reasons.append("invalid_market_price")
        if not math.isfinite(order.quantity) or order.quantity <= 0:
            reasons.append("invalid_quantity")
            return reasons
        if state.daily_realized_pnl <= -self.policy.max_daily_loss:
            reasons.append("daily_loss_limit_reached")
        if state.orders_today >= self.policy.max_orders_per_day:
            reasons.append("daily_order_limit_reached")
        if market_price > 0 and order.quantity * market_price > self.policy.max_notional_per_order:
            reasons.append("order_notional_limit")

        current = state.positions.get(order.symbol, 0.0)
        signed = order.quantity if order.side is Side.BUY else -order.quantity
        projected = current + signed
        if abs(projected) > self.policy.max_position_qty:
            reasons.append("position_quantity_limit")
        if projected < 0 and not self.policy.allow_short:
            reasons.append("short_not_allowed")

        currently_open = sum(1 for qty in state.positions.values() if qty != 0)
        opens_new = current == 0 and projected != 0
        if opens_new and currently_open >= self.policy.max_open_positions:
            reasons.append("open_positions_limit")

        if self.policy.require_stop_loss and order.stop_loss is None:
            reasons.append("stop_loss_required")
        elif order.stop_loss is not None:
            if not math.isfinite(order.stop_loss) or order.stop_loss <= 0:
                reasons.append("invalid_stop_loss")
            elif order.side is Side.BUY and order.stop_loss >= market_price:
                reasons.append("buy_stop_must_be_below_market")
            elif order.side is Side.SELL and current <= 0 and order.stop_loss <= market_price:
                reasons.append("short_stop_must_be_above_market")

        return reasons
