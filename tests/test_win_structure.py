import unittest
from dataclasses import replace
from datetime import datetime, timedelta

from daytrade_bot.domain import Candle
from daytrade_bot.market_data import Session
from daytrade_bot.strategies.masuda import Signal
from daytrade_bot.strategies.win_structure import (
    STRUCTURE_AGENTS, StructureFeatures, choch_with_m5, choch_with_volume, gap_signals, structure_signals,
)
from daytrade_bot.win_replay import BASE, WINDOW, prepare, run


START = datetime(2026, 1, 5, 9, tzinfo=WINDOW.tz)
PIVOTS = ((98, 102, 100), (97, 104, 100), (96, 110, 100), (97, 107, 100), (98, 105, 100))
TREND = (*PIVOTS, (100, 114, 113), (103, 119, 111), (104, 115, 111), (106, 113, 111))
RETEST = (*TREND, (112, 123, 122), (118, 123, 121))


def ohlc(rows, *, minutes=2):
    return tuple(Candle(START + timedelta(minutes=i * minutes), opening * 5, high * 5, low * 5, close * 5, 100)
                 for i, (opening, high, low, close) in enumerate(rows))


def ranges(rows):
    return ohlc((close, high, low, close) for low, high, close in rows)


class WinStructureTest(unittest.TestCase):
    def test_pivot_confirmation_and_one_sweep_per_pivot(self):
        candles = ranges((*PIVOTS, (100, 111, 106), (100, 112, 107)))
        self.assertEqual(structure_signals(candles[:5])["varredura_pivo"], {})
        self.assertEqual(structure_signals(candles)["varredura_pivo"], {
            5: Signal(-1, stop=560, trigger=495),
        })
        two_sided = ranges((*PIVOTS, (95, 111, 101)))
        self.assertEqual(structure_signals(two_sided)["varredura_pivo"], {})

    def test_bos_retest_requires_later_candle_and_disregards_invalidated_level(self):
        self.assertEqual(structure_signals(ranges(RETEST))["bos_reteste"], {
            10: Signal(1, stop=585, trigger=620),
        })
        invalid = (*RETEST[:10], (117, 121, 119), (118, 125, 122))
        self.assertEqual(structure_signals(ranges(invalid))["bos_reteste"], {})

    def test_choch_requires_a_prior_sweep_and_discards_revisited_extreme(self):
        candles = ranges((*TREND, (103, 120, 113), (92, 113, 94)))
        self.assertEqual(structure_signals(candles)["choch_varredura"], {
            10: Signal(-1, stop=605, trigger=455),
        })
        for rows in ((*TREND, (92, 113, 94)), (*TREND, (103, 120, 113), (92, 120, 94))):
            self.assertEqual(structure_signals(ranges(rows))["choch_varredura"], {})

    def test_choch_m5_filter_uses_only_the_last_closed_m5(self):
        bars = ranges((*((160, 160, 160),) * 47, *TREND, (103, 120, 113), (92, 113, 94)))
        signal_index = len(bars) - 1  # Fechamento M2 às 10h56, último M5 fechado às 10h55.
        falling = [(200 - i,) * 4 for i in range(23)]
        invalid_future = (400,) * 4
        for context in (falling, [*falling, invalid_future]):
            features = StructureFeatures(bars, 2, context_m5=ohlc(context, minutes=5))
            self.assertEqual(choch_with_m5(features, signal_index), Signal(-1, stop=605, trigger=455))
        rising = [(200 + i,) * 4 for i in range(23)]
        features = StructureFeatures(bars, 2, context_m5=ohlc((*rising, (10,) * 4), minutes=5))
        self.assertIsNone(choch_with_m5(features, signal_index))

    def test_choch_volume_filter_requires_strictly_above_prior_average(self):
        bars = ranges((*((160, 160, 160),) * 12, *TREND, (103, 120, 113), (92, 113, 94)))
        signal_index = len(bars) - 1
        self.assertIsNone(choch_with_volume(StructureFeatures(bars, 2), signal_index))
        lifted = (*bars[:-1], replace(bars[-1], volume=101))
        self.assertEqual(choch_with_volume(StructureFeatures(lifted, 2), signal_index),
                         Signal(-1, stop=605, trigger=455))
        short_history = lifted[4:]
        self.assertIsNone(choch_with_volume(StructureFeatures(short_history, 2), len(short_history) - 1))

    def test_gap_mirrors_direction_and_is_consumed_by_first_touch_or_expiry(self):
        initial = ((100, 103, 99, 101), (101, 111, 100, 110), (110, 113, 107, 111))
        retest = (107, 111, 105, 109)
        after = (108, 111, 105, 110)
        self.assertEqual(gap_signals(ohlc((*initial, retest, after))), {3: Signal(1, stop=510, trigger=560)})
        mirrored = ((250 - opening, 250 - low, 250 - high, 250 - close)
                    for opening, high, low, close in (*initial, retest, after))
        self.assertEqual(gap_signals(ohlc(mirrored)), {3: Signal(-1, stop=740, trigger=690)})
        self.assertEqual(gap_signals(ohlc((*initial, (107, 111, 103, 109), after))), {})
        self.assertEqual(gap_signals(ohlc((*initial, *((110, 112, 109, 110),) * 8, retest))), {})

    def test_agents_keep_past_signals_when_future_bars_arrive(self):
        candles = (
            ranges(RETEST),
            ranges((*TREND, (103, 120, 113), (92, 113, 94))),
            ohlc(((100, 103, 99, 101), (101, 111, 100, 110), (110, 113, 107, 111),
                  (107, 111, 105, 109), (109, 114, 106, 111))),
        )
        for agent in STRUCTURE_AGENTS:
            signal_count = 0
            for sample in candles:
                full = agent.signals(StructureFeatures(sample, agent.minutes))
                signal_count += len(full)
                for end in range(1, len(sample)):
                    past = agent.signals(StructureFeatures(sample[:end], agent.minutes))
                    self.assertEqual(past, {minute: s for minute, s in full.items() if minute <= end * agent.minutes})
            self.assertGreater(signal_count, 0, agent.key)

    def test_replay_first_eligible_entry_is_after_the_signal_candle(self):
        rows = []
        for low, high, close in (*RETEST, (121, 127, 121)):
            rows.extend(((close, high, low, close), (close, close, close, close)))
        rows.extend(((121, 121, 121, 121),) * (WINDOW.bars - len(rows)))
        session = Session(START.date(), ohlc(rows, minutes=1))
        (day,) = days = prepare((session,), structure_tutorials=True)
        self.assertTrue(all(agent.key in day.signals for agent in STRUCTURE_AGENTS))
        self.assertEqual(day.signals["bos_reteste_m2"], {22: Signal(1, stop=585, trigger=620)})
        (trade,) = run(days, "bos_reteste_m2", BASE, contextual=True).trades
        self.assertEqual(trade.entry.timestamp, START + timedelta(minutes=22))


if __name__ == "__main__":
    unittest.main()
