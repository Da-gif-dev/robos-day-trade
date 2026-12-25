"""Verifica um bloco reservado do WIN e deriva M1 dos negócios recebidos."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import date, datetime
from io import StringIO
from itertools import groupby
from pathlib import Path
from typing import Iterator, Sequence

from .cli import provenance_label
from .domain import Candle
from .market_data import MarketDataAgent
from .renko_research import MAX_CSV_FILES, TradePrint, read_prints
from .strategies.masuda import TICK
from .win_calendar import BLOCKS, PLAN
from .win_replay import WINDOW

HEADER = ("timestamp", "open", "high", "low", "close", "volume")


def expected_sessions(block: str = "confirmation") -> dict[date, str]:
    if block not in BLOCKS:
        raise ValueError("bloco de aquisição desconhecido")
    return BLOCKS[block].sessions()


def ordered_prints(paths: Sequence[Path], hashes: list[str],
                   calendar: dict[date, str]) -> Iterator[TradePrint]:
    previous = None
    for path in paths:
        for trade in read_prints(path, hashes):
            if previous is not None and trade.timestamp < previous:
                raise ValueError("arquivos de negócios fora de ordem")
            day = trade.timestamp.date()
            if calendar.get(day) != trade.symbol:
                raise ValueError(f"data ou vencimento fora do plano de aquisição em {day}: {trade.symbol}")
            previous = trade.timestamp
            yield trade


def minute_stamp(trade: TradePrint) -> datetime:
    return trade.timestamp.replace(second=0, microsecond=0)


def normalize(paths: Sequence[Path], *, block: str = "confirmation") -> tuple[bytes, dict]:
    if not 1 <= len(paths) <= MAX_CSV_FILES:
        raise ValueError(f"informe de um a {MAX_CSV_FILES} arquivos de negócios")
    calendar = expected_sessions(block)
    hashes = []
    trades_by_day: dict[date, int] = {}
    candles = []
    for minute, prints in groupby(ordered_prints(paths, hashes, calendar), key=minute_stamp):
        first = next(prints)
        high = low = close = first.price
        count, volume = 1, first.quantity
        for trade in prints:
            high, low = max(high, trade.price), min(low, trade.price)
            close = trade.price
            count += 1
            volume += trade.quantity
        candles.append(Candle(minute, first.price * TICK, high * TICK, low * TICK, close * TICK, volume))
        day = minute.date()
        trades_by_day[day] = trades_by_day.get(day, 0) + count
    missing = tuple(day.isoformat() for day in calendar if day not in trades_by_day)
    if missing:
        raise ValueError(f"faltam {len(missing)} pregões no lote. Primeiros: {', '.join(missing[:5])}")
    MarketDataAgent(WINDOW).prepare(candles)
    with StringIO(newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEADER)
        for bar in candles:
            writer.writerow((bar.timestamp.isoformat(), bar.open, bar.high, bar.low, bar.close, bar.volume))
        payload = out.getvalue().encode("utf-8")
    return payload, {"plan": PLAN, "block": block, "session_start": min(calendar), "session_end": max(calendar),
                     "sessions": len(calendar), "m1_rows": len(candles),
                     "trades_by_session": [{"date": day.isoformat(), "symbol": contract, "trades": trades_by_day[day]}
                                           for day, contract in calendar.items()],
                     "trades_csv_sha256": hashes, "m1_csv_sha256": hashlib.sha256(payload).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--plan", action="store_true", help="lista datas e vencimentos esperados, sem ler preços")
    inputs.add_argument("--csv", action="append", type=Path, help="negócios por vencimento, em ordem")
    parser.add_argument("--block", choices=tuple(BLOCKS), default="confirmation")
    parser.add_argument("--m1", type=Path, help="novo caminho para o CSV M1")
    parser.add_argument("--source", help="fornecedor e direito de uso declarados pelo operador")
    args = parser.parse_args()
    try:
        if args.plan:
            if args.m1 or args.source:
                raise ValueError("--plan lista o calendário sem parâmetros de importação")
            calendar = expected_sessions(args.block)
            print(json.dumps({"plan": PLAN, "block": args.block, "sessions": len(calendar),
                              "dates": [{"date": day.isoformat(), "symbol": symbol} for day, symbol in calendar.items()]},
                             ensure_ascii=False, indent=2))
            return
        if not args.m1 or not args.source:
            raise ValueError("informe --m1 e --source para importar os negócios")
        if args.m1.suffix.lower() != ".csv" or args.m1.exists():
            raise ValueError("escolha um novo caminho CSV para o M1 normalizado")
        source = provenance_label(args.source)
        payload, report = normalize(args.csv, block=args.block)
        args.m1.parent.mkdir(parents=True, exist_ok=True)
        with args.m1.open("xb") as output:
            output.write(payload)
        print(json.dumps({"source": source, **report}, ensure_ascii=False, indent=2,
                         default=lambda value: value.isoformat()))
    except (csv.Error, OSError, ValueError) as error:
        parser.exit(2, f"erro: {error}\n")


if __name__ == "__main__":
    main()
