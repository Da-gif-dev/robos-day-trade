from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True, slots=True)
class Candle:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    def __post_init__(self) -> None:
        if not all(math.isfinite(price) and price > 0 for price in (self.open, self.high, self.low, self.close)):
            raise ValueError("OHLC deve ser positivo e finito")
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("candle OHLC inconsistente")
        if not math.isfinite(self.volume) or self.volume < 0:
            raise ValueError("volume deve ser finito e não negativo")


@dataclass(frozen=True, slots=True)
class OrderIntent:
    symbol: str
    side: Side
    quantity: float
    stop_loss: float | None
    take_profit: float | None = None
    reason: str = "strategy"


@dataclass(frozen=True, slots=True)
class Fill:
    timestamp: datetime
    symbol: str
    side: Side
    quantity: float
    price: float
    fee: float
    realized_pnl: float


@dataclass(slots=True)
class Position:
    symbol: str
    quantity: float = 0.0
    average_price: float = 0.0
