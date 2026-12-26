import csv
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from daytrade_bot.renko_research import PROFILES, TickReplay, TradePrint, replay
from daytrade_bot.strategies.renko import Brick, PullbackRenko, RenkoBuilder
from daytrade_bot.win_calendar import CONFIRMATION, RENKO_PRIOR
from daytrade_bot.win_replay import WINDOW


class RenkoResearchTest(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 1, 5, 9, tzinfo=WINDOW.tz)

    def trade(self, offset, price):
        return TradePrint(self.start + timedelta(seconds=offset), "WING26", price)

    def test_six_r_has_five_tick_body_six_tick_continuation_and_eleven_tick_reversal(self):
        builder = RenkoBuilder(6)
        self.assertEqual(builder.update(100), ())
        self.assertEqual(builder.update(105), ())
        self.assertEqual(builder.update(106), (Brick(101, 106, 1),))
        self.assertEqual(builder.update(118), (Brick(107, 112, 1), Brick(113, 118, 1)))
        self.assertEqual(builder.update(108), ())
        self.assertEqual(builder.update(107), (Brick(112, 107, -1),))

    def test_limit_delayed_stressed_and_exit_uses_real_gap(self):
        engine = TickReplay(PROFILES["stress"])
        event = self.trade(0, 30_100)
        engine.observe(event)
        engine.replace_limit((1, 30_000), event)
        engine.observe(self.trade(0, 29_990))
        self.assertIsNone(engine.position)
        engine.observe(self.trade(1, 29_999))
        self.assertIsNone(engine.position)
        engine.observe(self.trade(1, 29_998))
        self.assertIsNotNone(engine.position)
        engine.observe(self.trade(2, 29_970))
        (result,) = engine.audit.trades
        self.assertEqual(result.exit.price, 29_968 * 5)
        self.assertEqual(result.exit.symbol, "WING26")
        self.assertEqual(result.net_pnl, -34)

    def test_limit_fill_that_gaps_beyond_stop_counts_the_loss(self):
        engine = TickReplay(PROFILES["base"])
        engine.replace_limit((-1, 30_000), self.trade(0, 29_990))
        engine.observe(self.trade(1, 30_050))
        (result,) = engine.audit.trades
        self.assertEqual(result.exit_reason, "gap_no_stop_na_entrada")
        self.assertEqual(result.net_pnl, -52)

    def test_keltner_target_is_frozen_and_keeps_the_same_stop(self):
        fixed = TickReplay(PROFILES["base"])
        competing = TickReplay(PROFILES["base"])
        order = self.trade(0, 30_020)
        fixed.replace_limit((1, 30_000), order)
        competing.replace_limit((1, 30_000), order, target=30_010)
        competing.replace_limit((1, 30_000), self.trade(1, 30_019), target=30_015)
        for engine in (fixed, competing):
            engine.observe(self.trade(2, 29_998))
            self.assertEqual(engine.position.stop, 29_980)
            engine.observe(self.trade(3, 30_011))
        self.assertIsNotNone(fixed.position)
        self.assertIsNone(competing.position)
        self.assertEqual(competing.audit.trades[0].exit.price, 30_010 * 5)

    def test_expiry_is_checked_before_filling_at_five_minutes(self):
        limit = TickReplay(PROFILES["base"], limit_lifetime=timedelta(minutes=5))
        limit.replace_limit((1, 30_000), self.trade(0, 30_010))
        limit.replace_limit((1, 30_000), self.trade(299, 30_010))
        limit.observe(self.trade(300, 29_998))
        self.assertIsNone(limit.position)
        self.assertEqual(limit.audit.rejections, {"limite_expirado": 1})
        limit.replace_limit((1, 30_000), self.trade(301, 30_010))
        self.assertIsNone(limit.pending)
        limit.replace_limit((1, 29_999), self.trade(302, 30_010))
        self.assertEqual(limit.pending.price, 29_999)

    def test_slow_ema_uses_its_own_price_and_the_same_warmup(self):
        builder, strategy = RenkoBuilder(), PullbackRenko()
        builder.update(30_000)
        for i in range(1, 146):
            price = 30_000 + i * 6
            stamp = self.trade(i * 60, price).timestamp
            fast_entry = strategy.update(builder.update(price), stamp, price)
            slow_entry = strategy.limit_candidate(stamp, price, period=72)
            self.assertEqual(fast_entry is None, slow_entry is None)
        self.assertEqual((fast_entry[0], slow_entry[0]), (1, 1))
        self.assertLess(slow_entry[1], fast_entry[1])
        self.assertIsNone(strategy.limit_candidate(stamp, slow_entry[1], period=72))

    def test_renko_histogram_can_veto_entry_while_line_is_positive(self):
        strategy = PullbackRenko()
        strategy.side, strategy.trend_started = 1, self.start
        strategy.means = {12: 30_030, 21: 30_010, 26: 30_020, 55: 30_000}
        stamp = self.start + timedelta(hours=1)
        strategy.macd_signal = 22
        self.assertEqual(strategy.limit_candidate(stamp, 30_040), (1, 30_010))
        self.assertIsNone(strategy.limit_candidate(stamp, 30_040, histogram=True))
        strategy.macd_signal = 19
        self.assertEqual(strategy.limit_candidate(stamp, 30_040, histogram=True), (1, 30_010))

    def test_mid_ema_alignment_keeps_order_price_and_vetoes_wrong_middle(self):
        strategy = PullbackRenko()
        strategy.side, strategy.trend_started = 1, self.start
        strategy.means = {12: 30_030, 21: 30_010, 26: 30_020, 42: 29_980, 72: 29_990}
        stamp = self.start + timedelta(hours=1)
        self.assertEqual(strategy.limit_candidate(stamp, 30_040), (1, 30_010))
        self.assertIsNone(strategy.limit_candidate(stamp, 30_040, aligned_mid=True))
        strategy.means[42] = 30_000
        self.assertEqual(strategy.limit_candidate(stamp, 30_040, aligned_mid=True), (1, 30_010))

    def test_wave_filter_requires_each_of_the_four_means_in_strict_order(self):
        strategy = PullbackRenko()
        stamp = self.start + timedelta(hours=1)
        for side in (1, -1):
            strategy.side, strategy.trend_started = side, self.start
            strategy.means = {9: 30_000 + side * 30, 12: 30_000 + side * 20, 21: 30_000,
                              26: 30_000, 42: 30_000 - side * 10, 66: 30_000 - side * 20}
            price = 30_000 + side * 40
            self.assertEqual(strategy.limit_candidate(stamp, price, wave_alignment=True), (side, 30_000))
            strategy.means[9] = strategy.means[21]
            self.assertIsNone(strategy.limit_candidate(stamp, price, wave_alignment=True))

    def test_replay_consumes_sorted_prints_and_reports_completed_bricks(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ticks.csv"
            prices = [30_000 + i * 6 for i in range(146)] + [30_808, 30_844]
            with path.open("w", encoding="utf-8", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(("timestamp", "symbol", "price", "quantity"))
                for i, price in enumerate(prices):
                    trade = self.trade(i * 60, price)
                    writer.writerow((trade.timestamp.isoformat(), trade.symbol, price * 5, 1))
            result = replay((path,), "synthetic", details=True, compare_targets=True, compare_slow_entry=True,
                            compare_alignment=True, compare_waves=True)
        self.assertEqual(result["coverage"][0]["bricks"], 158)
        self.assertFalse(result["coverage"][0]["expected_session_edges_observed"])
        self.assertEqual(result["results"]["base"]["trades"], 1)
        self.assertEqual(result["results"]["base"]["net_pnl"], 29)
        self.assertEqual(result["target_comparison"]["both_stop_points"], 100)
        self.assertEqual(result["target_comparison"]["keltner"]["base"]["trades"], 1)
        self.assertEqual(result["entry_comparison"]["mme72_entry"]["base"]["trades"], 0)
        self.assertEqual(result["alignment_comparison"]["variant_ema_periods"], [21, 42, 72])
        self.assertEqual(result["alignment_comparison"]["ema_alignment"]["base"]["trades"], 1)
        self.assertEqual(result["wave_comparison"]["added_ema_periods"], [9, 21, 42, 66])
        self.assertEqual(result["wave_comparison"]["wave_alignment"]["base"]["trades"], 1)
        self.assertEqual(result["status"], "research_only")

    def test_selection_uses_only_previous_window_and_rejects_incomplete_sessions(self):
        second_day = self.start + timedelta(days=1)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ticks.csv"
            lock = Path(folder) / "ticks.selection.json"
            with path.open("w", encoding="utf-8", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(("timestamp", "symbol", "price", "quantity"))
                for stamp in (self.start, second_day):
                    writer.writerow((stamp.isoformat(), "WING26", 150_000, 1))
            result = replay((path,), "synthetic", holdout_start=second_day.date(),
                            fresh_after=self.start.date(), selection_path=lock, renko_anchor="contract")
            selection = json.loads(lock.read_text(encoding="utf-8"))
        self.assertEqual(selection["sessions"], 1)
        self.assertEqual(selection["selected"], "caixa")
        self.assertEqual(selection["renko_anchor"], "contract")
        self.assertFalse(result["coverage"][1]["anchor_carried"])
        self.assertFalse(result["chronological"]["holdout_coverage_ok"])
        self.assertEqual(result["status"], "research_only")

    def test_reserved_replay_blocks_missing_prior_dates_before_freeze(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ticks.csv"
            lock = Path(folder) / "ticks.selection.json"
            with path.open("w", encoding="utf-8", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(("timestamp", "symbol", "price", "quantity"))
                for day, symbol in ((RENKO_PRIOR.first, "WINV25"), (CONFIRMATION.first, "WING26")):
                    stamp = datetime.combine(day, WINDOW.start, WINDOW.tz)
                    writer.writerow((stamp.isoformat(), symbol, 150_000, 1))
            with self.assertRaisesRegex(ValueError, "fora do calendário reservado"):
                replay((path,), "synthetic", holdout_start=CONFIRMATION.first, fresh_after=RENKO_PRIOR.last,
                       selection_path=lock, reserved_q1=True)
            self.assertFalse(lock.exists())

    def test_contract_anchor_carries_only_within_the_same_contract(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ticks.csv"
            with path.open("w", encoding="utf-8", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(("timestamp", "symbol", "price", "quantity"))
                days = (("WING26", (100, 106, 110)), ("WING26", (112, 116)), ("WINJ26", (118, 123)))
                for offset, (symbol, prices) in enumerate(days):
                    for minute, tick in enumerate(prices):
                        stamp = self.start + timedelta(days=offset, minutes=minute)
                        writer.writerow((stamp.isoformat(), symbol, 5 * tick, 1))
            daily = replay((path,), "fixture sintética")
            carried = replay((path,), "fixture sintética", renko_anchor="contract")
        self.assertEqual([day["bricks"] for day in daily["coverage"]], [1, 0, 0])
        self.assertEqual([day["bricks"] for day in carried["coverage"]], [1, 1, 0])
        self.assertEqual([day["anchor_carried"] for day in carried["coverage"]], [False, True, False])
        self.assertEqual(carried["status"], "research_only")


if __name__ == "__main__":
    unittest.main()
