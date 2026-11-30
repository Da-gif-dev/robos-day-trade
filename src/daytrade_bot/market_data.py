from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Iterable

from .domain import Candle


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
        for candle in candles:
            stamp = candle.timestamp
            if stamp.utcoffset() is None:
                raise ValueError("timestamps precisam de offset UTC explícito")
            if previous is not None and stamp <= previous:
                raise ValueError("timestamps duplicados ou fora de ordem")
            previous = stamp
            values = (candle.open, candle.high, candle.low, candle.close, candle.volume)
            if not all(math.isfinite(value) for value in values):
                raise ValueError("preço ou volume não finito")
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
