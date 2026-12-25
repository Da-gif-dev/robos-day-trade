import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from itertools import islice
from pathlib import Path
from types import SimpleNamespace

from daytrade_bot.desk_dashboard import render
from daytrade_bot.domain import Candle
from daytrade_bot.instruments import WIN
from daytrade_bot.market_data import Session
from daytrade_bot.quantdesk import CASH, EXPERIMENT, ExecutionSimulationEngine, choose_challenger, demo, load_policy
from daytrade_bot.strategies.masuda import Features, Signal, aggregate
from daytrade_bot.strategies.win_baselines import BASELINE_AGENTS
from daytrade_bot.win_replay import BASE, WINDOW, PreparedDay, Prices, run_schedule
from daytrade_bot.win_risk import WinRiskPolicy


def losing_session(day: date) -> PreparedDay:
    values = ((200, 201, 199, 200), (200, 202, 199, 200), (193, 194, 192, 193), (193, 194, 192, 193))
    start = datetime.combine(day, WINDOW.start, WINDOW.tz)
    candles = tuple(Candle(start + timedelta(minutes=i), *(WIN.tick_size * n for n in row), 100)
                    for i, row in enumerate(values))
    return PreparedDay(Session(day, candles), tuple(Prices(*row) for row in values),
                       {"tendencia_9_21": {1: Signal(1, stop=990, target=1050)}})


class QuantDeskTest(unittest.TestCase):
    def test_instrument_and_strategy_prefix(self):
        self.assertEqual((WIN.symbol, WIN.tick_size, WIN.tick_value, WINDOW.bars), ("WIN", 5, 1, 480))
        bars = tuple(islice(demo(43), 480))
        for agent in BASELINE_AGENTS:
            grouped = aggregate(bars, agent.minutes)
            all_signals = agent.signals(Features(grouped))
            for cut in (23, 37, 89):
                partial = agent.signals(Features(grouped[:cut]))
                self.assertEqual(partial, {at: signal for at, signal in all_signals.items() if at <= cut * agent.minutes})

    def test_engine_blocks_real_paper_and_kill_switch(self):
        for mode in ("live", "paper", "demo_broker"):
            with self.assertRaisesRegex(ValueError, "somente backtest"):
                ExecutionSimulationEngine(WinRiskPolicy(), mode)
        engine = ExecutionSimulationEngine(WinRiskPolicy(kill_switch=True))
        audit = engine.run((losing_session(date(2026, 1, 5)),), ("tendencia_9_21",), "base")
        self.assertEqual(audit.trades, [])
        self.assertEqual(audit.rejections, {"kill_switch": 1})

    def test_weekly_stop_and_reset(self):
        dates = (date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 12))
        days = tuple(losing_session(day) for day in dates)
        audit = run_schedule(days, ("tendencia_9_21",) * 3, BASE, risk=WinRiskPolicy(weekly_loss=8))
        self.assertEqual([trade.entry.timestamp.date() for trade in audit.trades], [dates[0], dates[2]])
        self.assertEqual(audit.rejections, {"limite_perda_semanal": 1})
        self.assertEqual(audit.sessions[-1].end_equity, 25_000 + sum(t.net_pnl for t in audit.trades))

    def test_candidate_requires_corrected_positive_evidence(self):
        key = "momentum_atr"
        row = SimpleNamespace(key=key, score_p05=2.0)
        result = {"net_pnl": 500, "trades": 45, "mean_session_lower_bonferroni_brl": -0.05}
        blocks = {key: {"base": result, "stress": result}}
        self.assertEqual(choose_challenger(blocks, blocks, [row]), CASH)
        self.assertEqual(choose_challenger(blocks, blocks, []), CASH)
        result["mean_session_lower_bonferroni_brl"] = 0.05
        self.assertEqual(choose_challenger(blocks, blocks, [row]), key)

    def test_policy_parser_and_report_escaping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "risk.toml"
            config.write_text("[risk]\nweekly_loss = 500\nkill_switch = true\n", encoding="utf-8")
            risk = load_policy(config, False)
            self.assertTrue(risk.kill_switch)
            self.assertEqual(risk.weekly_loss, 500)
            config.write_text("[risk]\nmode = 'live'\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_policy(config, False)
            source, output = root / "report.json", root / "dashboard.html"
            injection = "</script><img src=x onerror=alert(1)>"
            source.write_text(json.dumps({"schema": 1, "experiment": EXPERIMENT, "mode": "backtest", "holdout": {},
                                          "provenance": {"source": injection}}), encoding="utf-8")
            render(source, output)
            html = output.read_text(encoding="utf-8")
            self.assertNotIn(injection, html)
            self.assertIn("\\u003c/script>\\u003cimg", html)
            self.assertIn("script-src 'sha256-", html)
            self.assertNotIn("unsafe-inline", html)
            with self.assertRaises(ValueError):
                render(source, output)


if __name__ == "__main__":
    unittest.main()
