"""Comparação cronológica das dez hipóteses no simulador local de WIN."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Sequence

from .cli import provenance_label
from .market_data import MarketDataAgent, Session, read_candle_csv
from .monte_carlo import CandidatePath, MonteCarloAgent, MonteCarloConfig
from .replay import AuditAgent
from .research import bootstrap_mean_interval, period
from .strategies.masuda import AGENTS, TICK
from .win_replay import (
    BASE, CONTEXT, CONTEXT_MINUTES, RANGE_EFFICIENCY, STRESS, TREND_EFFICIENCY, WINDOW, DAILY_LOSS,
    EQUITY_FLOOR, INITIAL_CASH, MAX_CHASE_TICKS, MAX_NOTIONAL, MAX_TRADES, REAL_PER_TICK, TRADE_RISK,
    PreparedDay, prepare, run,
)

PROFILES = {"base": BASE, "stress": STRESS}
MIN_SESSIONS = 60
MIN_TRADES = 30


def write_json(path: Path, payload: dict) -> None:
    encoded = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False,
                         default=lambda value: value.isoformat())
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(encoded + "\n")


def summary(audit: AuditAgent, *, details: bool = False) -> dict:
    daily = [day.net_pnl for day in audit.sessions]
    n = len(daily)
    years: dict[int, float] = {}
    for day in audit.sessions:
        years[day.day.year] = years.get(day.day.year, 0) + day.net_pnl
    report = {
        **asdict(audit.metrics()), "rejections": audit.rejections,
        "long_trades": sum(trade.entry.side.value == "buy" for trade in audit.trades),
        "short_trades": sum(trade.entry.side.value == "sell" for trade in audit.trades),
        "daily_loss_limit_sessions": sum(day.halted for day in audit.sessions),
        "yearly_pnl_brl": years,
        "thirds_pnl_brl": [sum(daily[i * n // 3:(i + 1) * n // 3]) for i in range(3)],
        "without_top_three_brl": sum(daily) - sum(sorted((pnl for pnl in daily if pnl > 0), reverse=True)[:3]),
        "session_mean_empirical_95pct_brl": bootstrap_mean_interval(daily),
    }
    if details:
        report["position_ledger"] = [asdict(trade) for trade in audit.trades]
    return report


def run_profiles(days: Sequence[PreparedDay], key: str, *, contextual: bool) -> dict[str, AuditAgent]:
    return {name: run(days, key, costs, contextual=contextual) for name, costs in PROFILES.items()}


def gates(results: dict[str, dict]) -> dict[str, bool]:
    stress = results["stress"]
    return {
        "minimum_trades_both": all(m["trades"] >= MIN_TRADES for m in results.values()),
        "positive_both": all(m["net_pnl"] > 0 for m in results.values()),
        "profit_factor_both": all((m["profit_factor"] or 0) >= 1.10 for m in results.values()),
        "max_drawdown_both": all(m["max_drawdown_pct"] <= 3 for m in results.values()),
        "positive_stress_lower_bound": stress["session_mean_empirical_95pct_brl"][0] > 0,
        "positive_stress_in_two_thirds": sum(v > 0 for v in stress["thirds_pnl_brl"]) >= 2,
        "positive_stress_each_year": all(v > 0 for v in stress["yearly_pnl_brl"].values()),
        "positive_stress_without_top_three": stress["without_top_three_brl"] > 0,
    }


def evaluate(
    sessions: Sequence[Session], provenance: dict, validation_start: date, holdout_start: date,
    simulation: MonteCarloConfig, report_path: Path, *, details: bool = False, contextual: bool = False,
    refined: bool = False,
) -> dict:
    selection_path = report_path.with_suffix(".selection.json")
    if report_path.suffix.lower() != ".json" or report_path.exists() or selection_path.exists():
        raise ValueError("escolha um novo caminho terminado em .json para registrar o teste")
    if not validation_start < holdout_start:
        raise ValueError("a validação deve vir antes da amostra final")
    blocks = {
        "development": [day for day in sessions if day.day < validation_start],
        "validation": [day for day in sessions if validation_start <= day.day < holdout_start],
        "holdout": [day for day in sessions if day.day >= holdout_start],
    }
    if not blocks["holdout"] or min(map(len, blocks.values())) < MIN_SESSIONS:
        raise ValueError(f"cada período deve ter pelo menos {MIN_SESSIONS} sessões completas")
    if any(prev.day >= day.day for prev, day in zip(sessions, sessions[1:])):
        raise ValueError("sessões repetidas ou fora de ordem; cada data deve ocorrer em um único arquivo")
    reference_periods = {label: period(part) for label, part in blocks.items()}
    contextual = contextual or refined
    development = prepare(blocks["development"], contextual=contextual, refined=refined)
    validation = prepare(blocks["validation"], contextual=contextual, refined=refined)
    comparisons, paths = {}, []
    for agent in AGENTS:
        comparison = {label: run_profiles(part, agent.key, contextual=contextual) for label, part in (
            ("development", development), ("validation", validation),
        )}
        audit = comparison["validation"]
        paths.append(CandidatePath(agent.key, *(
            tuple(day.net_pnl * 100 / INITIAL_CASH for day in audit[profile].sessions) for profile in PROFILES
        )))
        comparisons[agent.key] = {
            label: {profile: summary(result) for profile, result in results.items()}
            for label, results in comparison.items()
        }
    ranking = MonteCarloAgent(simulation).rank(paths, (len(validation),))
    selected = next((row.key for row in ranking if row.score_p05 > 0 and all(
        summary_["net_pnl"] > 0 and summary_["trades"] >= MIN_TRADES
        for results in comparisons[row.key].values() for summary_ in results.values()
    )), "caixa")
    frozen = {
        "experiment": f"wall_street_invest_win_v{4 if refined else 3 if contextual else 2}",
        "provenance": provenance,
        "asset": "WIN", "periods": reference_periods, "market_offset_minutes": WINDOW.offset_minutes,
        "window_open": WINDOW.start.isoformat(), "window_close": WINDOW.end.isoformat(),
        "agents": [{"name": agent.key, "minutes": agent.minutes, "warmup": agent.warmup} for agent in AGENTS],
        "capital_brl": INITIAL_CASH, "tick_points": TICK, "tick_value_brl": REAL_PER_TICK,
        "limits": {"contracts": 1, "daily_trades": MAX_TRADES, "trade_risk_brl": TRADE_RISK,
                   "daily_loss_brl": DAILY_LOSS, "notional_brl": MAX_NOTIONAL, "equity_floor_brl": EQUITY_FLOOR,
                   "max_chase_ticks": MAX_CHASE_TICKS},
        "costs": {profile: asdict(costs) for profile, costs in PROFILES.items()},
        "simulation": asdict(simulation), "validation_ranking": [asdict(row) for row in ranking],
        "comparisons": comparisons, "selected_before_holdout": selected,
    }
    if contextual:
        frozen["context"] = {"rules": CONTEXT, "lookback_minutes": CONTEXT_MINUTES,
                             "minimum_directional_efficiency": TREND_EFFICIENCY,
                             "maximum_range_efficiency": RANGE_EFFICIENCY,
                             "cancel_invalidated_pending_breakout": True}
    if refined:
        frozen["context"]["rules"] = {**CONTEXT, "mme_keltner": "adx14_di"}
        frozen["variant_reference"] = "docs/ESTUDO_PLAYLIST_WIN.md"
    write_json(selection_path, frozen)
    del development, validation
    holdout = prepare(blocks["holdout"], contextual=contextual, refined=refined)
    outcomes = {agent.key: {profile: summary(result, details=details) for profile, result in
                            run_profiles(holdout, agent.key, contextual=contextual).items()} for agent in AGENTS}
    checks = gates(outcomes[selected]) if selected != "caixa" else None
    passed = bool(checks) and all(checks.values()) and not provenance.get("holdout_reuse")
    result = {**frozen, "holdout_is_diagnostic_for_unselected": True, "holdout": outcomes,
              "selected_strategy_gates": checks, "parameters_sensitivity_tested": False,
              "status": "confirm_on_fresh_paper_data" if passed else "research_only", "live_ready": False}
    write_json(report_path, result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="append", type=Path, required=True, help="CSV M1, um ou mais arquivos em ordem")
    parser.add_argument("--source", required=True)
    parser.add_argument("--price-basis", required=True)
    parser.add_argument("--validation-start", type=date.fromisoformat, required=True)
    parser.add_argument("--holdout-start", type=date.fromisoformat, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--rules", choices=("playlist", "contextual", "original"), default="contextual")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--details", action="store_true", help="inclui operações período final no JSON")
    args = parser.parse_args()
    try:
        if len(args.csv) > 12:
            raise ValueError("use até 12 arquivos em ordem cronológica")
        data_agent = MarketDataAgent(WINDOW)
        sessions, hashes = [], []
        for path in args.csv:
            candles, digest = read_candle_csv(path)
            sessions.extend(data_agent.prepare(candles))
            hashes.append(digest)
        provenance = {"source": provenance_label(args.source), "price_basis": provenance_label(args.price_basis),
                      "csv_sha256": hashes}
        report = evaluate(sessions, provenance, args.validation_start, args.holdout_start,
                          MonteCarloConfig(workers=args.workers), args.report, details=args.details,
                          contextual=args.rules == "contextual", refined=args.rules == "playlist")
        print(json.dumps({"selected": report["selected_before_holdout"], "status": report["status"],
                          "report": str(args.report)}, ensure_ascii=False))
    except (csv.Error, ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
