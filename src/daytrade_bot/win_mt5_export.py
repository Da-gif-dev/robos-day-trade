"""Converte uma exportação de ticks autorizada do MT5, de um vencimento WIN."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import stat
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from os import fstat
from pathlib import Path
from tempfile import TemporaryFile
from typing import Iterator, TextIO

from .cli import provenance_label
from .instruments import WIN
from .renko_research import CONTRACT, HEADER, MAX_CSV_BYTES

MT5_COLUMNS = ("DATE", "TIME", "BID", "ASK", "LAST", "VOLUME", "FLAGS")
TRADE_FLAGS = 8 | 16 | 32 | 64
MAX_LINE = 512


def bounded_lines(handle: TextIO) -> Iterator[str]:
    while line := handle.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            raise ValueError("linha do arquivo MT5 excede o limite")
        yield line


def mt5_header(line: str) -> str:
    for delimiter in ("\t", ",", ";"):
        names = tuple(name.strip().strip("<>").upper() for name in line.strip().split(delimiter))
        if names in (MT5_COLUMNS, (*MT5_COLUMNS[:5], "VOL", "FLAGS")):
            return delimiter
    raise ValueError("exporte a aba Ticks do MT5 com DATE, TIME, BID, ASK, LAST, VOLUME e FLAGS")


def trade_value(raw: str, upper: int) -> int:
    value = raw.strip().replace(",", ".")
    if not re.fullmatch(r"\d{1,9}(?:\.\d{1,8})?", value, re.ASCII):
        raise ValueError("preço e volume executado devem ser informados em cada negócio")
    number = Decimal(value)
    if not 1 <= number <= upper or number != number.to_integral_value():
        raise ValueError("preço em pontos ou quantidade fora do formato inteiro do WIN")
    return int(number)


def write_trades(handle: TextIO, output: TextIO, symbol: str, export_time: timezone) -> tuple[int, int]:
    lines = bounded_lines(handle)
    delimiter = mt5_header(next(lines, ""))
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(HEADER)
    quotes = trades = 0
    prior = None
    for number, row in enumerate(csv.reader(lines, delimiter=delimiter, strict=True), 2):
        try:
            day, clock, _, _, price, volume, flag_text = row
            stamp = datetime.fromisoformat(day.replace(".", "-") + "T" + clock)
            if (stamp.tzinfo is not None or (prior is not None and stamp < prior)
                    or not re.fullmatch(r"[0-9]{1,10}", flag_text.strip())):
                raise ValueError("timestamp fora de ordem, fuso embutido ou flags inválidas")
            prior = stamp
            if not (int(flag_text) & TRADE_FLAGS):
                quotes += 1
                continue
            points, quantity = trade_value(price, 1_000_000), trade_value(volume, 100_000)
            if points % WIN.tick_size:
                raise ValueError("preço executado fora da grade de cinco pontos")
        except ValueError as error:
            raise ValueError(f"exportação MT5 inválida na linha {number}: {error}") from error
        writer.writerow((stamp.replace(tzinfo=export_time).isoformat(), symbol, points, quantity))
        trades += 1
    if not trades:
        raise ValueError("a exportação não contém negócios executados")
    return trades, quotes


def convert(path: Path, output: Path, *, symbol: str, utc_offset_minutes: int, source: str, license_: str) -> dict:
    if not CONTRACT.fullmatch(symbol) or not -840 <= utc_offset_minutes <= 840:
        raise ValueError("informe um vencimento individual WIN e o desvio UTC da exportação")
    if not path.is_file() or output.suffix.lower() != ".csv" or output.exists():
        raise ValueError("forneça um arquivo MT5 regular e um caminho novo para o CSV de saída")
    source, license_ = provenance_label(source), provenance_label(license_)
    digest = hashlib.sha256()
    with path.open("rb") as original, TemporaryFile() as snapshot, TemporaryFile(mode="w+t", encoding="utf-8", newline="") as converted:
        info = fstat(original.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_CSV_BYTES:
            raise ValueError("arquivo MT5 vazio, irregular ou acima de 256 MiB")
        size = 0
        while chunk := original.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_CSV_BYTES:
                raise ValueError("arquivo MT5 acima de 256 MiB")
            digest.update(chunk)
            snapshot.write(chunk)
        snapshot.seek(0)
        encoding = "utf-16" if snapshot.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
        snapshot.seek(0)
        with io.TextIOWrapper(snapshot, encoding=encoding, newline="") as data:
            trades, quotes = write_trades(data, converted, symbol, timezone(timedelta(minutes=utc_offset_minutes)))
        converted.seek(0)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="") as result:
            shutil.copyfileobj(converted, result)
    return {"source": source, "license": license_, "symbol": symbol, "utc_offset_minutes": utc_offset_minutes,
            "mt5_sha256": digest.hexdigest(), "trades": trades, "quote_rows_skipped": quotes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--utc-offset-minutes", type=int, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--license", required=True)
    args = parser.parse_args()
    try:
        report = convert(args.input, args.output, symbol=args.symbol, utc_offset_minutes=args.utc_offset_minutes,
                         source=args.source, license_=args.license)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"erro: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
