from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from dataclasses import asdict
from datetime import time
from pathlib import Path

from .agents import Friction, Guardrails, StrategySpec
from .brokers.paper import PaperBroker
from .domain import Candle
from .engine import BacktestEngine
from .market_data import MarketDataAgent, SessionSpec, read_candle_csv, synthetic_candles
from .monte_carlo import MonteCarloConfig
from .research import EvaluationAgent, MIN_SESSIONS, period
from .risk import RiskManager, RiskPolicy
from .strategies.sma_crossover import SmaCrossover


def load_candles(path: Path) -> list[Candle]:
    return read_candle_csv(path, strict_schema=False)[0]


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


def provenance_label(value: str) -> str:
    value = value.strip()
    if not 1 <= len(value) <= 200 or any(unicodedata.category(char).startswith("C") for char in value):
        raise ValueError("rótulo de proveniência inválido")
    return value


def run_research(args: argparse.Namespace) -> int:
    simulation = MonteCarloConfig(args.simulations, args.workers, args.mc_seed)
    session = SessionSpec(args.session_start, args.session_end, args.interval, args.utc_offset_minutes)
    rules = Guardrails(
        initial_cash=args.initial_cash, risk_per_trade=args.risk_per_trade,
        max_daily_loss=args.max_daily_loss, max_notional=args.max_notional,
        max_qty=args.max_qty, max_orders=args.max_orders,
    )
    costs = Friction(args.fee_bps, args.spread_bps, args.slippage_bps, args.extra_delay)
    verify_seeds = list(dict.fromkeys(args.verify_seed))
    if len(verify_seeds) > 8 or args.seed in verify_seeds:
        raise ValueError("use até oito sementes de verificação diferentes de --seed")
    symbol = args.symbol or "SIM"
    if not re.fullmatch(r"[A-Za-z0-9.^:_/-]{1,32}", symbol):
        raise ValueError("símbolo inválido")
    if args.demo:
        if not MIN_SESSIONS <= args.sessions <= 1_000:
            raise ValueError("a demonstração aceita entre 60 e 1.000 sessões")
        candles = synthetic_candles(session, args.sessions, args.seed)
        provenance = {"kind": "synthetic", "source": "local_scenarios", "seed": args.seed}
    else:
        if args.verify_seed:
            raise ValueError("--verify-seed exige --demo")
        if not args.symbol or not args.source or not args.price_basis:
            raise ValueError("informe --symbol, --source e --price-basis para CSV histórico")
        candles, digest = read_candle_csv(args.csv)
        provenance = {
            "kind": "historical_csv", "source": provenance_label(args.source),
            "price_basis": provenance_label(args.price_basis),
            "sha256": digest,
        }

    data_agent = MarketDataAgent(session)
    sessions = data_agent.prepare(candles)
    evaluator = EvaluationAgent(symbol, session, rules, costs, simulation)
    report = evaluator.evaluate(sessions, provenance, args.details)
    if verify_seeds:
        spec = StrategySpec(**report["frozen_strategy"])
        replications = []
        for seed in verify_seeds:
            replication = data_agent.prepare(synthetic_candles(session, args.sessions, seed))
            replications.append({
                "seed": seed, "period": period(replication),
                "base": asdict(evaluator.run(spec, replication, costs).metrics()),
                "stress": asdict(evaluator.run(spec, replication, costs.stressed()).metrics()),
            })
        report["synthetic_replications_without_retuning"] = replications
    payload = json.dumps(report, default=lambda value: value.isoformat(), ensure_ascii=False,
                         allow_nan=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload + "\n")
        holdout = report["holdout"]
        print(json.dumps({
            "report": str(args.report), "diagnostic_candidate": report["frozen_strategy"],
            "selection": report["selection"],
            "best_monte_carlo_result": report["ranking"][0]["monte_carlo"],
            "period": holdout["period"], "base": holdout["base"]["metrics"],
            "stress": holdout["stress"]["metrics"], "gates": report["gates"],
            "replications": report.get("synthetic_replications_without_retuning", []),
            "status": report["status"],
        }, ensure_ascii=False, indent=2))
    else:
        print(payload)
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

    research = sub.add_parser("research", help="Calibração cronológica e replay de agentes")
    dataset = research.add_mutually_exclusive_group(required=True)
    dataset.add_argument("--demo", action="store_true", help="usa somente candles sintéticos")
    dataset.add_argument("--csv", type=Path, help="CSV histórico OHLCV de um ativo")
    research.add_argument("--symbol")
    research.add_argument("--source", help="origem declarada dos candles históricos")
    research.add_argument("--price-basis", help="ajustes ou política de formação do preço")
    research.add_argument("--sessions", type=int, default=120)
    research.add_argument("--seed", type=int, default=42)
    research.add_argument("--simulations", type=int, default=4_096, help="reamostragens Monte Carlo")
    research.add_argument("--workers", type=int, default=4, help="processos locais de simulação")
    research.add_argument("--mc-seed", type=int, default=991, help="semente das reamostragens")
    research.add_argument("--verify-seed", type=int, action="append", default=[],
                          help="reaplica a configuração congelada em outra série sintética")
    research.add_argument("--interval", type=int, default=1)
    research.add_argument("--session-start", type=time.fromisoformat, default=time(9))
    research.add_argument("--session-end", type=time.fromisoformat, default=time(10))
    research.add_argument("--utc-offset-minutes", type=int, default=-180)
    research.add_argument("--initial-cash", type=float, default=25_000)
    research.add_argument("--risk-per-trade", type=float, default=40)
    research.add_argument("--max-daily-loss", type=float, default=125)
    research.add_argument("--max-notional", type=float, default=5_000)
    research.add_argument("--max-qty", type=int, default=100)
    research.add_argument("--max-orders", type=int, default=12)
    research.add_argument("--fee-bps", type=float, default=2)
    research.add_argument("--spread-bps", type=float, default=4)
    research.add_argument("--slippage-bps", type=float, default=3)
    research.add_argument("--extra-delay", type=int, default=0)
    research.add_argument("--report", type=Path, help="cria novo JSON com o resultado")
    research.add_argument("--details", action="store_true", help="inclui operações no período final")
    research.set_defaults(func=run_research)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except (csv.Error, OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
