"""Comparação cronológica de hipóteses no simulador local de WIN."""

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
from .strategies.win_structure import (
    BOS_RETEST_BARS, FILTERED_CHOCH_AGENTS, FVG_RETEST_BARS, PIVOT_RADIUS, STRUCTURE_AGENTS, SWEEP_CONFIRM_BARS,
)
from .strategies.win_tutorials import (
    AFTERNOON_CONTEXT_MINUTES, AFTERNOON_MAX_RANGE_SHARE, AFTERNOON_MIN_TREND_SHARE, AFTERNOON_RANGE_MINUTES,
    AFTERNOON_SIGNAL_MINUTES, AFTERNOON_TUTORIAL_AGENTS,
    FILTERED_TUTORIAL_AGENTS, KELTNER_SLOW, KELTNER_TUTORIAL_AGENTS, KELTNER_WIDTH, LAST_OPEN_SIGNAL_MINUTE,
    M5_MIN_CLOSED, OPENING_TUTORIAL_AGENTS, OPEN_RANGE_MINUTES,
    PATTERN_TUTORIAL_AGENTS, REVERSAL_TUTORIAL_AGENTS, TUTORIAL_AGENTS, VOLUME_LOOKBACK,
)
from .win_replay import (
    BASE, CONTEXT, CONTEXT_MINUTES, RANGE_EFFICIENCY, STRESS, TREND_EFFICIENCY, WINDOW, DAILY_LOSS,
    EQUITY_FLOOR, INITIAL_CASH, MAX_CHASE_TICKS, MAX_NOTIONAL, MAX_TRADES, REAL_PER_TICK, TRADE_RISK,
    PreparedDay, prepare, run,
)

PROFILES = {"base": BASE, "stress": STRESS}
MIN_SESSIONS = 60
MIN_TRADES = 30
COMPARE_MINUTES = (1, 2, 5)
LAST_REUSED_WIN = date(2025, 11, 28)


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
        "performance": audit.performance(),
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


def candidate_key(key: str, frame: int | None) -> str:
    return key if frame is None else f"{key}_m{frame}"


def require_unseen_holdout(holdout_start: date, fresh_after: date) -> None:
    if holdout_start <= max(fresh_after, LAST_REUSED_WIN):
        raise ValueError("o período final deve começar depois de todo o histórico WIN já consultado")


def holdout_eligibility(holdout_start: date, fresh_after: date | None, provenance: dict) -> str:
    if provenance.get("holdout_reuse") or holdout_start <= max(LAST_REUSED_WIN, fresh_after or LAST_REUSED_WIN):
        return "previously_seen"
    return "declared_unseen" if fresh_after is not None else "freshness_undeclared"


