"""Seleção de estratégias WIN por recompensa de um pregão, em replay local."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, deque
from dataclasses import asdict
from datetime import date
from math import sqrt
from pathlib import Path
from statistics import fmean, stdev
from typing import Sequence

from .market_data import Session
from .research import period
from .strategies.win_tutorials import KELTNER_TUTORIAL_AGENTS, OPENING_TUTORIAL_AGENTS, TUTORIAL_AGENTS
from .win_replay import CONTEXT_MINUTES, TREND_EFFICIENCY, PreparedDay, prepare, regime_at, run_schedule
from .win_research import (
    MIN_SESSIONS, PROFILES, gates, holdout_eligibility, load_inputs, require_unseen_holdout, summary, write_json,
)

ARMS = tuple(agent.key for agent in (*TUTORIAL_AGENTS, *OPENING_TUTORIAL_AGENTS, *KELTNER_TUTORIAL_AGENTS))
REGIMES = ("alta", "baixa", "lateral")
CASH = "caixa"
MIN_CONTEXT_DAYS = 30
RECENT_WINDOWS = (120, 240)
MIN_RECENT_CONTEXT_DAYS = 20
REWARD_PENALTY = 1
RewardRow = tuple[str, dict[str, float]]


def opening_regime(day: PreparedDay) -> str:
    direction, efficiency = regime_at(day.prices, CONTEXT_MINUTES)
    if efficiency < TREND_EFFICIENCY or direction == 0:
        return "lateral"
    return "alta" if direction > 0 else "baixa"


def score_actions(rewards: dict[str, list[float]], penalty: int, *,
                  minimum: int = MIN_CONTEXT_DAYS) -> dict[str, float]:
    return {key: fmean(values) - penalty * stdev(values) / sqrt(len(values))
            for key, values in rewards.items() if len(values) >= minimum}


def best_action(scores: dict[str, float]) -> str:
    best = max(scores, key=scores.__getitem__, default=CASH)
    return best if scores.get(best, 0.0) > 0.0 else CASH


def reward_row(day: PreparedDay) -> RewardRow:
    rewards = {}
    for key in ARMS:
        audit = run_schedule((day,), (key,), PROFILES["stress"], contextual=True, earliest_signal=CONTEXT_MINUTES)
        rewards[key] = audit.sessions[0].net_pnl
    return opening_regime(day), rewards


def fit_policy(days: Sequence[PreparedDay], *, history: Sequence[RewardRow] | None = None) -> tuple[dict, dict]:
    rewards = {regime: {key: [] for key in ARMS} for regime in REGIMES}
    rows = history if history is not None else (reward_row(day) for day in days)
    for regime, outcomes in rows:
        for key, pnl in outcomes.items():
            rewards[regime][key].append(pnl)
    global_scores = score_actions({key: [v for name in REGIMES for v in rewards[name][key]] for key in ARMS}, 0)
    mean = {name: score_actions(rewards[name], 0) for name in REGIMES}
    conservative = {name: score_actions(rewards[name], 1) for name in REGIMES}
    policies = {
        "media_global": dict.fromkeys(REGIMES, best_action(global_scores)),
        "media_por_regime": {name: best_action(mean[name]) for name in REGIMES},
        "conservadora_por_regime": {name: best_action(conservative[name]) for name in REGIMES},
    }
    evidence = {
        "sessions_by_regime": {name: len(rewards[name][ARMS[0]]) for name in REGIMES},
        "trained_scores_brl_per_session": {"global": global_scores, "contextual_mean": mean,
                                          "contextual_one_standard_error": conservative},
    }
    return policies, evidence


def rolling_choices(history: Sequence[RewardRow], observations: Sequence[RewardRow],
                    windows: Sequence[int] = RECENT_WINDOWS) -> dict[str, list[str]]:
    """Atualiza as recompensas de cada sessão somente depois de escolher sua ação."""
    memory = {width: deque(history[-width:], maxlen=width) for width in windows}
    actions = {f"recente_{width}": [] for width in windows}
    for current in observations:
        regime, _ = current
        for width, past in memory.items():
            rewards = {key: [pnl[key] for observed, pnl in past if observed == regime] for key in ARMS}
            action = best_action(score_actions(rewards, REWARD_PENALTY, minimum=MIN_RECENT_CONTEXT_DAYS))
            actions[f"recente_{width}"].append(action)
            past.append(current)
    return actions


def simulate(days: Sequence[PreparedDay], policies: dict[str, dict[str, str]], *,
             adaptive_choices: dict[str, list[str]] | None = None) -> dict:
    regimes = [opening_regime(day) for day in days]
    planned = {name: [rules[regime] for regime in regimes] for name, rules in policies.items()}
    planned.update(adaptive_choices or {})
    results = {}
    for name, actions in planned.items():
        choices = [None if action == CASH else action for action in actions]
        audits = {profile: run_schedule(days, choices, cost, contextual=True, earliest_signal=CONTEXT_MINUTES)
                  for profile, cost in PROFILES.items()}
        regime_pnl = {
            profile: {regime: sum(session.net_pnl for observed, session in zip(regimes, audit.sessions, strict=True)
                                  if observed == regime)
                      for regime in REGIMES}
            for profile, audit in audits.items()
        }
        results[name] = {"choices": dict(Counter(actions)), "pnl_by_regime": regime_pnl,
                         "profiles": {profile: summary(audit) for profile, audit in audits.items()}}
    return results


def evaluate_policy(
    sessions: Sequence[Session], provenance: dict, validation_start: date, holdout_start: date,
    report_path: Path, *, fresh_after: date | None = None, adaptive: bool = False,
) -> dict:
    selection_path = report_path.with_suffix(".selection.json")
    if report_path.suffix.lower() != ".json" or report_path.exists() or selection_path.exists():
        raise ValueError("escolha um novo caminho .json para a rodada")
    if validation_start >= holdout_start:
        raise ValueError("a validação precisa vir antes do teste")
    if fresh_after is not None:
        require_unseen_holdout(holdout_start, fresh_after)
    if any(previous.day >= current.day for previous, current in zip(sessions, sessions[1:])):
        raise ValueError("sessões repetidas ou fora de ordem")
    development = [day for day in sessions if day.day < validation_start]
    validation = [day for day in sessions if validation_start <= day.day < holdout_start]
    final = [day for day in sessions if day.day >= holdout_start]
    if min(len(development), len(validation), len(final)) < MIN_SESSIONS:
        raise ValueError(f"cada período precisa de ao menos {MIN_SESSIONS} sessões completas")

    prep = {"opening_tutorials": True, "keltner_tutorials": True}
    development_days = prepare(development, **prep)
    history = [reward_row(day) for day in development_days] if adaptive else []
    learned, training = fit_policy(development_days, history=history if adaptive else None)
    del development_days
    references = {name: dict.fromkeys(REGIMES, name) for name in (CASH, *ARMS)}
    policies = {**learned, **references}
    validation_days = prepare(validation, **prep)
    validation_rewards = [reward_row(day) for day in validation_days] if adaptive else []
    adaptive_validation = rolling_choices(history, validation_rewards) if adaptive else {}
    validation_results = simulate(validation_days, policies, adaptive_choices=adaptive_validation)
    del validation_days
    checks = {name: gates(validation_results[name]["profiles"]) for name in (*learned, *adaptive_validation)}
    validated = [name for name, flags in checks.items() if all(flags.values())]
    selected = max(validated, key=lambda name: validation_results[name]["profiles"]["stress"]["net_pnl"], default=CASH)
    frozen = {
        "experiment": "win_opening_context_policy_v1", "provenance": provenance,
        "periods": {"development": period(development), "validation": period(validation), "holdout": period(final)},
        "decision_minute": CONTEXT_MINUTES, "trend_efficiency": TREND_EFFICIENCY, "min_context_days": MIN_CONTEXT_DAYS,
        "training_profile": "stress", "training_reward": "session_net_pnl_brl_from_initial_cash",
        "costs": {label: asdict(cost) for label, cost in PROFILES.items()},
        "training": training, "policies": policies, "validation": validation_results,
        "validation_gates": checks, "selected_before_holdout": selected,
        "holdout_eligibility": holdout_eligibility(holdout_start, fresh_after, provenance),
    }
    if adaptive:
        frozen["experiment"] = "win_rolling_context_policy_v2"
        frozen["rolling_configuration"] = {
            "windows": list(RECENT_WINDOWS), "minimum_context_days": MIN_RECENT_CONTEXT_DAYS,
            "standard_error_penalty": REWARD_PENALTY, "feedback_available": "after_session_close",
            "validation_action_counts": {name: dict(Counter(path)) for name, path in adaptive_validation.items()},
        }
    write_json(selection_path, frozen)
    final_days = prepare(final, **prep)
    adaptive_final = rolling_choices(history + validation_rewards, [reward_row(day) for day in final_days]) if adaptive else {}
    holdout = simulate(final_days, policies, adaptive_choices=adaptive_final)
    selected_gates = gates(holdout[selected]["profiles"]) if selected != CASH else {}
    passed = (bool(selected_gates) and all(selected_gates.values())
              and frozen["holdout_eligibility"] == "declared_unseen")
    result = {**frozen, "holdout": holdout, "selected_strategy_gates": selected_gates,
              "holdout_is_diagnostic_for_unselected": True, "live_ready": False,
              "status": "review_for_external_paper" if passed else "research_only"}
    write_json(report_path, result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="append", type=Path, required=True, help="CSV M1, em ordem de data")
    parser.add_argument("--source", required=True)
    parser.add_argument("--price-basis", required=True)
    parser.add_argument("--validation-start", type=date.fromisoformat, required=True)
    parser.add_argument("--holdout-start", type=date.fromisoformat, required=True)
    parser.add_argument("--fresh-after", type=date.fromisoformat)
    parser.add_argument("--adaptive", action="store_true", help="compara também as janelas móveis de 120 e 240 pregões")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        sessions, provenance = load_inputs(args.csv, args.source, args.price_basis)
        result = evaluate_policy(sessions, provenance, args.validation_start, args.holdout_start, args.report,
                                 fresh_after=args.fresh_after, adaptive=args.adaptive)
        print(json.dumps({key: result[key] for key in ("selected_before_holdout", "holdout_eligibility", "status")}))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"erro: {error}\n")


if __name__ == "__main__":
    main()
