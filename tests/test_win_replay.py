import unittest
from datetime import datetime, timedelta

from daytrade_bot.domain import Candle, Side
from daytrade_bot.market_data import Session
from daytrade_bot.strategies.masuda import AGENTS, Features, Signal, aggregate
from daytrade_bot.win_replay import BASE, STRESS, WINDOW, PreparedDay, Prices, run, ticks


class WinReplayTest(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 1, 5, 9, tzinfo=WINDOW.tz)

    def day(self, signals, *bars):
        candles = tuple(Candle(self.start + timedelta(minutes=i), *(5 * x for x in values), 100)
                        for i, values in enumerate(bars))
        return PreparedDay(Session(self.start.date(), candles), tuple(Prices(*values) for values in bars),
                           {"rompimento_candle": signals})

    def test_native_tick_and_adverse_fill_with_both_levels_in_minute(self):
        day = self.day({1: Signal(1, stop=900, target=1105)}, (200, 201, 199, 200),
                       (200, 222, 179, 202), (202, 205, 200, 202))
        (trade,) = run((day,), "rompimento_candle", BASE).trades
        self.assertEqual(trade.entry.timestamp, self.start + timedelta(minutes=1))
        self.assertEqual(trade.entry.price, 1005)
        self.assertEqual(trade.exit.price, 895)
        self.assertEqual(trade.exit_reason, "stop_intrabar")
        self.assertEqual(trade.net_pnl, -23)
        with self.assertRaises(ValueError):
            ticks(1001)

    def test_short_delay_and_session_close_cash(self):
        day = self.day({1: Signal(-1, stop=1100, target=850)}, (200, 201, 199, 200),
                       (199, 201, 199, 200), (198, 201, 195, 196), (196, 198, 190, 191))
        audit = run((day,), "rompimento_candle", STRESS)
        (trade,) = audit.trades
        self.assertEqual(trade.entry.side, Side.SELL)
        self.assertEqual(trade.exit.side, Side.BUY)
        self.assertEqual(trade.entry.timestamp, self.start + timedelta(minutes=2))
        self.assertEqual(trade.exit.timestamp, self.start + timedelta(minutes=4))
        self.assertEqual(trade.net_pnl, 1)
        self.assertEqual(audit.sessions[0].end_equity, 25_001)

    def test_stop_entry_ignores_target_touched_only_before_close(self):
        day = self.day({1: Signal(1, stop=950, target=1100, trigger=1010)}, (200, 201, 199, 200),
                       (199, 225, 196, 205), (204, 208, 203, 206))
        (trade,) = run((day,), "rompimento_candle", BASE).trades
        self.assertEqual(trade.entry.price, 1015)
        self.assertEqual(trade.exit.price, 1025)
        self.assertEqual(trade.exit_reason, "fim_da_janela")

    def test_all_agents_are_causal_at_closed_bar_boundary(self):
        bars = []
        for i in range(480):
            price = 150_000 + (i % 17 - 8) * 30
            bars.append(Candle(self.start + timedelta(minutes=i), price, price + 10, price - 10,
                               price + (5 if i % 2 else -5), i % 7 + 1))
        self.assertEqual(len({agent.key for agent in AGENTS}), 10)
        split = 450
        for agent in AGENTS:
            with self.subTest(agent=agent.key):
                complete = agent.signals(Features(aggregate(bars, agent.minutes)))
                prefix = agent.signals(Features(aggregate(bars[:split], agent.minutes)))
                self.assertEqual(prefix, {at: s for at, s in complete.items() if at <= split})


if __name__ == "__main__":
    unittest.main()
