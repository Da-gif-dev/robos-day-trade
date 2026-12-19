"""Simulador do pullback Renko 6R em WIN, por negócios em ordem de execução."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import stat
from dataclasses import asdict, dataclass
from datetime import datetime, time, timedelta
from itertools import chain, groupby
from os import fstat
from pathlib import Path
from typing import Iterator, Sequence

from .cli import provenance_label
from .domain import Fill, Side
from .replay import AuditAgent, SessionAudit
from .strategies.masuda import TICK
from .strategies.renko import PullbackRenko, RenkoBuilder
from .win_replay import (
    DAILY_LOSS, EQUITY_FLOOR, INITIAL_CASH, MAX_NOTIONAL, MAX_TRADES,
    REAL_PER_TICK, TRADE_RISK, WINDOW, Costs, Position, close_position, ticks,
)
from .win_research import summary, write_json

HEADER = ["timestamp", "symbol", "price", "quantity"]
CONTRACT = re.compile(r"WIN[GJMQVZ][0-9]{2}")
MAX_CSV_BYTES = 256 * 1024 * 1024
MAX_CSV_FILES = 90
MIN_READ_TIME = time(9, 5)
MAX_READ_TIME = time(16, 55)
STOP_TICKS = 100 // TICK
TARGET_TICKS = 150 // TICK


@dataclass(frozen=True, slots=True)
class TradePrint:
    timestamp: datetime
    symbol: str
    price: int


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
                yield TradePrint(local, symbol, ticks(raw_price))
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


class TickReplay:
    def __init__(self, profile: TickCosts) -> None:
        self.profile = profile
        self.audit = AuditAgent(INITIAL_CASH)
        self.cash = INITIAL_CASH
        self.start_day()

    def start_day(self) -> None:
        self.starting_cash = self.cash
        self.prior_trades = len(self.audit.trades)
        self.pending: Limit | None = None
        self.position: Position | None = None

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
            self.pending = Limit(side, price, trade.timestamp + timedelta(seconds=self.profile.delay_seconds), target)

    def end_day(self, trade: TradePrint) -> None:
        if self.position is not None:
            self.exit(trade, trade.price, "ultimo_negocio_da_janela", self.profile.stop_slippage)
        net = self.cash - self.starting_cash
        self.audit.sessions.append(SessionAudit(trade.timestamp.date(), net, self.cash, net <= -DAILY_LOSS))


def replay(paths: Sequence[Path], source: str, *, details: bool = False, compare_targets: bool = False) -> dict:
    hashes: list[str] = []
    replays = {label: TickReplay(profile) for label, profile in PROFILES.items()}
    alternative = {label: TickReplay(profile) for label, profile in PROFILES.items()} if compare_targets else {}
    engines = (*replays.values(), *alternative.values())
    trades = (trade for path in paths for trade in read_prints(path, hashes))
    coverage = []
    for day, feed in groupby(trades, key=lambda trade: trade.timestamp.date()):
        if coverage and day <= coverage[-1]["day"]:
            raise ValueError("datas repetidas ou fora de ordem nos arquivos de negócios")
        first = next(feed)
        last = first
        prints_seen = bricks_seen = 0
        builder, strategy = RenkoBuilder(), PullbackRenko()
        for engine in engines:
            engine.start_day()
        for print_ in chain((first,), feed):
            if print_.timestamp < last.timestamp or print_.symbol != first.symbol:
                raise ValueError("sessão usa negócios fora de ordem ou mais de um vencimento")
            last = print_
            prints_seen += 1
            for engine in engines:
                engine.observe(print_)
            bricks = builder.update(print_.price)
            if bricks:
                bricks_seen += len(bricks)
                candidate = strategy.update(bricks, print_.timestamp, print_.price)
                for engine in replays.values():
                    engine.replace_limit(candidate, print_)
                if alternative:
                    target = strategy.keltner_target(candidate[0]) if candidate is not None else None
                    for engine in alternative.values():
                        engine.replace_limit(candidate, print_, target=target)
        for engine in engines:
            engine.end_day(last)
        coverage.append({"day": day, "contract": first.symbol, "first_trade": first.timestamp,
                         "last_trade": last.timestamp, "prints": prints_seen, "bricks": bricks_seen,
                         "expected_session_edges_observed": (first.timestamp.time() <= MIN_READ_TIME
                                                             and last.timestamp.time() >= MAX_READ_TIME)})
    if not coverage:
        raise ValueError("sem negócios WIN na janela de 09:00 a 17:00")
    report = {
        "strategy": "pullback_renko_6r_mme_21_72", "source": source, "csv_sha256": hashes,
        "unit_of_exposure": "fraction_of_trade_prints", "coverage": coverage,
        "profiles": {label: asdict(profile) for label, profile in PROFILES.items()},
        "results": {label: summary(engine.audit, details=details) for label, engine in replays.items()},
        "status": "research_only", "profit_replay_verified": False, "live_ready": False,
    }
    if alternative:
        report["target_comparison"] = {
            "fixed_target_points": TARGET_TICKS * TICK, "both_stop_points": STOP_TICKS * TICK,
            "keltner_target": {"ema_bricks": 20, "atr_bricks": 20, "atr_multiple": 2.5, "fixed_at_order": True},
            "keltner": {label: summary(engine.audit, details=details) for label, engine in alternative.items()},
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, action="append", required=True, help="negócios em ordem, por sessão")
    parser.add_argument("--source", required=True, help="origem e convenção da série")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--compare-targets", action="store_true", help="compara alvo fixo e banda de Keltner")
    args = parser.parse_args()
    try:
        if len(args.csv) > MAX_CSV_FILES or args.report.suffix.lower() != ".json" or args.report.exists():
            raise ValueError("use até 90 CSVs e um caminho de relatório .json que ainda não exista")
        result = replay(args.csv, provenance_label(args.source), details=args.details,
                        compare_targets=args.compare_targets)
        write_json(args.report, result)
        print(json.dumps({"sessions": len(result["coverage"]), "status": result["status"],
                          "report": str(args.report)}, ensure_ascii=False))
    except (csv.Error, OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
