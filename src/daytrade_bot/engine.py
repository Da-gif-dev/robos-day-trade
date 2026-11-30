from __future__ import annotations

from dataclasses import asdict

from .brokers.paper import PaperBroker
from .domain import Candle
from .risk import RiskManager, RiskState
from .strategies.sma_crossover import SmaCrossover


class BacktestEngine:
    def __init__(self, broker: PaperBroker, strategy: SmaCrossover, risk: RiskManager) -> None:
        self.broker = broker
        self.strategy = strategy
        self.risk = risk
        self.history: list[Candle] = []
        self.rejections: list[dict[str, object]] = []

    def on_candle(self, candle: Candle) -> None:
        self.history.append(candle)
        self.broker.update_price(self.strategy.symbol, candle.close)
        current = self.broker.position_quantity(self.strategy.symbol)
        order = self.strategy.generate(self.history, current)
        if order is None:
            return
        state = RiskState(
            daily_realized_pnl=self.broker.realized_pnl,
            positions={symbol: position.quantity for symbol, position in self.broker.positions.items()},
            orders_today=len(self.broker.fills),
        )
        reasons = self.risk.validate(order, candle.close, state)
        if reasons:
            self.rejections.append({"timestamp": candle.timestamp.isoformat(), "order": asdict(order), "reasons": reasons})
            return
        self.broker.submit(order, candle.timestamp)

    def summary(self) -> dict[str, object]:
        return {
            "ending_equity": round(self.broker.equity(), 2),
            "cash": round(self.broker.cash, 2),
            "realized_pnl_after_fees": round(self.broker.realized_pnl, 2),
            "fills": len(self.broker.fills),
            "rejections": len(self.rejections),
            "positions": {symbol: position.quantity for symbol, position in self.broker.positions.items()},
        }
