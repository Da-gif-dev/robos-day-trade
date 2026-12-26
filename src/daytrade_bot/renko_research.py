"""Simulador do pullback Renko 6R em WIN, por negócios em ordem de execução."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import stat
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from itertools import chain, groupby
from os import fstat
from pathlib import Path
from typing import Iterator, Sequence

from .cli import provenance_label
from .domain import Fill, Side
from .monte_carlo import CandidatePath, MonteCarloAgent, MonteCarloConfig
from .replay import AuditAgent, SessionAudit
from .strategies.masuda import TICK
from .strategies.renko import MID_TREND_PERIOD, WAVE_PERIODS, PullbackRenko, RenkoBuilder
from .win_calendar import CONFIRMATION, PLAN, RENKO_PRIOR
from .win_replay import (
    DAILY_LOSS, EQUITY_FLOOR, INITIAL_CASH, MAX_NOTIONAL, MAX_TRADES,
    REAL_PER_TICK, TRADE_RISK, WINDOW, Costs, Position, close_position, ticks,
)
from .win_research import MIN_SESSIONS, gates, require_unseen_holdout, summary, write_json

HEADER = ["timestamp", "symbol", "price", "quantity"]
CONTRACT = re.compile(r"WIN[GJMQVZ][0-9]{2}")
MAX_CSV_BYTES = 256 * 1024 * 1024
MAX_CSV_FILES = 180
MIN_READ_TIME = time(9, 5)
MAX_READ_TIME = time(16, 55)
STOP_TICKS = 100 // TICK
TARGET_TICKS = 150 // TICK
LIMIT_LIFETIME = timedelta(minutes=5)
SLOW_ENTRY_PERIOD = 72
MAX_CONFIRM_GAP = timedelta(minutes=15)
RENKO_ANCHORS = ("session", "contract")


@dataclass(frozen=True, slots=True)
class TradePrint:
    timestamp: datetime
    symbol: str
    price: int
    quantity: int = 1


@dataclass(frozen=True, slots=True)
class TickCosts:
    penetration: int
    stop_slippage: int
    fee: float
    delay_seconds: int


PROFILES = {"base": TickCosts(1, 1, 0.50, 0), "stress": TickCosts(2, 2, 1.0, 1)}


def read_prints(path: Path, hashes: list[str]) -> Iterator[TradePrint]:
    if not path.is_file():
        raise ValueError("o CSV de negócios deve ser um arquivo regular")
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        info = fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_CSV_BYTES:
            raise ValueError("arquivo de negócios vazio ou acima de 256 MiB")
        previous = None
        size = 0
        number = 0
        while line := handle.readline(256):
            size += len(line)
            number += 1
            if len(line) >= 256 or size > MAX_CSV_BYTES:
                raise ValueError(f"linha ou arquivo de negócios excede o limite ({number})")
            digest.update(line)
            row = next(csv.reader([line.decode("utf-8-sig" if number == 1 else "utf-8")], strict=True))
            if number == 1:
                if row != HEADER:
                    raise ValueError("cabeçalho esperado: timestamp,symbol,price,quantity")
                continue
            if len(row) != len(HEADER):
                raise ValueError(f"negócio com campos ausentes ou a mais na linha {number}")
            symbol = row[1]
            stamp = datetime.fromisoformat(row[0])
            if (not CONTRACT.fullmatch(symbol) or stamp.utcoffset() is None
                    or (previous is not None and stamp < previous)):
                raise ValueError(f"contrato ou horário inválido na linha {number}")
            previous = stamp
            raw_price, size_contracts = float(row[2]), int(row[3])
            if not 0 < size_contracts <= 100_000 or not TICK <= raw_price <= 1_000_000:
                raise ValueError(f"preço ou quantidade fora da faixa na linha {number}")
            local = stamp.astimezone(WINDOW.tz)
            if WINDOW.start <= local.time() < WINDOW.end:
                yield TradePrint(local, symbol, ticks(raw_price), size_contracts)
        if number < 2:
            raise ValueError("CSV de negócios sem registros")
    fingerprint = digest.hexdigest()
    if fingerprint in hashes:
        raise ValueError("arquivo de negócios repetido")
    hashes.append(fingerprint)


@dataclass(frozen=True, slots=True)
class Limit:
    side: int
    price: int
    eligible_at: datetime
    target: int | None = None
    expires_at: datetime | None = None


class TickReplay:
    def __init__(self, profile: TickCosts, *, limit_lifetime: timedelta | None = None) -> None:
        self.profile = profile
        self.limit_lifetime = limit_lifetime
        self.audit = AuditAgent(INITIAL_CASH)
        self.cash = INITIAL_CASH
        self.start_day()

    def start_day(self) -> None:
        self.starting_cash = self.cash
        self.prior_trades = len(self.audit.trades)
        self.pending: Limit | None = None
        self.position: Position | None = None
        self.expired_candidate: tuple[int, int] | None = None

    def enter(self, limit: Limit, trade: TradePrint) -> None:
        fee = self.profile.fee
        loss = (STOP_TICKS + self.profile.stop_slippage) * REAL_PER_TICK + 2 * fee
        stop = limit.price - limit.side * STOP_TICKS
        target = limit.target if limit.target is not None else limit.price + limit.side * TARGET_TICKS
        if min(stop, target) <= 0:
            self.audit.reject("stop_ou_alvo_invalido")
            return
        if loss > min(TRADE_RISK, DAILY_LOSS + self.cash - self.starting_cash):
            self.audit.reject("orcamento_de_perda")
            return
        if self.cash < EQUITY_FLOOR + loss or limit.price * REAL_PER_TICK > MAX_NOTIONAL:
            self.audit.reject("piso_de_patrimonio_ou_nocional")
            return
        fill = Fill(trade.timestamp, trade.symbol, Side.BUY if limit.side > 0 else Side.SELL,
                    1, limit.price * TICK, fee, -fee)
        self.position = Position(fill, limit.side, limit.price, stop, target)

    def exit(self, trade: TradePrint, price: int, reason: str, slip: int) -> None:
        assert self.position is not None
        costs = Costs(slip, self.profile.fee, 0)
        result = close_position(self.position, price, trade.timestamp, reason, costs)
        self.audit.trades.append(result)
        self.cash += result.net_pnl
        self.audit.mark(self.cash)
        self.position = None

    def observe(self, trade: TradePrint) -> None:
        self.audit.bars += 1
        pos, pending = self.position, self.pending
        if pending is not None and pending.expires_at is not None and trade.timestamp >= pending.expires_at:
            self.audit.reject("limite_expirado")
            self.expired_candidate = (pending.side, pending.price)
            pending = self.pending = None
        if pos is not None:
            self.audit.exposed_bars += 1
            if pos.direction * (trade.price - pos.stop) <= 0:
                self.exit(trade, trade.price, "stop_no_negocio", self.profile.stop_slippage)
            elif pos.direction * (trade.price - pos.target) >= self.profile.penetration:
                self.exit(trade, pos.target, "alvo_limitado", 0)
            else:
                self.audit.mark(self.cash + pos.direction * (trade.price - pos.entry) * REAL_PER_TICK
                                - 2 * self.profile.fee)
        elif (pending is not None and trade.timestamp >= pending.eligible_at
              and pending.side * (pending.price - trade.price) >= self.profile.penetration):
            self.enter(pending, trade)
            self.pending = None
            if self.position is not None and pending.side * (trade.price - self.position.stop) <= 0:
                self.exit(trade, trade.price, "gap_no_stop_na_entrada", self.profile.stop_slippage)

    def replace_limit(self, candidate: tuple[int, int] | None, trade: TradePrint, *, target: int | None = None) -> None:
        if candidate is not None and candidate == self.expired_candidate:
            return
        self.expired_candidate = None
        if self.position is not None or candidate is None:
            self.pending = None
            return
        if (len(self.audit.trades) - self.prior_trades >= MAX_TRADES
                or self.cash - self.starting_cash <= -DAILY_LOSS):
            return
        side, price = candidate
        if self.pending is None or (side, price) != (self.pending.side, self.pending.price):
            self.pending = None
            if target is not None and side * (target - price) * REAL_PER_TICK <= 2 * self.profile.fee:
                self.audit.reject("banda_keltner_sem_espaco")
                return
            expires_at = trade.timestamp + self.limit_lifetime if self.limit_lifetime is not None else None
            self.pending = Limit(side, price, trade.timestamp + timedelta(seconds=self.profile.delay_seconds),
                                 target, expires_at)

    def end_day(self, trade: TradePrint) -> None:
        if self.position is not None:
            self.exit(trade, trade.price, "ultimo_negocio_da_janela", self.profile.stop_slippage)
        net = self.cash - self.starting_cash
        self.audit.sessions.append(SessionAudit(trade.timestamp.date(), net, self.cash, net <= -DAILY_LOSS))


def replay(
    paths: Sequence[Path], source: str, *, details: bool = False, compare_targets: bool = False,
    compare_expiry: bool = False, compare_slow_entry: bool = False, compare_histogram: bool = False,
    compare_alignment: bool = False, compare_waves: bool = False,
    holdout_start: date | None = None, fresh_after: date | None = None,
    selection_path: Path | None = None, reserved_q1: bool = False, renko_anchor: str = "session",
) -> dict:
    if renko_anchor not in RENKO_ANCHORS:
        raise ValueError("âncora Renko deve ser session ou contract")
    if (holdout_start is None) != (fresh_after is None) or (holdout_start is None) != (selection_path is None):
        raise ValueError("informe juntos data inicial, último pregão consultado e caminho de seleção")
    if reserved_q1 and holdout_start != CONFIRMATION.first:
        raise ValueError("o teste reservado deve começar em 02/01/2026")
    reserved = (RENKO_PRIOR.sessions() | CONFIRMATION.sessions()) if reserved_q1 else {}
    calendar = iter(reserved.items())
    if holdout_start is not None:
        require_unseen_holdout(holdout_start, fresh_after)
        if selection_path.exists():
            raise ValueError("escolha um novo caminho de seleção")
        compare_targets = compare_expiry = True
    hashes: list[str] = []
    variants = {"fixed": None}
    if compare_targets:
        variants["keltner"] = None
    if compare_expiry:
        variants["expires_5m"] = LIMIT_LIFETIME
    if compare_slow_entry:
        variants["mme72_entry"] = None
    if compare_histogram:
        variants["macd_histogram"] = None
    if compare_alignment:
        variants["ema_alignment"] = None
    if compare_waves:
        variants["wave_alignment"] = None
    engines = new_replays(variants)
    trades = (trade for path in paths for trade in read_prints(path, hashes))
    coverage = []
    validation = None
    holdout_offset = 0
    builder = RenkoBuilder()
    chart_contract = None
    for day, feed in groupby(trades, key=lambda trade: trade.timestamp.date()):
        if coverage and day <= coverage[-1]["day"]:
            raise ValueError("datas repetidas ou fora de ordem nos arquivos de negócios")
        first = next(feed)
        if reserved_q1:
            expected = next(calendar, None)
            if expected != (day, first.symbol):
                raise ValueError(f"pregão ou vencimento fora do calendário reservado: {day} {first.symbol}; esperado {expected}")
        if holdout_start is not None and day >= holdout_start and validation is None:
            if not coverage:
                raise ValueError("forneça sessões de validação anteriores ao período final")
            if reserved_q1 and not adequate_coverage(coverage):
                raise ValueError("o bloco anterior reservado falhou na cobertura de negócios do Renko")
            validation = select_renko(engines, coverage)
            holdout_offset = len(coverage)
            write_json(selection_path, {
                **validation, "source": source, "holdout_start": holdout_start, "unseen_after": fresh_after,
                "validation_start": coverage[0]["day"], "validation_end": coverage[-1]["day"],
                "renko_anchor": renko_anchor,
                **({"reserved_plan": PLAN} if reserved_q1 else {}),
                "profiles": {label: asdict(profile) for label, profile in PROFILES.items()},
                "entry_ema_periods": {name: SLOW_ENTRY_PERIOD if name == "mme72_entry" else 21 for name in variants},
                "momentum_filters": {name: "histogram_26_55_9" if name == "macd_histogram" else "macd_line_12_26"
                                     for name in variants},
                "trend_ema_periods": {name: [21, MID_TREND_PERIOD, 72] if name == "ema_alignment" else [21, 72]
                                      for name in variants},
                **({"wave_alignment_periods": list(WAVE_PERIODS)} if compare_waves else {}),
                "limit_lifetime_seconds": LIMIT_LIFETIME.total_seconds(),
                "stop_points": STOP_TICKS * TICK, "fixed_target_points": TARGET_TICKS * TICK,
            })
            engines = new_replays(variants)
            chart_contract = None
        last = first
        max_gap = timedelta()
        prints_seen = bricks_seen = 0
        carried = renko_anchor == "contract" and chart_contract == first.symbol
        if not carried:
            builder = RenkoBuilder()
        chart_contract = first.symbol
        strategy = PullbackRenko()
        active = tuple(engine for profiles in engines.values() for engine in profiles.values())
        for engine in active:
            engine.start_day()
        for print_ in chain((first,), feed):
            if print_.timestamp < last.timestamp or print_.symbol != first.symbol:
                raise ValueError("sessão usa negócios fora de ordem ou mais de um vencimento")
            max_gap = max(max_gap, print_.timestamp - last.timestamp)
            last = print_
            prints_seen += 1
            for engine in active:
                engine.observe(print_)
            bricks = builder.update(print_.price)
            if bricks:
                bricks_seen += len(bricks)
                candidate = strategy.update(bricks, print_.timestamp, print_.price)
                for name, profiles in engines.items():
                    entry = candidate
                    if name == "mme72_entry":
                        entry = strategy.limit_candidate(print_.timestamp, print_.price, period=SLOW_ENTRY_PERIOD)
                    elif name == "macd_histogram":
                        entry = strategy.limit_candidate(print_.timestamp, print_.price, histogram=True)
                    elif name == "ema_alignment":
                        entry = strategy.limit_candidate(print_.timestamp, print_.price, aligned_mid=True)
                    elif name == "wave_alignment":
                        entry = strategy.limit_candidate(print_.timestamp, print_.price, wave_alignment=True)
                    target = strategy.keltner_target(entry[0]) if name == "keltner" and entry else None
                    for engine in profiles.values():
                        engine.replace_limit(entry, print_, target=target)
        for engine in active:
            engine.end_day(last)
        coverage.append({"day": day, "contract": first.symbol, "first_trade": first.timestamp,
                         "last_trade": last.timestamp, "prints": prints_seen, "bricks": bricks_seen,
                         "anchor_carried": carried,
                         "max_intertrade_gap_seconds": max_gap.total_seconds(),
                         "expected_session_edges_observed": (first.timestamp.time() <= MIN_READ_TIME
                                                             and last.timestamp.time() >= MAX_READ_TIME)})
    if not coverage:
        raise ValueError("sem negócios WIN na janela de 09:00 a 17:00")
    if reserved_q1 and len(coverage) != len(reserved):
        raise ValueError(f"calendário reservado incompleto: {len(coverage)} de {len(reserved)} pregões")
    if holdout_start is not None and validation is None:
        raise ValueError("nenhuma sessão atingiu a data inicial do período final")
    results = summarize_replays(engines, details=details)
    report = {
        "strategy": "pullback_renko_6r_mme_21_72", "source": source, "csv_sha256": hashes,
        "renko_anchor": renko_anchor,
        "unit_of_exposure": "fraction_of_trade_prints", "coverage": coverage,
        "profiles": {label: asdict(profile) for label, profile in PROFILES.items()},
        "results": results["fixed"],
        **({"reserved_plan": PLAN} if reserved_q1 else {}),
        "status": "research_only", "profit_replay_verified": False, "live_ready": False,
    }
    if "keltner" in results:
        report["target_comparison"] = {
            "fixed_target_points": TARGET_TICKS * TICK, "both_stop_points": STOP_TICKS * TICK,
            "keltner_target": {"ema_bricks": 20, "atr_bricks": 20, "atr_multiple": 2.5, "fixed_at_order": True},
            "keltner": results["keltner"],
        }
    if "expires_5m" in results:
        report["expiry_comparison"] = {"limit_lifetime_seconds": LIMIT_LIFETIME.total_seconds(),
                                       "expires_5m": results["expires_5m"]}
    if "mme72_entry" in results:
        report["entry_comparison"] = {"reference_ema_bricks": 21, "variant_ema_bricks": SLOW_ENTRY_PERIOD,
                                      "mme72_entry": results["mme72_entry"]}
    if "macd_histogram" in results:
        report["momentum_comparison"] = {"reference_macd_line": [12, 26], "variant_macd_histogram": [26, 55, 9],
                                         "macd_histogram": results["macd_histogram"]}
    if "ema_alignment" in results:
        report["alignment_comparison"] = {"reference_ema_periods": [21, 72],
                                          "variant_ema_periods": [21, MID_TREND_PERIOD, 72],
                                          "ema_alignment": results["ema_alignment"]}
    if "wave_alignment" in results:
        report["wave_comparison"] = {"added_ema_periods": list(WAVE_PERIODS),
                                     "wave_alignment": results["wave_alignment"]}
    if validation is not None:
        selected = validation["selected"]
        final_coverage_ok = adequate_coverage(coverage[holdout_offset:])
        checks = gates(results[selected]) if selected != "caixa" else None
        report["chronological"] = {"validation": validation, "holdout_start": holdout_start,
                                   "holdout_coverage_ok": final_coverage_ok, "holdout_gates": checks}
        if final_coverage_ok and checks and all(checks.values()):
            report["status"] = "review_for_external_paper"
    return report


def new_replays(variants: dict[str, timedelta | None]) -> dict[str, dict[str, TickReplay]]:
    return {key: {profile: TickReplay(costs, limit_lifetime=lifetime) for profile, costs in PROFILES.items()}
            for key, lifetime in variants.items()}


def summarize_replays(engines: dict[str, dict[str, TickReplay]], *, details: bool = False) -> dict:
    return {key: {profile: summary(engine.audit, details=details) for profile, engine in profiles.items()}
            for key, profiles in engines.items()}


def adequate_coverage(coverage: list[dict]) -> bool:
    return len(coverage) >= MIN_SESSIONS and all(
        day["expected_session_edges_observed"] and day["max_intertrade_gap_seconds"] <= MAX_CONFIRM_GAP.total_seconds()
        for day in coverage
    )


def select_renko(engines: dict[str, dict[str, TickReplay]], coverage: list[dict]) -> dict:
    selection = {"selected": "caixa", "sessions": len(coverage), "coverage_ok": adequate_coverage(coverage),
                 "results": summarize_replays(engines), "ranking": []}
    if selection["coverage_ok"]:
        paths = [CandidatePath(key, *(tuple(day.net_pnl * 100 / INITIAL_CASH for day in profiles[mode].audit.sessions)
                                     for mode in PROFILES)) for key, profiles in engines.items()]
        ranking = MonteCarloAgent(MonteCarloConfig()).rank(paths, (len(coverage),))
        selection["ranking"] = [asdict(row) for row in ranking]
        selection["selected"] = next((row.key for row in ranking if row.score_p05 > 0
                                     and all(gates(selection["results"][row.key]).values())), "caixa")
    return selection


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, action="append", required=True, help="negócios em ordem, por sessão")
    parser.add_argument("--source", required=True, help="origem e convenção da série")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--compare-targets", action="store_true", help="compara alvo fixo e banda de Keltner")
    parser.add_argument("--compare-expiry", action="store_true", help="compara a ordem original e a validade de 5 minutos")
    parser.add_argument("--compare-slow-entry", action="store_true", help="compara os limites nas MME 21 e 72")
    parser.add_argument("--compare-histogram", action="store_true", help="compara linha MACD e histograma no Renko 6R")
    parser.add_argument("--compare-alignment", action="store_true", help="adiciona alinhamento da MME 42")
    parser.add_argument("--compare-waves", action="store_true", help="adiciona alinhamento das MME 9, 21, 42 e 66")
    parser.add_argument("--reserved-q1", action="store_true", help="exige as 120 sessões do plano WIN 2025–2026")
    parser.add_argument("--renko-anchor", choices=RENKO_ANCHORS, default="session",
                        help="mantém a sequência de tijolos entre sessões do mesmo vencimento em modo contract")
    parser.add_argument("--holdout-start", type=date.fromisoformat, help="início do teste final inédito")
    parser.add_argument("--fresh-after", type=date.fromisoformat, help="última data consultada")
    args = parser.parse_args()
    try:
        if len(args.csv) > MAX_CSV_FILES or args.report.suffix.lower() != ".json" or args.report.exists():
            raise ValueError(f"use até {MAX_CSV_FILES} CSVs e um caminho de relatório .json que ainda não exista")
        result = replay(args.csv, provenance_label(args.source), details=args.details,
                        compare_targets=args.compare_targets, compare_expiry=args.compare_expiry,
                        compare_slow_entry=args.compare_slow_entry, compare_histogram=args.compare_histogram,
                        compare_alignment=args.compare_alignment, compare_waves=args.compare_waves,
                        holdout_start=args.holdout_start, fresh_after=args.fresh_after,
                        selection_path=args.report.with_suffix(".selection.json") if args.holdout_start else None,
                        reserved_q1=args.reserved_q1, renko_anchor=args.renko_anchor)
        write_json(args.report, result)
        print(json.dumps({"sessions": len(result["coverage"]), "status": result["status"],
                          "report": str(args.report)}, ensure_ascii=False))
    except (csv.Error, OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
