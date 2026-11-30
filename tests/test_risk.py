import unittest

from daytrade_bot.domain import OrderIntent, Side
from daytrade_bot.risk import RiskManager, RiskPolicy, RiskState


class RiskManagerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = RiskManager(RiskPolicy(
            allowed_symbols=frozenset({"WIN"}), max_position_qty=2,
            max_notional_per_order=1000, max_daily_loss=100,
            max_open_positions=1, max_orders_per_day=3,
            require_stop_loss=True, allow_short=False,
        ))

    def test_accepts_order_inside_limits(self) -> None:
        order = OrderIntent("WIN", Side.BUY, 1, stop_loss=90)
        self.assertEqual([], self.manager.validate(order, 100, RiskState()))

    def test_rejects_missing_stop_and_daily_loss(self) -> None:
        order = OrderIntent("WIN", Side.BUY, 1, stop_loss=None)
        reasons = self.manager.validate(order, 100, RiskState(daily_realized_pnl=-100))
        self.assertIn("stop_loss_required", reasons)
        self.assertIn("daily_loss_limit_reached", reasons)

    def test_rejects_uncovered_short(self) -> None:
        order = OrderIntent("WIN", Side.SELL, 1, stop_loss=110)
        self.assertIn("short_not_allowed", self.manager.validate(order, 100, RiskState()))


if __name__ == "__main__":
    unittest.main()
