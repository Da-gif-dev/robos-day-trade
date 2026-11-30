from __future__ import annotations

import math
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context
from statistics import median
from typing import Sequence

BLOCK_LENGTHS = (3, 5, 10)
BATCH_SIZE = 256
MAX_WORK = 120_000_000


@dataclass(frozen=True, slots=True)
class MonteCarloConfig:
    scenarios: int = 4_096
    workers: int = 4
    seed: int = 991

    def __post_init__(self) -> None:
        if not 256 <= self.scenarios <= 20_000 or not 1 <= self.workers <= 8:
            raise ValueError("use 256 a 20.000 cenários e 1 a 8 processos")
        if not 0 <= self.seed < 2**63:
            raise ValueError("semente Monte Carlo fora do intervalo aceito")


@dataclass(frozen=True, slots=True)
class CandidatePath:
    key: str
    base: tuple[float, ...]
    stress: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class ScenarioStats:
    key: str
    score_p05: float
    return_p05_pct: float
    median_return_pct: float
    loss_frequency: float
    drawdown_p95_pct: float


def _sample_indices(rng: random.Random, fold_sizes: tuple[int, ...]) -> list[int]:
    indices: list[int] = []
    offset = 0
    block_length = rng.choice(BLOCK_LENGTHS)
    for count in fold_sizes:
        width = min(block_length, count)
        end = offset + count
        while len(indices) < end:
            start = offset + rng.randrange(count - width + 1)
            indices.extend(range(start, start + min(width, end - len(indices))))
        offset = end
    return indices


def _scenario_path(pnl: tuple[float, ...], indices: list[int]) -> tuple[float, float]:
    cash = peak = 100.0
    drawdown = 0.0
    for index in indices:
        cash += pnl[index]
        peak = max(peak, cash)
        drawdown = max(drawdown, 100 * (peak - cash) / peak)
    return cash - 100, drawdown


def _evaluate_batch(
    paths: tuple[CandidatePath, ...], fold_sizes: tuple[int, ...], seed: int, start: int, end: int,
) -> list[list[tuple[float, float, float]]]:
    outcomes: list[list[tuple[float, float, float]]] = [[] for _ in paths]
    for scenario in range(start, end):
        indices = _sample_indices(random.Random((seed << 32) | scenario), fold_sizes)
        for path, series in zip(paths, outcomes):
            base, base_dd = _scenario_path(path.base, indices)
            stress, stress_dd = _scenario_path(path.stress, indices)
            score = min(base - 0.75 * base_dd, stress - 0.75 * stress_dd)
            series.append((score, min(base, stress), max(base_dd, stress_dd)))
    return outcomes


def _quantile(values: Sequence[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * fraction) - 1]


class MonteCarloAgent:
    """Compara candidatas em reamostragens pareadas da validação."""

    def __init__(self, config: MonteCarloConfig) -> None:
        self.config = config

    def rank(self, paths: Sequence[CandidatePath], fold_sizes: tuple[int, ...]) -> list[ScenarioStats]:
        size = sum(fold_sizes)
        candidates = tuple(paths)
        if not candidates or not fold_sizes or any(count < 1 for count in fold_sizes):
            raise ValueError("séries de validação vazias")
        if self.config.scenarios * size * len(candidates) * 2 > MAX_WORK:
            raise ValueError("orçamento Monte Carlo excedido, reduza cenários ou sessões")
        if len({path.key for path in candidates}) != len(candidates):
            raise ValueError("chaves de candidatas duplicadas")
        for path in candidates:
            for pnl in (path.base, path.stress):
                if len(pnl) != size or not all(math.isfinite(value) and abs(value) <= 1e8 for value in pnl):
                    raise ValueError("série de validação inválida")

        starts = range(0, self.config.scenarios, BATCH_SIZE)
        work = [
            (candidates, fold_sizes, self.config.seed, start, min(start + BATCH_SIZE, self.config.scenarios))
            for start in starts
        ]
        combined: list[list[tuple[float, float, float]]] = [[] for _ in candidates]
        if self.config.workers == 1 or len(work) == 1:
            self._collect(combined, (_evaluate_batch(*batch) for batch in work))
        else:
            with ProcessPoolExecutor(
                max_workers=min(self.config.workers, len(work)), mp_context=get_context("spawn"),
            ) as pool:
                futures = [pool.submit(_evaluate_batch, *batch) for batch in work]
                self._collect(combined, (future.result() for future in futures))

        stats = []
        for path, outcomes in zip(candidates, combined):
            scores, returns, drawdowns = zip(*outcomes)
            stats.append(ScenarioStats(
                path.key, _quantile(scores, 0.05), _quantile(returns, 0.05), median(returns),
                sum(value < 0 for value in returns) / len(returns), _quantile(drawdowns, 0.95),
            ))
        return sorted(stats, key=lambda item: (-item.score_p05, -item.median_return_pct, item.key))

    @staticmethod
    def _collect(combined: list, batches) -> None:
        for batch in batches:
            for total, chunk in zip(combined, batch):
                total.extend(chunk)
