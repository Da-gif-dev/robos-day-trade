import unittest
from datetime import datetime, time, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from daytrade_bot.agents import ExecutionAgent, Friction, Guardrails, StrategySpec
from daytrade_bot.domain import Candle, OrderIntent, Side
from daytrade_bot.market_data import MarketDataAgent, Session, SessionSpec, read_candle_csv, synthetic_candles
from daytrade_bot.monte_carlo import MonteCarloConfig
from daytrade_bot.replay import ReplayEngine
from daytrade_bot.research import EvaluationAgent


class ResearchTest(unittest.TestCase):
    start = datetime(2024, 1, 2, 9, tzinfo=timezone(timedelta(hours=-3)))

    def bar(self, minute, opening=100, close=100, low=None):
        timestamp = self.start + timedelta(minutes=minute)
        return Candle(timestamp, opening, max(opening, close),
                      min(opening, close) if low is None else low, close, 100)

    def engine(self, rules=None, costs=None):
        return ReplayEngine("SIM", StrategySpec("trend", 7, 0.01),
                            rules or Guardrails(), costs or Friction(0, 0, 0), 1)

    def test_rejects_duplicates_gaps_and_incomplete_sessions(self):
        agent = MarketDataAgent(SessionSpec(end=time(9, 3)))
        for bars, message in (
            ([self.bar(0), self.bar(0)], "duplicados"),
            ([self.bar(0), self.bar(2)], "lacuna"),
            ([self.bar(0), self.bar(1)], "incompleta"),
            ([Candle(self.start.replace(tzinfo=None), 100, 100, 100, 100)], "offset UTC"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                agent.prepare(bars)

    def test_csv_snapshot_hash_and_schema(self):
        payload = b"timestamp,open,high,low,close,volume\n2024-01-02T09:00:00-03:00,100,101,99,100,20\n"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "candles.csv"
            path.write_bytes(payload)
            candles, digest = read_candle_csv(path)
            self.assertEqual(candles[0].close, 100)
            self.assertEqual(digest, sha256(payload).hexdigest())
            path.write_bytes(payload.replace(b"close,volume", b"close,close"))
            with self.assertRaisesRegex(ValueError, "cabeçalho"):
                read_candle_csv(path)
            path.write_bytes(payload.replace(b",99,100,", b",99,NaN,"))
            with self.assertRaisesRegex(ValueError, "candle CSV inválido"):
                read_candle_csv(path)
            path.write_bytes(payload)
            with patch("daytrade_bot.market_data.MAX_CSV_BYTES", 16):
                with self.assertRaisesRegex(ValueError, "32 MiB"):
                    read_candle_csv(path)

    def test_next_open_stop_gap_and_daily_circuit(self):
        engine = self.engine(Guardrails(max_daily_loss=80, risk_per_trade=40, max_entry_gap_bps=300))
        session = Session(self.start.date(), (
            self.bar(0), self.bar(1, 102, 102), self.bar(2, 95, 95),
            self.bar(3, 95, 95), self.bar(4, 95, 95),
        ))
        with patch.object(engine.signal, "decide", return_value=Side.BUY):
            audit = engine.run([session])
        (trade,) = audit.trades
        self.assertEqual(trade.entry.timestamp, session.candles[1].timestamp)
        self.assertEqual(trade.entry.price, 102)
        self.assertEqual(trade.exit.price, 95)
        self.assertEqual(trade.exit_reason, "stop_gap")
        self.assertTrue(audit.sessions[0].halted)
        self.assertEqual(engine.execution.broker.position_quantity("SIM"), 0)

    def test_intrabar_stop_and_session_exit(self):
        for low, expected in ((98, "stop_intrabar"), (100, "session_close")):
            with self.subTest(expected=expected):
                engine = self.engine()
                session = Session(self.start.date(), (self.bar(0), self.bar(1, low=low), self.bar(2)))
                with patch.object(engine.signal, "decide", side_effect=[Side.BUY, None]):
                    audit = engine.run([session])
                (trade,) = audit.trades
                self.assertEqual(trade.exit_reason, expected)
                self.assertEqual(trade.exit.price, 99 if low == 98 else 100)
                self.assertEqual(engine.execution.broker.position_quantity("SIM"), 0)

    def test_ignores_exact_execution_retry_and_rejects_conflicting_retry(self):
        executor = ExecutionAgent("SIM", Guardrails(), Friction())
        order = OrderIntent("SIM", Side.BUY, 1, 99)
        submitted = executor.submit("one", order, 100, self.start)
        self.assertIs(submitted, executor.submit("one", order, 100, self.start))
        with self.assertRaisesRegex(ValueError, "divergente"):
            executor.submit("one", order, 101, self.start)
        self.assertEqual(len(executor.broker.fills), 1)

    def test_execution_protects_balance_and_position(self):
        executor = ExecutionAgent("SIM", Guardrails(initial_cash=100), Friction(0, 0, 0))
        with self.assertRaisesRegex(ValueError, "posição"):
            executor.submit("sell", OrderIntent("SIM", Side.SELL, 1, None), 100, self.start)
        with self.assertRaisesRegex(ValueError, "saldo"):
            executor.submit("buy", OrderIntent("SIM", Side.BUY, 2, 99), 100, self.start)
        self.assertEqual(executor.broker.cash, 100)
        self.assertEqual(len(executor.broker.fills), 0)

    def test_final_period_cannot_change_strategy_selection(self):
        spec = SessionSpec(end=time(9, 22))
        agent = MarketDataAgent(spec)
        first = agent.prepare(synthetic_candles(spec, 60, 42))
        second = agent.prepare(synthetic_candles(spec, 60, 43))
        evaluator = EvaluationAgent("SIM", spec, Guardrails(), Friction(), MonteCarloConfig(256, 1))
        baseline = evaluator.evaluate(first, {"kind": "synthetic"})
        replaced = evaluator.evaluate(first[:45] + second[45:], {"kind": "synthetic"})
        self.assertEqual(baseline["ranking"], replaced["ranking"])
        self.assertEqual(baseline["frozen_strategy"], replaced["frozen_strategy"])
        self.assertEqual(baseline["selection"], replaced["selection"])
        self.assertNotEqual(baseline["holdout"], replaced["holdout"])
        self.assertEqual(replaced["status"], "research_only")
        self.assertFalse(replaced["live_ready"])

    def test_cash_wins_when_validation_does_not_support_any_trade(self):
        spec = SessionSpec(end=time(9, 22))
        flat_candles = (
            Candle(bar.timestamp, 100, 100, 100, 100)
            for bar in synthetic_candles(spec, 60, 42)
        )
        sessions = MarketDataAgent(spec).prepare(flat_candles)
        evaluator = EvaluationAgent("SIM", spec, Guardrails(), Friction(), MonteCarloConfig(256, 1))
        report = evaluator.evaluate(sessions, {"kind": "synthetic"})
        self.assertEqual(report["selection"]["decision"], "flat")
        self.assertIsNone(report["selection"]["selected_strategy"])
        self.assertTrue(report["holdout"]["diagnostic_only"])
