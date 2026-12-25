from __future__ import annotations

import random
from dataclasses import asdict, dataclass
from statistics import fmean
from typing import Sequence

from .agents import Family, Friction, Guardrails, StrategySpec
from .market_data import Session, SessionSpec
from .monte_carlo import BLOCK_LENGTHS, CandidatePath, MonteCarloAgent, MonteCarloConfig
from .replay import AuditAgent, Metrics, ReplayEngine

FAMILIES: tuple[Family, ...] = ("trend", "breakout", "reversion")
FOLD_COUNT = 3
MIN_SESSIONS = 60


@dataclass(frozen=True, slots=True)
class CandidateResult:
    spec: StrategySpec
    validation: tuple[Metrics, ...]

    @property
    def score(self) -> float:
        return fmean(metric.net_return_pct - 0.75 * metric.max_drawdown_pct for metric in self.validation)

    @property
    def profitable_folds(self) -> int:
        return sum(metric.net_pnl > 0 for metric in self.validation)


def period(sessions: Sequence[Session]) -> dict[str, str | int]:
    return {"start": sessions[0].day.isoformat(), "end": sessions[-1].day.isoformat(),
            "sessions": len(sessions)}


def bootstrap_mean_samples(pnl: Sequence[float], seed: int = 731) -> list[float]:
    """Médias ordenadas de reamostragens por blocos móveis de até cinco sessões."""
    rng = random.Random(seed)
    size = len(pnl)
    block_size = min(5, size)
    samples = []
    for _ in range(2_000):
        draw: list[float] = []
        while len(draw) < size:
            start = rng.randrange(size - block_size + 1)
            draw.extend(pnl[start:start + block_size])
        samples.append(fmean(draw[:size]))
    samples.sort()
    return samples


def bootstrap_mean_interval(pnl: Sequence[float], seed: int = 731) -> tuple[float, float]:
    samples = bootstrap_mean_samples(pnl, seed)
    return samples[49], samples[1949]


