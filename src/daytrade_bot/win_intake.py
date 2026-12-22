"""Verifica os 60 pregões reservados do WIN e deriva M1 dos negócios recebidos."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import date, datetime, timedelta
from io import StringIO
from itertools import groupby
from pathlib import Path
from typing import Iterator, Sequence

from .cli import provenance_label
from .domain import Candle
from .market_data import MarketDataAgent
from .renko_research import MAX_CSV_FILES, TradePrint, read_prints
from .strategies.masuda import TICK
from .win_replay import WINDOW

FIRST = date(2026, 1, 2)
LAST = date(2026, 3, 31)
ROLL = date(2026, 2, 19)
EXCLUSIONS = frozenset({date(2026, 2, day) for day in (16, 17, 18)})
HEADER = ("timestamp", "open", "high", "low", "close", "volume")


def expected_sessions() -> dict[date, str]:
    dates = (FIRST + timedelta(days=n) for n in range((LAST - FIRST).days + 1))
    return {day: "WING26" if day < ROLL else "WINJ26" for day in dates
            if day.weekday() < 5 and day not in EXCLUSIONS}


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


def normalize(paths: Sequence[Path]) -> tuple[bytes, dict]:
    if not 1 <= len(paths) <= MAX_CSV_FILES:
        raise ValueError(f"informe de um a {MAX_CSV_FILES} arquivos de negócios")
    calendar = expected_sessions()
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
    return payload, {"session_start": FIRST, "session_end": LAST, "sessions": len(calendar), "m1_rows": len(candles),
                     "trades_by_session": [{"date": day.isoformat(), "symbol": contract, "trades": trades_by_day[day]}
                                           for day, contract in calendar.items()],
                     "trades_csv_sha256": hashes, "m1_csv_sha256": hashlib.sha256(payload).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="append", type=Path, required=True, help="negócios por vencimento, em ordem")
    parser.add_argument("--m1", type=Path, required=True, help="novo caminho para o CSV M1")
    parser.add_argument("--source", required=True, help="fornecedor e direito de uso declarados pelo operador")
    args = parser.parse_args()
    try:
        if args.m1.suffix.lower() != ".csv" or args.m1.exists():
            raise ValueError("escolha um novo caminho CSV para o M1 normalizado")
        source = provenance_label(args.source)
        payload, report = normalize(args.csv)
        args.m1.parent.mkdir(parents=True, exist_ok=True)
        with args.m1.open("xb") as output:
            output.write(payload)
        print(json.dumps({"source": source, **report}, ensure_ascii=False, indent=2,
                         default=lambda value: value.isoformat()))
    except (csv.Error, OSError, ValueError) as error:
        parser.exit(2, f"erro: {error}\n")


if __name__ == "__main__":
    main()
