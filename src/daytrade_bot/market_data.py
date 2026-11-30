from __future__ import annotations

import csv
import hashlib
import io
import random
import stat
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from os import fstat
from pathlib import Path
from typing import Iterable

from .domain import Candle

MAX_CSV_BYTES = 32 * 1024 * 1024
MAX_CANDLES = 250_000
CSV_REQUIRED = frozenset({"timestamp", "open", "high", "low", "close"})
CSV_FIELDS = CSV_REQUIRED | {"volume"}


def read_candle_csv(path: Path, *, strict_schema: bool = True) -> tuple[list[Candle], str]:
    """Carrega e identifica o mesmo snapshot limitado de um arquivo local."""
    if not path.is_file():
        raise ValueError("o CSV deve ser um arquivo regular")
    with path.open("rb") as source:
        info = fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_CSV_BYTES:
            raise ValueError("o CSV excede 32 MiB ou não é um arquivo regular")
        snapshot = source.read(MAX_CSV_BYTES + 1)
    if len(snapshot) > MAX_CSV_BYTES:
        raise ValueError("o CSV excede 32 MiB")

    rows = csv.reader(io.StringIO(snapshot.decode("utf-8-sig"), newline=""), strict=True)
    header = next(rows, [])
    fields = set(header)
    if (len(header) > 64 or len(header) != len(fields) or not CSV_REQUIRED <= fields
            or (strict_schema and not fields <= CSV_FIELDS)):
        raise ValueError("cabeçalho CSV inválido ou duplicado")
    index = {field: header.index(field) for field in fields & CSV_FIELDS}
    candles = []
    for row in rows:
        if not row:
            continue
        if len(candles) >= MAX_CANDLES:
            raise ValueError("o CSV excede 250.000 candles")
        if len(row) != len(header) or any(len(row[i]) > 64 for i in index.values()):
            raise ValueError(f"campos CSV inválidos na linha {rows.line_num}")
        try:
            volume = row[index["volume"]] if "volume" in index else ""
            candles.append(Candle(
                timestamp=datetime.fromisoformat(row[index["timestamp"]]),
                open=float(row[index["open"]]), high=float(row[index["high"]]),
                low=float(row[index["low"]]), close=float(row[index["close"]]),
                volume=float(volume or 0),
            ))
        except ValueError as error:
            raise ValueError(f"candle CSV inválido na linha {rows.line_num}") from error
    if not candles:
        raise ValueError("o CSV está sem candles")
    return candles, hashlib.sha256(snapshot).hexdigest()

@dataclass(frozen=True, slots=True)
class SessionSpec:
    start: time = time(9)
    end: time = time(10)
    step_minutes: int = 1
    offset_minutes: int = -180

    def __post_init__(self) -> None:
        duration = self.minute(self.end) - self.minute(self.start)
        if any(t.tzinfo or t.second or t.microsecond for t in (self.start, self.end)):
            raise ValueError("use horários locais no formato HH:MM")
        if self.step_minutes < 1 or duration <= 0 or duration % self.step_minutes:
            raise ValueError("sessão deve ser intradiária e divisível pelo intervalo")
        if not -1440 < self.offset_minutes < 1440:
            raise ValueError("offset UTC inválido")

    @staticmethod
    def minute(value: time) -> int:
        return value.hour * 60 + value.minute

    @property
    def tz(self) -> timezone:
        return timezone(timedelta(minutes=self.offset_minutes))

    @property
    def bars(self) -> int:
        return (self.minute(self.end) - self.minute(self.start)) // self.step_minutes


@dataclass(frozen=True, slots=True)
class Session:
    day: date
    candles: tuple[Candle, ...]


class MarketDataAgent:
    def __init__(self, spec: SessionSpec) -> None:
        self.spec = spec

    def prepare(self, candles: Iterable[Candle]) -> tuple[Session, ...]:
        sessions: dict[date, list[Candle]] = {}
        previous: datetime | None = None
        start_minute = self.spec.minute(self.spec.start)
        end_minute = self.spec.minute(self.spec.end)
        for index, candle in enumerate(candles):
            if index >= MAX_CANDLES:
                raise ValueError("o lote excede 250.000 candles")
            stamp = candle.timestamp
            if stamp.utcoffset() is None:
                raise ValueError("timestamps precisam de offset UTC explícito")
            if previous is not None and stamp <= previous:
                raise ValueError("timestamps duplicados ou fora de ordem")
            previous = stamp
            prices = (candle.open, candle.high, candle.low, candle.close)
            if not all(1e-8 <= value <= 1e9 for value in prices) or not 0 <= candle.volume <= 1e18:
                raise ValueError("preço ou volume fora da faixa aceita")
            local = stamp.astimezone(self.spec.tz)
            minute = self.spec.minute(local.time())
            if not start_minute <= minute < end_minute:
                continue
            bars = sessions.setdefault(local.date(), [])
            expected = start_minute + len(bars) * self.spec.step_minutes
            if minute != expected or local.second or local.microsecond:
                raise ValueError(f"lacuna ou desalinhamento em {local.isoformat()}")
            bars.append(candle)
        if not sessions:
            raise ValueError("nenhum candle na janela solicitada")
        for day, bars in sessions.items():
            if len(bars) != self.spec.bars:
                raise ValueError(f"sessão incompleta: {day}")
        return tuple(Session(day, tuple(bars)) for day, bars in sessions.items())


def synthetic_candles(spec: SessionSpec, count: int, seed: int) -> Iterable[Candle]:
    """Cenários reproduzíveis de tendência, reversão e volatilidade."""
    rng = random.Random(seed)
    day = date(2024, 1, 2)
    price = 100.0
    for session_index in range(count):
        while day.weekday() >= 5:
            day += timedelta(days=1)
        stamp = datetime.combine(day, spec.start, spec.tz)
        price *= 1 + rng.uniform(-0.015, 0.015)
        anchor = price
        regime = session_index % 4
        for bar_index in range(spec.bars):
            drift = (0.0008, -0.00065, 0.0, 0.0)[regime]
            if regime == 2:
                drift = 0.12 * (anchor / price - 1)
            open_price = price
            price *= 1 + drift + rng.gauss(0, 0.005 if regime == 3 else 0.0018)
            wiggle = open_price * rng.uniform(0.0002, 0.001)
            yield Candle(
                stamp + timedelta(minutes=bar_index * spec.step_minutes),
                open_price, max(open_price, price) + wiggle,
                min(open_price, price) - wiggle, price, rng.randint(500, 3000),
            )
        day += timedelta(days=1)