class EvaluationAgent:
    def __init__(
        self, symbol: str, session: SessionSpec, rules: Guardrails, costs: Friction,
        simulation: MonteCarloConfig = MonteCarloConfig(),
    ) -> None:
        self.symbol = symbol
        self.session = session
        self.rules = rules
        self.costs = costs
        self.simulation = simulation

    def run(self, spec: StrategySpec, sessions: Sequence[Session], costs: Friction) -> AuditAgent:
        return ReplayEngine(self.symbol, spec, self.rules, costs, self.session.step_minutes).run(sessions)

    @staticmethod
    def _describe(audit: AuditAgent, details: bool) -> dict:
        result = {
            "metrics": asdict(audit.metrics()),
            "performance": audit.performance(),
            "mean_session_pnl_95pct": bootstrap_mean_interval([day.net_pnl for day in audit.sessions]),
            "rejections": audit.rejections,
            "sessions": [asdict(day) for day in audit.sessions],
        }
        if details:
            result["trades"] = [asdict(trade) for trade in audit.trades]
        return result

    def evaluate(
        self, sessions: Sequence[Session], provenance: dict[str, object], details: bool = False,
    ) -> dict:
        if len(sessions) < MIN_SESSIONS:
            raise ValueError(f"forneça ao menos {MIN_SESSIONS} sessões completas")
        if self.session.bars < 22:
            raise ValueError("a janela de pesquisa precisa de pelo menos 22 candles por sessão")
        candidates = [
            StrategySpec(family, window, stop)
            for family in FAMILIES
            for window in (7, 11, 16)
            for stop in (0.003, 0.006, 0.010)
        ]
        cutoff = len(sessions) - max(15, len(sessions) // 5)
        warmup = cutoff // 2
        boundaries = [warmup + (cutoff - warmup) * index // FOLD_COUNT for index in range(FOLD_COUNT + 1)]
        folds = list(zip(boundaries[:-1], boundaries[1:]))
        validation = {spec: [] for spec in candidates}
        base_paths: dict[StrategySpec, list[float]] = {spec: [] for spec in candidates}
        stress_paths: dict[StrategySpec, list[float]] = {spec: [] for spec in candidates}
        stress_costs = self.costs.stressed()
        scale = 100 / self.rules.initial_cash
        walk_forward = []

        for start, end in folds:
            training = sessions[:start]
            window = sessions[start:end]
            training_results = [
                CandidateResult(spec, (self.run(spec, training, self.costs).metrics(),))
                for spec in candidates
            ]
            selected = max(training_results, key=lambda item: item.score)
            for spec in candidates:
                base = self.run(spec, window, self.costs)
                stress = self.run(spec, window, stress_costs)
                validation[spec].append(base.metrics())
                base_paths[spec].extend(day.net_pnl * scale for day in base.sessions)
                stress_paths[spec].extend(day.net_pnl * scale for day in stress.sessions)
            walk_forward.append({
                "training": period(training), "validation": period(window),
                "strategy": selected.spec.key, "validation_metrics": asdict(validation[selected.spec][-1]),
            })

        path_ranking = MonteCarloAgent(self.simulation).rank(
            [CandidatePath(spec.key, tuple(base_paths[spec]), tuple(stress_paths[spec])) for spec in candidates],
            tuple(end - start for start, end in folds),
        )
        results = {spec.key: CandidateResult(spec, tuple(validation[spec])) for spec in candidates}
        ranking = [results[item.key] for item in path_ranking]
        winner = ranking[0]
        active_selected = path_ranking[0].score_p05 > 0
        neighbors = [
            entry for entry in ranking
            if entry.spec.family == winner.spec.family
            and (entry.spec.window == winner.spec.window) != (entry.spec.stop_pct == winner.spec.stop_pct)
        ]
        neighbors_positive = sum(
            fmean(metric.net_pnl for metric in entry.validation) > 0 for entry in neighbors
        )
        holdout = sessions[cutoff:]
        base = self.run(winner.spec, holdout, self.costs)
        stress = self.run(winner.spec, holdout, stress_costs)
        base_report = self._describe(base, details)
        stress_report = self._describe(stress, details)
        base_metrics = base.metrics()
        stress_metrics = stress.metrics()
        gates = {
            "monte_carlo_beats_no_trade": active_selected,
            "base_and_stress_at_least_30_trades": min(base_metrics.trades, stress_metrics.trades) >= 30,
            "base_and_stress_positive_net_pnl": min(base_metrics.net_pnl, stress_metrics.net_pnl) > 0,
            "base_and_stress_profit_factor_at_least_1_1": min(
                base_metrics.profit_factor or 0, stress_metrics.profit_factor or 0,
            ) >= 1.1,
            "base_and_stress_drawdown_at_most_3_pct": max(
                base_metrics.max_drawdown_pct, stress_metrics.max_drawdown_pct,
            ) <= 3,
            "positive_validation_in_two_folds": winner.profitable_folds >= 2,
            "at_least_half_neighbors_positive": neighbors_positive * 2 >= len(neighbors),
            "positive_lower_bootstrap_bound_under_stress": stress_report["mean_session_pnl_95pct"][0] > 0,
        }
        gates_passed = all(gates.values())
        status = "review_for_external_paper" if gates_passed and provenance["kind"] == "historical_csv" else "research_only"
        return {
            "mode": "offline_paper",
            "symbol": self.symbol,
            "data": provenance,
            "session": {
                "start": self.session.start.isoformat(), "end": self.session.end.isoformat(),
                "interval_minutes": self.session.step_minutes, "utc_offset_minutes": self.session.offset_minutes,
                "timestamp_convention": "bar_open",
            },
            "risk": asdict(self.rules),
            "walk_forward": walk_forward,
            "selection": {
                "decision": "active_candidate" if active_selected else "flat",
                "selected_strategy": asdict(winner.spec) if active_selected else None,
                "cash_score": 0,
                "simulation": asdict(self.simulation),
                "block_lengths": BLOCK_LENGTHS,
                "candidate_count": len(candidates),
                "rule": "p05_of_worst_cost_profile_return_minus_0_75_drawdown",
            },
            "ranking": [
                {"strategy": asdict(entry.spec), "score": result.score_p05,
                 "validation_score": entry.score, "positive_folds": entry.profitable_folds,
                 "monte_carlo": asdict(result)}
                for entry, result in zip(ranking, path_ranking)
            ],
            "frozen_strategy": asdict(winner.spec),
            "sensitivity": {"positive_neighbors": neighbors_positive, "neighbors_tested": len(neighbors)},
            "holdout": {
                "period": period(holdout),
                "diagnostic_only": not active_selected,
                "flat_benchmark_net_return_pct": 0,
                "base": {"costs": asdict(self.costs), **base_report},
                "stress": {"costs": asdict(stress_costs), **stress_report},
            },
            "gates": gates,
            "numeric_gates_passed": gates_passed,
            "status": status,
            "live_ready": False,
        }
