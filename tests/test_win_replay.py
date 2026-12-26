import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from daytrade_bot.domain import Candle, Side
from daytrade_bot.market_data import Session
from daytrade_bot.strategies.masuda import AGENTS, Features, Signal, aggregate
from daytrade_bot.strategies.masuda_refined import REFINED_AGENTS, RefinedFeatures, confirmed_hammer
from daytrade_bot.strategies.win_tutorials import (
    AFTERNOON_TUTORIAL_AGENTS, FILTERED_TUTORIAL_AGENTS, KELTNER_TUTORIAL_AGENTS, OPENING_TUTORIAL_AGENTS,
    PATTERN_TUTORIAL_AGENTS,
    REVERSAL_TUTORIAL_AGENTS, TUTORIAL_AGENTS, TutorialFeatures, keltner_pullback, weighted_average,
)
from daytrade_bot.replay import AuditAgent, SessionAudit
from daytrade_bot.win_research import LAST_REUSED_WIN, holdout_eligibility, require_unseen_holdout
from daytrade_bot.win_replay import BASE, STRESS, WINDOW, PreparedDay, Prices, context_allows, prepare, regime_at, run, ticks


class WinReplayTest(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 1, 5, 9, tzinfo=WINDOW.tz)

    def day(self, signals, *bars, key="rompimento_candle", dma_slope=None):
        candles = tuple(Candle(self.start + timedelta(minutes=i), *(5 * x for x in values), 100)
                        for i, values in enumerate(bars))
        return PreparedDay(Session(self.start.date(), candles), tuple(Prices(*values) for values in bars),
                           {key: signals}, dma_slope)

    def test_afternoon_breakout_uses_closed_bars_and_requires_trend_and_compression(self):
        for agent in AFTERNOON_TUTORIAL_AGENTS:
            minutes = agent.minutes
            trend = [(level, level + 1, level - 1, level + 1) for level in range(100, 160, minutes)]
            box = [(160, 163, 157, 160)] * (20 // minutes)
            before = [(100, 101, 99, 100)] * ((240 - 80) // minutes)
            positive = (160, 166, 159, 165)
            no_close = (160, 166, 159, 163)
            wide_box = [(160, 190, 130, 160)] * len(box)
            with self.subTest(minutes=minutes):
                history = (*before, *trend, *box)
                self.assertEqual(agent.signals(Features(self.day({}, *history).session.candles)), {})
                for neutral in ((*history, no_close), (*before, *trend, *wide_box, positive),
                                (*before, *([(160, 180, 130, 160)] * len(trend)), *box, positive)):
                    self.assertEqual(agent.signals(Features(self.day({}, *neutral).session.candles)), {})

                long_bars = (*history, positive)
                short_bars = tuple((300 - o, 300 - low, 300 - high, 300 - c) for o, high, low, c in long_bars)
                long = agent.signals(Features(self.day({}, *long_bars).session.candles))
                short = agent.signals(Features(self.day({}, *short_bars).session.candles))
                self.assertEqual(long, {240 + minutes: Signal(1, stop=780, trigger=835)})
                self.assertEqual(short, {240 + minutes: Signal(-1, stop=720, trigger=665)})
                late = (before[0],) * (200 // minutes) + long_bars
                self.assertEqual(agent.signals(Features(self.day({}, *late).session.candles)), {})

                waiting = (165, 166, 164, 165)
                fill_bar = (165, 175, 164, 170)
                order = next(iter(long.values()))
                minute = 2 * minutes
                replay_day = self.day({1: order}, *(waiting,) * minute, fill_bar, fill_bar, key=agent.key)
                trades = run((replay_day,), agent.key, BASE, contextual=True).trades
                self.assertEqual([trade.entry.timestamp for trade in trades], [self.start + timedelta(minutes=minute)])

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

    def test_revised_rule_cancels_breakout_after_a_prior_stop_touch(self):
        day = self.day({1: Signal(1, stop=950, target=1100, trigger=1010)}, (200, 201, 199, 200),
                       (200, 201, 189, 198), (198, 207, 196, 205), (205, 221, 203, 216))
        original = run((day,), "rompimento_candle", BASE)
        revised = run((day,), "rompimento_candle", BASE, contextual=True)
        self.assertEqual(len(original.trades), 1)
        self.assertEqual(len(revised.trades), 0)
        self.assertEqual(revised.rejections, {"gatilho_invalidado_antes_da_entrada": 1})

    def test_market_context_uses_only_the_thirty_closed_minutes(self):
        history = [Prices(i, i + 1, i, i + 1) for i in range(100, 130)]
        prices = [*history, Prices(130, 310, 4, 4)]
        context = regime_at(prices, 30)
        self.assertEqual(context, (1, 1.0))
        self.assertTrue(context_allows("mme_keltner", Signal(1, 500), context))
        self.assertTrue(context_allows("martelo_fibonacci", Signal(-1, 660), context))
        self.assertFalse(context_allows("retorno_media", Signal(-1, 660), context))

    def test_dma_limit_requires_trade_through_and_can_be_cancelled_on_closed_slope(self):
        bars = ((202, 205, 201, 204), (204, 205, 200, 202), (202, 204, 199, 203), (203, 224, 202, 223))
        signal = Signal(1, stop=950, target=1100, limit=1000)
        day = self.day({1: signal}, *bars, key="mme_deslocada")
        (trade,) = run((day,), "mme_deslocada", BASE).trades
        self.assertEqual(trade.entry.timestamp, self.start + timedelta(minutes=2))
        self.assertEqual(trade.entry.price, 1000)
        cancelled = self.day({1: signal}, *bars, key="mme_deslocada", dma_slope={2: -1.0})
        audit = run((cancelled,), "mme_deslocada", BASE)
        self.assertEqual(audit.trades, [])
        self.assertEqual(audit.rejections, {"limite_cancelado_por_inclinacao": 1})

    def test_hammer_uses_the_next_closed_strength_candle_as_reference(self):
        rows = [(200 - i, 201 - i, 198 - i, 199 - i) for i in range(20)]
        rows.extend(((180, 182, 173, 181), (181, 189, 180, 188)))
        day = self.day({}, *rows)
        f = Features(day.session.candles)
        self.assertIsNone(confirmed_hammer(f, 20))
        signal = confirmed_hammer(f, 21)
        self.assertEqual((signal.direction, signal.trigger, signal.stop), (1, 950, 895))

    def test_all_agents_are_causal_at_closed_bar_boundary(self):
        bars = []
        for i in range(480):
            price = 150_000 + (i % 17 - 8) * 30
            bars.append(Candle(self.start + timedelta(minutes=i), price, price + 10, price - 10,
                               price + (5 if i % 2 else -5), i % 7 + 1))
        self.assertEqual(len({agent.key for agent in AGENTS}), 10)
        split = 450
        for agent in (*AGENTS, *REFINED_AGENTS):
            with self.subTest(agent=agent.key):
                cls = RefinedFeatures if agent in REFINED_AGENTS else Features
                complete = agent.signals(cls(aggregate(bars, agent.minutes)))
                prefix = agent.signals(cls(aggregate(bars[:split], agent.minutes)))
                self.assertEqual(prefix, {at: s for at, s in complete.items() if at <= split})

    def test_signal_candle_aggregation_and_tutorials_use_only_closed_groups(self):
        self.assertAlmostEqual(weighted_average((100, 105, 110)), 106.6666666667)
        bars = []
        for i in range(480):
            open_ = 150_000 + i * 10 + (i % 13 - 6) * 15
            bars.append(Candle(self.start + timedelta(minutes=i), open_, open_ + 25,
                               open_ - 15, open_ + 10, 100 + i % 7))
        for minutes in (2, 5):
            with self.subTest(minutes=minutes):
                group = aggregate(bars[:minutes + 1], minutes)
                self.assertEqual(len(group), 1)
                self.assertEqual(group[0].open, bars[0].open)
                self.assertEqual(group[0].close, bars[minutes - 1].close)
                self.assertEqual(group[0].volume, sum(bar.volume for bar in bars[:minutes]))
                agent = next(agent for agent in TUTORIAL_AGENTS if agent.minutes == minutes)
                split = 373
                full = agent.signals(TutorialFeatures(aggregate(bars, minutes), minutes))
                prefix = agent.signals(TutorialFeatures(aggregate(bars[:split], minutes), minutes))
                self.assertEqual(prefix, {at: signal for at, signal in full.items() if at <= split})
                self.assertTrue(all(at % minutes == 0 for at in full))

    def test_m2_confirmation_waits_for_the_m5_candle_to_close(self):
        agent = FILTERED_TUTORIAL_AGENTS[0]
        bars = tuple(Candle(self.start + timedelta(minutes=2 * i), 1000, 1010, 990, 1005, 100)
                     for i in range(58))
        features = TutorialFeatures(bars, 2)
        features.trend_m5 = [0] * 21 + [1, -1]
        setup = Signal(1, stop=990, trigger=1015)
        with patch("daytrade_bot.strategies.win_tutorials.aligned_pullback", return_value=setup):
            # O M5 seguinte só fecha às 10h55, entre estes dois fechamentos M2.
            self.assertEqual(agent.signals(features), {114: setup})

    def test_fresh_holdout_rejects_unseen_claim_for_previous_archive(self):
        with self.assertRaises(ValueError):
            require_unseen_holdout(LAST_REUSED_WIN, LAST_REUSED_WIN - timedelta(days=1))
        require_unseen_holdout(LAST_REUSED_WIN + timedelta(days=1), LAST_REUSED_WIN)

    def test_win_progression_requires_provenance_and_explicit_freshness(self):
        new = LAST_REUSED_WIN + timedelta(days=1)
        self.assertEqual(holdout_eligibility(LAST_REUSED_WIN, None, {}), "previously_seen")
        self.assertEqual(holdout_eligibility(new, None, {}), "freshness_undeclared")
        self.assertEqual(holdout_eligibility(new, LAST_REUSED_WIN, {"holdout_reuse": "arquivo antigo"}),
                         "previously_seen")
        self.assertEqual(holdout_eligibility(new, LAST_REUSED_WIN, {}), "declared_unseen")

    def test_performance_reports_null_when_variability_or_sample_is_missing(self):
        audit = AuditAgent(100)
        self.assertIsNone(audit.performance()["expectancy_per_trade"])
        day = self.start.date()
        audit.sessions = [SessionAudit(day, 0, 100, False),
                          SessionAudit(day + timedelta(days=1), 0, 100, False)]
        self.assertIsNone(audit.performance()["sharpe_annualized"])
        self.assertIsNone(audit.performance()["sortino_annualized"])
        audit.sessions = [SessionAudit(day, 10, 110, False),
                          SessionAudit(day + timedelta(days=1), -5.5, 104.5, False)]
        audit.mark(110)
        audit.mark(104.5)
        stats = audit.performance()
        self.assertGreater(stats["sharpe_annualized"], 0)
        self.assertGreater(stats["sortino_annualized"], 0)
        self.assertIsNone(stats["calmar_annualized"])

    def test_opening_breakout_waits_until_range_closes_and_fires_only_once(self):
        with self.assertRaisesRegex(ValueError, "M2 e M5"):
            prepare((), opening_tutorials=True, signal_minutes=1)
        for agent in OPENING_TUTORIAL_AGENTS:
            with self.subTest(minutes=agent.minutes):
                opening = [(100, 101, 99, 100)] * (30 // agent.minutes)
                following = [(101, 104, 100, 103), (103, 105, 97, 97)]
                early = Features(self.day({}, *opening).session.candles)
                self.assertEqual(agent.signals(early), {})
                full = Features(self.day({}, *opening, *following).session.candles)
                self.assertEqual(agent.signals(full), {30 + agent.minutes: Signal(1, stop=500, trigger=525)})

    def test_opening_breakout_ignores_wick_and_late_breakout(self):
        agent = OPENING_TUTORIAL_AGENTS[1]
        inside = [(100, 101, 99, 100)] * 6 + [(100, 105, 98, 100)] * 18
        late = Features(self.day({}, *inside, (102, 106, 101, 105)).session.candles)
        self.assertEqual(agent.signals(late), {})
        short = Features(self.day({}, *inside[:7], (98, 100, 96, 97)).session.candles)
        self.assertEqual(agent.signals(short), {40: Signal(-1, stop=500, trigger=475)})

    def test_keltner_uses_close_beyond_band_and_freezes_target_for_execution(self):
        for side in (1, -1):
            with self.subTest(side=side):
                bar = (192, 196, 190, 193) if side == 1 else (208, 210, 204, 207)
                original = self.day({}, bar).session.candles
                features = TutorialFeatures(original, 5, keltner=True)
                features.ema[20][0], features.ema[60][0], features.atr[0] = 1000, 1000 - side * 10, 15
                expected = Signal(side, stop=945 if side == 1 else 1055, target=1000)
                self.assertEqual(keltner_pullback(features, 0), expected)
                features.atr[0] = 17.5
                self.assertIsNone(keltner_pullback(features, 0))
        for agent in KELTNER_TUTORIAL_AGENTS:
            day = self.day({1: Signal(1, stop=945, target=1000)}, (192, 196, 190, 193),
                           (191, 201, 190, 200), (200, 201, 199, 200), key=agent.key)
            (trade,) = run((day,), agent.key, BASE).trades
            self.assertEqual(trade.entry.timestamp, self.start + timedelta(minutes=1))
            self.assertEqual(trade.exit_reason, "alvo_intrabar")

    def test_inside_bar_uses_inner_trigger_and_outer_stop_after_close(self):
        inside, _ = PATTERN_TUTORIAL_AGENTS
        rows = [(180 + i, 181 + i, 178 + i, 180 + i) for i in range(22)]
        rows.extend(((203, 210, 201, 208), (205, 208, 204, 207)))
        candles = self.day({}, *rows).session.candles
        self.assertEqual(inside.signals(Features(candles)), {48: Signal(1, stop=1000, trigger=1045)})
        self.assertEqual(inside.signals(Features(candles[:-1])), {})

    def test_reversal_detectors_wait_for_confirmation_and_distinguish_the_small_body(self):
        harami, star = REVERSAL_TUTORIAL_AGENTS
        rows = [(230, 232, 228, 230), (229, 231, 227, 229), (223, 225, 221, 223),
                (222, 223, 197, 200), (202, 205, 198, 204), (203, 216, 201, 215)]
        day = self.day({}, *rows).session.candles
        self.assertEqual(harami.signals(Features(day[:-1])), {})
        signal = Signal(1, stop=1000, trigger=1085)
        self.assertEqual(harami.signals(Features(day)), {12: signal})
        self.assertEqual(star.signals(Features(day)), {30: signal})
        rows[4] = (198, 201, 195, 196)
        outside = Features(self.day({}, *rows).session.candles)
        self.assertEqual(harami.signals(outside), {})
        self.assertEqual(star.signals(outside), {30: signal})

    def test_three_candle_reversal_uses_third_candle_and_mirrors_short(self):
        _, reversal = PATTERN_TUTORIAL_AGENTS
        rows = [(210, 212, 209, 210), (208, 211, 207, 208), (206, 209, 205, 206),
                (203, 205, 202, 204), (202, 204, 195, 201), (202, 209, 197, 207)]
        for side in (1, -1):
            with self.subTest(side=side):
                mapped = rows if side == 1 else [(400 - o, 400 - lo, 400 - hi, 400 - c) for o, hi, lo, c in rows]
                candles = self.day({}, *mapped).session.candles
                self.assertEqual(reversal.signals(Features(candles[:-1])), {})
                (signal,) = reversal.signals(Features(candles)).values()
                self.assertEqual((signal.direction, signal.stop, signal.trigger),
                                 (1, 970, 1050) if side == 1 else (-1, 1030, 950))


if __name__ == "__main__":
    unittest.main()
