import json
import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from pathlib import Path
from unittest.mock import patch

from daytrade_bot.domain import Candle
from daytrade_bot.market_data import Session
from daytrade_bot.strategies.masuda import Signal
from daytrade_bot.win_policy import ARMS, CASH, evaluate_policy, fit_policy, opening_regime, rolling_choices
from daytrade_bot.win_replay import BASE, CONTEXT_MINUTES, WINDOW, PreparedDay, Prices, run_schedule


def sample(day, prefix, *, offer=False):
    stamp = datetime.combine(day, time(9), WINDOW.tz)
    prices = tuple(prefix) + (Prices(191, 201, 190, 200), Prices(200, 201, 199, 200))
    candles = tuple(Candle(stamp + timedelta(minutes=i), b.opening * 5, b.high * 5,
                           b.low * 5, b.close * 5, 1) for i, b in enumerate(prices))
    signals = {key: {} for key in ARMS}
    if offer:
        signal = Signal(1, stop=945, target=1000)
        signals[ARMS[0]] = {20: signal, CONTEXT_MINUTES: signal}
    return PreparedDay(Session(day, candles), prices, signals)


class WinPolicyTest(unittest.TestCase):
    def setUp(self):
        self.first = date(2024, 1, 2)
        self.flat = (Prices(193, 194, 192, 193),) * CONTEXT_MINUTES

    def test_schedule_ignores_early_signal_and_keeps_cash_on_idle_session(self):
        active = sample(self.first, self.flat, offer=True)
        idle = sample(self.first + timedelta(days=1), self.flat, offer=True)
        audit = run_schedule((active, idle), (ARMS[0], None), BASE, earliest_signal=CONTEXT_MINUTES)
        self.assertEqual(len(audit.trades), 1)
        self.assertEqual(audit.trades[0].entry.timestamp, active.session.candles[CONTEXT_MINUTES].timestamp)
        self.assertEqual(audit.sessions[1].net_pnl, 0)
        self.assertEqual(audit.sessions[1].end_equity, audit.sessions[0].end_equity)
        with self.assertRaises(ValueError):
            run_schedule((active, idle), (None,), BASE)

    def test_regime_uses_closed_prefix_and_rare_states_use_cash(self):
        prefix = [Prices(150 + i, 152 + i, 149 + i, 151 + i) for i in range(CONTEXT_MINUTES)]
        rising = sample(self.first, prefix, offer=True)
        self.assertEqual(opening_regime(rising), "alta")
        self.assertEqual(opening_regime(sample(self.first, self.flat)), "lateral")
        choices, training = fit_policy((rising,))
        self.assertTrue(all(action == CASH for rule in choices.values() for action in rule.values()))
        self.assertEqual(training["sessions_by_regime"]["alta"], 1)

    def test_rolling_choices_learn_only_after_session_and_evict_old_rewards(self):
        def row(reward):
            return "alta", {name: reward if name == ARMS[0] else -100 for name in ARMS}

        with patch("daytrade_bot.win_policy.MIN_RECENT_CONTEXT_DAYS", 2):
            paths = rolling_choices([row(-10), row(-10)], [row(100), row(100), row(-100)], windows=(2,))
        self.assertEqual(paths["recente_2"], [CASH, CASH, ARMS[0]])

    def test_policy_is_frozen_before_preparing_final_block(self):
        days = [sample(self.first + timedelta(days=i), self.flat) for i in range(6)]
        lookup = {day.session.day: day for day in days}
        prior, final = days[2].session.day, days[4].session.day
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.json"
            lock = path.with_suffix(".selection.json")

            def prepare(sessions, **_):
                self.assertEqual(lock.exists(), sessions[0].day >= final)
                return [lookup[session.day] for session in sessions]

            with patch("daytrade_bot.win_policy.MIN_SESSIONS", 2), patch(
                "daytrade_bot.win_policy.prepare", side_effect=prepare,
            ):
                report = evaluate_policy([day.session for day in days], {"holdout_reuse": "test"},
                                         prior, final, path, adaptive=True)
            snapshot = json.loads(lock.read_text(encoding="utf8"))
            self.assertEqual(report["selected_before_holdout"], CASH)
            self.assertEqual(report["holdout_eligibility"], "previously_seen")
            self.assertEqual(report["status"], "research_only")
            self.assertEqual(report["holdout"][CASH]["profiles"]["stress"]["net_pnl"], 0)
            self.assertNotIn("holdout", snapshot)
            self.assertEqual(snapshot["rolling_configuration"]["feedback_available"], "after_session_close")
