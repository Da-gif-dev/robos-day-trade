from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

from .brokers.paper import PaperBroker
from .domain import Candle
from .engine import BacktestEngine
from .risk import RiskManager, RiskPolicy
from .strategies.sma_crossover import SmaCrossover


def load_candles(path: Path) -> list[Candle]:
    candles: list[Candle] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            candles.append(Candle(
                timestamp=datetime.fromisoformat(row["timestamp"]),
                open=float(row["open"]), high=float(row["high"]),
                low=float(row["low"]), close=float(row["close"]),
                volume=float(row.get("volume") or 0),
            ))
    return candles


def run_backtest(args: argparse.Namespace) -> int:
    candles = load_candles(args.csv)
    policy = RiskPolicy(
        allowed_symbols=frozenset({args.symbol}), max_position_qty=args.quantity,
        max_notional_per_order=args.max_notional, max_daily_loss=args.max_daily_loss,
        max_open_positions=1, max_orders_per_day=args.max_orders,
        require_stop_loss=True, allow_short=False,
    )
    broker = PaperBroker(args.initial_cash, args.slippage_bps, args.fee_bps)
    strategy = SmaCrossover(args.symbol, args.fast, args.slow, args.quantity, args.stop_pct)
    engine = BacktestEngine(broker, strategy, RiskManager(policy))
    for candle in candles:
        engine.on_candle(candle)
    print(json.dumps(engine.summary(), ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Backtest/paper trading com controles de risco")
    sub = parser.add_subparsers(dest="command", required=True)
    backtest = sub.add_parser("backtest")
    backtest.add_argument("--csv", type=Path, required=True)
    backtest.add_argument("--symbol", required=True)
    backtest.add_argument("--fast", type=int, default=10)
    backtest.add_argument("--slow", type=int, default=30)
    backtest.add_argument("--quantity", type=float, default=1.0)
    backtest.add_argument("--stop-pct", type=float, default=0.01)
    backtest.add_argument("--initial-cash", type=float, default=100000.0)
    backtest.add_argument("--max-notional", type=float, default=10000.0)
    backtest.add_argument("--max-daily-loss", type=float, default=500.0)
    backtest.add_argument("--max-orders", type=int, default=20)
    backtest.add_argument("--slippage-bps", type=float, default=2.0)
    backtest.add_argument("--fee-bps", type=float, default=1.0)
    backtest.set_defaults(func=run_backtest)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
