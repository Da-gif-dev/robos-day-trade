"""Torneio histórico do QuantDesk. O único executor disponível é o replay local."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import stat
import tomllib
from collections import defaultdict
from dataclasses import asdict, replace
from datetime import date, datetime, timedelta
from os import fstat
from pathlib import Path
from typing import Iterator, Sequence

from .cli import provenance_label
from .domain import Candle
from .instruments import WIN, Costs
from .market_data import MarketDataAgent, Session
from .monte_carlo import CandidatePath, MonteCarloAgent, MonteCarloConfig, ScenarioStats
from .replay import AuditAgent
from .research import bootstrap_mean_samples, period
from .strategies.win_baselines import BASELINE_AGENTS, BASELINE_LABELS, SENSITIVITY_PAIRS
from .win_replay import PreparedDay, prepare, regime_at, run_schedule
from .win_research import MIN_SESSIONS, MIN_TRADES, gates, holdout_eligibility, load_inputs, require_unseen_holdout, write_json
from .win_risk import DESK_WIN_RISK, WinRiskPolicy

PROFILES = {"base": WIN.base_costs, "stress": WIN.stress_costs}
STRATEGIES = tuple(agent.key for agent in BASELINE_AGENTS)
CASH = "caixa"
EXPERIMENT = "quantdesk_win_baselines_v1"
ALPHA = 0.05
MAX_SESSIONS = 2_000


class ExecutionSimulationEngine:
    def __init__(self, risk: WinRiskPolicy, mode: str = "backtest") -> None:
        if mode != "backtest":
            raise ValueError("o QuantDesk aceita somente backtest virtual local")
        self.risk = risk

    def run(self, days: Sequence[PreparedDay], choices: Sequence[str], profile: str) -> AuditAgent:
        return run_schedule(days, tuple(None if key == CASH else key for key in choices), PROFILES[profile],
                            contextual=True, risk=self.risk)


def opening_regime(day: PreparedDay) -> str:
    direction, efficiency = regime_at(day.prices, 30)
    if efficiency < 0.25 or not direction:
        return "lateral"
    return "alta" if direction > 0 else "baixa"


def audit_candidate(audit: AuditAgent, regimes: Sequence[str], costs: Costs, *, details: bool) -> dict:
    metrics = asdict(audit.metrics())
    monthly: defaultdict[str, float] = defaultdict(float)
    by_regime = {label: {"sessions": 0, "net_pnl": 0.0} for label in ("alta", "baixa", "lateral")}
    daily = [row.net_pnl for row in audit.sessions]
    for row, label in zip(audit.sessions, regimes, strict=True):
        by_regime[label]["sessions"] += 1
        by_regime[label]["net_pnl"] += row.net_pnl
        monthly[row.day.strftime("%Y-%m")] += row.net_pnl
    distribution = bootstrap_mean_samples(daily)
    result = {
        **metrics, "performance": audit.performance(), "rejections": audit.rejections,
        "monthly_pnl_brl": dict(monthly), "positive_months": sum(v > 0 for v in monthly.values()),
        "yearly_pnl_brl": {year: sum(value for month, value in monthly.items() if month.startswith(year))
                           for year in sorted({month[:4] for month in monthly})},
        "thirds_pnl_brl": [sum(daily[i * len(daily) // 3:(i + 1) * len(daily) // 3]) for i in range(3)],
        "by_opening_regime": by_regime, "without_top_three_brl": sum(daily) - sum(sorted(v for v in daily if v > 0)[-3:]),
        "session_mean_empirical_95pct_brl": [distribution[49], distribution[1949]],
        "mean_session_lower_bonferroni_brl": distribution[math.ceil(len(distribution) * ALPHA / len(STRATEGIES)) - 1],
        "daily": [asdict(day) for day in audit.sessions],
        "price_friction_brl": metrics["trades"] * 2 * costs.price_ticks * WIN.tick_value,
    }
    if details:
        result["position_ledger"] = [asdict(trade) for trade in audit.trades]
    return result


def evaluate_block(
    days: Sequence[PreparedDay], engine: ExecutionSimulationEngine, *, details: bool = False,
) -> dict[str, dict]:
    regimes = [opening_regime(day) for day in days]
    return {key: {profile: audit_candidate(engine.run(days, (key,) * len(days), profile), regimes, costs, details=details)
                  for profile, costs in PROFILES.items()} for key in (*STRATEGIES, CASH)}


def choose_challenger(development: dict, validation: dict, ranking: Sequence[ScenarioStats]) -> str:
    for row in ranking:
        key = row.key
        if (row.score_p05 > 0 and validation[key]["stress"]["mean_session_lower_bonferroni_brl"] > 0
                and all(result["net_pnl"] > 0 and result["trades"] >= MIN_TRADES
                        for period_results in (development, validation) for result in period_results[key].values())):
            return key
    return CASH


def measure_sensitivity(validation: dict) -> list[dict]:
    checks = []
    for a, b in SENSITIVITY_PAIRS:
        pnl = {key: {profile: validation[key][profile]["net_pnl"] for profile in PROFILES} for key in (a, b)}
        checks.append({"variants": [a, b], "net_pnl_brl": pnl,
                       "both_positive_after_costs": all(value > 0 for result in pnl.values() for value in result.values())})
    return checks


def walk_forward(development: dict, validation: dict, days: Sequence[PreparedDay], engine: ExecutionSimulationEngine) -> dict:
    folds, choices = [], []
    regimes = [opening_regime(day) for day in days]
    for fold in range(3):
        start, end = fold * len(days) // 3, (fold + 1) * len(days) // 3
        scores = {key: min(development[key][p]["net_pnl"] + sum(row["net_pnl"] for row in validation[key][p]["daily"][:start])
                           for p in PROFILES) for key in (*STRATEGIES, CASH)}
        chosen = max(scores, key=lambda key: (scores[key], key == CASH))
        folds.append({"start": days[start].session.day, "end": days[end - 1].session.day, "selected": chosen,
                      "score_from_prior_periods_brl": scores[chosen]})
        choices.extend([chosen] * (end - start))
    return {"folds": folds, "results": {p: audit_candidate(engine.run(days, choices, p), regimes, costs, details=False)
                                          for p, costs in PROFILES.items()}}


def agent_states() -> dict[str, str]:
    return {
        "Pesquisa quantitativa": "Ativo · janelas cronológicas e reamostragem por blocos",
        "Scanner de mercado": "Ativo · fonte, hash, sessão, sequência e grade de preços",
        "Detector de regime": "Ativo · eficiência dos primeiros 30 minutos",
        "Tendência": "Ativo · médias exponenciais e retorno à VWAP",
        "Reversão à média": "Ativo · bandas e falha de rompimento da abertura",
        "Rompimento": "Ativo · faixa de abertura, momento e expansão de amplitude",
        "Fluxo de ordens": "Bloqueado · exige negócios com agressor e, para fila, eventos do livro",
        "Inteligência macro": "Bloqueado · exige horário original e versão de publicação oficial",
        "Seletor de estratégias": "Ativo · compara com caixa e congela a seleção",
        "Governador de risco": "Ativo · veto determinístico, exposição de um contrato e reconciliação",
        "Simulador de execução": "Ativo · replay M1, com preços e custos simulados",
        "Auditoria de performance": "Ativo · operações, lotes, vetos, métricas e proveniência",
    }


def evaluate(
    sessions: Sequence[Session], provenance: dict, validation_start: date, holdout_start: date, report: Path, *,
    risk: WinRiskPolicy = DESK_WIN_RISK, simulation: MonteCarloConfig = MonteCarloConfig(),
    fresh_after: date | None = None, mode: str = "backtest",
) -> dict:
    engine = ExecutionSimulationEngine(risk, mode)
    if provenance.get("kind") not in ("historical", "synthetic") or not all(
        provenance.get(key) for key in ("source", "license")
    ):
        raise ValueError("declaração de origem, licença e tipo de dado é obrigatória")
    selection_path = report.with_suffix(".selection.json")
    if report.suffix.lower() != ".json" or report.exists() or selection_path.exists():
        raise ValueError("use um caminho JSON novo para o relatório e a seleção")
    if not validation_start < holdout_start or not 3 * MIN_SESSIONS <= len(sessions) <= MAX_SESSIONS:
        raise ValueError("use janelas em ordem e entre 180 e 2.000 sessões")
    if any(a.day >= b.day for a, b in zip(sessions, sessions[1:])):
        raise ValueError("sessões duplicadas ou fora de ordem")
    if fresh_after is not None:
        require_unseen_holdout(holdout_start, fresh_after)
    start, end = ([day for day in sessions if day.day < boundary] for boundary in (validation_start, holdout_start))
    blocks = {"development": start, "validation": end[len(start):], "holdout": sessions[len(end):]}
    if min(map(len, blocks.values())) < MIN_SESSIONS:
        raise ValueError(f"cada janela precisa de {MIN_SESSIONS} sessões completas")
    development = evaluate_block(prepare(blocks["development"], baselines=True), engine)
    validation_days = prepare(blocks["validation"], baselines=True)
    validation = evaluate_block(validation_days, engine)
    paths = tuple(CandidatePath(key, *(tuple(row["net_pnl"] * 100 / risk.initial_cash for row in validation[key][p]["daily"])
                                       for p in PROFILES)) for key in STRATEGIES)
    ranking = MonteCarloAgent(simulation).rank(paths, (len(validation_days),))
    selected = choose_challenger(development, validation, ranking)
    walk = walk_forward(development, validation, validation_days, engine)
    frozen = {
        "schema": 1, "experiment": EXPERIMENT, "mode": "backtest", "provenance": provenance,
        "instrument": {**asdict(WIN), "tick_value": WIN.tick_value}, "risk_policy": asdict(risk),
        "agents": agent_states(), "strategies": BASELINE_LABELS, "champion": CASH, "challenger": selected,
        "periods": {label: period(days) for label, days in blocks.items()},
        "execution_profiles": {key: asdict(costs) for key, costs in PROFILES.items()},
        "simulation": asdict(simulation), "ranking": [asdict(row) for row in ranking],
        "multiplicity": {"method": "Bonferroni, limite unilateral por blocos na validação", "alpha_family": ALPHA,
                         "attempts": len(STRATEGIES)},
        "fresh_after": fresh_after,
        "holdout_eligibility": ("synthetic" if provenance["kind"] == "synthetic"
                                else holdout_eligibility(holdout_start, fresh_after, provenance)),
        "sensitivity": measure_sensitivity(validation), "walk_forward": walk,
        "development": development, "validation": validation,
    }
    write_json(selection_path, frozen)
    final_days = prepare(blocks["holdout"], baselines=True)
    outcomes = evaluate_block(final_days, engine, details=True)
    last = final_days[-1].session.candles[-1]
    checks = gates(outcomes[selected]) if selected != CASH else None
    result = {**frozen, "holdout": outcomes, "selected_strategy_gates": checks, "status": "research_only",
              "live_ready": False, "paper_trading": "not_run", "data_resolution": "OHLCV M1",
              "quote": {"price": last.close, "at": last.timestamp + timedelta(minutes=1),
                        "regime": opening_regime(final_days[-1])}}
    write_json(report, result)
    return result


def demo(seed: int) -> Iterator[Candle]:
    rng = random.Random(seed)
    day = date(2024, 1, 2)
    spec = WIN.research_session
    for n in range(180):
        while day.weekday() >= 5:
            day += timedelta(days=1)
        stamp = datetime.combine(day, spec.start, spec.tz)
        anchor = value = 24_000 + rng.randrange(-200, 201)
        drift = (2, -2, 0, 0)[n % 4]
        for minute in range(spec.bars):
            open_tick = value
            shock = rng.randrange(-22, 23) if n % 4 == 3 else rng.randrange(-10, 11)
            value += drift + shock + ((anchor - value) // 18 if n % 4 == 2 else 0)
            high = max(open_tick, value) + rng.randrange(5)
            low = min(open_tick, value) - rng.randrange(5)
            yield Candle(stamp + timedelta(minutes=minute), open_tick * WIN.tick_size, high * WIN.tick_size,
                         low * WIN.tick_size, value * WIN.tick_size, rng.randrange(100, 900))
        day += timedelta(days=1)


def load_policy(path: Path | None, kill_switch: bool) -> WinRiskPolicy:
    if path is None:
        return replace(DESK_WIN_RISK, kill_switch=kill_switch)
    if not path.is_file():
        raise ValueError("a política deve ser um arquivo regular")
    with path.open("rb") as handle:
        info = fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 8192:
            raise ValueError("a política deve ser um TOML de até 8 KiB")
        payload = handle.read(8193)
    if len(payload) > 8192:
        raise ValueError("a política deve ser um TOML de até 8 KiB")
    config = tomllib.loads(payload.decode("utf-8"))
    if set(config) != {"risk"} or not isinstance(config["risk"], dict):
        raise ValueError("esperada apenas a seção [risk]")
    policy = WinRiskPolicy.configured({**asdict(DESK_WIN_RISK), **config["risk"]})
    return replace(policy, kill_switch=True) if kill_switch else policy


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--csv", action="append", type=Path)
    parser.add_argument("--source")
    parser.add_argument("--license")
    parser.add_argument("--price-basis")
    parser.add_argument("--validation-start", type=date.fromisoformat)
    parser.add_argument("--holdout-start", type=date.fromisoformat)
    parser.add_argument("--fresh-after", type=date.fromisoformat)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--simulations", type=int, default=4096)
    parser.add_argument("--risk", type=Path)
    parser.add_argument("--kill-switch", action="store_true")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.demo:
            if any((args.fresh_after, args.source, args.license, args.price_basis, args.validation_start, args.holdout_start)):
                raise ValueError("a demonstração usa proveniência e janelas sintéticas predefinidas")
            sessions = MarketDataAgent(WIN.research_session).prepare(demo(args.seed))
            provenance = {"kind": "synthetic", "source": "Gerador QuantDesk", "license": "Gerado localmente",
                          "seed": args.seed, "sha256": hashlib.sha256(f"{EXPERIMENT}:{args.seed}".encode()).hexdigest()}
            validation_start, holdout_start = sessions[60].day, sessions[120].day
        else:
            if not all((args.source, args.license, args.price_basis, args.validation_start, args.holdout_start)):
                raise ValueError("CSV exige fonte, licença, base de preço e as duas datas de corte")
            sessions, provenance = load_inputs(args.csv, args.source, args.price_basis)
            provenance.update(kind="historical", license=provenance_label(args.license))
            validation_start, holdout_start = args.validation_start, args.holdout_start
        result = evaluate(sessions, provenance, validation_start, holdout_start, args.report,
                          risk=load_policy(args.risk, args.kill_switch), fresh_after=args.fresh_after,
                          simulation=MonteCarloConfig(workers=args.workers, scenarios=args.simulations))
    except (OSError, csv.Error, ValueError) as error:
        parser.exit(2, f"erro: {error}\n")
    print(json.dumps({key: result[key] for key in ("status", "champion", "challenger", "holdout_eligibility")}))


if __name__ == "__main__":
    main()