def evaluate(
    sessions: Sequence[Session], provenance: dict, validation_start: date, holdout_start: date,
    simulation: MonteCarloConfig, report_path: Path, *, details: bool = False, contextual: bool = False,
    refined: bool = False, compare_timeframes: bool = False, tutorials: bool = False,
    filtered_tutorials: bool = False, pattern_tutorials: bool = False, reversal_tutorials: bool = False,
    opening_tutorials: bool = False, keltner_tutorials: bool = False, structure_tutorials: bool = False,
    choch_tutorials: bool = False, afternoon_tutorials: bool = False, fresh_after: date | None = None,
) -> dict:
    selection_path = report_path.with_suffix(".selection.json")
    if report_path.suffix.lower() != ".json" or report_path.exists() or selection_path.exists():
        raise ValueError("escolha um novo caminho terminado em .json para registrar o teste")
    if not validation_start < holdout_start:
        raise ValueError("a validação deve vir antes da amostra final")
    structure_tutorials = structure_tutorials or choch_tutorials
    tutorials = (tutorials or filtered_tutorials or pattern_tutorials or reversal_tutorials
                 or opening_tutorials or keltner_tutorials or structure_tutorials or afternoon_tutorials)
    if tutorials and (contextual or refined or compare_timeframes):
        raise ValueError("as regras das aulas usam periodicidades e filtros próprios")
    if fresh_after is not None:
        require_unseen_holdout(holdout_start, fresh_after)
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
    check_pending = contextual or tutorials
    frames = COMPARE_MINUTES if compare_timeframes else (None,)
    agents = TUTORIAL_AGENTS if tutorials else AGENTS
    if filtered_tutorials:
        agents = (*agents, *FILTERED_TUTORIAL_AGENTS)
    if pattern_tutorials:
        agents = (*agents, *PATTERN_TUTORIAL_AGENTS)
    if reversal_tutorials:
        agents = (*agents, *REVERSAL_TUTORIAL_AGENTS)
    if opening_tutorials:
        agents = (*agents, *OPENING_TUTORIAL_AGENTS)
    if keltner_tutorials:
        agents = (*agents, *KELTNER_TUTORIAL_AGENTS)
    if structure_tutorials:
        agents = (*agents, *STRUCTURE_AGENTS)
    if choch_tutorials:
        agents = (*agents, *FILTERED_CHOCH_AGENTS)
    if afternoon_tutorials:
        agents = (*agents, *AFTERNOON_TUTORIAL_AGENTS)
    setup = {"contextual": contextual, "refined": refined, "tutorials": tutorials,
             "filtered_tutorials": filtered_tutorials, "pattern_tutorials": pattern_tutorials,
             "reversal_tutorials": reversal_tutorials, "opening_tutorials": opening_tutorials,
             "keltner_tutorials": keltner_tutorials, "structure_tutorials": structure_tutorials,
             "choch_tutorials": choch_tutorials, "afternoon_tutorials": afternoon_tutorials}
    comparisons, paths = {}, []
    candidates = {}
    for frame in frames:
        development = prepare(blocks["development"], signal_minutes=frame, **setup)
        validation = prepare(blocks["validation"], signal_minutes=frame, **setup)
        for agent in agents:
            key = candidate_key(agent.key, frame)
            candidates[key] = (agent.key, frame)
            comparison = {label: run_profiles(part, agent.key, contextual=check_pending) for label, part in (
                ("development", development), ("validation", validation),
            )}
            audit = comparison["validation"]
            paths.append(CandidatePath(key, *(
                tuple(day.net_pnl * 100 / INITIAL_CASH for day in audit[profile].sessions) for profile in PROFILES
            )))
            comparisons[key] = {
                label: {profile: summary(result) for profile, result in results.items()}
                for label, results in comparison.items()
            }
        del development, validation
    ranking = MonteCarloAgent(simulation).rank(paths, (len(blocks["validation"]),))
    selected = next((row.key for row in ranking if row.score_p05 > 0 and all(
        summary_["net_pnl"] > 0 and summary_["trades"] >= MIN_TRADES
        for results in comparisons[row.key].values() for summary_ in results.values()
    )), "caixa")
    frozen = {
        "experiment": f"wall_street_invest_win_v{4 if refined else 3 if contextual else 2}",
        "provenance": provenance,
        "asset": "WIN", "periods": reference_periods, "market_offset_minutes": WINDOW.offset_minutes,
        "window_open": WINDOW.start.isoformat(), "window_close": WINDOW.end.isoformat(),
        "agents": [{"name": agent.key, "minutes": agent.minutes, "warmup": agent.warmup} for agent in agents],
        "capital_brl": INITIAL_CASH, "tick_points": TICK, "tick_value_brl": REAL_PER_TICK,
        "limits": {"contracts": 1, "daily_trades": MAX_TRADES, "trade_risk_brl": TRADE_RISK,
                   "daily_loss_brl": DAILY_LOSS, "notional_brl": MAX_NOTIONAL, "equity_floor_brl": EQUITY_FLOOR,
                   "max_chase_ticks": MAX_CHASE_TICKS},
        "costs": {profile: asdict(costs) for profile, costs in PROFILES.items()},
        "holdout_eligibility": holdout_eligibility(holdout_start, fresh_after, provenance),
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
    if tutorials:
        frozen["experiment"] = "win_tutorials_atom_m2_masuda_m5"
        frozen["cancel_invalidated_pending_breakout"] = True
    if filtered_tutorials:
        frozen["experiment"] += "_context_volume"
    if pattern_tutorials:
        frozen["experiment"] += "_inside_123"
    if reversal_tutorials:
        frozen["experiment"] += "_harami_stars"
    if opening_tutorials:
        frozen["experiment"] += "_opening_range"
        frozen["opening_range"] = {"minutes": OPEN_RANGE_MINUTES, "last_signal_minute": LAST_OPEN_SIGNAL_MINUTE}
    if keltner_tutorials:
        frozen["experiment"] += "_keltner_pullback"
        frozen["keltner_pullback"] = {"ema_periods": [20, KELTNER_SLOW], "atr_period": 20,
                                     "atr_multiple": KELTNER_WIDTH, "stop_offset_ticks": 1}
    if structure_tutorials:
        frozen["experiment"] += "_price_structure_v1"
        frozen["price_structure"] = {"pivot_bars_each_side": PIVOT_RADIUS, "bos_retest_max_bars": BOS_RETEST_BARS,
                                     "sweep_confirmation_max_bars": SWEEP_CONFIRM_BARS,
                                     "fvg_retest_max_bars": FVG_RETEST_BARS, "fvg_middle_min_body_share": 0.6,
                                     "level_offset_ticks": 1, "reward_risk": 1.5}
    if choch_tutorials:
        frozen["experiment"] += "_choch_filters_v1"
        frozen["choch_filters"] = {"closed_m5_ema_periods": [9, 21], "min_closed_m5": M5_MIN_CLOSED,
                                   "prior_m2_volume_bars": VOLUME_LOOKBACK}
    if afternoon_tutorials:
        frozen["experiment"] += "_afternoon_breakout_v1"
        frozen["afternoon_breakout"] = {
            "context_minutes": AFTERNOON_CONTEXT_MINUTES, "range_minutes": AFTERNOON_RANGE_MINUTES,
            "confirmation_minutes_from_open": AFTERNOON_SIGNAL_MINUTES,
            "minimum_trend_share": AFTERNOON_MIN_TREND_SHARE, "maximum_range_share": AFTERNOON_MAX_RANGE_SHARE,
        }
    if fresh_after is not None:
        frozen["holdout_unseen_after"] = fresh_after
    if compare_timeframes:
        frozen["experiment"] += "_m1_m2_m5"
        frozen["timeframes"] = {"signal_minutes": COMPARE_MINUTES, "execution_minutes": 1,
                                "indicator_periods": "same_number_of_candles",
                                "pending_order_minutes": "held_at_each_agents_original_value"}
        frozen["candidates"] = {key: {"agent": agent, "signal_minutes": frame}
                                for key, (agent, frame) in candidates.items()}
    write_json(selection_path, frozen)
    outcomes = {}
    for frame in frames:
        holdout = prepare(blocks["holdout"], signal_minutes=frame, **setup)
        outcomes.update({
            candidate_key(agent.key, frame): {profile: summary(result, details=details) for profile, result in
                                              run_profiles(holdout, agent.key, contextual=check_pending).items()}
            for agent in agents
        })
        del holdout
    checks = gates(outcomes[selected]) if selected != "caixa" else None
    if compare_timeframes and checks is not None:
        agent, frame = candidates[selected]
        index = COMPARE_MINUTES.index(frame)
        neighbors = [other for j, other in enumerate(COMPARE_MINUTES) if abs(j - index) == 1]
        checks["positive_in_an_adjacent_timeframe"] = any(
            all(m["net_pnl"] > 0 and m["trades"] >= MIN_TRADES
                for m in outcomes[candidate_key(agent, other)].values()) for other in neighbors
        )
    passed = bool(checks) and all(checks.values()) and frozen["holdout_eligibility"] == "declared_unseen"
    result = {**frozen, "holdout_is_diagnostic_for_unselected": True, "holdout": outcomes,
              "selected_strategy_gates": checks, "parameters_sensitivity_tested": False,
              "timeframe_sensitivity_tested": compare_timeframes,
              "status": "confirm_on_fresh_paper_data" if passed else "research_only", "live_ready": False}
    write_json(report_path, result)
    return result


def load_inputs(paths: Sequence[Path], source: str, price_basis: str) -> tuple[list[Session], dict]:
    if not 1 <= len(paths) <= 12:
        raise ValueError("use de um a 12 arquivos em ordem cronológica")
    data_agent = MarketDataAgent(WINDOW)
    sessions, hashes = [], []
    for path in paths:
        candles, digest = read_candle_csv(path)
        sessions.extend(data_agent.prepare(candles))
        hashes.append(digest)
    provenance = {"source": provenance_label(source), "price_basis": provenance_label(price_basis),
                  "csv_sha256": hashes}
    return sessions, provenance


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="append", type=Path, required=True, help="CSV M1, um ou mais arquivos em ordem")
    parser.add_argument("--source", required=True)
    parser.add_argument("--price-basis", required=True)
    parser.add_argument("--validation-start", type=date.fromisoformat, required=True)
    parser.add_argument("--holdout-start", type=date.fromisoformat, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--rules", choices=("playlist", "contextual", "original", "aulas-m2-m5", "aulas-filtradas",
                                            "aulas-formacoes", "aulas-reversao", "abertura", "keltner", "estrutura",
                                            "estrutura-choch", "congestao-tarde"),
                        default="contextual")
    parser.add_argument("--fresh-after", type=date.fromisoformat, help="última data já consultada no projeto")
    parser.add_argument("--compare-timeframes", action="store_true", help="testa sinais M1, M2 e M5 nos mesmos pregões")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--details", action="store_true", help="inclui operações período final no JSON")
    args = parser.parse_args()
    try:
        sessions, provenance = load_inputs(args.csv, args.source, args.price_basis)
        report = evaluate(sessions, provenance, args.validation_start, args.holdout_start,
                          MonteCarloConfig(workers=args.workers), args.report, details=args.details,
                          contextual=args.rules == "contextual", refined=args.rules == "playlist",
                          compare_timeframes=args.compare_timeframes, tutorials=args.rules == "aulas-m2-m5",
                          filtered_tutorials=args.rules == "aulas-filtradas",
                          pattern_tutorials=args.rules == "aulas-formacoes",
                          reversal_tutorials=args.rules == "aulas-reversao",
                          opening_tutorials=args.rules == "abertura", keltner_tutorials=args.rules == "keltner",
                          structure_tutorials=args.rules == "estrutura", choch_tutorials=args.rules == "estrutura-choch",
                          afternoon_tutorials=args.rules == "congestao-tarde", fresh_after=args.fresh_after)
        print(json.dumps({"selected": report["selected_before_holdout"], "status": report["status"],
                          "report": str(args.report)}, ensure_ascii=False))
    except (csv.Error, ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
