from __future__ import annotations

from ..domain import Candle, OrderIntent, Side


class SmaCrossover:
    """Exemplo educacional; não representa vantagem estatística comprovada."""

    def __init__(self, symbol: str, fast: int = 10, slow: int = 30, quantity: float = 1.0, stop_pct: float = 0.01) -> None:
        if not 1 <= fast < slow:
            raise ValueError("esperado 1 <= fast < slow")
        if quantity <= 0 or not 0 < stop_pct < 1:
            raise ValueError("parâmetros inválidos")
        self.symbol = symbol
        self.fast = fast
        self.slow = slow
        self.quantity = quantity
        self.stop_pct = stop_pct

    def generate(self, candles: list[Candle], current_position: float) -> OrderIntent | None:
        if len(candles) < self.slow + 1:
            return None
        closes = [c.close for c in candles[-self.slow - 1:]]
        fast_prev = sum(closes[-self.fast - 1 : -1]) / self.fast
        slow_prev = sum(closes[-self.slow - 1 : -1]) / self.slow
        fast_now = sum(closes[-self.fast :]) / self.fast
        slow_now = sum(closes[-self.slow :]) / self.slow
        price = closes[-1]

        if fast_prev <= slow_prev and fast_now > slow_now and current_position == 0:
            return OrderIntent(self.symbol, Side.BUY, self.quantity, price * (1 - self.stop_pct), reason="sma_cross_up")
        if fast_prev >= slow_prev and fast_now < slow_now and current_position > 0:
            return OrderIntent(self.symbol, Side.SELL, current_position, price * (1 - self.stop_pct), reason="sma_cross_down")
        return None
