import unittest

from daytrade_bot.brokers.paper import PaperBroker
from daytrade_bot.domain import OrderIntent, Side


class PaperBrokerTest(unittest.TestCase):
    def test_round_trip_tracks_position_and_equity(self) -> None:
        broker = PaperBroker(initial_cash=1000, slippage_bps=0, fee_bps=0)
        broker.update_price("ABC", 10)
        broker.submit(OrderIntent("ABC", Side.BUY, 10, stop_loss=9))
        broker.update_price("ABC", 12)
        broker.submit(OrderIntent("ABC", Side.SELL, 10, stop_loss=9))
        self.assertEqual(0, broker.position_quantity("ABC"))
        self.assertEqual(20, broker.realized_pnl)
        self.assertEqual(1020, broker.equity())


if __name__ == "__main__":
    unittest.main()
